#!/usr/bin/env python3
"""Format a low-severity review suggestion for local assessment.

Input JSON contains suggestion, code, and facts. Output omits the code excerpt.
"""

import argparse
import json
import re
import sys

MIN_FACTS = 3
SECRET = re.compile(
    r"(sk-[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}|-----BEGIN [A-Z ]*PRIVATE KEY|eyJ[A-Za-z0-9_-]{30,}\.[A-Za-z0-9_-]{30,})"
)

QUESTIONS = {
    "failure_reachable": {
        "instructions": (
            "Could the failure this suggestion guards against occur in normal operation of this code, "
            "not only in contrived or adversarial situations?"
        ),
        "criteria": {
            "true": "Plausible during ordinary runs",
            "false": "Needs a contrived or extremely unlikely event",
        },
    },
    "change_achieves_goal": {
        "instructions": (
            "In the failure scenario described under facts, would the proposed change actually deliver "
            "its stated benefit?"
        ),
        "criteria": {
            "true": "The change works as intended in that scenario",
            "false": "The scenario defeats the change, so the benefit is not delivered",
        },
    },
    "worth_the_cost": {
        "instructions": "Is the benefit of the change worth the cost listed under facts?",
    },
}


def validate(data: object) -> dict:
    """Return the validated local input or raise ValueError with a safe message."""
    if not isinstance(data, dict):
        raise ValueError("input must be a JSON object")
    suggestion = data.get("suggestion")
    code = data.get("code")
    facts = data.get("facts")
    if not isinstance(suggestion, str) or not suggestion.strip():
        raise ValueError("suggestion must be a non-empty string")
    if isinstance(code, str):
        code = [code]
    if not isinstance(code, list) or not code or not all(isinstance(line, str) for line in code):
        raise ValueError("code must be a non-empty string or list of strings")
    if not isinstance(facts, list) or not all(isinstance(fact, str) and fact.strip() for fact in facts):
        raise ValueError("facts must be a list of non-empty strings")
    if len(facts) < MIN_FACTS:
        raise ValueError(
            f"give at least {MIN_FACTS} verified facts (reachability, what the cleanup/fallback path does, cost of fixing)"
        )
    state = {"suggestion": suggestion, "code": code, "facts": facts}
    if SECRET.search(json.dumps(state)):
        raise ValueError("input looks like it contains a secret or token; remove it from the review notes")
    return state


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("input")
    parser.add_argument("--print-request", action="store_true", help="compatibility alias for the offline output")
    args = parser.parse_args()
    try:
        with open(args.input, encoding="utf-8") as handle:
            state = validate(json.load(handle))
    except (OSError, ValueError) as error:
        print(f"input error: {error}", file=sys.stderr)
        return 2
    state.pop("code")
    print(json.dumps({"state": state, "questions": QUESTIONS}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
