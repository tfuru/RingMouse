#!/usr/bin/env python3
"""RingMouse firmware automation: test / build / flash / log / verify.

Usage (from board/firmware/, or via `make`):
  python3 tools/devloop.py test                          # host unit tests (native env)
  python3 tools/devloop.py build                         # device firmware build
  python3 tools/devloop.py check                         # test + build
  python3 tools/devloop.py flash   [--port PORT]         # upload over USB (DFU)
  python3 tools/devloop.py log     [--port PORT] [--seconds N]
  python3 tools/devloop.py verify  [--port PORT] [--seconds N]   # flash + log + expectations

Exit code 0 = success. Results are also written to logs/*.json.
"""

import argparse
import glob
import json
import re
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

FW_DIR = Path(__file__).resolve().parent.parent
ENV = "seeed_xiao_nrf52840_plus"
NATIVE_ENV = "native"
LOG_DIR = FW_DIR / "logs"
BAUD = 115200
PORT_GLOB = "/dev/cu.usbmodem*"

LINE_RE = re.compile(r"^\[(\d+)\] (ERROR|WARN|INFO|DEBUG) ([a-z]+): (.*)$")
REQUIRED_TAGS = ["boot", "hb"]


def pio(*args):
    return ["pio", *args]


def run(cmd):
    proc = subprocess.run(cmd, cwd=FW_DIR, capture_output=True, text=True)
    return proc.returncode, proc.stdout + proc.stderr


def save_json(name, data):
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    (LOG_DIR / name).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")


def cmd_test():
    rc, out = run(pio("test", "-e", NATIVE_ENV))
    summary = [line for line in out.splitlines() if re.search(r"PASSED|FAILED|ERROR|Tests? ", line)]
    print("\n".join(summary[-20:]))
    result = {"step": "test", "ok": rc == 0, "returncode": rc}
    save_json("last_test.json", result)
    return 0 if rc == 0 else 1


def cmd_build():
    rc, out = run(pio("run", "-e", ENV))
    sizes = [line.strip() for line in out.splitlines() if line.startswith(("RAM:", "Flash:"))]
    print("\n".join(sizes))
    result = {"step": "build", "ok": rc == 0, "returncode": rc, "sizes": sizes}
    save_json("last_build.json", result)
    return 0 if rc == 0 else 1


def cmd_check():
    rc_test = cmd_test()
    rc_build = cmd_build()
    return 0 if rc_test == 0 and rc_build == 0 else 1


def detect_port(port):
    if port:
        return port
    candidates = sorted(glob.glob(PORT_GLOB))
    if not candidates:
        raise SystemExit("no device found (expected /dev/cu.usbmodem*). Connect the board or pass --port.")
    return candidates[0]


def wait_for_port(preferred, timeout_s=20.0):
    """After DFU the board re-enumerates, possibly under a new port name."""
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        if Path(preferred).exists():
            return preferred
        candidates = sorted(glob.glob(PORT_GLOB))
        if candidates:
            return candidates[0]
        time.sleep(0.5)
    raise SystemExit("device did not reappear after upload")


def cmd_flash(port):
    port = detect_port(port)
    cmd = pio("run", "-e", ENV, "-t", "upload", "--upload-port", port)
    rc, out = run(cmd)
    if rc != 0:
        # Tool installation occasionally fails on the first run; retry once.
        rc, out = run(cmd)
    ok = rc == 0 and "SUCCESS" in out
    result = {"step": "flash", "ok": ok, "returncode": rc, "port": port}
    save_json("last_flash.json", result)
    print(f"flash: {'OK' if ok else 'FAILED'} (port {port})")
    return port if ok else None


def capture(port, seconds):
    import serial  # pyserial

    lines = []
    deadline = time.time() + seconds
    with serial.Serial(port, BAUD, timeout=0.2) as ser:
        ser.reset_input_buffer()
        while time.time() < deadline:
            try:
                raw = ser.readline()
            except serial.SerialException:
                # The board powered off (System OFF, firmware 2-6) or was
                # unplugged mid-capture: the USB serial device disappears.
                # Stop cleanly and keep everything captured so far.
                lines.append("[capture stopped: device disappeared (System OFF / unplugged)]")
                break
            if raw:
                lines.append(raw.decode("utf-8", errors="replace").rstrip("\r\n"))
    return lines


def summarize(lines):
    by_level = {"ERROR": 0, "WARN": 0, "INFO": 0, "DEBUG": 0}
    tags = {}
    parsed = []
    for line in lines:
        m = LINE_RE.match(line)
        if not m:
            continue
        _, level, tag, _ = m.groups()
        by_level[level] += 1
        tags[tag] = tags.get(tag, 0) + 1
        parsed.append(m.groups())
    return {
        "lines": len(lines),
        "parsed": len(parsed),
        "by_level": by_level,
        "tags": tags,
        "errors": [line for line in lines if " ERROR " in line],
    }


def save_lines(lines):
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = LOG_DIR / f"serial_{stamp}.log"
    path.write_text("\n".join(lines) + "\n")
    return path


def cmd_log(port, seconds):
    port = detect_port(port)
    lines = capture(port, seconds)
    path = save_lines(lines)
    summary = summarize(lines)
    summary.update({"step": "log", "port": port, "file": str(path.relative_to(FW_DIR))})
    save_json("last_log.json", summary)
    print(f"captured {summary['lines']} lines -> {summary['file']}")
    print(json.dumps({"by_level": summary["by_level"], "tags": summary["tags"]}, ensure_ascii=False))
    return 0


def cmd_verify(port, seconds):
    flashed_port = cmd_flash(port)
    if flashed_port is None:
        return 1
    time.sleep(2.0)
    port = wait_for_port(flashed_port)
    lines = capture(port, seconds)
    path = save_lines(lines)
    summary = summarize(lines)
    missing = [tag for tag in REQUIRED_TAGS if summary["tags"].get(tag, 0) == 0]
    ok = not missing and not summary["errors"]
    summary.update({"step": "verify", "ok": ok, "port": port, "missing_tags": missing,
                    "file": str(path.relative_to(FW_DIR))})
    save_json("last_verify.json", summary)
    print(f"verify: {'OK' if ok else 'FAILED'} tags={summary['tags']} missing={missing}")
    for err in summary["errors"]:
        print(f"  {err}")
    return 0 if ok else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("test")
    sub.add_parser("build")
    sub.add_parser("check")
    for name in ("flash", "log", "verify"):
        p = sub.add_parser(name)
        p.add_argument("--port", default=None)
        if name != "flash":
            p.add_argument("--seconds", type=int, default=10)
    args = parser.parse_args()

    if args.cmd == "test":
        return cmd_test()
    if args.cmd == "build":
        return cmd_build()
    if args.cmd == "check":
        return cmd_check()
    if args.cmd == "flash":
        return 0 if cmd_flash(args.port) else 1
    if args.cmd == "log":
        return cmd_log(args.port, args.seconds)
    if args.cmd == "verify":
        return cmd_verify(args.port, args.seconds)
    return 2


if __name__ == "__main__":
    sys.exit(main())
