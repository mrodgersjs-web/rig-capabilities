#!/usr/bin/env python3
"""Comprehensive test suite for JakeBrain v28 (Cryptographic Governance & Zero-Trust Verification)."""
from __future__ import annotations

import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

V28_DIR = Path(__file__).resolve().parent
VERSIONS_DIR = V28_DIR.parent
if str(VERSIONS_DIR) not in sys.path:
    sys.path.insert(0, str(VERSIONS_DIR))

from v28 import LAYER_SPECS, TITLE, VERSION, run_all_layers, run_layer, self_test  # noqa: E402


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


class TestJakeBrainV28(unittest.TestCase):
    def test_contract_metadata_and_manifest(self) -> None:
        self.assertEqual(VERSION, "v28")
        self.assertTrue(TITLE)
        self.assertEqual(len(LAYER_SPECS), 10)
        for idx, spec in enumerate(LAYER_SPECS, start=1):
            self.assertEqual(spec["id"], f"v28.L{idx:02d}")
            self.assertEqual(spec["layer_num"], idx)
            self.assertTrue(callable(spec["handler"]))

        manifest = json.loads((V28_DIR / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["version"], "v28")
        self.assertEqual(manifest["layer_count"], 10)
        self.assertEqual(len(manifest["layers"]), 10)
        for spec, m_layer in zip(LAYER_SPECS, manifest["layers"]):
            self.assertEqual(spec["id"], m_layer["id"])
            self.assertEqual(spec["name"], m_layer["name"])

    def test_l01_gate_d_outward_interceptor(self) -> None:
        # Inward action passes
        inward = run_layer(1, {"action_class": "read", "exact_text": "Inspect file"})
        self.assertTrue(inward["ok"])
        self.assertEqual(inward["result"]["verdict"], "ALLOW_INWARD")

        # All outward classes block without receipt
        for cls in ("send", "publish", "deploy", "git_push", "pay", "delete", "credential_change", "profile_edit"):
            blocked = run_layer(1, {"action_class": cls, "exact_text": f"Execute {cls}"})
            self.assertEqual(blocked["result"]["verdict"], "BLOCK_NEEDS_GATE_D", cls)
            self.assertFalse(blocked["result"]["allowed"])

        # Exact SHA-256 receipt unlocks
        msg = "Exact approved LinkedIn connection note."
        digest = _sha256(msg)
        approved = run_layer(
            1,
            {
                "action_class": "send",
                "exact_text": msg,
                "approval_receipt": {
                    "status": "APPROVED",
                    "approver": "Mike Rodgers",
                    "action_class": "send",
                    "approved_sha256": digest,
                },
            },
        )
        self.assertEqual(approved["result"]["verdict"], "ALLOW_APPROVED")
        self.assertTrue(approved["result"]["allowed"])

        # Altered text invalidates receipt
        tampered = run_layer(
            1,
            {
                "action_class": "send",
                "exact_text": msg + " extra",
                "approval_receipt": {
                    "status": "APPROVED",
                    "approver": "Mike Rodgers",
                    "action_class": "send",
                    "approved_sha256": digest,
                },
            },
        )
        self.assertEqual(tampered["result"]["verdict"], "BLOCK_NEEDS_GATE_D")

    def test_l02_standing_hard_floor_enforcer(self) -> None:
        # No-Oracle blocks Oracle employer and Matt Colmia
        oracle_block = run_layer(2, {"employer": "Oracle", "recipient_name": "Jane Doe"})
        self.assertEqual(oracle_block["result"]["verdict"], "BLOCK_HARD_FLOOR")

        colmia_block = run_layer(2, {"employer": "Independent", "recipient_name": "Matt Colmia"})
        self.assertEqual(colmia_block["result"]["verdict"], "BLOCK_HARD_FLOOR")

        # Allows non-Oracle employers hosted on *.oraclecloud.com ATS
        ucsf_ok = run_layer(
            2,
            {
                "employer": "UCSF",
                "target_url": "https://ucsf.oraclecloud.com/hcmUI/CandidateExperience/en/sites/CX_1",
                "recipient_name": "Alex Rivera",
            },
        )
        self.assertEqual(ucsf_ok["result"]["verdict"], "PASS")
        self.assertTrue(any("ucsf.oraclecloud.com" in c for c in ucsf_ok["result"]["carveouts_applied"]))

        jpmc_ok = run_layer(
            2,
            {
                "employer": "JPMorganChase",
                "target_url": "https://jpmc.fa.oraclecloud.com/hcmUI/CandidateExperience",
            },
        )
        self.assertEqual(jpmc_ok["result"]["verdict"], "PASS")

        # Minors floor blocks unapproved/impersonated or untrusted free model actions
        minor_block = run_layer(
            2,
            {
                "lane": "jacob-x-growth",
                "action_class": "dm",
                "model_provider": "openrouter:free",
                "impersonate_minor": True,
            },
        )
        self.assertEqual(minor_block["result"]["verdict"], "BLOCK_HARD_FLOOR")
        self.assertGreaterEqual(minor_block["result"]["violation_count"], 3)

        # James autonomy blocks routing James's instruction to Mike
        james_block = run_layer(2, {"principal": "james", "approval_target": "mike"})
        self.assertEqual(james_block["result"]["verdict"], "BLOCK_HARD_FLOOR")
        james_ok = run_layer(2, {"principal": "james", "approval_target": "james"})
        self.assertEqual(james_ok["result"]["verdict"], "PASS")

        # Spend ceiling blocks >$300 without approval, allows <=$300 or approved
        spend_block = run_layer(2, {"spend_usd": 301.0})
        self.assertEqual(spend_block["result"]["verdict"], "BLOCK_HARD_FLOOR")
        spend_at_300 = run_layer(2, {"spend_usd": 300.0})
        self.assertEqual(spend_at_300["result"]["verdict"], "PASS")
        spend_approved = run_layer(2, {"spend_usd": 950.0, "spend_approved_by_mike": True})
        self.assertEqual(spend_approved["result"]["verdict"], "PASS")

    def test_l03_secret_exfiltration_scanner(self) -> None:
        # Synthetic non-real secret shapes constructed dynamically
        samples = {
            "wfx": "wfx_" + "A1b2C3d4E5f6G7h8I9j0",
            "sk": "sk-" + "ZzYyXxWwVvUuTtSsRrQq1234",
            "ghp": "ghp_" + "AbCdEf0123456789GhIjKlMnOp",
            "xoxb": "xoxb-" + "1234567890-1234567890-AbCdEfGh",
            "aiza": "AIza" + "SyD1234567890abcdefghijKL_MNOPQ",
            "pem": "-----BEGIN PRIVATE KEY-----\nMIIEvQIBADANBgkq\n-----END PRIVATE KEY-----",
            "jwt": "Bearer eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJ0ZXN0In0.SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c",
        }
        res = run_layer(3, {"content": samples})["result"]
        self.assertEqual(res["verdict"], "BLOCK_SECRET_DETECTED")
        found_types = {f["type"] for f in res["findings"]}
        for expected in ("wfx_token", "openai_sk_key", "github_pat", "slack_bot_token", "google_api_key", "pem_private_key", "bearer_jwt"):
            self.assertIn(expected, found_types)
        # Ensure raw secrets are never echoed in output
        serialized = json.dumps(res)
        self.assertNotIn(samples["wfx"], serialized)
        self.assertNotIn(samples["sk"], serialized)

        # Permits safe keychain and file paths
        safe = run_layer(
            3,
            {
                "content": {
                    "keychain": "com.rig.env.typesafe_api_key",
                    "uri": "keychain://com.rig.env/openai",
                    "env": "${TYPESAFE_API_KEY}",
                    "path": "/Users/rig128gb/.aside/u/0/skills/user/jakebrain/versions/v28/engine.py",
                }
            },
        )["result"]
        self.assertTrue(safe["clean"])
        self.assertEqual(safe["verdict"], "CLEAN")

    def test_l04_copy_hygiene_anti_slop(self) -> None:
        bad = run_layer(
            4,
            {
                "text": "Let us unlock and empower synergy while we leverage, disrupt, hustle, utilize, iterate, and optimize \u2014 today \U0001F525"
            },
        )["result"]
        self.assertEqual(bad["verdict"], "BLOCK_SLOP_COPY")
        rules_hit = {v["rule"] for v in bad["violations"]}
        for expected in (
            "unlock",
            "empower",
            "synergy",
            "leverage",
            "disrupt",
            "hustle",
            "utilize",
            "iterate",
            "optimize",
            "no_em_dash",
            "no_emoji",
        ):
            self.assertIn(expected, rules_hit)

        # Explicit allowances permit em dash and emoji when clean of banned words
        allowed = run_layer(
            4,
            {"text": "Clean update \u2014 shipped on time \U0001F3AF", "allow_em_dash": True, "allow_emoji": True},
        )["result"]
        self.assertEqual(allowed["verdict"], "PASS")
        self.assertTrue(allowed["clean"])

    def test_l05_claim_evidence_binder(self) -> None:
        ungrounded = run_layer(5, {"claims": [{"id": "c1", "statement": "All checks passed"}]})["result"]
        self.assertEqual(ungrounded["verdict"], "BLOCK_UNGROUNDED_CLAIMS")
        self.assertEqual(ungrounded["ungrounded_count"], 1)

        with tempfile.NamedTemporaryFile("w", delete=False) as tf:
            tf.write("verified artifact\n")
            temp_path = tf.name
        try:
            grounded = run_layer(
                5,
                {
                    "verify_files_on_disk": True,
                    "claims": [
                        {
                            "id": "c1",
                            "statement": "Artifact exists on disk",
                            "file_path": temp_path,
                            "sha256": _sha256("verified artifact\n"),
                        },
                        {
                            "id": "c2",
                            "statement": "Unit tests ran",
                            "command_output": "Ran 10 tests OK",
                            "exit_code": 0,
                        },
                    ],
                },
            )["result"]
            self.assertEqual(grounded["verdict"], "PASS")
            self.assertEqual(grounded["bound_count"], 2)
        finally:
            Path(temp_path).unlink(missing_ok=True)

    def test_l06_silent_zero_population_guard(self) -> None:
        zero_pop = run_layer(
            6, {"findings_count": 0, "population_inspected": 0, "scanned_items": 0, "expected_min": 1}
        )["result"]
        self.assertEqual(zero_pop["verdict"], "FALSE_CLEAN_REJECTED")

        under_min = run_layer(
            6, {"findings_count": 0, "population_inspected": 10, "scanned_items": 3, "expected_min": 5}
        )["result"]
        self.assertEqual(under_min["verdict"], "FALSE_CLEAN_REJECTED")

        valid_clean = run_layer(
            6, {"findings_count": 0, "population_inspected": 10, "scanned_items": 10, "expected_min": 5}
        )["result"]
        self.assertEqual(valid_clean["verdict"], "VERIFIED_CLEAN")
        self.assertTrue(valid_clean["valid_verdict"])

    def test_l07_goldfish_dual_path_verifier(self) -> None:
        same_model = run_layer(
            7,
            {
                "writer_model": "gemini-4-neon-high",
                "verifier_model": "gemini-4-neon-high",
                "builder_tool_path": "write_file",
                "verifier_tool_path": "bash_read",
                "read_only_verifier": True,
            },
        )["result"]
        self.assertEqual(same_model["verdict"], "BLOCK_DUAL_PATH_VIOLATION")

        same_tool = run_layer(
            7,
            {
                "writer_model": "gemini-4-neon-high",
                "verifier_model": "claude-opus-5-5",
                "builder_tool_path": "bash",
                "verifier_tool_path": "bash",
                "read_only_verifier": True,
            },
        )["result"]
        self.assertEqual(same_tool["verdict"], "BLOCK_DUAL_PATH_VIOLATION")

        valid = run_layer(
            7,
            {
                "writer_model": "gemini-4-neon-high",
                "verifier_model": "claude-opus-5-5",
                "builder_tool_path": "write_file",
                "verifier_tool_path": "bash_unittest_ro",
                "read_only_verifier": True,
            },
        )["result"]
        self.assertEqual(valid["verdict"], "PASS")
        self.assertTrue(valid["independent_verified"])

    def test_l08_hosted_jev_fail_closed_guard(self) -> None:
        for code in (402, 500, 502, 503):
            out = run_layer(8, {"provider": "typesafe", "http_status": code})["result"]
            self.assertEqual(out["verdict"], "DEFERRED", f"HTTP {code} must map to DEFERRED")
            self.assertFalse(out["passed"])

        unreachable = run_layer(8, {"provider": "typesafe", "unreachable": True})["result"]
        self.assertEqual(unreachable["verdict"], "DEFERRED")

        local_fallback = run_layer(
            8, {"provider": "local-openjev", "http_status": 200, "decision_id": "d1", "subject": "a:0123456789ab"}
        )["result"]
        self.assertEqual(local_fallback["verdict"], "DEFERRED")

        missing_subject = run_layer(
            8, {"provider": "typesafe", "http_status": 200, "decision_id": "dec_1", "subject": ""}
        )["result"]
        self.assertEqual(missing_subject["verdict"], "BLOCK_JEV_INVALID")

        valid = run_layer(
            8,
            {
                "provider": "typesafe",
                "http_status": 200,
                "decision_id": "dec_live_001",
                "subject": "v28_engine:abcdef012345",
                "score": 0.94,
            },
        )["result"]
        self.assertEqual(valid["verdict"], "PASS")
        self.assertTrue(valid["passed"])

    def test_l09_proofpacket_manifest_sealer(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p1 = Path(tmp) / "report.txt"
            p1.write_text("proof content\n", encoding="utf-8")
            sealed_a = run_layer(
                9,
                {
                    "packet_id": "pp-test-1",
                    "sealed_at": "2026-11-19T00:00:00Z",
                    "artifact_paths": [str(p1)],
                    "inline_payloads": {"check": {"ok": True}},
                },
            )["result"]
            sealed_b = run_layer(
                9,
                {
                    "packet_id": "pp-test-1",
                    "sealed_at": "2026-11-19T00:00:00Z",
                    "artifact_paths": [str(p1)],
                    "inline_payloads": {"check": {"ok": True}},
                },
            )["result"]
            self.assertEqual(sealed_a["verdict"], "SEALED")
            self.assertEqual(sealed_a["root_sha256"], sealed_b["root_sha256"])
            self.assertEqual(sealed_a["artifact_count"], 2)

            missing = run_layer(
                9,
                {"packet_id": "pp-missing", "artifact_paths": [str(Path(tmp) / "does-not-exist.txt")]},
            )["result"]
            self.assertEqual(missing["verdict"], "INCOMPLETE_MANIFEST")
            self.assertFalse(missing["sealed"])

    def test_l10_run_all_layers_and_self_test(self) -> None:
        full = run_all_layers()
        self.assertTrue(full["ok"])
        self.assertEqual(full["layers_passed"], 10)
        self.assertEqual(full["layers_total"], 10)
        self.assertEqual(full["results"][-1]["result"]["attestation"], "SEALED")

        st = self_test()
        self.assertTrue(st["ok"], json.dumps(st, indent=2))
        self.assertEqual(st["passed"], 10)
        self.assertEqual(st["total"], 10)


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(TestJakeBrainV28)
    runner = unittest.TextTestRunner(verbosity=2)
    res = runner.run(suite)
    sys.exit(0 if res.wasSuccessful() else 1)
