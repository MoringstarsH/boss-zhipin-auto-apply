#!/usr/bin/env python
"""Track successful BOSS greetings and enforce the daily safety limit."""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import date
from pathlib import Path
from typing import Any

from profile_manager import (
    MAX_DAILY_CONTACTS,
    load_profile,
    resolve_profile_path,
    validate_profile,
)


LOG_ENV = "BOSS_ZHIPIN_ACTIVITY_LOG"


def log_path(profile_path: Path, override: str | None = None) -> Path:
    value = override or os.environ.get(LOG_ENV)
    return Path(value).expanduser() if value else profile_path.parent / "activity.json"


def read_log(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {"version": 1, "days": {}}
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("days"), dict):
        raise ValueError("activity log must contain a days object")
    return data


def write_log(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    temporary.replace(path)


def daily_limit(profile: dict[str, Any]) -> int:
    automation = profile.get("automation", {})
    configured = automation.get("daily_contact_limit", MAX_DAILY_CONTACTS)
    if not isinstance(configured, int) or isinstance(configured, bool):
        return MAX_DAILY_CONTACTS
    return max(1, min(configured, MAX_DAILY_CONTACTS))


def day_entry(data: dict[str, Any], day: str) -> dict[str, Any]:
    days = data.setdefault("days", {})
    entry = days.setdefault(day, {"count": 0, "jobs": []})
    if not isinstance(entry, dict):
        entry = {"count": 0, "jobs": []}
        days[day] = entry
    if not isinstance(entry.get("count"), int):
        entry["count"] = 0
    if not isinstance(entry.get("jobs"), list):
        entry["jobs"] = []
    return entry


def output(value: dict[str, Any]) -> None:
    json.dump(value, sys.stdout, ensure_ascii=False, indent=2)
    print()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--profile", help="Per-user profile path")
    parser.add_argument("--log", help=f"Activity path; defaults to ${LOG_ENV} or the profile directory")
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("status", help="Show today's used and remaining greetings")
    record_parser = subparsers.add_parser("record", help="Record one visibly successful greeting")
    record_parser.add_argument("--job-key", required=True, help="Stable job URL or title plus company")
    ns = parser.parse_args()

    profile_path = resolve_profile_path(ns.profile)
    if not profile_path.exists():
        output({"error": "profile_not_found", "allowed": False})
        return 2
    try:
        profile = load_profile(profile_path)
        validation = validate_profile(profile)
        if not validation["complete"]:
            output({"error": "onboarding_incomplete", "allowed": False, **validation})
            return 2
        activity_path = log_path(profile_path, ns.log)
        activity = read_log(activity_path)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        output({"error": "invalid_state", "allowed": False, "detail": str(exc)})
        return 2

    today = date.today().isoformat()
    entry = day_entry(activity, today)
    limit = daily_limit(profile)
    used = max(0, int(entry["count"]))
    remaining = max(0, limit - used)

    if ns.command == "status":
        output({
            "date": today,
            "used": used,
            "limit": limit,
            "remaining": remaining,
            "allowed": remaining > 0,
            "log": str(activity_path),
        })
        return 0 if remaining > 0 else 3

    job_key = ns.job_key.strip()
    if not job_key:
        output({"error": "empty_job_key", "recorded": False, "allowed": False})
        return 2
    if job_key in entry["jobs"]:
        output({
            "date": today,
            "recorded": False,
            "duplicate": True,
            "used": used,
            "limit": limit,
            "remaining": remaining,
            "allowed": remaining > 0,
        })
        return 0
    if remaining <= 0:
        output({
            "error": "daily_limit_reached",
            "recorded": False,
            "used": used,
            "limit": limit,
            "remaining": 0,
            "allowed": False,
        })
        return 3

    entry["count"] = used + 1
    entry["jobs"].append(job_key)
    activity["days"] = dict(sorted(activity["days"].items())[-31:])
    write_log(activity_path, activity)
    output({
        "date": today,
        "recorded": True,
        "used": used + 1,
        "limit": limit,
        "remaining": limit - used - 1,
        "allowed": used + 1 < limit,
    })
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
