#!/usr/bin/env python3
"""EasyEDA Pro WebSocket Bridge HTTP client helper for RingMouse circuit/PCB scripts."""

import json
import urllib.request

MM_TO_MIL = 1000.0 / 25.4  # 39.37007874015748


def mm(val: float) -> float:
    """Convert millimeters to EasyEDA PCB units (1 mil)."""
    return round(val * MM_TO_MIL, 3)


def find_bridge_port() -> int:
    for port in range(49620, 49630):
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=1.5) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                if data.get("service") == "easyeda-bridge":
                    if not data.get("edaConnected"):
                        raise RuntimeError(f"EasyEDA bridge found on port {port}, but no EasyEDA window is connected.")
                    return port
        except Exception:
            continue
    raise RuntimeError("EasyEDA bridge server not found on ports 49620-49629.")


def eda_exec(code: str, port: int | None = None, timeout: int = 45):
    """Execute async JS snippet inside EasyEDA Pro (single-line, no // comments!)."""
    if port is None:
        port = find_bridge_port()
    # Strip leading/trailing whitespace and collapse newlines to single spaces safely
    single_line = " ".join(line.strip() for line in code.splitlines() if line.strip())
    req = urllib.request.Request(
        f"http://127.0.0.1:{port}/execute",
        data=json.dumps({"code": single_line}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            res = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"EasyEDA HTTP {e.code}: {body}") from None
    if not res.get("success"):
        raise RuntimeError(f"EasyEDA API error: {res.get('error', res)}")
    return res.get("result")
