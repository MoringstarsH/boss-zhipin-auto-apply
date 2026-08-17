#!/usr/bin/env python
"""Create, inspect, and validate a per-user BOSS Zhipin profile."""

from __future__ import annotations

import argparse
import json
import os
import sys
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


PROFILE_ENV = "BOSS_ZHIPIN_PROFILE"
MAX_DAILY_CONTACTS = 150


def default_profile_path() -> Path:
    override = os.environ.get(PROFILE_ENV)
    if override:
        return Path(override).expanduser()
    codex_home = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex"))
    return codex_home / "boss-zhipin-auto-apply" / "profile.json"


def profile_template() -> dict[str, Any]:
    return {
        "version": 1,
        "candidate": {
            "name": "",
            "resume_files": [],
            "summary": "",
            "skills": [],
            "strengths": [],
        },
        "targets": {
            "roles": [],
            "cities": [],
            "salary_min_k": None,
            "salary_max_k": None,
            "experience": "",
            "education": "",
            "excluded_terms": [],
        },
        "matching": {
            "strong_terms": [],
            "support_terms": [],
            "risk_terms": [],
            "total_threshold": 75,
            "relevance_threshold": 25,
        },
        "automation": {
            "max_contacts_per_run": 10,
            "daily_contact_limit": MAX_DAILY_CONTACTS,
        },
        "confirmed": False,
        "updated_at": None,
    }


def resolve_profile_path(value: str | None) -> Path:
    return Path(value).expanduser() if value else default_profile_path()


def load_profile(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict):
        raise ValueError("profile root must be a JSON object")
    return data


def _value(data: dict[str, Any], *keys: str) -> Any:
    current: Any = data
    for key in keys:
        if not isinstance(current, dict):
            return None
        current = current.get(key)
    return current


def _nonempty_list(value: Any) -> bool:
    return isinstance(value, list) and any(
        isinstance(item, str) and item.strip() for item in value
    )


def validate_profile(data: dict[str, Any], check_files: bool = True) -> dict[str, Any]:
    missing: list[str] = []
    warnings: list[str] = []

    required_strings = [
        (("candidate", "name"), "candidate.name"),
        (("candidate", "summary"), "candidate.summary"),
    ]
    for keys, label in required_strings:
        value = _value(data, *keys)
        if not isinstance(value, str) or not value.strip():
            missing.append(label)

    required_lists = [
        (("candidate", "resume_files"), "candidate.resume_files"),
        (("candidate", "skills"), "candidate.skills"),
        (("targets", "roles"), "targets.roles"),
        (("targets", "cities"), "targets.cities"),
        (("matching", "strong_terms"), "matching.strong_terms"),
    ]
    for keys, label in required_lists:
        if not _nonempty_list(_value(data, *keys)):
            missing.append(label)

    if _value(data, "confirmed") is not True:
        missing.append("confirmed")

    total_threshold = _value(data, "matching", "total_threshold")
    relevance_threshold = _value(data, "matching", "relevance_threshold")
    max_contacts = _value(data, "automation", "max_contacts_per_run")
    daily_limit = _value(data, "automation", "daily_contact_limit")
    for value, label, minimum, maximum in [
        (total_threshold, "matching.total_threshold", 1, 100),
        (relevance_threshold, "matching.relevance_threshold", 1, 40),
        (max_contacts, "automation.max_contacts_per_run", 1, 50),
    ]:
        if not isinstance(value, int) or isinstance(value, bool) or not minimum <= value <= maximum:
            missing.append(label)

    if daily_limit is not None and (
        not isinstance(daily_limit, int)
        or isinstance(daily_limit, bool)
        or not 1 <= daily_limit <= MAX_DAILY_CONTACTS
    ):
        missing.append("automation.daily_contact_limit")

    if (
        isinstance(total_threshold, int)
        and isinstance(relevance_threshold, int)
        and relevance_threshold > total_threshold
    ):
        warnings.append("relevance_threshold is greater than total_threshold")

    resumes = _value(data, "candidate", "resume_files")
    if check_files and isinstance(resumes, list):
        for resume in resumes:
            if isinstance(resume, str) and resume.strip() and not Path(resume).expanduser().is_file():
                warnings.append(f"resume file not found: {resume}")

    return {
        "complete": not missing,
        "missing": sorted(set(missing)),
        "warnings": warnings,
    }


def merge_template(data: dict[str, Any]) -> dict[str, Any]:
    merged = deepcopy(profile_template())
    for section, value in data.items():
        if isinstance(value, dict) and isinstance(merged.get(section), dict):
            merged[section].update(value)
        else:
            merged[section] = value
    return merged


def write_profile(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    data["updated_at"] = datetime.now(timezone.utc).isoformat()
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    temporary.replace(path)


def print_json(value: Any) -> None:
    json.dump(value, sys.stdout, ensure_ascii=False, indent=2)
    print()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--profile", help=f"Profile path; defaults to ${PROFILE_ENV} or the Codex user directory")
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("path", help="Print the resolved profile path")
    subparsers.add_parser("template", help="Print a blank profile template")
    subparsers.add_parser("init", help="Create an incomplete profile template if none exists")
    subparsers.add_parser("show", help="Print the current profile")
    status_parser = subparsers.add_parser("status", help="Check whether onboarding is complete")
    status_parser.add_argument("--skip-file-check", action="store_true")
    save_parser = subparsers.add_parser("save", help="Validate and save a completed profile")
    save_parser.add_argument("--input", required=True, help="UTF-8 JSON file, or - for stdin")
    save_parser.add_argument("--skip-file-check", action="store_true")

    ns = parser.parse_args()
    path = resolve_profile_path(ns.profile)

    if ns.command == "path":
        print(path)
        return 0
    if ns.command == "template":
        print_json(profile_template())
        return 0
    if ns.command == "init":
        if path.exists():
            print_json({"created": False, "path": str(path), "reason": "already exists"})
            return 0
        write_profile(path, profile_template())
        print_json({"created": True, "path": str(path), "complete": False})
        return 0
    if ns.command == "show":
        if not path.exists():
            print_json({"error": "profile_not_found", "path": str(path)})
            return 2
        try:
            print_json(load_profile(path))
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            print_json({"error": "invalid_profile", "path": str(path), "detail": str(exc)})
            return 2
        return 0
    if ns.command == "status":
        if not path.exists():
            print_json({
                "complete": False,
                "path": str(path),
                "missing": ["profile"],
                "warnings": [],
            })
            return 2
        try:
            data = load_profile(path)
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            print_json({
                "complete": False,
                "error": "invalid_profile",
                "path": str(path),
                "detail": str(exc),
            })
            return 2
        result = validate_profile(data, check_files=not ns.skip_file_check)
        result["path"] = str(path)
        print_json(result)
        return 0 if result["complete"] else 2
    if ns.command == "save":
        try:
            if ns.input == "-":
                incoming = json.load(sys.stdin)
            else:
                incoming = json.loads(Path(ns.input).read_text(encoding="utf-8"))
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            print_json({"error": "invalid_input", "detail": str(exc), "saved": False})
            return 2
        if not isinstance(incoming, dict):
            print_json({"error": "profile root must be a JSON object"})
            return 2
        data = merge_template(incoming)
        result = validate_profile(data, check_files=not ns.skip_file_check)
        if not result["complete"]:
            result["saved"] = False
            result["path"] = str(path)
            print_json(result)
            return 2
        write_profile(path, data)
        result["saved"] = True
        result["path"] = str(path)
        print_json(result)
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
