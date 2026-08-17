#!/usr/bin/env python
"""Score BOSS Zhipin job text against the confirmed per-user profile."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

from profile_manager import (
    load_profile,
    resolve_profile_path,
    validate_profile,
)


def clean_terms(value: Any) -> list[str]:
    if not isinstance(value, list):
        return []
    seen: set[str] = set()
    result: list[str] = []
    for item in value:
        if not isinstance(item, str):
            continue
        term = item.strip().lower()
        if term and term not in seen:
            seen.add(term)
            result.append(term)
    return result


def nested(profile: dict[str, Any], section: str, key: str) -> Any:
    value = profile.get(section, {})
    return value.get(key) if isinstance(value, dict) else None


def count_hits(text: str, terms: list[str]) -> list[str]:
    normalized = text.lower()
    return [term for term in terms if term in normalized]


def clamp(value: int, upper: int) -> int:
    return max(0, min(value, upper))


def score(text: str, profile: dict[str, Any]) -> dict[str, object]:
    collapsed = re.sub(r"\s+", " ", text.strip()).lower()

    role_terms = clean_terms(nested(profile, "targets", "roles"))
    city_terms = [term for term in clean_terms(nested(profile, "targets", "cities")) if term != "不限"]
    skill_terms = clean_terms(nested(profile, "candidate", "skills"))
    strength_terms = clean_terms(nested(profile, "candidate", "strengths"))
    strong_terms = clean_terms(nested(profile, "matching", "strong_terms"))
    support_terms = clean_terms(nested(profile, "matching", "support_terms"))
    risk_terms = clean_terms(nested(profile, "matching", "risk_terms"))
    excluded_terms = clean_terms(nested(profile, "targets", "excluded_terms"))

    role_hits = count_hits(collapsed, role_terms)
    strong_hits = count_hits(collapsed, strong_terms)
    skill_hits = count_hits(collapsed, skill_terms)
    strength_hits = count_hits(collapsed, strength_terms)
    support_hits = count_hits(collapsed, support_terms)
    risk_hits = count_hits(collapsed, risk_terms)
    excluded_hits = count_hits(collapsed, excluded_terms)
    city_hits = count_hits(collapsed, city_terms)

    relevance_score = clamp(len(role_hits) * 14 + len(strong_hits) * 5, 40)
    candidate_score = clamp(len(skill_hits) * 4 + len(strength_hits) * 3, 35)
    support_score = clamp(len(support_hits) * 3, 15)

    condition_score = 8
    if city_terms and city_hits:
        condition_score = 10
    condition_score = max(0, condition_score - len(risk_hits) * 2)
    if len(collapsed) < 80 and len(role_hits) + len(strong_hits) + len(skill_hits) < 4:
        condition_score = min(condition_score, 4)
    if excluded_hits:
        condition_score = 0

    total = relevance_score + candidate_score + support_score + condition_score
    total_threshold = int(nested(profile, "matching", "total_threshold"))
    relevance_threshold = int(nested(profile, "matching", "relevance_threshold"))
    passed = (
        not excluded_hits
        and total >= total_threshold
        and relevance_score >= relevance_threshold
    )

    return {
        "total": total,
        "target_relevance": relevance_score,
        "candidate_match": candidate_score,
        "supporting_match": support_score,
        "conditions_and_risk": condition_score,
        "thresholds": {
            "total": total_threshold,
            "relevance": relevance_threshold,
        },
        "passed": passed,
        "hits": {
            "roles": role_hits,
            "strong": strong_hits,
            "skills": skill_hits,
            "strengths": strength_hits,
            "support": support_hits,
            "cities": city_hits,
            "risk": risk_hits,
            "excluded": excluded_hits,
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--text", help="Job text to score. If omitted, read stdin.")
    parser.add_argument("--profile", help="Profile path; defaults to the per-user profile")
    ns = parser.parse_args()

    profile_path = resolve_profile_path(ns.profile)
    if not profile_path.exists():
        json.dump(
            {"error": "profile_not_found", "profile": str(profile_path), "passed": False},
            sys.stdout,
            ensure_ascii=False,
            indent=2,
        )
        print()
        return 2

    try:
        profile = load_profile(profile_path)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        json.dump(
            {"error": "invalid_profile", "detail": str(exc), "passed": False},
            sys.stdout,
            ensure_ascii=False,
            indent=2,
        )
        print()
        return 2

    validation = validate_profile(profile)
    if not validation["complete"]:
        json.dump(
            {
                "error": "onboarding_incomplete",
                "profile": str(profile_path),
                "passed": False,
                **validation,
            },
            sys.stdout,
            ensure_ascii=False,
            indent=2,
        )
        print()
        return 2

    text = ns.text if ns.text is not None else sys.stdin.read()
    result = score(text, profile)
    result["profile"] = str(Path(profile_path))
    json.dump(result, sys.stdout, ensure_ascii=False, indent=2)
    print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
