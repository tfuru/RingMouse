#!/usr/bin/env python3
"""
jlcpcb.py - JLCPCB 部品ライブラリ検索・PCB/PCBA 仕様確認・BOM 試算＆CSV出力・キャッシュ管理 CLI

Python 3 標準ライブラリのみで動作し、以下の 2 系統の公開 JSON API を利用します（認証・.env 不要）：
  1. プライマリ  : JLCPCB リアルタイム SMT 部品 API (https://jlcpcb.com/parts 互換: selectSmtComponentList/v2)
  2. フォールバック/補助: jlcsearch オープン JSON API (jlcsearch.tscircuit.com) + EasyEDA 設計メタデータ取得

AGENTS.md「EasyEDA 設計標準ワークフロー」の部品選定・Basic Part 優先・
board/circuit/parts_cache.json キャッシュ管理および JLCPCB PCBA BOM 作成に直接連携できます。
"""

import argparse
import csv
import datetime
import json
import os
import re
import sys
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

USER_AGENT = "RingMouse-JLCPCB-CLI/1.2"
JLCPCB_SEARCH_URL = (
    "https://jlcpcb.com/api/overseas-pcb-order/v1/shoppingCart/smtGood/selectSmtComponentList/v2"
)
JLCSEARCH_API_BASE = "https://jlcsearch.tscircuit.com/api"
HTTP_TIMEOUT = 15
EXTENDED_SETUP_FEE_USD = 3.00

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent.parent
DEFAULT_README_PATH = REPO_ROOT / "board" / "circuit" / "README.md"
DEFAULT_CACHE_PATH = REPO_ROOT / "board" / "circuit" / "parts_cache.json"
DEFAULT_DATASHEET_DIR = REPO_ROOT / "board" / "circuit" / "datasheets"

KNOWN_SUBCOMMANDS = {"search", "info", "stock", "bom", "cache"}
THT_PACKAGE_PATTERNS = ("plugin", "through hole", "through-hole", "tht", "dip-", "radial", "axial", "sip-")


# ---------------------------------------------------------------------------
# Display & Formatting Utilities (CJK width safe)
# ---------------------------------------------------------------------------
def display_width(text: str) -> int:
    w = 0
    for ch in text:
        eaw = unicodedata.east_asian_width(ch)
        w += 2 if eaw in ("F", "W", "A") else 1
    return w


def truncate_text(text: str, max_w: int) -> str:
    text = re.sub(r"\s+", " ", (text or "")).strip()
    if display_width(text) <= max_w:
        return text
    out: List[str] = []
    cur = 0
    for ch in text:
        cw = 2 if unicodedata.east_asian_width(ch) in ("F", "W", "A") else 1
        if cur + cw > max_w - 1:
            break
        out.append(ch)
        cur += cw
    return "".join(out) + "…"


def pad_cell(text: str, width: int, align: str = "left") -> str:
    t = truncate_text(text, width)
    pad = max(0, width - display_width(t))
    return (" " * pad + t) if align == "right" else (t + " " * pad)


def format_price(price: Optional[float]) -> str:
    if price is None:
        return "-"
    if price < 0.01:
        return f"${price:.4f}"
    if price < 1.0:
        return f"${price:.4f}".rstrip("0").rstrip(".")
    return f"${price:.3f}".rstrip("0").rstrip(".")


def format_stock(stock: Optional[int]) -> str:
    if stock is None:
        return "-"
    return f"{int(stock):,}"


def normalize_lcsc(code: str) -> str:
    c = code.strip().upper()
    if c.isdigit():
        return f"C{c}"
    return c


def print_table(headers: List[Tuple[str, int, str]], rows: List[List[str]]) -> None:
    header_line = "  ".join(pad_cell(h, w, a) for h, w, a in headers)
    sep_line = "  ".join("-" * w for _, w, _ in headers)
    print(header_line)
    print(sep_line)
    for r in rows:
        print("  ".join(pad_cell(val, w, a) for val, (_, w, a) in zip(r, headers)))


def escape_md(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "")).strip().replace("|", "\\|")


def price_for_quantity(prices: List[Dict[str, Any]], qty: int) -> Optional[float]:
    if not prices:
        return None
    chosen = prices[0]["price"]
    for tier in sorted(prices, key=lambda x: x["min_qty"]):
        if qty >= tier["min_qty"] and (tier["max_qty"] == -1 or qty <= tier["max_qty"]):
            return tier["price"]
        if qty >= tier["min_qty"]:
            chosen = tier["price"]
    return chosen


def classify_assembly_type(package: str, description: str, moq: int, stock: int, can_presale: int) -> str:
    pkg_l = (package or "").lower()
    desc_l = (description or "").lower()
    if stock <= 0 and can_presale <= 0:
        return "Pre-order"
    if any(p in pkg_l for p in THT_PACKAGE_PATTERNS) or "插件" in description or "through hole" in desc_l:
        return "THT/Plugin"
    if moq == 0 and "smd" not in pkg_l and "smt" not in pkg_l and "qfn" not in pkg_l and "sot" not in pkg_l:
        return "THT/Plugin"
    return "SMT"


# ---------------------------------------------------------------------------
# HTTP & Backend Clients
# ---------------------------------------------------------------------------
def http_json(url: str, payload: Optional[Dict[str, Any]] = None, timeout: int = HTTP_TIMEOUT) -> Any:
    headers = {
        "User-Agent": USER_AGENT,
        "Accept": "application/json",
    }
    data = None
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read().decode("utf-8", errors="replace")
        return json.loads(raw)


def normalize_jlcpcb_item(raw: Dict[str, Any]) -> Dict[str, Any]:
    lib_raw = (raw.get("componentLibraryType") or "").lower()
    is_basic = lib_raw == "base"
    is_preferred = bool(raw.get("preferredComponentFlag"))
    if is_basic:
        lib_type = "Basic"
    elif is_preferred:
        lib_type = "Preferred"
    else:
        lib_type = "Extended"

    prices_raw = raw.get("componentPrices") or []
    prices: List[Dict[str, Any]] = []
    for p in prices_raw:
        if not isinstance(p, dict):
            continue
        pr = p.get("productPrice")
        if pr is not None:
            prices.append({
                "min_qty": int(p.get("startNumber") or 1),
                "max_qty": int(p.get("endNumber") if p.get("endNumber") is not None else -1),
                "price": float(pr),
            })
    prices.sort(key=lambda x: x["min_qty"])
    unit_price = prices[0]["price"] if prices else None

    code = normalize_lcsc(str(raw.get("componentCode") or ""))
    url_suffix = (raw.get("urlSuffix") or "").strip().lstrip("/")
    if url_suffix:
        jlcpcb_url = f"https://jlcpcb.com/partdetail/{url_suffix}"
    elif code:
        jlcpcb_url = f"https://jlcpcb.com/parts/componentSearch?searchTxt={code}"
    else:
        jlcpcb_url = ""
    lcsc_url = raw.get("lcscGoodsUrl") or (f"https://www.lcsc.com/product-detail/{code}.html" if code else "")
    alt_raw = raw.get("componentAlternativesCode") or ""
    alternatives = [
        normalize_lcsc(x)
        for x in re.split(r"[,;\s]+", str(alt_raw))
        if re.match(r"^C?\d{4,}$", x.strip(), re.I)
    ]

    # Structured electrical/mechanical attributes
    attrs: List[Dict[str, str]] = []
    for a in raw.get("attributes") or []:
        if not isinstance(a, dict):
            continue
        name = (a.get("attribute_name_en") or "").strip()
        val = (a.get("attribute_value_name") or "").strip()
        if name and val and val != "-":
            attrs.append({"name": name, "value": val})

    pkg = (raw.get("componentSpecificationEn") or "").strip()
    desc = (raw.get("describe") or raw.get("erpComponentName") or "").strip()
    stock = int(raw.get("stockCount") or 0)
    can_presale = int(raw.get("canPresaleNumber") or 0)
    moq = int(raw.get("leastPatchNumber") or 0)
    loss_num = int(raw.get("lossNumber") or 0)
    assembly_type = classify_assembly_type(pkg, desc, moq, stock, can_presale)

    return {
        "lcsc": code,
        "mfr_part": (raw.get("componentModelEn") or "").strip(),
        "brand": (raw.get("componentBrandEn") or "").strip(),
        "category": (raw.get("componentTypeEn") or "").strip(),
        "package": pkg,
        "library_type": lib_type,
        "is_basic": is_basic,
        "is_preferred": is_preferred,
        "no_fee": is_basic or is_preferred,
        "assembly_type": assembly_type,
        "is_smt": assembly_type == "SMT",
        "stock": stock,
        "can_presale": can_presale,
        "component_source": (raw.get("componentSource") or "").strip(),
        "moq": moq,
        "loss_number": loss_num,
        "min_purchase": int(raw.get("minPurchaseNum") or 1),
        "pre_min_purchase": int(raw.get("preMinPurchaseNum") or 0),
        "rohs": bool(raw.get("rohsFlag")),
        "is_buyable": str(raw.get("isBuyComponent") if raw.get("isBuyComponent") is not None else "1") == "1",
        "no_buy_reason": (raw.get("noBuyReason") or "").strip(),
        "unit_price": unit_price,
        "prices": prices,
        "attributes": attrs,
        "description": desc,
        "datasheet_url": (raw.get("dataManualUrl") or "").strip(),
        "datasheet_mirror_url": (raw.get("dataManualFileAccessIdUrl") or "").strip(),
        "jlcpcb_url": jlcpcb_url,
        "lcsc_url": lcsc_url,
        "alternatives": alternatives,
        "source": "jlcpcb",
    }


def normalize_jlcsearch_item(raw: Dict[str, Any]) -> Dict[str, Any]:
    is_basic = bool(raw.get("is_basic"))
    is_preferred = bool(raw.get("is_preferred"))
    if is_basic:
        lib_type = "Basic"
    elif is_preferred:
        lib_type = "Preferred"
    else:
        lib_type = "Extended"

    code = normalize_lcsc(str(raw.get("lcsc") or ""))
    price_val = raw.get("price")
    unit_price = float(price_val) if price_val is not None else None
    prices = [{"min_qty": 1, "max_qty": -1, "price": unit_price}] if unit_price is not None else []
    pkg = (raw.get("package") or "").strip()
    desc = (raw.get("description") or "").strip()
    stock = int(raw.get("stock") or 0)
    assembly_type = classify_assembly_type(pkg, desc, 1, stock, 0)

    return {
        "lcsc": code,
        "mfr_part": (raw.get("mfr") or "").strip(),
        "brand": "",
        "category": "",
        "package": pkg,
        "library_type": lib_type,
        "is_basic": is_basic,
        "is_preferred": is_preferred,
        "no_fee": is_basic or is_preferred,
        "assembly_type": assembly_type,
        "is_smt": assembly_type == "SMT",
        "stock": stock,
        "can_presale": 0,
        "component_source": "jlcsearch",
        "moq": 1,
        "loss_number": 0,
        "min_purchase": 1,
        "pre_min_purchase": 0,
        "rohs": True,
        "is_buyable": stock > 0,
        "no_buy_reason": "",
        "unit_price": unit_price,
        "prices": prices,
        "attributes": [],
        "description": desc,
        "datasheet_url": "",
        "datasheet_mirror_url": "",
        "jlcpcb_url": f"https://jlcpcb.com/parts/componentSearch?searchTxt={code}" if code else "",
        "lcsc_url": f"https://www.lcsc.com/product-detail/{code}.html" if code else "",
        "alternatives": [],
        "source": "jlcsearch",
    }


def search_jlcpcb_backend(
    keyword: str,
    page: int = 1,
    page_size: int = 20,
    basic_only: bool = False,
    scope: str = "all",
    package: Optional[str] = None,
    brand: Optional[str] = None,
) -> Tuple[int, List[Dict[str, Any]]]:
    payload: Dict[str, Any] = {
        "keyword": keyword,
        "searchType": 2,
        "searchSource": "search",
        "currentPage": page,
        "pageSize": min(max(page_size, 1), 100),
        "stockFlag": scope == "in-stock",
    }
    if basic_only:
        payload["componentLibraryType"] = "base"
    if scope == "presale":
        payload["presaleType"] = "post"
    if package:
        payload["componentSpecificationList"] = [package]
    if brand:
        payload["componentBrandList"] = [brand]

    data = http_json(JLCPCB_SEARCH_URL, payload=payload)
    if data.get("code") != 200:
        raise RuntimeError(f"JLCPCB API returned code={data.get('code')}: {data.get('message')}")
    page_info = (data.get("data") or {}).get("componentPageInfo") or {}
    total = int(page_info.get("total") or 0)
    raw_list = page_info.get("list") or []
    return total, [normalize_jlcpcb_item(item) for item in raw_list]


def search_jlcsearch_backend(
    keyword: str,
    limit: int = 20,
    package: Optional[str] = None,
) -> Tuple[int, List[Dict[str, Any]]]:
    params: Dict[str, Any] = {
        "q": keyword,
        "limit": min(max(limit, 1), 100),
        "full": "true",
    }
    if package:
        params["package"] = package
    url = f"{JLCSEARCH_API_BASE}/search?{urllib.parse.urlencode(params)}"
    data = http_json(url)
    comps = data.get("components") or []
    items = [normalize_jlcsearch_item(item) for item in comps]
    return len(items), items


def parse_easyeda_pins(shapes: List[Any]) -> List[Dict[str, str]]:
    pins: List[Dict[str, str]] = []
    seen = set()
    for shape in shapes or []:
        if not isinstance(shape, str) or not shape.startswith("P~"):
            continue
        sections = shape.split("^^")
        head_fields = sections[0].split("~")
        pin_num = head_fields[3].strip() if len(head_fields) > 3 else ""
        pin_name = ""
        if len(sections) > 3:
            name_fields = sections[3].split("~")
            if len(name_fields) > 4:
                pin_name = name_fields[4].strip()
        if not pin_name:
            pin_name = pin_num
        key = (pin_num, pin_name)
        if pin_num and key not in seen:
            seen.add(key)
            pins.append({"number": pin_num, "name": pin_name})

    def sort_key(p: Dict[str, str]) -> Tuple[int, Any]:
        return (0, int(p["number"])) if p["number"].isdigit() else (1, p["number"])

    pins.sort(key=sort_key)
    return pins


def fetch_easyeda_info(lcsc_code: str) -> Optional[Dict[str, Any]]:
    code = normalize_lcsc(lcsc_code)
    url = f"{JLCSEARCH_API_BASE}/easyeda_components/{urllib.parse.quote(code)}"
    try:
        data = http_json(url, timeout=10)
    except Exception:
        return None
    details = data.get("easyeda_component_details")
    if not isinstance(details, dict):
        return None
    ej = details.get("easyeda_json") or {}
    sym_data = ej.get("dataStr") or {}
    sym_cpara = (sym_data.get("head") or {}).get("c_para") or {}
    pkg_detail = ej.get("packageDetail") or {}
    pkg_cpara = ((pkg_detail.get("dataStr") or {}).get("head") or {}).get("c_para") or {}
    pins = parse_easyeda_pins(sym_data.get("shape") or [])

    return {
        "easyeda_std_uuid": details.get("easyeda_uuid") or ej.get("uuid") or "",
        "easyeda_uuid": details.get("easyeda_uuid") or ej.get("uuid") or "",
        "title": ej.get("title") or "",
        "description": ej.get("description") or "",
        "prefix": sym_cpara.get("pre") or "",
        "smt": bool(ej.get("SMT")) if ej.get("SMT") is not None else None,
        "jlc_on_sale": bool(ej.get("jlcOnSale")) if ej.get("jlcOnSale") is not None else None,
        "footprint_title": pkg_detail.get("title") or sym_cpara.get("package") or "",
        "footprint_uuid": pkg_detail.get("uuid") or "",
        "model_3d": pkg_cpara.get("3DModel") or "",
        "pin_count": len(pins),
        "pins": pins,
        "fetched_at": details.get("fetched_at") or "",
    }


def download_datasheet_pdf(comp: Dict[str, Any], out_dir: Path) -> Path:
    urls = [u for u in (comp.get("datasheet_url"), comp.get("datasheet_mirror_url")) if u]
    if not urls:
        raise RuntimeError(f"{comp['lcsc']} のデータシート URL が登録されていません。")

    safe_mfr = re.sub(r"[^A-Za-z0-9._-]+", "_", comp.get("mfr_part") or "datasheet").strip("_")
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"{comp['lcsc']}_{safe_mfr}.pdf"

    last_err: Optional[Exception] = None
    for url in urls:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=25) as resp:
                content = resp.read()
            if not content.startswith(b"%PDF"):
                raise RuntimeError(f"PDF ではない応答を受信しました ({url})")
            out_path.write_bytes(content)
            return out_path
        except Exception as exc:
            last_err = exc
    raise RuntimeError(f"データシートのダウンロードに失敗しました: {last_err}")


def query_components(
    keyword: str,
    backend: str = "auto",
    basic_only: bool = False,
    no_fee: bool = False,
    smt_only: bool = False,
    scope: str = "all",
    min_stock: int = 0,
    package: Optional[str] = None,
    brand: Optional[str] = None,
    sort_by: str = "relevance",
    limit: int = 15,
    page: int = 1,
) -> Tuple[str, int, List[Dict[str, Any]]]:
    needs_post_filter = bool(no_fee or smt_only or min_stock > 0 or sort_by != "relevance")
    fetch_size = min(100, max(limit * 3, 50)) if needs_post_filter else limit

    used_backend = backend
    total = 0
    items: List[Dict[str, Any]] = []

    if backend in ("auto", "jlcpcb"):
        try:
            total, items = search_jlcpcb_backend(
                keyword=keyword,
                page=page,
                page_size=fetch_size,
                basic_only=basic_only,
                scope=scope,
                package=package,
                brand=brand,
            )
            if total == 0 and (package or brand):
                total, items = search_jlcpcb_backend(
                    keyword=keyword,
                    page=page,
                    page_size=min(100, max(limit * 4, 60)),
                    basic_only=basic_only,
                    scope=scope,
                )
            used_backend = "jlcpcb"
        except Exception as exc:
            if backend == "jlcpcb":
                raise
            print(
                f"[警告] JLCPCB リアルタイム API へ接続できませんでした ({exc})。jlcsearch へフォールバックします。",
                file=sys.stderr,
            )
            total, items = search_jlcsearch_backend(keyword=keyword, limit=fetch_size, package=package)
            used_backend = "jlcsearch"
    else:
        total, items = search_jlcsearch_backend(keyword=keyword, limit=fetch_size, package=package)
        used_backend = "jlcsearch"

    filtered: List[Dict[str, Any]] = []
    pkg_lower = package.lower() if package else None
    brand_lower = brand.lower() if brand else None
    for it in items:
        if basic_only and not it["is_basic"]:
            continue
        if no_fee and not it["no_fee"]:
            continue
        if smt_only and not it["is_smt"]:
            continue
        if scope == "in-stock" and it["stock"] <= 0:
            continue
        if min_stock > 0 and it["stock"] < min_stock:
            continue
        if pkg_lower and pkg_lower not in (it["package"] or "").lower():
            continue
        if brand_lower and brand_lower not in (it["brand"] or "").lower():
            continue
        filtered.append(it)

    if sort_by == "stock":
        filtered.sort(key=lambda x: x["stock"], reverse=True)
    elif sort_by == "price":
        filtered.sort(key=lambda x: x["unit_price"] if x["unit_price"] is not None else 1e9)

    return used_backend, total, filtered[:limit]


def fetch_single_component(lcsc_code: str, backend: str = "auto") -> Optional[Dict[str, Any]]:
    code = normalize_lcsc(lcsc_code)
    _, _, items = query_components(
        keyword=code,
        backend=backend,
        scope="all",
        limit=10,
    )
    for it in items:
        if it["lcsc"] == code:
            return it
    return items[0] if items else None


# ---------------------------------------------------------------------------
# Subcommand Handlers
# ---------------------------------------------------------------------------
def cmd_search(args: argparse.Namespace) -> int:
    keyword = " ".join(args.query).strip()
    if not keyword:
        print("エラー: 検索キーワードまたは LCSC 品番を指定してください。", file=sys.stderr)
        return 2

    scope = args.scope
    if args.in_stock:
        scope = "in-stock"
    elif args.all_stock:
        scope = "all"

    try:
        used_backend, total, items = query_components(
            keyword=keyword,
            backend=args.backend,
            basic_only=args.basic,
            no_fee=args.no_fee,
            smt_only=args.smt_only,
            scope=scope,
            min_stock=args.min_stock,
            package=args.package,
            brand=args.brand,
            sort_by=args.sort,
            limit=args.limit,
            page=args.page,
        )
    except Exception as exc:
        print(f"エラー: 検索に失敗しました: {exc}", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps({
            "query": keyword,
            "scope": scope,
            "smt_only": args.smt_only,
            "backend": used_backend,
            "total_reported": total,
            "count": len(items),
            "components": items,
        }, ensure_ascii=False, indent=2))
        return 0

    if not items:
        print(f"該当部品が見つかりませんでした (query='{keyword}', scope={scope}, backend={used_backend})")
        return 0

    if args.md:
        print("| LCSC | 区分 | 実装 | 型番 | メーカー | パッケージ | 在庫 | 単価(USD) | 仕様 / 説明 |")
        print("| :--- | :-: | :-: | :--- | :--- | :--- | --: | --: | :--- |")
        for it in items:
            link_url = it.get("jlcpcb_url") or it.get("lcsc_url")
            code_link = f"[{it['lcsc']}]({link_url})" if link_url else it["lcsc"]
            print(
                f"| {code_link} | {it['library_type']} | {it['assembly_type']} | `{escape_md(it['mfr_part'])}` | "
                f"{escape_md(truncate_text(it['brand'], 18))} | {escape_md(it['package'])} | "
                f"{format_stock(it['stock'])} | {format_price(it['unit_price'])} | "
                f"{escape_md(truncate_text(it['description'], 48))} |"
            )
        return 0

    scope_labels = {"all": "全登録品(jlcpcb.com/parts互換)", "in-stock": "在庫あり限定", "presale": "事前調達(Presale)"}
    flags = [scope_labels.get(scope, scope)]
    if args.basic:
        flags.append("Basic限定")
    if args.no_fee:
        flags.append("手数料なし(Basic/Preferred)")
    if args.smt_only:
        flags.append("SMT自動実装限定")
    if args.package:
        flags.append(f"PKG:{args.package}")
    if args.brand:
        flags.append(f"BRAND:{args.brand}")
    flag_str = f" [{', '.join(flags)}]"

    print(f"=== JLCPCB 部品検索: '{keyword}'{flag_str} (backend={used_backend}, 表示 {len(items)} 件 / 総ヒット {total:,} 件) ===")
    headers = [
        ("LCSC", 11, "left"),
        ("区分", 9, "left"),
        ("実装", 10, "left"),
        ("型番", 22, "left"),
        ("パッケージ", 12, "left"),
        ("在庫", 11, "right"),
        ("単価", 8, "right"),
        ("仕様 / 説明", 30, "left"),
    ]
    rows = [
        [
            it["lcsc"],
            it["library_type"],
            it["assembly_type"],
            it["mfr_part"],
            it["package"],
            format_stock(it["stock"]),
            format_price(it["unit_price"]),
            it["description"],
        ]
        for it in items
    ]
    print_table(headers, rows)
    print("\nヒント: 詳細・電気仕様・PCBAロス数・データシート確認は './board/scripts/jlcpcb.py info <LCSC品番> --easyeda' を実行してください。")
    return 0


def cmd_info(args: argparse.Namespace) -> int:
    code = normalize_lcsc(args.lcsc)
    try:
        comp = fetch_single_component(code, backend=args.backend)
    except Exception as exc:
        print(f"エラー: 部品情報の取得に失敗しました ({code}): {exc}", file=sys.stderr)
        return 1

    if comp is None:
        print(f"エラー: 部品が見つかりませんでした: {code}", file=sys.stderr)
        return 1

    easyeda = fetch_easyeda_info(code) if args.easyeda else None
    if easyeda:
        comp["easyeda"] = easyeda

    downloaded_pdf: Optional[Path] = None
    if args.download_datasheet is not None:
        ds_dir = Path(args.download_datasheet) if args.download_datasheet != "__DEFAULT__" else DEFAULT_DATASHEET_DIR
        try:
            downloaded_pdf = download_datasheet_pdf(comp, ds_dir)
            comp["downloaded_datasheet"] = str(downloaded_pdf)
        except Exception as exc:
            print(f"[警告] {exc}", file=sys.stderr)

    if args.json:
        print(json.dumps(comp, ensure_ascii=False, indent=2))
        return 0

    fee_note = "拡張手数料なし ($0)" if comp["no_fee"] else f"Extended Part (PCBA 拡張手数料 +${EXTENDED_SETUP_FEE_USD:.0f}/reel)"
    asm_map = {
        "SMT": "SMT 自動実装対応 (Economic / Standard PCBA 可)",
        "THT/Plugin": "THT / Plugin (手はんだ・Standard PCBA 対象、Economic 不可)",
        "Pre-order": "在庫なし / 要事前調達 (Pre-order)",
    }
    asm_note = asm_map.get(comp["assembly_type"], comp["assembly_type"])
    buy_note = "購入・実装可" if comp.get("is_buyable", True) else f"制限あり ({comp.get('no_buy_reason') or '要確認'})"

    print("=" * 72)
    print(f"  {comp['lcsc']}  |  {comp['mfr_part']}  [{comp['library_type']} / {comp['assembly_type']}]")
    print("=" * 72)
    print(f"・メーカー     : {comp['brand'] or '-'}")
    print(f"・カテゴリ     : {comp['category'] or '-'}")
    print(f"・パッケージ   : {comp['package'] or '-'}")
    print(f"・RoHS         : {'適合 (RoHS)' if comp.get('rohs') else '未確認'}")
    print(f"・説明         : {comp['description'] or '-'}")
    print("-" * 72)
    print("【PCBA 実装条件】")
    print(f"・PCBA 区分    : {comp['library_type']} ({fee_note})")
    print(f"・実装方式     : {asm_note}")
    print(f"・購入/実装可否: {buy_note}")
    print(f"・在庫数       : {format_stock(comp['stock'])} 個  (事前確保可能数: {format_stock(comp.get('can_presale', 0))})")
    print(
        f"・数量条件     : 最小実装数(MOQ) {comp['moq']} 個 / ロス予備数 {comp.get('loss_number', 0)} 個"
        f" / 事前調達最小 {comp.get('pre_min_purchase', 0)} 個"
    )
    if comp["prices"]:
        print("・数量別単価   :")
        for p in comp["prices"]:
            rng = f"{p['min_qty']}+" if p["max_qty"] == -1 else f"{p['min_qty']}..{p['max_qty']}"
            print(f"    {rng:<14} : {format_price(p['price'])} /個")

    if comp.get("attributes"):
        print("-" * 72)
        print("【電気・機械仕様パラメータ】")
        for a in comp["attributes"]:
            print(f"  - {a['name']:<24}: {a['value']}")

    print("-" * 72)
    print("【リンク・データシート】")
    if comp.get("jlcpcb_url"):
        print(f"・JLCPCB 詳細   : {comp['jlcpcb_url']}")
    if comp["datasheet_url"]:
        print(f"・データシート  : {comp['datasheet_url']}")
    if comp.get("datasheet_mirror_url"):
        print(f"・DS ミラー(JLC): {comp['datasheet_mirror_url']}")
    if comp["lcsc_url"]:
        print(f"・LCSC ページ   : {comp['lcsc_url']}")
    if comp["alternatives"]:
        print(f"・代替候補      : {', '.join(comp['alternatives'])}")
    if downloaded_pdf:
        print(f"・PDF 保存先    : {downloaded_pdf} ({downloaded_pdf.stat().st_size / 1024:.1f} KB)")

    if easyeda:
        print("-" * 72)
        print("【EasyEDA PCB 設計情報】")
        print(f"・シンボル名    : {easyeda.get('title') or '-'}  (リファレンス接頭辞: {easyeda.get('prefix') or '-'})")
        print(f"・EasyEDA SMT   : {easyeda.get('smt')}  (JLC販売中: {easyeda.get('jlc_on_sale')})")
        print(f"・フットプリント: {easyeda.get('footprint_title') or '-'} ({easyeda.get('footprint_uuid') or '-'})")
        print(f"・3D モデル名   : {easyeda.get('model_3d') or '-'}")
        pins = easyeda.get("pins") or []
        if pins:
            pin_preview = ", ".join(f"{p['number']}:{p['name']}" for p in pins[:16])
            if len(pins) > 16:
                pin_preview += f", ... (+{len(pins) - 16} pins)"
            print(f"・ピン一覧 ({len(pins):>2}P): {pin_preview}")
        print(f"・Std 版 UUID   : {easyeda.get('easyeda_std_uuid') or '-'}")
        print("  ※EasyEDA Pro API (eda.lib_Device.search) では上記 UUID ではなく LCSC 品番 (Cxxxxx) で検索してください。")
    print("=" * 72)
    return 0


def extract_lcsc_codes_from_file(path: Path) -> List[str]:
    if not path.is_file():
        raise FileNotFoundError(f"ファイルが見つかりません: {path}")
    text = path.read_text(encoding="utf-8")
    seen: List[str] = []
    for match in re.findall(r"\bC[0-9]{4,}\b", text):
        code = normalize_lcsc(match)
        if code not in seen:
            seen.append(code)
    return seen


def cmd_stock(args: argparse.Namespace) -> int:
    codes: List[str] = [normalize_lcsc(c) for c in (args.codes or [])]
    if args.from_readme is not None:
        readme_path = Path(args.from_readme) if args.from_readme != "__DEFAULT__" else DEFAULT_README_PATH
        try:
            extracted = extract_lcsc_codes_from_file(readme_path)
        except Exception as exc:
            print(f"エラー: {exc}", file=sys.stderr)
            return 1
        for c in extracted:
            if c not in codes:
                codes.append(c)

    if not codes:
        print(
            "チェック対象の LCSC 品番 (Cxxxxx) が見つかりませんでした。"
            " 引数で指定するか、仕様書に LCSC 品番を記載してください。",
            file=sys.stderr,
        )
        return 0

    results: List[Dict[str, Any]] = []
    warnings = 0
    for code in codes:
        try:
            comp = fetch_single_component(code, backend=args.backend)
        except Exception as exc:
            comp = None
            err_msg = str(exc)
        else:
            err_msg = ""

        if comp is None:
            warnings += 1
            results.append({
                "lcsc": code,
                "status": "NOT_FOUND",
                "mfr_part": err_msg or "取得失敗",
                "library_type": "-",
                "assembly_type": "-",
                "package": "-",
                "stock": 0,
                "unit_price": None,
            })
            continue

        if comp["stock"] <= 0:
            status = "OUT"
            warnings += 1
        elif comp["stock"] < args.min_stock:
            status = "LOW"
            warnings += 1
        else:
            status = "OK"

        comp["status"] = status
        results.append(comp)

    if args.json:
        print(json.dumps({
            "min_stock": args.min_stock,
            "warnings": warnings,
            "results": results,
        }, ensure_ascii=False, indent=2))
        return 0

    if args.md:
        print("| 状態 | LCSC | 区分 | 実装 | 型番 | パッケージ | 在庫 | 単価(USD) |")
        print("| :-: | :--- | :-: | :-: | :--- | :--- | --: | --: |")
        for r in results:
            print(
                f"| {r['status']} | {r['lcsc']} | {r['library_type']} | {r.get('assembly_type', '-')} | "
                f"`{escape_md(r['mfr_part'])}` | {escape_md(r['package'])} | "
                f"{format_stock(r['stock'])} | {format_price(r['unit_price'])} |"
            )
        return 0

    print(f"=== JLCPCB 一括在庫チェック ({len(results)} 品番, 低在庫閾値 < {args.min_stock}) ===")
    headers = [
        ("状態", 9, "left"),
        ("LCSC", 11, "left"),
        ("区分", 9, "left"),
        ("実装", 10, "left"),
        ("型番", 22, "left"),
        ("パッケージ", 12, "left"),
        ("在庫", 11, "right"),
        ("単価", 8, "right"),
    ]
    rows = [
        [
            r["status"],
            r["lcsc"],
            r["library_type"],
            r.get("assembly_type", "-"),
            r["mfr_part"],
            r["package"],
            format_stock(r["stock"]),
            format_price(r["unit_price"]),
        ]
        for r in results
    ]
    print_table(headers, rows)
    if warnings > 0:
        print(f"\n[注意] 在庫切れ / 低在庫 / 未取得の部品が {warnings} 件あります。Basic Part の代替候補検索をおすすめします。")
    else:
        print("\n全対象部品の在庫は十分です。")
    return 0


# ---------------------------------------------------------------------------
# BOM Cost Estimation & Official JLCPCB 4-Column BOM CSV Generator
# ---------------------------------------------------------------------------
def parse_bom_entries(raw_items: List[str]) -> List[Dict[str, Any]]:
    """
    Parse BOM specifications in any of these formats:
      - 'R1,R2:C25804'  -> designators=['R1','R2'], lcsc='C25804', per_board=2
      - 'C25804:3'      -> designators=['P1','P2','P3'], lcsc='C25804', per_board=3
      - 'C25804'        -> designators=['P1'], lcsc='C25804', per_board=1
    """
    entries: List[Dict[str, Any]] = []
    auto_idx = 1
    for token in raw_items:
        token = token.strip()
        if not token:
            continue
        if ":" in token:
            left, right = token.split(":", 1)
            left, right = left.strip(), right.strip()
            if re.match(r"^C?\d{4,}$", left, re.I) and right.isdigit():
                code = normalize_lcsc(left)
                qty = max(1, int(right))
                desigs = [f"P{auto_idx + i}" for i in range(qty)]
                auto_idx += qty
                entries.append({"designators": desigs, "lcsc": code, "per_board": qty, "auto_desig": True})
            else:
                code = normalize_lcsc(right)
                desigs = [d.strip() for d in left.split(",") if d.strip()]
                if not desigs:
                    desigs = [f"P{auto_idx}"]
                    auto_idx += 1
                entries.append({"designators": desigs, "lcsc": code, "per_board": len(desigs), "auto_desig": False})
        else:
            code = normalize_lcsc(token)
            entries.append({"designators": [f"P{auto_idx}"], "lcsc": code, "per_board": 1, "auto_desig": True})
            auto_idx += 1
    return entries


def cmd_bom(args: argparse.Namespace) -> int:
    entries = parse_bom_entries(args.items or [])
    if args.from_cache:
        cache_data = load_cache(Path(args.cache_file))
        for code in sorted((cache_data.get("parts") or {}).keys()):
            if not any(e["lcsc"] == code for e in entries):
                entries.append({"designators": [code], "lcsc": code, "per_board": 1, "auto_desig": True})

    if not entries:
        print(
            "エラー: BOM 対象を指定してください (例: R1,R2:C25804 SW1,SW2:C115360 または --from-cache)。",
            file=sys.stderr,
        )
        return 2

    boards = max(1, int(args.qty))
    bom_rows: List[Dict[str, Any]] = []
    total_parts_usd = 0.0
    total_setup_usd = 0.0
    extended_count = 0
    tht_warnings: List[str] = []
    stock_warnings: List[str] = []

    for idx, entry in enumerate(entries, start=1):
        code = entry["lcsc"]
        comp = fetch_single_component(code, backend=args.backend)
        if comp is None:
            stock_warnings.append(f"{code}: 部品情報が見つかりません")
            bom_rows.append({
                "designator": ",".join(entry["designators"]),
                "lcsc": code,
                "mfr_part": "NOT_FOUND",
                "footprint": "-",
                "library_type": "-",
                "assembly_type": "-",
                "per_board": entry["per_board"],
                "needed": entry["per_board"] * boards,
                "loss": 0,
                "moq": 0,
                "billable": entry["per_board"] * boards,
                "unit_price": None,
                "parts_cost": 0.0,
                "setup_fee": 0.0,
                "stock": 0,
                "status": "NOT_FOUND",
            })
            continue

        easyeda = fetch_easyeda_info(code) if args.easyeda else None
        footprint = (easyeda or {}).get("footprint_title") or comp["package"] or "-"
        if entry["auto_desig"] and easyeda and easyeda.get("prefix"):
            pref = easyeda["prefix"].rstrip("?")
            entry["designators"] = [f"{pref}{idx}" if entry["per_board"] == 1 else f"{pref}{idx}_{k+1}" for k in range(entry["per_board"])]

        needed = entry["per_board"] * boards
        loss = comp.get("loss_number", 0)
        moq = comp.get("moq", 0)
        billable = max(needed + loss, moq, needed)
        unit_price = price_for_quantity(comp.get("prices") or [], billable)
        parts_cost = (billable * unit_price) if unit_price is not None else 0.0
        setup_fee = 0.0 if comp["no_fee"] else EXTENDED_SETUP_FEE_USD
        if not comp["no_fee"]:
            extended_count += 1

        total_parts_usd += parts_cost
        total_setup_usd += setup_fee

        if comp["stock"] <= 0:
            status = "OUT"
            stock_warnings.append(f"{code} ({comp['mfr_part']}): 在庫切れ (必要 {billable} 個)")
        elif comp["stock"] < billable:
            status = "SHORT"
            stock_warnings.append(f"{code} ({comp['mfr_part']}): 在庫不足 ({comp['stock']} < 課金数 {billable})")
        else:
            status = "OK"

        if not comp["is_smt"]:
            tht_warnings.append(f"{code} ({comp['mfr_part']}): {comp['assembly_type']} — Economic PCBA 不可・Standard PCBA / 手はんだ確認要")

        bom_rows.append({
            "designator": ",".join(entry["designators"]),
            "lcsc": code,
            "mfr_part": comp["mfr_part"],
            "comment": comp["mfr_part"],
            "footprint": footprint,
            "library_type": comp["library_type"],
            "assembly_type": comp["assembly_type"],
            "per_board": entry["per_board"],
            "needed": needed,
            "loss": loss,
            "moq": moq,
            "billable": billable,
            "unit_price": unit_price,
            "parts_cost": round(parts_cost, 4),
            "setup_fee": setup_fee,
            "stock": comp["stock"],
            "status": status,
        })

    # Optional JLCPCB official 4-column BOM CSV export
    csv_out: Optional[Path] = None
    if args.csv:
        csv_out = Path(args.csv)
        csv_out.parent.mkdir(parents=True, exist_ok=True)
        with csv_out.open("w", encoding="utf-8", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["Comment", "Designator", "Footprint", "JLCPCB Part #"])
            for r in bom_rows:
                writer.writerow([r["mfr_part"], r["designator"], r["footprint"], r["lcsc"]])

    grand_total = round(total_parts_usd + total_setup_usd, 4)
    summary = {
        "boards": boards,
        "unique_parts": len(bom_rows),
        "extended_parts": extended_count,
        "parts_cost_usd": round(total_parts_usd, 4),
        "extended_setup_fee_usd": round(total_setup_usd, 2),
        "estimated_component_total_usd": grand_total,
        "per_board_component_usd": round(grand_total / boards, 4),
        "csv_exported": str(csv_out) if csv_out else None,
        "stock_warnings": stock_warnings,
        "assembly_warnings": tht_warnings,
        "rows": bom_rows,
    }

    if args.json:
        print(json.dumps(summary, ensure_ascii=False, indent=2))
        return 0

    if args.md:
        print("| Designator | Comment | Footprint | JLCPCB Part # | 区分 | 実装 | 課金数(要+ロス/MOQ) | 部品代 | 拡張費 |")
        print("| :--- | :--- | :--- | :--- | :-: | :-: | --: | --: | --: |")
        for r in bom_rows:
            print(
                f"| `{escape_md(r['designator'])}` | `{escape_md(r['mfr_part'])}` | {escape_md(r['footprint'])} | "
                f"{r['lcsc']} | {r['library_type']} | {r['assembly_type']} | {r['billable']} ({r['needed']}+{r['loss']}/M{r['moq']}) | "
                f"${r['parts_cost']:.3f} | ${r['setup_fee']:.2f} |"
            )
        print(
            f"\n**{boards} 枚概算合計（部品＋拡張費のみ）**: `${grand_total:.2f}`"
            f"（部品代 `${total_parts_usd:.3f}` + Extended 拡張費 `${total_setup_usd:.2f}` / 1 枚あたり `${grand_total / boards:.2f}`）"
        )
        return 0

    print(f"=== JLCPCB PCBA BOM 概算見積 ({boards} 枚 / {len(bom_rows)} 種) ===")
    headers = [
        ("状態", 6, "left"),
        ("Desig", 11, "left"),
        ("LCSC", 10, "left"),
        ("区分", 9, "left"),
        ("実装", 10, "left"),
        ("型番", 18, "left"),
        ("課金数", 7, "right"),
        ("部品代", 8, "right"),
        ("拡張費", 7, "right"),
    ]
    rows = [
        [
            r["status"],
            r["designator"],
            r["lcsc"],
            r["library_type"],
            r["assembly_type"],
            r["mfr_part"],
            str(r["billable"]),
            f"${r['parts_cost']:.3f}",
            f"${r['setup_fee']:.2f}",
        ]
        for r in bom_rows
    ]
    print_table(headers, rows)
    print("-" * 96)
    print(
        f"概算部品費合計 ({boards} 枚): 部品代 ${total_parts_usd:.3f} + Extended 拡張手数料 ${total_setup_usd:.2f} ({extended_count} 種)"
        f" = 合計 ${grand_total:.2f}  (1 枚あたり ${grand_total / boards:.2f})"
    )
    print("※上記は部品代＋Extended 拡張手数料の概算です（PCB 製造費・SMT 基本費・はんだ点数費・送料は別途）。")
    if csv_out:
        print(f"✓ JLCPCB PCBA 用 4 列 BOM CSV を出力しました -> {csv_out}")
    for w in stock_warnings:
        print(f"[在庫警告] {w}")
    for w in tht_warnings:
        print(f"[実装警告] {w}")
    return 0


# ---------------------------------------------------------------------------
# Cache Management (AGENTS.md: board/circuit/parts_cache.json)
# ---------------------------------------------------------------------------
def load_cache(cache_path: Path) -> Dict[str, Any]:
    if not cache_path.is_file():
        return {"schema_version": 1, "parts": {}}
    data = json.loads(cache_path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        return {"schema_version": 1, "parts": {}}
    if "parts" not in data or not isinstance(data["parts"], dict):
        data["parts"] = {}
    return data


def save_cache(cache_path: Path, data: Dict[str, Any]) -> None:
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    data["updated_at"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
    cache_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def cmd_cache(args: argparse.Namespace) -> int:
    cache_path = Path(args.cache_file)
    action = args.cache_action

    if action == "list":
        data = load_cache(cache_path)
        parts: Dict[str, Any] = data.get("parts") or {}
        if args.json:
            print(json.dumps(data, ensure_ascii=False, indent=2))
            return 0
        if not parts:
            print(f"キャッシュは空です ({cache_path})")
            return 0
        print(f"=== ローカル部品キャッシュ ({len(parts)} 件): {cache_path} ===")
        headers = [
            ("LCSC", 11, "left"),
            ("区分", 9, "left"),
            ("実装", 10, "left"),
            ("型番", 20, "left"),
            ("パッケージ", 12, "left"),
            ("在庫", 11, "right"),
            ("EasyEDA Std UUID", 34, "left"),
        ]
        rows = [
            [
                code,
                p.get("library_type", "-"),
                p.get("assembly_type", "-"),
                p.get("mfr_part", "-"),
                p.get("package", "-"),
                format_stock(p.get("stock")),
                (p.get("easyeda") or {}).get("easyeda_uuid", "-") or "-",
            ]
            for code, p in sorted(parts.items())
        ]
        print_table(headers, rows)
        return 0

    if action == "save":
        if not args.codes:
            print("エラー: 保存する LCSC 品番を 1 つ以上指定してください。", file=sys.stderr)
            return 2
        data = load_cache(cache_path)
        parts = data["parts"]
        now_iso = datetime.datetime.now(datetime.timezone.utc).isoformat()
        saved = 0
        for raw_code in args.codes:
            code = normalize_lcsc(raw_code)
            comp = fetch_single_component(code, backend=args.backend)
            if comp is None:
                print(f"[警告] {code} は取得できなかったためスキップします。", file=sys.stderr)
                continue
            easyeda = fetch_easyeda_info(code)
            if easyeda:
                comp["easyeda"] = easyeda
            comp["cached_at"] = now_iso
            parts[code] = comp
            saved += 1
            uuid_str = (easyeda or {}).get("easyeda_uuid") or "なし"
            print(
                f"✓ キャッシュ保存: {code} ({comp['mfr_part']} / {comp['library_type']} / {comp['assembly_type']}"
                f" / 在庫 {format_stock(comp['stock'])} / Std UUID: {uuid_str})"
            )
        save_cache(cache_path, data)
        print(f"-> {cache_path} を更新しました ({saved} 件保存)")
        return 0

    if action == "rm":
        if not args.codes:
            print("エラー: 削除する LCSC 品番を 1 つ以上指定してください。", file=sys.stderr)
            return 2
        data = load_cache(cache_path)
        parts = data["parts"]
        removed = 0
        for raw_code in args.codes:
            code = normalize_lcsc(raw_code)
            if code in parts:
                del parts[code]
                removed += 1
                print(f"✓ キャッシュ削除: {code}")
            else:
                print(f"[スキップ] キャッシュに存在しません: {code}", file=sys.stderr)
        save_cache(cache_path, data)
        print(f"-> {cache_path} を更新しました ({removed} 件削除)")
        return 0

    print(f"エラー: 不明な cache アクションです: {action}", file=sys.stderr)
    return 2


# ---------------------------------------------------------------------------
# Argument Parser
# ---------------------------------------------------------------------------
def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="jlcpcb.py",
        description="JLCPCB 部品ライブラリ検索・PCB/PCBA 仕様確認・BOM 試算＆CSV出力・キャッシュ管理 CLI",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""使用例:
  ./board/scripts/jlcpcb.py "10k 0603" --basic --smt-only           # Economic PCBA 向け Basic SMT 検索
  ./board/scripts/jlcpcb.py "XIAO nRF52840"                         # jlcpcb.com/parts 互換検索(在庫0/事前調達含む)
  ./board/scripts/jlcpcb.py info C115360 --easyeda --download-datasheet  # 電気仕様+PCBA条件+EasyEDA+PDF保存
  ./board/scripts/jlcpcb.py bom --qty 5 R1,R2:C25804 SW1,SW2:C115360 --csv board/circuit/bom_jlcpcb.csv
  ./board/scripts/jlcpcb.py stock --from-readme                     # board/circuit/README.md の一括在庫確認
  ./board/scripts/jlcpcb.py cache save C25804 C115360               # board/circuit/parts_cache.json へ保存
""",
    )
    sub = parser.add_subparsers(dest="command", metavar="{search,info,stock,bom,cache}")

    # search
    p_search = sub.add_parser("search", help="キーワード・型番・LCSC 品番で JLCPCB 部品を検索 (jlcpcb.com/parts 互換)")
    p_search.add_argument("query", nargs="+", help="検索キーワードまたは LCSC 品番 (例: '10k 0603', 'XIAO nRF52840', 'C25804')")
    p_search.add_argument(
        "--scope",
        choices=["all", "in-stock", "presale"],
        default="all",
        help="検索範囲: all=jlcpcb.com/parts標準互換(在庫0/事前調達含む・既定), in-stock=在庫あり限定, presale=事前調達品",
    )
    p_search.add_argument("--in-stock", action="store_true", help="--scope in-stock のショートカット (在庫あり限定)")
    p_search.add_argument("--all-stock", action="store_true", help="--scope all のショートカット (後方互換)")
    p_search.add_argument("--basic", action="store_true", help="JLCPCB Basic Part のみ表示")
    p_search.add_argument("--no-fee", action="store_true", help="Basic または Preferred (拡張手数料 $0) のみ表示")
    p_search.add_argument("--smt-only", action="store_true", help="SMT 自動実装対応品のみ (THT/Plugin・在庫0事前調達を除外)")
    p_search.add_argument("--min-stock", type=int, default=0, help="最低在庫数フィルタ")
    p_search.add_argument("--package", default=None, help="パッケージ絞込 (サーバー側一致→部分一致自動フォールバック, 例: 0402, SMD)")
    p_search.add_argument("--brand", default=None, help="メーカー絞込 (サーバー側一致→部分一致自動フォールバック, 例: ALPSALPINE, Seeed)")
    p_search.add_argument("--sort", choices=["relevance", "stock", "price"], default="relevance", help="並び順")
    p_search.add_argument("--limit", type=int, default=15, help="表示件数 (既定: 15)")
    p_search.add_argument("--page", type=int, default=1, help="ページ番号 (既定: 1)")
    p_search.add_argument("--backend", choices=["auto", "jlcpcb", "jlcsearch"], default="auto", help="API バックエンド")
    p_search.add_argument("--json", action="store_true", help="JSON 形式で出力")
    p_search.add_argument("--md", action="store_true", help="Markdown テーブル形式で出力 (jlcpcb.com/partdetail リンク付)")
    p_search.set_defaults(func=cmd_search)

    # info
    p_info = sub.add_parser("info", help="LCSC 品番の電気仕様・PCBA 条件・データシート・EasyEDA PCB 情報を表示")
    p_info.add_argument("lcsc", help="LCSC 品番 (例: C115360 または 115360)")
    p_info.add_argument("--easyeda", action="store_true", help="EasyEDA シンボル/フットプリント/3Dモデル/ピン一覧も表示")
    p_info.add_argument(
        "--download-datasheet",
        nargs="?",
        const="__DEFAULT__",
        default=None,
        metavar="DIR",
        help=f"データシート PDF をローカル保存 (省略時: {DEFAULT_DATASHEET_DIR.relative_to(REPO_ROOT)})",
    )
    p_info.add_argument("--backend", choices=["auto", "jlcpcb", "jlcsearch"], default="auto", help="API バックエンド")
    p_info.add_argument("--json", action="store_true", help="JSON 形式で出力")
    p_info.set_defaults(func=cmd_info)

    # stock
    p_stock = sub.add_parser("stock", help="複数 LCSC 品番または仕様書 README からの一括在庫チェック")
    p_stock.add_argument("codes", nargs="*", help="LCSC 品番リスト (例: C25804 C1525)")
    p_stock.add_argument(
        "--from-readme",
        nargs="?",
        const="__DEFAULT__",
        default=None,
        metavar="PATH",
        help=f"指定 Markdown 内の LCSC 品番 (Cxxxxx) を自動抽出 (省略時: {DEFAULT_README_PATH.relative_to(REPO_ROOT)})",
    )
    p_stock.add_argument("--min-stock", type=int, default=100, help="低在庫警告の閾値 (既定: 100)")
    p_stock.add_argument("--backend", choices=["auto", "jlcpcb", "jlcsearch"], default="auto", help="API バックエンド")
    p_stock.add_argument("--json", action="store_true", help="JSON 形式で出力")
    p_stock.add_argument("--md", action="store_true", help="Markdown テーブル形式で出力")
    p_stock.set_defaults(func=cmd_stock)

    # bom
    p_bom = sub.add_parser("bom", help="PCBA 部品費・拡張手数料の概算試算 ＆ JLCPCB 発注用 4 列 BOM CSV 出力")
    p_bom.add_argument(
        "items",
        nargs="*",
        help="部品指定 (例: 'R1,R2:C25804' 'C1:C1525' 'SW1,SW2:C115360' または 'C25804:2')",
    )
    p_bom.add_argument("--qty", type=int, default=5, help="製造する基板枚数 (既定: 5 枚)")
    p_bom.add_argument("--csv", default=None, metavar="PATH", help="JLCPCB 公式 4 列 BOM CSV の出力先パス")
    p_bom.add_argument("--easyeda", action="store_true", help="Footprint 列に EasyEDA フットプリント名を取得・反映")
    p_bom.add_argument("--from-cache", action="store_true", help="parts_cache.json の登録部品を BOM 対象に追加")
    p_bom.add_argument("--cache-file", default=str(DEFAULT_CACHE_PATH), help="--from-cache 時のキャッシュファイルパス")
    p_bom.add_argument("--backend", choices=["auto", "jlcpcb", "jlcsearch"], default="auto", help="API バックエンド")
    p_bom.add_argument("--json", action="store_true", help="JSON 形式で出力")
    p_bom.add_argument("--md", action="store_true", help="Markdown テーブル形式で出力")
    p_bom.set_defaults(func=cmd_bom)

    # cache
    p_cache = sub.add_parser("cache", help="board/circuit/parts_cache.json の部品ローカルキャッシュ管理")
    p_cache.add_argument("cache_action", choices=["save", "list", "rm"], help="操作 (save / list / rm)")
    p_cache.add_argument("codes", nargs="*", help="対象 LCSC 品番 (save / rm 時)")
    p_cache.add_argument("--cache-file", default=str(DEFAULT_CACHE_PATH), help="キャッシュファイルパス")
    p_cache.add_argument("--backend", choices=["auto", "jlcpcb", "jlcsearch"], default="auto", help="API バックエンド")
    p_cache.add_argument("--json", action="store_true", help="JSON 形式で出力 (list 時)")
    p_cache.set_defaults(func=cmd_cache)

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    raw_argv = list(sys.argv[1:] if argv is None else argv)
    if not raw_argv:
        build_parser().print_help()
        return 0

    if raw_argv[0] not in KNOWN_SUBCOMMANDS and raw_argv[0] not in ("-h", "--help"):
        raw_argv = ["search"] + raw_argv

    parser = build_parser()
    args = parser.parse_args(raw_argv)
    if not hasattr(args, "func"):
        parser.print_help()
        return 0
    return int(args.func(args))


if __name__ == "__main__":
    sys.exit(main())
