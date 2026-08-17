#!/usr/bin/env python
"""Send one command to Kimi WebBridge.

Usage:
  python webbridge_command.py list_tabs
  python webbridge_command.py snapshot --session boss-auto-apply
  python webbridge_command.py navigate --args "{\"url\":\"https://www.zhipin.com/\",\"newTab\":true}"
"""

from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.request


ENDPOINT = "http://127.0.0.1:10086/command"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", help="WebBridge action, for example list_tabs or snapshot")
    parser.add_argument("--args", default="{}", help="JSON object for action args")
    parser.add_argument("--session", default="boss-auto-apply", help="WebBridge session name")
    ns = parser.parse_args()

    try:
        args = json.loads(ns.args)
        if not isinstance(args, dict):
            raise ValueError("--args must decode to a JSON object")
    except Exception as exc:
        print(f"invalid args JSON: {exc}", file=sys.stderr)
        return 2

    body = json.dumps(
        {"action": ns.action, "args": args, "session": ns.session},
        ensure_ascii=False,
        separators=(",", ":"),
    ).encode("utf-8")

    req = urllib.request.Request(
        ENDPOINT,
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            sys.stdout.buffer.write(resp.read())
            return 0
    except urllib.error.URLError as exc:
        print(f"webbridge request failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
