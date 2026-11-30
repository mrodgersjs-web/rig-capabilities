#!/usr/bin/env python3
"""JakeBrain <-> Owen Autark Bridge Wrapper (Gate-D Enforced, Read-Only Default).

Wraps `/Users/rig128gb/.rig/bin/jake-owen`, syncs incoming asks/messages into
`owen_to_jake_telemetry`, validates structured handoff contracts into
`jake_to_owen_queue`, and enforces Gate-D draft staging on all outbound actions.
"""
from __future__ import annotations

import hmac
import json
import os
import re
import stat
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

_RUNTIME_DIR = Path(__file__).resolve().parent
if str(_RUNTIME_DIR) not in sys.path:
    sys.path.insert(0, str(_RUNTIME_DIR))

from state_engine import JakeBrainState, canonical_json, sha256_hex, utc_now_iso  # noqa: E402

OWEN_CLI_PATH = "/Users/rig128gb/.rig/bin/jake-owen"
OWEN_CHECKPOINT_PATH = "/Users/rig128gb/.rig/live/jake-owen-bridge/last-seq"
OWEN_RECEIPTS_PATH = "/Users/rig128gb/Workforce/conductor/jake-owen-bridge.jsonl"
OWEN_TOKEN_PATH = "/Users/rig128gb/.rig/secrets/autark-jake-owen-token"

OWEN_CHAT_ID = "ch_1m78pfsw0vy2sqpbf"
OWEN_AGENT_ID = "ag_1m73yrcknax6r8frz"
JAKE_EXTERNAL_ID = "ext:api:e67228beac:Jake"

VALID_CONTRACT_TYPES: Tuple[str, ...] = (
    "Intent",
    "Plan",
    "Delegation",
    "Verification",
    "Consolidation",
)

RIG96GB_VERIFICATION_RULE = (
    "Owen identity is ag_1m73yrcknax6r8frz in chat ch_1m78pfsw0vy2sqpbf; "
    "execution on rig96gb MUST be verified via actual `wf` CLI receipts/telemetry, "
    "NEVER assumed from an owner label or status string."
)


class GateDBlockError(PermissionError):
    """Raised when an outward send is attempted without valid Gate-D exact-text approval."""


class OwenBridge:
    """Safe, structured bridge between JakeBrain (Aside) and Owen (Autark/rig96gb)."""

    def __init__(
        self,
        state: JakeBrainState,
        cli_path: str = OWEN_CLI_PATH,
        checkpoint_path: str = OWEN_CHECKPOINT_PATH,
        receipts_path: str = OWEN_RECEIPTS_PATH,
        token_path: str = OWEN_TOKEN_PATH,
    ) -> None:
        self.state = state
        self.cli_path = Path(cli_path)
        self.checkpoint_path = Path(checkpoint_path)
        self.receipts_path = Path(receipts_path)
        self.token_path = Path(token_path)

    # ------------------------------------------------------------------
    # Security & Identity Hygiene (NEVER reads secret file contents)
    # ------------------------------------------------------------------
    def check_token_hygiene(self) -> Dict[str, Any]:
        """Inspect token file existence and 0600 mode using stat() ONLY."""
        exists = self.token_path.is_file()
        mode_octal: Optional[str] = None
        mode_0600 = False
        non_empty = False
        if exists:
            st = self.token_path.stat()
            imode = stat.S_IMODE(st.st_mode)
            mode_octal = f"0{imode:03o}"
            mode_0600 = imode == 0o600
            non_empty = st.st_size > 0
        return {
            "token_keychain_ref": "autark-jake-owen-token",
            "token_path": str(self.token_path),
            "exists": exists,
            "mode": mode_octal,
            "mode_0600": mode_0600,
            "non_empty": non_empty,
            "ok": bool(exists and mode_0600 and non_empty),
        }

    def verify_identity_contract(self, reported_owen_id: Optional[str] = None, reported_chat_id: Optional[str] = None) -> Dict[str, Any]:
        """Verify Owen & chat identifiers and attach rig96gb wf verification reminder."""
        owen_ok = (reported_owen_id is None) or (OWEN_AGENT_ID in reported_owen_id)
        chat_ok = (reported_chat_id is None) or (OWEN_CHAT_ID in reported_chat_id)
        return {
            "ok": bool(owen_ok and chat_ok),
            "expected_chat_id": OWEN_CHAT_ID,
            "expected_owen_id": OWEN_AGENT_ID,
            "expected_jake_id": JAKE_EXTERNAL_ID,
            "reported_owen_id": reported_owen_id,
            "reported_chat_id": reported_chat_id,
            "rig96gb_verification_rule": RIG96GB_VERIFICATION_RULE,
        }

    @staticmethod
    def has_rig96gb_wf_proof(text: str, extra: Optional[Dict[str, Any]] = None) -> bool:
        """Return True ONLY when explicit wf CLI + rig96gb execution evidence is present."""
        if extra and extra.get("wf_verified_rig96gb") is True and extra.get("wf_receipt_id"):
            return True
        body = text or ""
        has_host = "rig96gb" in body.lower()
        has_wf_receipt = bool(re.search(r"\bwf\s+(?:call|runs|tasks|status|receipt)\b", body))
        return bool(has_host and has_wf_receipt)

    # ------------------------------------------------------------------
    # Subprocess Wrapper around ~/.rig/bin/jake-owen
    # ------------------------------------------------------------------
    def _run_cli(self, args: List[str], timeout: float = 10.0) -> Dict[str, Any]:
        if not self.cli_path.is_file():
            return {
                "ok": False,
                "returncode": 127,
                "stdout": "",
                "stderr": f"CLI missing at {self.cli_path}",
            }
        try:
            proc = subprocess.run(
                [str(self.cli_path), *args],
                capture_output=True,
                text=True,
                timeout=timeout,
                check=False,
            )
            return {
                "ok": proc.returncode == 0,
                "returncode": proc.returncode,
                "stdout": proc.stdout,
                "stderr": proc.stderr,
            }
        except subprocess.TimeoutExpired:
            return {
                "ok": False,
                "returncode": 124,
                "stdout": "",
                "stderr": f"jake-owen {' '.join(args[:1])} timed out after {timeout}s",
            }
        except Exception as exc:
            return {
                "ok": False,
                "returncode": 2,
                "stdout": "",
                "stderr": str(exc),
            }

    # ------------------------------------------------------------------
    # Read-Only Bridge Inspection & Telemetry Sync
    # ------------------------------------------------------------------
    def status(self, timeout: float = 8.0) -> Dict[str, Any]:
        """Run `jake-owen status` and validate token hygiene + identity contract."""
        token_info = self.check_token_hygiene()
        res = self._run_cli(["status"], timeout=timeout)
        fields: Dict[str, str] = {}
        for line in res["stdout"].splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                fields[k.strip().lower()] = v.strip()

        identity = self.verify_identity_contract(
            reported_owen_id=fields.get("owen identity"),
            reported_chat_id=fields.get("chat"),
        )
        checkpoint_seq = 0
        if fields.get("checkpoint", "").isdigit():
            checkpoint_seq = int(fields["checkpoint"])
        elif self.checkpoint_path.is_file():
            try:
                raw_cp = self.checkpoint_path.read_text(encoding="utf-8").strip()
                if raw_cp.isdigit():
                    checkpoint_seq = int(raw_cp)
            except OSError:
                pass

        endpoint = fields.get("endpoint", "")
        chat_check = fields.get("chat check", "")
        autark_live = (
            bool(endpoint)
            and "not running" not in endpoint.lower()
            and not chat_check.upper().startswith("FAILED")
        )
        return {
            "ok": bool(res["ok"] and token_info["ok"] and identity["ok"]),
            "returncode": res["returncode"],
            "endpoint": endpoint or "unknown",
            "autark_rpc_live": autark_live,
            "checkpoint_seq": checkpoint_seq,
            "chat_check": chat_check or "ok",
            "fields": fields,
            "token_hygiene": token_info,
            "identity": identity,
            "stderr": res["stderr"].strip(),
        }

    def inbox(self, limit: int = 20, timeout: float = 10.0) -> Dict[str, Any]:
        """Read last N messages via `jake-owen inbox` (read-only)."""
        res = self._run_cli(["inbox", str(max(1, min(100, int(limit))))], timeout=timeout)
        messages: List[Dict[str, Any]] = []
        if res["ok"]:
            for line in res["stdout"].splitlines():
                parts = line.split("\t", 2)
                if len(parts) == 3 and parts[0].strip().isdigit():
                    seq = int(parts[0].strip())
                    author = parts[1].strip()
                    body = parts[2].strip()
                    messages.append({"seq": seq, "author": author, "body": body})
        return {
            "ok": res["ok"],
            "returncode": res["returncode"],
            "messages": messages,
            "stderr": res["stderr"].strip(),
        }

    def asks(self, limit: int = 30, timeout: float = 10.0) -> Dict[str, Any]:
        """Read un-checkpointed asks for Jake via `jake-owen asks` (NEVER --claim by default)."""
        res = self._run_cli(["asks", str(max(1, min(100, int(limit))))], timeout=timeout)
        items: List[Dict[str, Any]] = []
        if res["ok"]:
            for line in res["stdout"].splitlines():
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                try:
                    items.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
        return {
            "ok": res["ok"],
            "returncode": res["returncode"],
            "asks": items,
            "stderr": res["stderr"].strip(),
        }

    def log_receipt(self, note: str, dry_run: bool = True, timeout: float = 5.0) -> Dict[str, Any]:
        """Log a bridge receipt (dry-run by default so build/tests stay inside WRITE_SCOPE)."""
        if dry_run:
            return {"ok": True, "dry_run": True, "note": note}
        res = self._run_cli(["log", note], timeout=timeout)
        return {"ok": res["ok"], "dry_run": False, "stdout": res["stdout"].strip(), "stderr": res["stderr"].strip()}

    def sync_telemetry(self, limit: int = 20) -> Dict[str, Any]:
        """Sync bridge status, asks, and Owen inbox rows into owen_to_jake_telemetry."""
        st = self.status()
        synced_rows: List[Dict[str, Any]] = []

        if st.get("autark_rpc_live"):
            asks_res = self.asks(limit=limit)
            for ask in asks_res.get("asks", []):
                seq = ask.get("seq")
                body = str(ask.get("body") or "")
                task_match = re.search(r"\btask[_-]?id[:=\s]+([A-Za-z0-9._-]+)", body, flags=re.IGNORECASE)
                task_id = task_match.group(1) if task_match else None
                verified = self.has_rig96gb_wf_proof(body, ask)
                rec = self.state.record_owen_telemetry(
                    source_seq=int(seq) if seq is not None else None,
                    task_id=task_id,
                    status="ask_pending",
                    payload={
                        "author": ask.get("author"),
                        "flag": ask.get("flag"),
                        "at": ask.get("at"),
                        "body": body,
                        "rig96gb_verification_rule": RIG96GB_VERIFICATION_RULE,
                    },
                    verified_on_rig96gb=verified,
                )
                synced_rows.append(rec)

            inbox_res = self.inbox(limit=limit)
            for msg in inbox_res.get("messages", []):
                author = str(msg.get("author") or "")
                if author == "jake":
                    continue
                seq = int(msg["seq"])
                if any(r.get("source_seq") == seq for r in synced_rows):
                    continue
                body = str(msg.get("body") or "")
                task_match = re.search(r"\btask[_-]?id[:=\s]+([A-Za-z0-9._-]+)", body, flags=re.IGNORECASE)
                task_id = task_match.group(1) if task_match else None
                verified = self.has_rig96gb_wf_proof(body)
                rec = self.state.record_owen_telemetry(
                    source_seq=seq,
                    task_id=task_id,
                    status="inbox_message",
                    payload={
                        "author": author,
                        "body": body,
                        "rig96gb_verification_rule": RIG96GB_VERIFICATION_RULE,
                    },
                    verified_on_rig96gb=verified,
                )
                synced_rows.append(rec)

        self.state.append_event(
            "owen_bridge.synced",
            {
                "bridge_ok": st["ok"],
                "autark_rpc_live": st["autark_rpc_live"],
                "checkpoint_seq": st["checkpoint_seq"],
                "synced_count": len(synced_rows),
            },
            actor="OwenBridge",
        )
        return {
            "ok": st["ok"],
            "autark_rpc_live": st["autark_rpc_live"],
            "checkpoint_seq": st["checkpoint_seq"],
            "synced_count": len(synced_rows),
            "synced_telemetry": synced_rows,
            "status": st,
        }

    def sync_status(self) -> Dict[str, Any]:
        """Alias used by daemon watchdog cycle."""
        return self.sync_telemetry(limit=20)

    # ------------------------------------------------------------------
    # Structured Handoff Contracts & Gate-D Safe Outbound Staging
    # ------------------------------------------------------------------
    @staticmethod
    def compute_approval_token(task_id: str, message: str) -> str:
        """Compute exact-text Gate-D SHA-256 approval hash for an outbound Owen message."""
        canonical = f"GATE-D|{OWEN_CHAT_ID}|{OWEN_AGENT_ID}|{task_id.strip()}|{message.strip()}"
        return sha256_hex(canonical)

    def validate_contract(
        self,
        contract_type: str,
        task_id: str,
        summary: str,
        details: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Validate a Jake -> Owen handoff contract against the 5-stage schema."""
        ctype = (contract_type or "").strip()
        if ctype not in VALID_CONTRACT_TYPES:
            raise ValueError(f"contract_type must be one of {VALID_CONTRACT_TYPES}, got {ctype!r}")
        tid = (task_id or "").strip()
        if not tid:
            raise ValueError("task_id must be non-empty")
        clean_summary = (summary or "").strip()
        if not clean_summary:
            raise ValueError("summary must be non-empty")

        extra = dict(details or {})
        contract = {
            "schema_version": "1.0",
            "contract_type": ctype,
            "task_id": tid,
            "chat_id": OWEN_CHAT_ID,
            "source_agent": JAKE_EXTERNAL_ID,
            "target_agent": OWEN_AGENT_ID,
            "summary": clean_summary,
            "rig96gb_verify_cmd": extra.pop(
                "rig96gb_verify_cmd",
                "wf runs list --agent ag_1m73yrcknax6r8frz",
            ),
            "rig96gb_verification_rule": RIG96GB_VERIFICATION_RULE,
            "gate_d_hold": True,
            "details": extra,
            "created_at": utc_now_iso(),
        }
        contract["contract_sha256"] = sha256_hex(canonical_json(contract))
        return contract

    def enqueue_contract(
        self,
        task_id: str,
        contract_type: str,
        summary: str,
        details: Optional[Dict[str, Any]] = None,
        priority: int = 5,
    ) -> Dict[str, Any]:
        """Validate and stage a Jake -> Owen contract in jake_to_owen_queue."""
        contract = self.validate_contract(
            contract_type=contract_type,
            task_id=task_id,
            summary=summary,
            details=details,
        )
        approval_token = self.compute_approval_token(task_id, summary)
        contract["expected_approval_token"] = approval_token
        queued = self.state.enqueue_jake_to_owen(
            task_id=contract["task_id"],
            contract_type=contract["contract_type"],
            payload=contract,
            status="staged",
            priority=priority,
        )
        return {
            "queued": queued,
            "gate_d": "STAGED_DRAFT_ONLY",
            "approval_token": approval_token,
            "approval_sha12": approval_token[:12],
        }

    def stage_outbound_to_owen(
        self,
        task_id: str,
        message: str,
        contract_type: str = "Delegation",
        priority: int = 5,
        approved_send: bool = False,
        approved_token: Optional[str] = None,
        allow_live_rpc: bool = False,
    ) -> Dict[str, Any]:
        """Stage outbound message in jake_to_owen_queue with strict Gate-D enforcement.

        - ALWAYS stages as a draft in SQLite `jake_to_owen_queue` first.
        - NEVER invokes `jake-owen send` unless `approved_send=True`, `approved_token`
          matches `compute_approval_token(task_id, message)` in constant time,
          `allow_live_rpc=True`, and `JAKEBRAIN_BLOCK_OUTWARD` is not set.
        """
        expected_token = self.compute_approval_token(task_id, message)
        staged = self.enqueue_contract(
            task_id=task_id,
            contract_type=contract_type,
            summary=message,
            details={"outbound_message": message},
            priority=priority,
        )
        queue_id = int(staged["queued"]["id"])

        if not approved_send:
            return {
                "ok": True,
                "sent": False,
                "status": "staged",
                "gate_d": "HELD_FOR_EXACT_TEXT_APPROVAL",
                "queue_id": queue_id,
                "task_id": task_id,
                "approval_token": expected_token,
                "approval_sha12": expected_token[:12],
            }

        supplied = (approved_token or "").strip()
        if not supplied or not hmac.compare_digest(supplied, expected_token):
            self.state.append_event(
                "owen_bridge.gate_d_blocked",
                {"queue_id": queue_id, "task_id": task_id, "reason": "invalid_or_missing_approval_token"},
                actor="OwenBridge",
            )
            raise GateDBlockError(
                f"Gate-D blocked live send for task {task_id!r}: exact-text approval token missing or mismatched "
                f"(expected sha12={expected_token[:12]}). Draft remains staged at queue_id={queue_id}."
            )

        if os.environ.get("JAKEBRAIN_BLOCK_OUTWARD", "0") == "1" or not allow_live_rpc:
            self.state.update_jake_to_owen_status(queue_id, status="approved_dry_run")
            return {
                "ok": True,
                "sent": False,
                "status": "approved_dry_run",
                "gate_d": "APPROVED_TOKEN_VERIFIED_DRY_RUN",
                "queue_id": queue_id,
                "task_id": task_id,
                "approval_sha12": expected_token[:12],
            }

        res = self._run_cli(["send", message], timeout=12.0)
        if res["ok"]:
            self.state.update_jake_to_owen_status(queue_id, status="sent", increment_attempts=True)
            self.state.append_event(
                "owen_bridge.sent",
                {"queue_id": queue_id, "task_id": task_id, "stdout": res["stdout"].strip()},
                actor="OwenBridge",
            )
            return {
                "ok": True,
                "sent": True,
                "status": "sent",
                "gate_d": "APPROVED_AND_DISPATCHED",
                "queue_id": queue_id,
                "task_id": task_id,
                "cli_output": res["stdout"].strip(),
            }

        self.state.update_jake_to_owen_status(queue_id, status="send_failed", increment_attempts=True)
        return {
            "ok": False,
            "sent": False,
            "status": "send_failed",
            "queue_id": queue_id,
            "task_id": task_id,
            "error": (res["stderr"] or res["stdout"]).strip(),
        }
