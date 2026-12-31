#!/usr/bin/env python3
"""Tests for triage_suggestion.py (no network). Run: python3 scripts/test_triage_suggestion.py"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from triage_suggestion import QUESTIONS, validate  # noqa: E402

FACTS = ["it is test code", "cleanup reuses the same connection", "a fix needs a new commit and a CI rerun"]


def good(**overrides):
    data = {"suggestion": "move the lookup into try", "code": ["a = 1"], "facts": list(FACTS)}
    data.update(overrides)
    return data


class ValidateTests(unittest.TestCase):
    def test_accepts_a_complete_input_and_normalises_string_code(self):
        self.assertEqual(validate(good(code="a = 1"))["code"], ["a = 1"])

    def test_rejects_missing_or_thin_input(self):
        for bad in (
            [],
            good(suggestion=" "),
            good(code=[]),
            good(code=[1]),
            good(facts=FACTS[:2]),
            good(facts=["ok", " ", "x"]),
        ):
            with self.assertRaises(ValueError):
                validate(bad)

    def test_refuses_to_send_secrets(self):
        for secret in ("sk-" + "a" * 24, "AKIA" + "A" * 16, "-----BEGIN RSA PRIVATE KEY-----"):
            with self.assertRaises(ValueError):
                validate(good(code=[f"token = '{secret}'"]))


class CliTests(unittest.TestCase):
    def run_cli(self, data, *flags):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as handle:
            json.dump(data, handle)
        try:
            return subprocess.run(
                [sys.executable, os.path.join(HERE, "triage_suggestion.py"), handle.name, *flags],
                capture_output=True,
                text=True,
            )
        finally:
            os.unlink(handle.name)

    def test_print_request_shows_the_payload_without_a_network_call(self):
        result = self.run_cli(good(), "--print-request")
        self.assertEqual(result.returncode, 0, result.stderr)
        request = json.loads(result.stdout)
        self.assertEqual(request["state"]["suggestion"], "move the lookup into try")
        self.assertEqual(set(request["questions"]), set(QUESTIONS))
        self.assertNotIn("code", request["state"])

    def test_default_invocation_is_an_offline_preview(self):
        result = self.run_cli(good())
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("code", json.loads(result.stdout)["state"])

    def test_external_scoring_flag_is_rejected(self):
        result = self.run_cli(good(), "--allow-external")
        self.assertEqual(result.returncode, 2)
        self.assertIn("unrecognized arguments", result.stderr)
        self.assertFalse(result.stdout)

    def test_bad_input_exits_2_with_a_message(self):
        result = self.run_cli(good(facts=[]), "--print-request")
        self.assertEqual(result.returncode, 2)
        self.assertIn("input error", result.stderr)


if __name__ == "__main__":
    unittest.main()
