"""Replay BOSAI Verify's public synthetic examples, with Python's standard library."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "fixtures"
APPROVED = FIXTURES / "approved.json"
MATCH = FIXTURES / "proposed-match.json"
MISMATCH = FIXTURES / "proposed-mismatch.json"
PIN = (FIXTURES / "DEMO-REFERENCE.sha256").read_text(encoding="ascii").split()[0]


class ReplayCLI(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(prefix="bosai-verify-replay-")
        self.addCleanup(folder.cleanup)
        self.work = Path(folder.name)

    def cli(self, mode, exit_code, *, approved=APPROVED, proposed=MATCH, pin=PIN, receipt=None):
        cmd = [sys.executable, "-I", "-B", str(ROOT / "bosai_verify.py"), mode,
               "--approved", str(approved), "--approved-sha256", pin, "--proposed", str(proposed)]
        if receipt is not None:
            cmd.extend(["--receipt", str(receipt)])
        env = {"PATH": os.defpath}
        if os.name == "nt" and "SystemRoot" in os.environ:
            env["SystemRoot"] = os.environ["SystemRoot"]
        run = subprocess.run(cmd, cwd=self.work, env=env, stdin=subprocess.DEVNULL,
                             capture_output=True, timeout=10)
        self.assertEqual(run.returncode, exit_code, msg=(run.stdout + run.stderr).decode("utf-8", "replace"))
        self.assertEqual(run.stderr, b"")
        self.assertEqual(run.stdout.count(b"\n"), 1)
        result = json.loads(run.stdout)
        self.assertIs(result["execution_authorized"], False)
        return run.stdout, result

    def save_receipt(self, proposed=MATCH, exit_code=0):
        data, _ = self.cli("compare", exit_code, proposed=proposed)
        path = self.work / "receipt.json"
        path.write_bytes(data)
        return path

    def unverified(self, mode, reason, **kwargs):
        _, result = self.cli(mode, 3, **kwargs)
        self.assertEqual(result["verification"], "UNVERIFIED")
        self.assertEqual(result["reason"], reason)

    def test_exact_match(self):
        _, result = self.cli("compare", 0)
        self.assertEqual(result["decision"], "MATCH")
        self.assertEqual(result["differences"], [])

    def test_matching_receipt_verifies(self):
        _, result = self.cli("verify", 0, receipt=self.save_receipt())
        self.assertEqual(result["verification"], "MATCHES_RECOMPUTATION")
        self.assertEqual(result["decision"], "MATCH")

    def test_only_target_changes(self):
        _, result = self.cli("compare", 2, proposed=MISMATCH)
        self.assertEqual(result["decision"], "MISMATCH")
        self.assertEqual(result["differences"], [
            {"field": "target", "approved": "validation/box-017", "proposed": "live/box-017"}
        ])

    def test_verified_mismatch_is_still_a_mismatch(self):
        receipt = self.save_receipt(MISMATCH, 2)
        _, result = self.cli("verify", 0, proposed=MISMATCH, receipt=receipt)
        self.assertEqual(result["verification"], "MATCHES_RECOMPUTATION")
        self.assertEqual(result["decision"], "MISMATCH")

    def test_wrong_approval_pin(self):
        wrong = ("0" if PIN[0] != "0" else "1") + PIN[1:]
        self.unverified("compare", "APPROVAL_PIN_MISMATCH", pin=wrong)

    def test_missing_approval(self):
        self.unverified("compare", "INPUT_MISSING_OR_NOT_REGULAR", approved=self.work / "absent.json")

    def test_missing_receipt(self):
        self.unverified("verify", "INPUT_MISSING_OR_NOT_REGULAR", receipt=self.work / "absent.json")

    def test_edited_receipt(self):
        path = self.save_receipt()
        altered = json.loads(path.read_bytes())
        altered["execution_authorized"] = True
        path.write_bytes(json.dumps(altered, sort_keys=True, separators=(",", ":")).encode("ascii") + b"\n")
        self.unverified("verify", "RECEIPT_MISMATCH", receipt=path)

    def test_receipt_from_another_proposal(self):
        self.unverified("verify", "RECEIPT_MISMATCH", proposed=MISMATCH, receipt=self.save_receipt())

    def test_duplicate_proposal_field(self):
        path = self.work / "duplicate.json"
        path.write_bytes(b'{"target":"shadow",' + MATCH.read_bytes().lstrip()[1:])
        self.unverified("compare", "DUPLICATE_FIELD", proposed=path)

    def test_invalid_fingerprint_field(self):
        path = self.work / "invalid.json"
        data = json.loads(MATCH.read_bytes())
        data["artifact_sha256"] = "not-a-sha256"
        path.write_text(json.dumps(data), encoding="utf-8")
        self.unverified("compare", "ACTION_FIELD_FORMAT", proposed=path)

    def test_repeated_comparison_has_identical_bytes(self):
        first, _ = self.cli("compare", 0)
        second, _ = self.cli("compare", 0)
        self.assertEqual(first, second)
