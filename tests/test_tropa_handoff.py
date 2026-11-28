"""Tests for the local Nexus handoff boundary."""

import hashlib
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

CLI = Path(__file__).resolve().parents[1] / "platforms" / "tropa" / "consume.py"
REVISION = "a" * 40


class TropaHandoffTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.paths = {name: self.root / (name + ".json") for name in ("envelope", "adapter", "compatibility-matrix")}
        self.adapter = {
            "schema": "nexus.adapter.v1", "adapter_id": "synthetic", "adapter_version": "1.0.0",
            "capabilities": ["offline", "hosted"],
        }
        self.matrix = {
            "schema": "nexus.compatibility-matrix.v1", "adapter_id": "synthetic", "adapter_version": "1.0.0",
            "capabilities": {"offline": {"status": "S", "evidence": "Verificação local."}, "hosted": {"status": "U"}},
        }
        self.envelope = {
            "contract_version": 1, "source": "tropa-scientific-skills", "source_revision": REVISION,
            "target": "nexus-agent-engineering-academy", "status": "prepared",
        }
        self.write_handoff()

    def write_handoff(self):
        artifacts = {}
        for name, value in (("adapter", self.adapter), ("compatibility-matrix", self.matrix)):
            data = json.dumps(value, ensure_ascii=False).encode("utf-8")
            self.paths[name].write_bytes(data)
            artifacts[name] = hashlib.sha256(data).hexdigest()
        self.envelope["artifacts"] = artifacts
        self.paths["envelope"].write_text(json.dumps(self.envelope), encoding="utf-8")

    def consume(self, *extra):
        return subprocess.run(
            [sys.executable, str(CLI), "--expected-revision", REVISION,
             *(part for name, path in self.paths.items() for part in ("--" + name, str(path))), *extra],
            env={**os.environ, "PYTHONIOENCODING": "ascii"}, capture_output=True, timeout=12,
        )

    def rejected(self, result, message):
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertEqual(result.stdout, b"")
        self.assertIn(message, result.stderr)
        self.assertNotIn(b"private-marker", result.stderr)

    def test_receipt_accepts_unicode_evidence_without_echoing_evidence(self):
        result = self.consume("--require-capability", "offline")
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["status"], "verified")
        self.assertEqual(payload["artifacts"], self.envelope["artifacts"])
        self.assertEqual(payload["capabilities"], {"hosted": "U", "offline": "S"})
        self.assertNotIn(b"Verifica", result.stdout)

    def test_rejects_required_capability_with_unknown_status(self):
        self.rejected(self.consume("--require-capability", "hosted"), b"capability not supported")

    def test_rejects_unreviewed_revision(self):
        self.envelope["source_revision"] = "b" * 40
        self.write_handoff()
        self.rejected(self.consume(), b"source revision mismatch")

    def test_tamper_rejection_allows_retry_without_mutating_inputs(self):
        path = self.paths["adapter"]
        original = path.read_bytes()
        path.write_bytes(original + b"\n")
        self.rejected(self.consume(), b"SHA-256 mismatch")
        self.assertEqual(path.read_bytes(), original + b"\n")
        path.write_bytes(original)
        self.assertEqual(self.consume().returncode, 0)
        self.assertEqual(path.read_bytes(), original)

    def test_rejects_compatible_digest_with_different_adapter_version(self):
        self.matrix["adapter_version"] = "2.0.0"
        self.write_handoff()
        self.rejected(self.consume(), b"adapter identity or version mismatch")

    def test_rejects_evidence_free_supported_status(self):
        self.matrix["capabilities"]["offline"].pop("evidence")
        self.write_handoff()
        self.rejected(self.consume(), b"evidence required")

    def test_rejects_duplicate_keys_unknown_fields_and_non_integer_version(self):
        original = self.paths["envelope"].read_text(encoding="utf-8")
        payloads = [
            original[:-1] + ', "status":"prepared"}',
            original[:-1] + ', "private-marker":"unknown"}',
            original.replace('"contract_version": 1', '"contract_version": true'),
        ]
        for payload in payloads:
            with self.subTest(payload=payload):
                self.paths["envelope"].write_text(payload, encoding="utf-8")
                self.rejected(self.consume(), b"envelope")

    def test_rejects_oversized_and_non_regular_inputs(self):
        path = self.paths["adapter"]
        path.write_bytes(b"x" * (1024 * 1024 + 1))
        self.rejected(self.consume(), b"size exceeds limit")
        path.unlink()
        path.mkdir()
        self.rejected(self.consume(), b"regular or readable file required")

    def test_rejects_symbolic_input_even_if_target_matches_digest(self):
        path = self.paths["adapter"]
        target = path.with_name("original.json")
        path.rename(target)
        try:
            path.symlink_to(target)
        except (OSError, NotImplementedError):
            self.skipTest("symbolic links unavailable")
        self.rejected(self.consume(), b"regular or readable file required")

    def test_closes_descriptor_if_opened_file_differs_from_checked_file(self):
        read_local = runpy.run_path(str(CLI))["read_local"]
        other = self.root / "other.json"
        other.write_bytes(b"{}")
        fd = os.open(other, os.O_RDONLY)
        with patch.object(os, "open", return_value=fd):
            with self.assertRaisesRegex(ValueError, "regular or readable file required"):
                read_local(self.paths["adapter"], "adapter", 1024)
        with self.assertRaises(OSError):
            os.fstat(fd)
