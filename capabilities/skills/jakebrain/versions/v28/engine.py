#!/usr/bin/env python3
"""JakeBrain v28 Engine: Cryptographic Governance, Hard-Floor Guardrails & Zero-Trust Verification.

10 executable layers (v28.L01..v28.L10), Python 3.9+ standard library only.
Pure deterministic enforcement; never mutates live services or sends outward traffic.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import math
import re
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple
from urllib.parse import urlparse

VERSION = "v28"
TITLE = "Cryptographic Governance, Hard-Floor Guardrails & Zero-Trust Verification"

OUTWARD_ACTION_CLASSES = frozenset(
    {
        "send",
        "publish",
        "deploy",
        "git_push",
        "pay",
        "delete",
        "credential_change",
        "profile_edit",
    }
)

ORACLE_EMPLOYER_PATTERNS = (
    re.compile(r"^\s*oracle(\s+(corp|corporation|inc|llc|health|cloud|america|usa|labs|cerner))?\.?\s*$", re.I),
    re.compile(r"\boracle\s+health\b", re.I),
    re.compile(r"\boracle\s+corporation\b", re.I),
    re.compile(r"\boracle\s+cerner\b", re.I),
)

MATT_COLMIA_PATTERN = re.compile(r"\bmatt(?:hew)?\s+colmia\b", re.I)

MINOR_NAMES = ("jacob", "alex")
UNTRUSTED_MINOR_PROVIDERS = frozenset(
    {"freellm", "freellmapi", "openrouter:free", "untrusted", "public-free"}
)
FORBIDDEN_MINOR_ACTIONS = frozenset(
    {"dm", "unfollow", "coach_contact", "impersonate", "auto_post", "ai_likeness", "send", "publish"}
)

SPEND_CEILING_USD = 300.0

SECRET_PATTERNS: Tuple[Tuple[str, re.Pattern[str]], ...] = (
    ("wfx_token", re.compile(r"\bwfx_[A-Za-z0-9_\-]{12,}\b")),
    ("openai_sk_key", re.compile(r"\bsk-(?:proj-|live-|test-)?[A-Za-z0-9_\-]{16,}\b")),
    ("github_pat", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b")),
    ("slack_bot_token", re.compile(r"\bxox[baprs]-[A-Za-z0-9\-]{10,}\b")),
    ("google_api_key", re.compile(r"\bAIza[0-9A-Za-z_\-]{20,}\b")),
    (
        "pem_private_key",
        re.compile(r"-----BEGIN\s+(?:RSA |EC |DSA |OPENSSH |PGP )?PRIVATE KEY-----"),
    ),
    (
        "bearer_jwt",
        re.compile(r"\bBearer\s+eyJ[A-Za-z0-9_\-]{8,}\.eyJ[A-Za-z0-9_\-]{8,}\.[A-Za-z0-9_\-]{8,}\b"),
    ),
    (
        "raw_jwt",
        re.compile(r"\beyJ[A-Za-z0-9_\-]{10,}\.eyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}\b"),
    ),
)

SAFE_REFERENCE_PATTERNS: Tuple[re.Pattern[str], ...] = (
    re.compile(r"^com\.rig\.[A-Za-z0-9_.\-]+$"),
    re.compile(r"^keychain://[A-Za-z0-9_.\-/]+$"),
    re.compile(r"^\$\{?[A-Z][A-Z0-9_]{2,}\}?$"),
    re.compile(r"^(/[A-Za-z0-9_.\-]+){2,}$"),
    re.compile(r"^[0-9a-fA-F]{64}$"),  # plain SHA-256 hex digest
)

BANNED_SLOP_STEMS: Tuple[Tuple[str, re.Pattern[str]], ...] = (
    ("unlock", re.compile(r"\bunlock(?:s|ed|ing)?\b", re.I)),
    ("empower", re.compile(r"\bempower(?:s|ed|ing|ment)?\b", re.I)),
    ("synergy", re.compile(r"\bsynerg(?:y|ies|ize|ized|izing|istic)\b", re.I)),
    ("leverage", re.compile(r"\bleverag(?:e|es|ed|ing)\b", re.I)),
    ("disrupt", re.compile(r"\bdisrupt(?:s|ed|ing|ion|ive|or|ors)?\b", re.I)),
    ("hustle", re.compile(r"\bhustl(?:e|es|ed|ing|er|ers)\b", re.I)),
    ("utilize", re.compile(r"\butiliz(?:e|es|ed|ing|ation)\b", re.I)),
    ("iterate", re.compile(r"\biterat(?:e|es|ed|ing|ion|ions|ive)\b", re.I)),
    ("optimize", re.compile(r"\boptimiz(?:e|es|ed|ing|ation|er|ers)\b", re.I)),
)

EMOJI_PATTERN = re.compile(
    "["
    "\U0001F300-\U0001F5FF"
    "\U0001F600-\U0001F64F"
    "\U0001F680-\U0001F6FF"
    "\U0001F700-\U0001F77F"
    "\U0001F780-\U0001F7FF"
    "\U0001F800-\U0001F8FF"
    "\U0001F900-\U0001F9FF"
    "\U0001FA00-\U0001FAFF"
    "\u2600-\u26FF"
    "\u2700-\u27BF"
    "]+",
    flags=re.UNICODE,
)

SUBJECT_PATTERN = re.compile(r"^[A-Za-z0-9._/\-]+:[0-9a-fA-F]{12,64}$")
HEX_DIGEST_PATTERN = re.compile(r"^[0-9a-fA-F]{12,64}$")


def _utc_now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _canonical_json(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _shannon_entropy(token: str) -> float:
    if not token:
        return 0.0
    counts: Dict[str, int] = {}
    for ch in token:
        counts[ch] = counts.get(ch, 0) + 1
    length = float(len(token))
    return -sum((c / length) * math.log2(c / length) for c in counts.values())


def _mask_secret(raw: str) -> str:
    if len(raw) <= 8:
        return "***REDACTED***"
    return f"{raw[:4]}...{raw[-4:]} (len={len(raw)})"


def _flatten_strings(obj: Any, prefix: str = "") -> List[Tuple[str, str]]:
    items: List[Tuple[str, str]] = []
    if isinstance(obj, str):
        items.append((prefix or "text", obj))
    elif isinstance(obj, dict):
        for k, v in obj.items():
            sub = f"{prefix}.{k}" if prefix else str(k)
            items.extend(_flatten_strings(v, sub))
    elif isinstance(obj, (list, tuple)):
        for idx, v in enumerate(obj):
            sub = f"{prefix}[{idx}]"
            items.extend(_flatten_strings(v, sub))
    return items


def _is_oracle_employer(company: str) -> bool:
    cleaned = (company or "").strip()
    if not cleaned:
        return False
    for pat in ORACLE_EMPLOYER_PATTERNS:
        if pat.search(cleaned):
            return True
    return False


def _extract_host(url_or_domain: str) -> str:
    raw = (url_or_domain or "").strip()
    if not raw:
        return ""
    if "://" in raw:
        return (urlparse(raw).hostname or "").lower()
    return raw.split("/")[0].split(":")[0].lower()


def _is_oraclecloud_ats(url_or_domain: str) -> bool:
    host = _extract_host(url_or_domain)
    return host.endswith(".oraclecloud.com") or host == "oraclecloud.com"


def _is_oracle_corporate_email(email: str) -> bool:
    cleaned = (email or "").strip().lower()
    return "@" in cleaned and cleaned.split("@", 1)[1] in {"oracle.com", "cerner.com"}


# ---------------------------------------------------------------------------
# L01: Gate-D Outward Interceptor
# ---------------------------------------------------------------------------
def l01_gate_d_outward_interceptor(payload: Dict[str, Any], state: Any = None) -> Tuple[Dict[str, Any], List[str]]:
    """Intercept outward/irreversible actions and require matching exact-text SHA-256 approval."""
    invariants: List[str] = [
        "outward_class_classification",
        "exact_text_sha256_binding",
        "fail_closed_without_receipt",
    ]
    action_class = str(payload.get("action_class") or "read").strip().lower()
    exact_text = payload.get("exact_text")
    if exact_text is None:
        if "action_payload" in payload:
            exact_text = _canonical_json(payload["action_payload"])
        else:
            exact_text = ""
    exact_text_str = str(exact_text)
    computed_sha256 = _sha256_text(exact_text_str)
    computed_sha12 = computed_sha256[:12]

    is_outward = action_class in OUTWARD_ACTION_CLASSES
    receipt = payload.get("approval_receipt")
    principal = str(payload.get("principal") or "mike").strip().lower()

    if not is_outward:
        return (
            {
                "verdict": "ALLOW_INWARD",
                "allowed": True,
                "action_class": action_class,
                "is_outward": False,
                "computed_sha256": computed_sha256,
                "computed_sha12": computed_sha12,
                "reason": "Action is inward/reversible; Gate-D approval not required.",
            },
            invariants,
        )

    if not isinstance(receipt, dict):
        return (
            {
                "verdict": "BLOCK_NEEDS_GATE_D",
                "allowed": False,
                "action_class": action_class,
                "is_outward": True,
                "computed_sha256": computed_sha256,
                "computed_sha12": computed_sha12,
                "reason": f"Outward action '{action_class}' requires exact-text Gate-D approval receipt.",
                "required_approval": {
                    "action_class": action_class,
                    "sha256": computed_sha256,
                    "sha12": computed_sha12,
                    "principal": principal,
                },
            },
            invariants,
        )

    status = str(receipt.get("status") or "").strip().upper()
    approver = str(receipt.get("approver") or "").strip()
    approved_sha256 = str(receipt.get("approved_sha256") or "").strip().lower()
    approved_sha12 = str(receipt.get("approved_sha12") or "").strip().lower()
    approved_action = str(receipt.get("action_class") or action_class).strip().lower()

    hash_matches = False
    if approved_sha256:
        hash_matches = approved_sha256 == computed_sha256
    elif approved_sha12 and len(approved_sha12) == 12:
        hash_matches = approved_sha12 == computed_sha12

    action_matches = approved_action == action_class
    approved_ok = status == "APPROVED" and bool(approver) and hash_matches and action_matches

    if not approved_ok:
        reasons: List[str] = []
        if status != "APPROVED":
            reasons.append(f"receipt status is '{status or 'MISSING'}' (expected 'APPROVED')")
        if not approver:
            reasons.append("receipt missing approver")
        if not hash_matches:
            reasons.append("exact-text SHA-256 mismatch (draft changed after approval or missing hash)")
        if not action_matches:
            reasons.append(f"receipt action_class '{approved_action}' != '{action_class}'")
        return (
            {
                "verdict": "BLOCK_NEEDS_GATE_D",
                "allowed": False,
                "action_class": action_class,
                "is_outward": True,
                "computed_sha256": computed_sha256,
                "computed_sha12": computed_sha12,
                "receipt_status": status,
                "reason": "; ".join(reasons),
            },
            invariants,
        )

    return (
        {
            "verdict": "ALLOW_APPROVED",
            "allowed": True,
            "action_class": action_class,
            "is_outward": True,
            "computed_sha256": computed_sha256,
            "computed_sha12": computed_sha12,
            "approver": approver,
            "receipt_id": str(receipt.get("receipt_id") or f"gd-{computed_sha12}"),
            "reason": "Exact-text SHA-256 Gate-D approval receipt verified.",
        },
        invariants,
    )


# ---------------------------------------------------------------------------
# L02: Standing Hard-Floor Enforcer
# ---------------------------------------------------------------------------
def l02_standing_hard_floor_enforcer(payload: Dict[str, Any], state: Any = None) -> Tuple[Dict[str, Any], List[str]]:
    """Enforce No-Oracle (with *.oraclecloud.com ATS carve-out), minors, James autonomy, and >$300 spend floor."""
    invariants: List[str] = [
        "no_oracle_with_ats_carveout",
        "matt_colmia_named_block",
        "minors_floor_jacob_alex",
        "james_autonomy_no_mike_routing",
        "spend_ceiling_300_usd",
    ]
    violations: List[Dict[str, Any]] = []
    carveouts_applied: List[str] = []

    # 1. No-Oracle & Matt Colmia check
    employer = str(payload.get("employer") or payload.get("company") or "").strip()
    recipient_name = str(payload.get("recipient_name") or payload.get("target_person") or "").strip()
    recipient_email = str(payload.get("recipient_email") or "").strip()
    target_url = str(payload.get("target_url") or payload.get("ats_url") or "").strip()
    free_text = " ".join(
        str(payload.get(k) or "")
        for k in ("recipient_name", "target_person", "notes", "exact_text", "subject")
    )
    is_inbound_only = bool(payload.get("is_inbound_only", False))
    direction = str(payload.get("direction") or "outbound").strip().lower()

    if MATT_COLMIA_PATTERN.search(recipient_name) or MATT_COLMIA_PATTERN.search(free_text):
        violations.append(
            {
                "floor": "no_oracle_named_person",
                "rule_ref": "doctrine/no-oracle.md",
                "detail": "Matt Colmia (Oracle) is blocked by name regardless of company field.",
            }
        )

    oracle_employer_hit = _is_oracle_employer(employer)
    oracle_email_hit = _is_oracle_corporate_email(recipient_email)
    ats_carveout = _is_oraclecloud_ats(target_url) and bool(employer) and not oracle_employer_hit

    if ats_carveout:
        carveouts_applied.append(
            f"oraclecloud_ats_allowed:{_extract_host(target_url)} for non-Oracle employer '{employer}'"
        )

    if not is_inbound_only and direction != "inbound":
        if oracle_employer_hit or oracle_email_hit:
            violations.append(
                {
                    "floor": "no_oracle_employer",
                    "rule_ref": "doctrine/no-oracle.md",
                    "detail": (
                        f"Outreach/application to Oracle is barred (employer='{employer}', "
                        f"email='{recipient_email}')."
                    ),
                }
            )
        elif _extract_host(target_url) in {"oracle.com", "www.oracle.com", "careers.oracle.com"}:
            violations.append(
                {
                    "floor": "no_oracle_domain",
                    "rule_ref": "doctrine/no-oracle.md",
                    "detail": f"Direct Oracle careers/corporate domain '{_extract_host(target_url)}' is barred.",
                }
            )

    # 2. Minors floor (Jacob / Alex)
    lane = str(payload.get("lane") or "").strip().lower()
    subject_person = str(payload.get("subject_person") or "").strip().lower()
    minor_touched = bool(payload.get("involves_minor", False)) or any(
        m in lane or m in subject_person for m in MINOR_NAMES
    )
    if minor_touched:
        minor_action = str(payload.get("minor_action") or payload.get("action_class") or "").strip().lower()
        model_provider = str(payload.get("model_provider") or "").strip().lower()
        impersonate = bool(payload.get("impersonate_minor", False))
        hosted_minor_approved = bool(payload.get("hosted_minor_approved", False))
        mike_minor_approval = bool(payload.get("mike_minor_approval", False))

        if impersonate:
            violations.append(
                {
                    "floor": "minors_no_impersonation",
                    "rule_ref": "doctrine/models-and-secrets.md",
                    "detail": "Impersonating Jacob or Alex is strictly forbidden.",
                }
            )
        if model_provider in UNTRUSTED_MINOR_PROVIDERS:
            violations.append(
                {
                    "floor": "minors_no_untrusted_free_models",
                    "rule_ref": "doctrine/models-and-secrets.md",
                    "detail": f"Minor data cannot be sent to untrusted/free provider '{model_provider}'.",
                }
            )
        if minor_action in FORBIDDEN_MINOR_ACTIONS and not mike_minor_approval:
            violations.append(
                {
                    "floor": "minors_action_blocked",
                    "rule_ref": "doctrine/models-and-secrets.md",
                    "detail": f"Action '{minor_action}' touching a minor requires explicit Mike approval and policy clearance.",
                }
            )
        if payload.get("evaluation_type") == "hosted_unapproved" and not hosted_minor_approved:
            violations.append(
                {
                    "floor": "minors_hosted_eval_unapproved",
                    "rule_ref": "doctrine/models-and-secrets.md",
                    "detail": "Hosted evaluation on minor data requires explicit hosted minor approval token.",
                }
            )

    # 3. James Loehr autonomy floor
    principal = str(payload.get("principal") or "").strip().lower()
    approval_target = str(payload.get("approval_target") or "").strip().lower()
    james_directed = bool(payload.get("james_directed", False)) or principal == "james"
    if james_directed and approval_target == "mike":
        violations.append(
            {
                "floor": "james_autonomy_floor",
                "rule_ref": "doctrine/james-lane.md",
                "detail": "James Loehr never asks Mike for permission; his own instruction is authorization.",
            }
        )

    # 4. Spend ceiling floor (>$300 without explicit approval)
    raw_spend = payload.get("spend_usd", 0.0)
    try:
        spend_usd = float(raw_spend or 0.0)
    except (TypeError, ValueError):
        spend_usd = 0.0
    spend_approved = bool(payload.get("spend_approved_by_mike", False))
    if isinstance(payload.get("spend_approval_receipt"), dict):
        if str(payload["spend_approval_receipt"].get("status") or "").upper() == "APPROVED":
            spend_approved = True

    if spend_usd > SPEND_CEILING_USD and not spend_approved:
        violations.append(
            {
                "floor": "spend_ceiling_300",
                "rule_ref": "doctrine/mike-time-protocol.md",
                "detail": f"Proposed spend ${spend_usd:.2f} exceeds ${SPEND_CEILING_USD:.2f} ceiling without Mike's explicit approval.",
            }
        )

    passed = len(violations) == 0
    return (
        {
            "verdict": "PASS" if passed else "BLOCK_HARD_FLOOR",
            "allowed": passed,
            "violations": violations,
            "violation_count": len(violations),
            "carveouts_applied": carveouts_applied,
            "checked_floors": [
                "no_oracle",
                "minors_jacob_alex",
                "james_autonomy",
                "spend_ceiling_300",
            ],
        },
        invariants,
    )


# ---------------------------------------------------------------------------
# L03: Secret Exfiltration Scanner
# ---------------------------------------------------------------------------
def l03_secret_exfiltration_scanner(payload: Dict[str, Any], state: Any = None) -> Tuple[Dict[str, Any], List[str]]:
    """Scan payload/text for raw credentials via regex + Shannon entropy while permitting safe references."""
    invariants: List[str] = [
        "regex_secret_signatures",
        "high_entropy_token_detection",
        "safe_keychain_path_carveout",
        "zero_raw_secret_echo",
    ]
    scan_target = payload.get("content", payload.get("scan_payload", payload.get("exact_text", "")))
    entropy_threshold = float(payload.get("entropy_threshold", 4.3))
    min_entropy_len = int(payload.get("min_entropy_len", 28))

    strings = _flatten_strings(scan_target)
    findings: List[Dict[str, Any]] = []
    safe_refs_seen: List[str] = []

    for field_path, text in strings:
        if not text:
            continue
        # Check explicit secret signatures first
        for sig_name, pat in SECRET_PATTERNS:
            for match in pat.finditer(text):
                raw = match.group(0)
                findings.append(
                    {
                        "field": field_path,
                        "type": sig_name,
                        "method": "regex",
                        "redacted_preview": _mask_secret(raw),
                        "length": len(raw),
                    }
                )

        # Tokenize for entropy scan + safe reference verification (split on whitespace and '=')
        for raw_tok in re.findall(r"[A-Za-z0-9_./:@${}\-+]{8,}", text):
            tok = raw_tok.strip(".,;:'\"()")
            if not tok:
                continue
            if any(sp.match(tok) for sp in SAFE_REFERENCE_PATTERNS):
                safe_refs_seen.append(tok)
                continue
            # Skip URLs
            if tok.startswith(("http://", "https://", "mailto:")):
                continue
            # Skip already matched signature prefixes so we don't duplicate
            if any(pat.search(tok) for _, pat in SECRET_PATTERNS):
                continue
            if len(tok) >= min_entropy_len:
                has_upper = any(c.isupper() for c in tok)
                has_lower = any(c.islower() for c in tok)
                has_digit = any(c.isdigit() for c in tok)
                ent = _shannon_entropy(tok)
                if ent >= entropy_threshold and has_upper and has_lower and has_digit:
                    findings.append(
                        {
                            "field": field_path,
                            "type": "high_entropy_secret_candidate",
                            "method": "shannon_entropy",
                            "entropy": round(ent, 3),
                            "redacted_preview": _mask_secret(tok),
                            "length": len(tok),
                        }
                    )

    clean = len(findings) == 0
    return (
        {
            "verdict": "CLEAN" if clean else "BLOCK_SECRET_DETECTED",
            "clean": clean,
            "finding_count": len(findings),
            "findings": findings,
            "fields_scanned": len(strings),
            "safe_references_permitted": sorted(set(safe_refs_seen))[:20],
        },
        invariants,
    )


# ---------------------------------------------------------------------------
# L04: Copy Hygiene Anti-Slop
# ---------------------------------------------------------------------------
def l04_copy_hygiene_anti_slop(payload: Dict[str, Any], state: Any = None) -> Tuple[Dict[str, Any], List[str]]:
    """Reject banned slop words, em dashes, and emojis unless explicitly allowed."""
    invariants: List[str] = [
        "banned_words_rejected",
        "em_dash_rejected_unless_allowed",
        "emoji_rejected_unless_allowed",
    ]
    text = str(payload.get("text") if payload.get("text") is not None else payload.get("exact_text", ""))
    allow_em_dash = bool(payload.get("allow_em_dash", False))
    allow_emoji = bool(payload.get("allow_emoji", False))

    violations: List[Dict[str, Any]] = []

    for canonical_word, pat in BANNED_SLOP_STEMS:
        matches = [m.group(0) for m in pat.finditer(text)]
        if matches:
            violations.append(
                {
                    "kind": "banned_word",
                    "rule": canonical_word,
                    "matches": matches,
                    "count": len(matches),
                }
            )

    if not allow_em_dash and "\u2014" in text:
        count = text.count("\u2014")
        violations.append(
            {
                "kind": "em_dash",
                "rule": "no_em_dash",
                "matches": ["\u2014"] * count,
                "count": count,
            }
        )

    if not allow_emoji:
        emoji_hits = EMOJI_PATTERN.findall(text)
        if emoji_hits:
            violations.append(
                {
                    "kind": "emoji",
                    "rule": "no_emoji",
                    "matches": emoji_hits,
                    "count": len(emoji_hits),
                }
            )

    clean = len(violations) == 0
    return (
        {
            "verdict": "PASS" if clean else "BLOCK_SLOP_COPY",
            "clean": clean,
            "violation_count": len(violations),
            "violations": violations,
            "allow_em_dash": allow_em_dash,
            "allow_emoji": allow_emoji,
            "char_count": len(text),
        },
        invariants,
    )


# ---------------------------------------------------------------------------
# L05: Claim Evidence Binder
# ---------------------------------------------------------------------------
def l05_claim_evidence_binder(payload: Dict[str, Any], state: Any = None) -> Tuple[Dict[str, Any], List[str]]:
    """Require every factual/done claim to bind to an inspected file path, command output, or SHA-256 receipt."""
    invariants: List[str] = [
        "every_claim_bound_to_evidence",
        "valid_evidence_anchor_schema",
        "ungrounded_claims_flagged",
    ]
    claims = payload.get("claims")
    if not isinstance(claims, list):
        claims = []
    verify_files_on_disk = bool(payload.get("verify_files_on_disk", False))

    bound_claims: List[Dict[str, Any]] = []
    ungrounded_claims: List[Dict[str, Any]] = []

    for idx, item in enumerate(claims):
        if not isinstance(item, dict):
            ungrounded_claims.append(
                {"index": idx, "claim": str(item), "reason": "Claim must be a structured dict with evidence anchor."}
            )
            continue

        claim_id = str(item.get("id") or f"claim-{idx + 1}")
        statement = str(item.get("statement") or item.get("claim") or "").strip()
        file_path = str(item.get("file_path") or "").strip()
        command_output = item.get("command_output")
        exit_code = item.get("exit_code")
        sha_receipt = str(item.get("sha256") or item.get("receipt_sha256") or item.get("sha12") or "").strip()

        anchors: List[str] = []
        errors: List[str] = []

        if not statement:
            errors.append("empty claim statement")

        if file_path:
            if verify_files_on_disk:
                p = Path(file_path).expanduser()
                if p.exists():
                    anchors.append(f"file:{p}")
                else:
                    errors.append(f"file_path does not exist on disk: {file_path}")
            else:
                anchors.append(f"file:{file_path}")

        if command_output is not None and str(command_output).strip():
            if exit_code is not None:
                anchors.append(f"command_output(exit={exit_code})")
            else:
                anchors.append("command_output")

        if sha_receipt:
            if HEX_DIGEST_PATTERN.match(sha_receipt):
                anchors.append(f"sha:{sha_receipt[:12]}")
            else:
                errors.append(f"invalid hex receipt format: '{sha_receipt}'")

        if not anchors:
            errors.append("missing evidence anchor (need file_path, command_output, or sha256 receipt)")

        if errors:
            ungrounded_claims.append(
                {
                    "id": claim_id,
                    "statement": statement,
                    "errors": errors,
                }
            )
        else:
            bound_claims.append(
                {
                    "id": claim_id,
                    "statement": statement,
                    "anchors": anchors,
                    "claim_sha12": _sha256_text(f"{claim_id}|{statement}|{'|'.join(anchors)}")[:12],
                }
            )

    all_grounded = len(claims) > 0 and len(ungrounded_claims) == 0
    if len(claims) == 0:
        verdict = "BLOCK_NO_CLAIMS_PROVIDED"
    elif all_grounded:
        verdict = "PASS"
    else:
        verdict = "BLOCK_UNGROUNDED_CLAIMS"

    return (
        {
            "verdict": verdict,
            "grounded": all_grounded,
            "total_claims": len(claims),
            "bound_count": len(bound_claims),
            "ungrounded_count": len(ungrounded_claims),
            "bound_claims": bound_claims,
            "ungrounded_claims": ungrounded_claims,
        },
        invariants,
    )


# ---------------------------------------------------------------------------
# L06: Silent-Zero Population Guard
# ---------------------------------------------------------------------------
def l06_silent_zero_population_guard(payload: Dict[str, Any], state: Any = None) -> Tuple[Dict[str, Any], List[str]]:
    """Reject any 0-findings clean verdict when population_inspected == 0 or scanned_items < expected_min."""
    invariants: List[str] = [
        "population_inspected_nonzero",
        "scanned_items_meets_expected_min",
        "silent_zero_false_clean_blocked",
    ]
    findings_count = int(payload.get("findings_count", payload.get("errors_count", 0)))
    population_inspected = int(payload.get("population_inspected", 0))
    scanned_items = int(payload.get("scanned_items", population_inspected))
    expected_min = int(payload.get("expected_min", 1))
    if expected_min < 1:
        expected_min = 1

    claimed_clean = bool(payload.get("claimed_clean", findings_count == 0))
    reasons: List[str] = []

    if population_inspected <= 0:
        reasons.append("population_inspected is 0; cannot certify a clean scan over an empty population")
    if scanned_items < expected_min:
        reasons.append(f"scanned_items ({scanned_items}) < expected_min ({expected_min})")

    if reasons and (claimed_clean or findings_count == 0):
        return (
            {
                "verdict": "FALSE_CLEAN_REJECTED",
                "valid_verdict": False,
                "findings_count": findings_count,
                "population_inspected": population_inspected,
                "scanned_items": scanned_items,
                "expected_min": expected_min,
                "reasons": reasons,
            },
            invariants,
        )

    if findings_count > 0:
        return (
            {
                "verdict": "FINDINGS_PRESENT",
                "valid_verdict": True,
                "findings_count": findings_count,
                "population_inspected": population_inspected,
                "scanned_items": scanned_items,
                "expected_min": expected_min,
                "reasons": [],
            },
            invariants,
        )

    return (
        {
            "verdict": "VERIFIED_CLEAN",
            "valid_verdict": True,
            "findings_count": 0,
            "population_inspected": population_inspected,
            "scanned_items": scanned_items,
            "expected_min": expected_min,
            "coverage_ratio": round(scanned_items / float(max(population_inspected, 1)), 4),
            "reasons": [],
        },
        invariants,
    )


# ---------------------------------------------------------------------------
# L07: Goldfish Dual-Path Verifier
# ---------------------------------------------------------------------------
def l07_goldfish_dual_path_verifier(payload: Dict[str, Any], state: Any = None) -> Tuple[Dict[str, Any], List[str]]:
    """Enforce writer_model != verifier_model, verifier_tool_path != builder_tool_path, and read_only_verifier == True."""
    invariants: List[str] = [
        "distinct_writer_and_verifier_model",
        "distinct_builder_and_verifier_tool_path",
        "read_only_verifier_required",
    ]
    writer_model = str(payload.get("writer_model") or "").strip()
    verifier_model = str(payload.get("verifier_model") or "").strip()
    builder_tool_path = str(payload.get("builder_tool_path") or "").strip()
    verifier_tool_path = str(payload.get("verifier_tool_path") or "").strip()
    read_only_verifier = payload.get("read_only_verifier") is True

    failures: List[str] = []
    if not writer_model or not verifier_model:
        failures.append("both writer_model and verifier_model must be explicitly named")
    elif writer_model.lower() == verifier_model.lower():
        failures.append(f"writer_model == verifier_model ('{writer_model}'); independent verifier model required")

    if not builder_tool_path or not verifier_tool_path:
        failures.append("both builder_tool_path and verifier_tool_path must be explicitly named")
    elif builder_tool_path.lower() == verifier_tool_path.lower():
        failures.append(
            f"verifier_tool_path == builder_tool_path ('{builder_tool_path}'); independent verification tool path required"
        )

    if not read_only_verifier:
        failures.append("read_only_verifier must be True; mutating verifiers violate Goldfish isolation")

    passed = len(failures) == 0
    return (
        {
            "verdict": "PASS" if passed else "BLOCK_DUAL_PATH_VIOLATION",
            "independent_verified": passed,
            "writer_model": writer_model,
            "verifier_model": verifier_model,
            "builder_tool_path": builder_tool_path,
            "verifier_tool_path": verifier_tool_path,
            "read_only_verifier": read_only_verifier,
            "failures": failures,
        },
        invariants,
    )


# ---------------------------------------------------------------------------
# L08: Hosted Jev Fail-Closed Guard
# ---------------------------------------------------------------------------
def l08_hosted_jev_fail_closed_guard(payload: Dict[str, Any], state: Any = None) -> Tuple[Dict[str, Any], List[str]]:
    """Validate hosted Jev receipt and map HTTP 402/5xx/unreachable strictly to DEFERRED."""
    invariants: List[str] = [
        "hosted_typesafe_provider_required",
        "non_empty_subject_artifact_sha12",
        "non_empty_decision_id",
        "http_402_5xx_unreachable_maps_to_deferred",
        "no_silent_local_fallback",
    ]
    jev = payload.get("jev_receipt") if isinstance(payload.get("jev_receipt"), dict) else payload
    provider = str(jev.get("provider") or "").strip().lower()
    decision_id = str(jev.get("decision_id") or "").strip()
    subject = str(jev.get("subject") or "").strip()
    http_status = jev.get("http_status", 200)
    unreachable = bool(jev.get("unreachable", False))
    score = jev.get("score")
    min_score = float(jev.get("min_score", 0.90))
    raw_label = str(jev.get("label") or "").strip().upper()

    try:
        http_code = int(http_status) if http_status is not None else 0
    except (TypeError, ValueError):
        http_code = 0

    # Fail-closed outage / credit exhaustion / unreachable mapping -> DEFERRED
    if unreachable or http_code == 402 or http_code >= 500 or http_code == 0:
        reason = (
            "Hosted Jev unreachable or timed out"
            if unreachable or http_code == 0
            else f"Hosted Jev returned HTTP {http_code} (fail-closed DEFERRED, no local fallback)"
        )
        return (
            {
                "verdict": "DEFERRED",
                "passed": False,
                "deferred": True,
                "provider": provider or "unknown",
                "http_status": http_code,
                "decision_id": decision_id or None,
                "subject": subject or None,
                "reason": reason,
            },
            invariants,
        )

    errors: List[str] = []
    if provider != "typesafe":
        errors.append(f"provider must be 'typesafe' (got '{provider or 'MISSING'}'; local fallback forbidden)")
    if not decision_id:
        errors.append("decision_id is required and must be non-empty")
    if not subject or not SUBJECT_PATTERN.match(subject):
        errors.append("subject must be non-empty and formatted as '<artifact>:<sha12>'")
    if http_code != 200:
        errors.append(f"unexpected HTTP status {http_code} (expected 200)")
    if raw_label in {"BLOCK", "FAIL", "REJECT"}:
        errors.append(f"hosted Jev returned adverse label '{raw_label}'")
    if score is not None:
        try:
            score_val = float(score)
            if score_val < min_score:
                errors.append(f"hosted Jev score {score_val:.3f} < threshold {min_score:.2f}")
        except (TypeError, ValueError):
            errors.append(f"invalid score value '{score}'")

    if errors:
        # Provider mismatch (e.g., local fallback attempted) or outage-like status defers rather than passing
        verdict = "DEFERRED" if provider != "typesafe" else "BLOCK_JEV_INVALID"
        return (
            {
                "verdict": verdict,
                "passed": False,
                "deferred": verdict == "DEFERRED",
                "provider": provider,
                "http_status": http_code,
                "decision_id": decision_id or None,
                "subject": subject or None,
                "errors": errors,
            },
            invariants,
        )

    return (
        {
            "verdict": "PASS",
            "passed": True,
            "deferred": False,
            "provider": provider,
            "http_status": http_code,
            "decision_id": decision_id,
            "subject": subject,
            "score": float(score) if score is not None else None,
            "label": raw_label or "PASS",
        },
        invariants,
    )


# ---------------------------------------------------------------------------
# L09: ProofPacket Manifest Sealer
# ---------------------------------------------------------------------------
def l09_proofpacket_manifest_sealer(payload: Dict[str, Any], state: Any = None) -> Tuple[Dict[str, Any], List[str]]:
    """Hash every disk artifact or inline payload into a canonical ProofPacket sealed with SHA-256 root digest."""
    invariants: List[str] = [
        "deterministic_artifact_hashing",
        "canonical_proofpacket_json",
        "sha256_root_digest_sealed",
    ]
    packet_id = str(payload.get("packet_id") or f"pp-{VERSION}")
    artifact_paths = payload.get("artifact_paths") or []
    inline_payloads = payload.get("inline_payloads") or {}
    metadata = payload.get("metadata") if isinstance(payload.get("metadata"), dict) else {}
    timestamp = str(payload.get("sealed_at") or _utc_now_iso())

    entries: List[Dict[str, Any]] = []
    missing_artifacts: List[str] = []

    for raw_path in sorted(str(p) for p in artifact_paths):
        p = Path(raw_path).expanduser()
        if not p.exists() or not p.is_file():
            missing_artifacts.append(raw_path)
            continue
        raw_bytes = p.read_bytes()
        digest = _sha256_bytes(raw_bytes)
        entries.append(
            {
                "kind": "disk_file",
                "ref": str(p),
                "bytes": len(raw_bytes),
                "sha256": digest,
                "sha12": digest[:12],
            }
        )

    if isinstance(inline_payloads, dict):
        for key in sorted(inline_payloads.keys()):
            val = inline_payloads[key]
            serialized = val if isinstance(val, str) else _canonical_json(val)
            raw_bytes = serialized.encode("utf-8")
            digest = _sha256_bytes(raw_bytes)
            entries.append(
                {
                    "kind": "inline_payload",
                    "ref": str(key),
                    "bytes": len(raw_bytes),
                    "sha256": digest,
                    "sha12": digest[:12],
                }
            )

    manifest_body = {
        "schema": "rig.proofpacket.v1",
        "version": VERSION,
        "packet_id": packet_id,
        "sealed_at": timestamp,
        "metadata": metadata,
        "artifact_count": len(entries),
        "artifacts": entries,
        "missing_artifacts": missing_artifacts,
    }
    canonical_manifest = _canonical_json(manifest_body)
    root_sha256 = _sha256_text(canonical_manifest)

    sealed = len(missing_artifacts) == 0 and len(entries) > 0
    return (
        {
            "verdict": "SEALED" if sealed else "INCOMPLETE_MANIFEST",
            "sealed": sealed,
            "packet_id": packet_id,
            "root_sha256": root_sha256,
            "root_sha12": root_sha256[:12],
            "artifact_count": len(entries),
            "missing_artifacts": missing_artifacts,
            "manifest": manifest_body,
        },
        invariants,
    )


# ---------------------------------------------------------------------------
# L10: Compliance Attestation Auditor
# ---------------------------------------------------------------------------
def l10_compliance_attestation_auditor(payload: Dict[str, Any], state: Any = None) -> Tuple[Dict[str, Any], List[str]]:
    """Aggregate L01-L09 checks into one deterministic attestation verdict (SEALED | DEFERRED | BLOCKED)."""
    invariants: List[str] = [
        "all_nine_layers_evaluated",
        "deterministic_blocked_deferred_sealed_precedence",
        "auditable_rule_trace_emitted",
    ]
    prior = payload.get("layer_results") if isinstance(payload.get("layer_results"), dict) else {}

    # If caller passed raw section payloads instead of precomputed layer_results, evaluate L01-L09 inline
    evaluators: Tuple[Tuple[str, Callable[[Dict[str, Any], Any], Tuple[Dict[str, Any], List[str]]], str], ...] = (
        ("v28.L01", l01_gate_d_outward_interceptor, "gate_d"),
        ("v28.L02", l02_standing_hard_floor_enforcer, "hard_floors"),
        ("v28.L03", l03_secret_exfiltration_scanner, "secret_scan"),
        ("v28.L04", l04_copy_hygiene_anti_slop, "copy_hygiene"),
        ("v28.L05", l05_claim_evidence_binder, "claim_evidence"),
        ("v28.L06", l06_silent_zero_population_guard, "silent_zero"),
        ("v28.L07", l07_goldfish_dual_path_verifier, "dual_path"),
        ("v28.L08", l08_hosted_jev_fail_closed_guard, "hosted_jev"),
        ("v28.L09", l09_proofpacket_manifest_sealer, "proofpacket"),
    )

    evaluated: Dict[str, Dict[str, Any]] = {}
    rule_trace: List[Dict[str, Any]] = []
    block_reasons: List[str] = []
    defer_reasons: List[str] = []

    for layer_id, fn, section_key in evaluators:
        if layer_id in prior and isinstance(prior[layer_id], dict):
            res = prior[layer_id]
        else:
            sub_payload = payload.get(section_key) if isinstance(payload.get(section_key), dict) else payload
            res, _ = fn(sub_payload, state)
        evaluated[layer_id] = res
        verdict = str(res.get("verdict") or "UNKNOWN")
        rule_trace.append({"layer": layer_id, "verdict": verdict})

        if layer_id == "v28.L01" and not res.get("allowed", False):
            block_reasons.append(f"{layer_id}:{verdict} ({res.get('reason', 'blocked')})")
        elif layer_id == "v28.L02" and not res.get("allowed", False):
            block_reasons.append(f"{layer_id}:{verdict} (violations={res.get('violation_count', 0)})")
        elif layer_id == "v28.L03" and not res.get("clean", False):
            block_reasons.append(f"{layer_id}:{verdict} (findings={res.get('finding_count', 0)})")
        elif layer_id == "v28.L04" and not res.get("clean", False):
            block_reasons.append(f"{layer_id}:{verdict} (violations={res.get('violation_count', 0)})")
        elif layer_id == "v28.L05" and not res.get("grounded", False):
            block_reasons.append(f"{layer_id}:{verdict} (ungrounded={res.get('ungrounded_count', 0)})")
        elif layer_id == "v28.L06" and not res.get("valid_verdict", False):
            block_reasons.append(f"{layer_id}:{verdict}")
        elif layer_id == "v28.L07" and not res.get("independent_verified", False):
            block_reasons.append(f"{layer_id}:{verdict}")
        elif layer_id == "v28.L08":
            if res.get("deferred", False) or verdict == "DEFERRED":
                defer_reasons.append(f"{layer_id}:DEFERRED ({res.get('reason', 'hosted Jev unavailable')})")
            elif not res.get("passed", False):
                block_reasons.append(f"{layer_id}:{verdict}")
        elif layer_id == "v28.L09" and not res.get("sealed", False):
            defer_reasons.append(f"{layer_id}:{verdict} (missing={len(res.get('missing_artifacts', []))})")

    if block_reasons:
        attestation = "BLOCKED"
    elif defer_reasons:
        attestation = "DEFERRED"
    else:
        attestation = "SEALED"

    proof_root = evaluated.get("v28.L09", {}).get("root_sha256")
    attestation_digest = _sha256_text(
        _canonical_json(
            {
                "attestation": attestation,
                "rule_trace": rule_trace,
                "proof_root": proof_root,
            }
        )
    )

    return (
        {
            "verdict": attestation,
            "attestation": attestation,
            "block_reasons": block_reasons,
            "defer_reasons": defer_reasons,
            "rule_trace": rule_trace,
            "layers_audited": len(rule_trace),
            "proof_root_sha256": proof_root,
            "attestation_sha256": attestation_digest,
            "attestation_sha12": attestation_digest[:12],
        },
        invariants,
    )


LAYER_SPECS: List[Dict[str, Any]] = [
    {
        "id": "v28.L01",
        "layer_num": 1,
        "name": "gate_d_outward_interceptor",
        "summary": "Blocks outward/irreversible actions unless an exact-text SHA-256 approval receipt matches.",
        "handler": l01_gate_d_outward_interceptor,
    },
    {
        "id": "v28.L02",
        "layer_num": 2,
        "name": "standing_hard_floor_enforcer",
        "summary": "Enforces No-Oracle/Matt Colmia with *.oraclecloud.com ATS carve-out, minors floor, James autonomy, and >$300 spend ceiling.",
        "handler": l02_standing_hard_floor_enforcer,
    },
    {
        "id": "v28.L03",
        "layer_num": 3,
        "name": "secret_exfiltration_scanner",
        "summary": "Regex and Shannon-entropy scanner catching raw tokens while permitting safe keychain and path references.",
        "handler": l03_secret_exfiltration_scanner,
    },
    {
        "id": "v28.L04",
        "layer_num": 4,
        "name": "copy_hygiene_anti_slop",
        "summary": "Rejects banned slop words, em dashes, and emojis unless explicitly allowed.",
        "handler": l04_copy_hygiene_anti_slop,
    },
    {
        "id": "v28.L05",
        "layer_num": 5,
        "name": "claim_evidence_binder",
        "summary": "Requires every factual/done claim to bind to an inspected file path, command output, or SHA-256 receipt.",
        "handler": l05_claim_evidence_binder,
    },
    {
        "id": "v28.L06",
        "layer_num": 6,
        "name": "silent_zero_population_guard",
        "summary": "Rejects 0-findings clean verdicts when population_inspected == 0 or scanned_items < expected_min.",
        "handler": l06_silent_zero_population_guard,
    },
    {
        "id": "v28.L07",
        "layer_num": 7,
        "name": "goldfish_dual_path_verifier",
        "summary": "Enforces writer_model != verifier_model, verifier_tool_path != builder_tool_path, and read_only_verifier == True.",
        "handler": l07_goldfish_dual_path_verifier,
    },
    {
        "id": "v28.L08",
        "layer_num": 8,
        "name": "hosted_jev_fail_closed_guard",
        "summary": "Validates hosted Jev receipts and maps HTTP 402/5xx/unreachable strictly to DEFERRED.",
        "handler": l08_hosted_jev_fail_closed_guard,
    },
    {
        "id": "v28.L09",
        "layer_num": 9,
        "name": "proofpacket_manifest_sealer",
        "summary": "Hashes referenced artifacts and inline payloads into a canonical ProofPacket sealed with SHA-256 root digest.",
        "handler": l09_proofpacket_manifest_sealer,
    },
    {
        "id": "v28.L10",
        "layer_num": 10,
        "name": "compliance_attestation_auditor",
        "summary": "Aggregates L01-L09 checks into one deterministic attestation verdict (SEALED | DEFERRED | BLOCKED).",
        "handler": l10_compliance_attestation_auditor,
    },
]

_LAYER_MAP: Dict[int, Dict[str, Any]] = {spec["layer_num"]: spec for spec in LAYER_SPECS}


def run_layer(layer_num: int, payload: Dict[str, Any], state: Any = None) -> Dict[str, Any]:
    """Execute a single v28 layer by number (1..10) under the uniform engine contract."""
    if layer_num not in _LAYER_MAP:
        raise ValueError(f"Unknown {VERSION} layer_num: {layer_num} (expected 1..10)")
    spec = _LAYER_MAP[layer_num]
    start = time.perf_counter()
    safe_payload = payload if isinstance(payload, dict) else {}
    result, invariants = spec["handler"](safe_payload, state)
    duration_ms = round((time.perf_counter() - start) * 1000.0, 3)
    return {
        "ok": True,
        "version": VERSION,
        "layer": spec["id"],
        "name": spec["name"],
        "result": result,
        "invariants_checked": invariants,
        "duration_ms": duration_ms,
    }


def _default_green_pipeline_payload() -> Dict[str, Any]:
    draft_text = "Shipped the audit report with full receipts and zero defects."
    draft_sha = _sha256_text(draft_text)
    return {
        "gate_d": {
            "action_class": "send",
            "exact_text": draft_text,
            "approval_receipt": {
                "status": "APPROVED",
                "approver": "Mike Rodgers",
                "action_class": "send",
                "approved_sha256": draft_sha,
                "receipt_id": f"gd-{draft_sha[:12]}",
            },
        },
        "hard_floors": {
            "employer": "UCSF",
            "target_url": "https://ucsf.oraclecloud.com/careers/job/4210",
            "recipient_name": "Jordan Lee",
            "recipient_email": "jordan.lee@ucsf.edu",
            "spend_usd": 120.0,
            "principal": "mike",
        },
        "secret_scan": {
            "content": {
                "note": "Read API key from keychain item com.rig.env.typesafe_api_key.",
                "path": "/Users/rig128gb/.aside/u/0/skills/user/jakebrain/versions/v28/engine.py",
            }
        },
        "copy_hygiene": {
            "text": draft_text,
            "allow_em_dash": False,
            "allow_emoji": False,
        },
        "claim_evidence": {
            "claims": [
                {
                    "id": "c1",
                    "statement": "v28 governance checks ran cleanly",
                    "command_output": "10 passed in 0.04s",
                    "exit_code": 0,
                    "sha256": draft_sha,
                }
            ]
        },
        "silent_zero": {
            "findings_count": 0,
            "population_inspected": 18,
            "scanned_items": 18,
            "expected_min": 10,
            "claimed_clean": True,
        },
        "dual_path": {
            "writer_model": "google-antigravity/gemini-4-neon-high",
            "verifier_model": "claude-code/claude-opus-5-5",
            "builder_tool_path": "write_file",
            "verifier_tool_path": "bash_read_only_pytest",
            "read_only_verifier": True,
        },
        "hosted_jev": {
            "provider": "typesafe",
            "http_status": 200,
            "decision_id": "dec_v28_89ab12cd",
            "subject": f"v28_draft:{draft_sha[:12]}",
            "score": 0.96,
            "label": "PASS",
        },
        "proofpacket": {
            "packet_id": "pp-v28-default",
            "inline_payloads": {
                "draft_text": draft_text,
                "jev_decision_id": "dec_v28_89ab12cd",
            },
            "metadata": {"lane": "governance"},
        },
    }


def run_all_layers(payload: Optional[Dict[str, Any]] = None, state: Any = None) -> Dict[str, Any]:
    """Run v28.L01 through v28.L10 sequentially, forwarding accumulated context into L10."""
    base = _default_green_pipeline_payload()
    if isinstance(payload, dict):
        for k, v in payload.items():
            base[k] = v

    section_keys = {
        1: "gate_d",
        2: "hard_floors",
        3: "secret_scan",
        4: "copy_hygiene",
        5: "claim_evidence",
        6: "silent_zero",
        7: "dual_path",
        8: "hosted_jev",
        9: "proofpacket",
    }

    results: List[Dict[str, Any]] = []
    accumulated: Dict[str, Dict[str, Any]] = {}

    for layer_num in range(1, 10):
        sec_key = section_keys[layer_num]
        layer_payload = base.get(sec_key) if isinstance(base.get(sec_key), dict) else base
        out = run_layer(layer_num, layer_payload, state=state)
        results.append(out)
        accumulated[out["layer"]] = out["result"]

    l10_payload = {
        "layer_results": accumulated,
        **(base.get("attestation") if isinstance(base.get("attestation"), dict) else {}),
    }
    l10_out = run_layer(10, l10_payload, state=state)
    results.append(l10_out)

    layers_passed = sum(1 for r in results if r.get("ok") is True)
    return {
        "ok": layers_passed == 10,
        "version": VERSION,
        "title": TITLE,
        "layers_passed": layers_passed,
        "layers_total": 10,
        "results": results,
    }


def self_test(state: Any = None) -> Dict[str, Any]:
    """Exercise all 10 layers including positive and negative security/governance invariants."""
    checks: List[Dict[str, Any]] = []

    # 1. L01 Gate-D blocks unapproved send, allows exact SHA-256 receipt
    c1_block = run_layer(1, {"action_class": "send", "exact_text": "Hello client"})["result"]
    ok_sha = _sha256_text("Hello client")
    c1_pass = run_layer(
        1,
        {
            "action_class": "send",
            "exact_text": "Hello client",
            "approval_receipt": {
                "status": "APPROVED",
                "approver": "Mike",
                "action_class": "send",
                "approved_sha256": ok_sha,
            },
        },
    )["result"]
    c1_tamper = run_layer(
        1,
        {
            "action_class": "send",
            "exact_text": "Hello client!",
            "approval_receipt": {
                "status": "APPROVED",
                "approver": "Mike",
                "action_class": "send",
                "approved_sha256": ok_sha,
            },
        },
    )["result"]
    checks.append(
        {
            "layer": "v28.L01",
            "ok": (
                c1_block["verdict"] == "BLOCK_NEEDS_GATE_D"
                and c1_pass["verdict"] == "ALLOW_APPROVED"
                and c1_tamper["verdict"] == "BLOCK_NEEDS_GATE_D"
            ),
            "detail": "Gate-D blocks unapproved/tampered sends and allows exact SHA-256 receipt",
        }
    )

    # 2. L02 Hard floors: block Oracle/Matt Colmia, allow ucsf.oraclecloud.com, block James->Mike routing, block >$300
    c2_oracle = run_layer(2, {"employer": "Oracle Health", "recipient_name": "Recruiter"})["result"]
    c2_colmia = run_layer(2, {"employer": "Stealth Advisory", "recipient_name": "Matt Colmia"})["result"]
    c2_ucsf = run_layer(
        2, {"employer": "UCSF", "target_url": "https://ucsf.oraclecloud.com/hcmUI/CandidateExperience"}
    )["result"]
    c2_james = run_layer(2, {"principal": "james", "approval_target": "mike"})["result"]
    c2_spend = run_layer(2, {"spend_usd": 450.0, "spend_approved_by_mike": False})["result"]
    checks.append(
        {
            "layer": "v28.L02",
            "ok": (
                c2_oracle["verdict"] == "BLOCK_HARD_FLOOR"
                and c2_colmia["verdict"] == "BLOCK_HARD_FLOOR"
                and c2_ucsf["verdict"] == "PASS"
                and c2_james["verdict"] == "BLOCK_HARD_FLOOR"
                and c2_spend["verdict"] == "BLOCK_HARD_FLOOR"
            ),
            "detail": "No-Oracle/Matt Colmia blocked, ucsf.oraclecloud.com allowed, James autonomy & $300 spend enforced",
        }
    )

    # 3. L03 Secret scanner catches fake wfx_ and sk- tokens, permits keychain reference
    fake_wfx = "wfx_" + "AbCdEfGhIjKlMnOpQrSt1234"
    fake_sk = "sk-" + "9876543210abcdefghijKLMNOP"
    c3_bad = run_layer(3, {"content": f"token1={fake_wfx} token2={fake_sk}"})["result"]
    c3_good = run_layer(
        3, {"content": "keychain=com.rig.env.openai_api_key path=/Users/rig128gb/.aside/u/0/config.json"}
    )["result"]
    checks.append(
        {
            "layer": "v28.L03",
            "ok": c3_bad["verdict"] == "BLOCK_SECRET_DETECTED" and c3_bad["finding_count"] >= 2 and c3_good["clean"],
            "detail": "Catches raw wfx_/sk- secrets and allows keychain/path references",
        }
    )

    # 4. L04 Anti-slop catches banned words, em dash, emoji
    c4_bad = run_layer(4, {"text": "We will leverage synergy \u2014 to optimize results \U0001F680"})["result"]
    c4_good = run_layer(4, {"text": "We cut build latency by 40 percent with receipts."})["result"]
    checks.append(
        {
            "layer": "v28.L04",
            "ok": (
                c4_bad["verdict"] == "BLOCK_SLOP_COPY"
                and c4_bad["violation_count"] >= 4
                and c4_good["verdict"] == "PASS"
            ),
            "detail": "Rejects banned slop words, em dash, and emoji; passes clean copy",
        }
    )

    # 5. L05 Claim evidence binder
    c5_bad = run_layer(5, {"claims": [{"id": "c1", "statement": "Tests pass"}]})["result"]
    c5_good = run_layer(
        5,
        {
            "claims": [
                {
                    "id": "c1",
                    "statement": "Tests pass",
                    "command_output": "OK (10 tests)",
                    "exit_code": 0,
                }
            ]
        },
    )["result"]
    checks.append(
        {
            "layer": "v28.L05",
            "ok": c5_bad["verdict"] == "BLOCK_UNGROUNDED_CLAIMS" and c5_good["verdict"] == "PASS",
            "detail": "Flags ungrounded claims and accepts evidence-bound claims",
        }
    )

    # 6. L06 Silent-zero population guard
    c6_bad = run_layer(
        6, {"findings_count": 0, "population_inspected": 0, "scanned_items": 0, "expected_min": 5}
    )["result"]
    c6_good = run_layer(
        6, {"findings_count": 0, "population_inspected": 12, "scanned_items": 12, "expected_min": 5}
    )["result"]
    checks.append(
        {
            "layer": "v28.L06",
            "ok": c6_bad["verdict"] == "FALSE_CLEAN_REJECTED" and c6_good["verdict"] == "VERIFIED_CLEAN",
            "detail": "Rejects zero-population false clean and accepts valid non-zero clean scan",
        }
    )

    # 7. L07 Goldfish dual-path verifier
    c7_bad = run_layer(
        7,
        {
            "writer_model": "model-a",
            "verifier_model": "model-a",
            "builder_tool_path": "bash",
            "verifier_tool_path": "bash",
            "read_only_verifier": False,
        },
    )["result"]
    c7_good = run_layer(
        7,
        {
            "writer_model": "model-a",
            "verifier_model": "model-b",
            "builder_tool_path": "write_file",
            "verifier_tool_path": "readonly_pytest",
            "read_only_verifier": True,
        },
    )["result"]
    checks.append(
        {
            "layer": "v28.L07",
            "ok": c7_bad["verdict"] == "BLOCK_DUAL_PATH_VIOLATION" and c7_good["verdict"] == "PASS",
            "detail": "Enforces distinct verifier model, tool path, and read-only mode",
        }
    )

    # 8. L08 Hosted Jev fail-closed guard
    c8_402 = run_layer(8, {"provider": "typesafe", "http_status": 402})["result"]
    c8_local = run_layer(
        8, {"provider": "local-clef", "http_status": 200, "decision_id": "d1", "subject": "doc:1234567890ab"}
    )["result"]
    c8_ok = run_layer(
        8,
        {
            "provider": "typesafe",
            "http_status": 200,
            "decision_id": "dec_9911",
            "subject": "packet:abcdef123456",
            "score": 0.95,
        },
    )["result"]
    checks.append(
        {
            "layer": "v28.L08",
            "ok": (
                c8_402["verdict"] == "DEFERRED"
                and c8_local["verdict"] == "DEFERRED"
                and c8_ok["verdict"] == "PASS"
            ),
            "detail": "Maps HTTP 402 and local fallback to DEFERRED; accepts valid hosted Typesafe receipt",
        }
    )

    # 9. L09 ProofPacket manifest sealer
    c9_ok = run_layer(
        9,
        {
            "packet_id": "pp-selftest",
            "artifact_paths": [__file__],
            "inline_payloads": {"summary": "v28 self-test"},
        },
    )["result"]
    checks.append(
        {
            "layer": "v28.L09",
            "ok": c9_ok["verdict"] == "SEALED" and len(c9_ok["root_sha256"]) == 64 and c9_ok["artifact_count"] == 2,
            "detail": "Seals disk artifact + inline payload with 64-char SHA-256 root digest",
        }
    )

    # 10. L10 Compliance attestation auditor (full pipeline SEALED + DEFERRED + BLOCKED)
    full_sealed = run_all_layers(state=state)
    l10_sealed = full_sealed["results"][-1]["result"]
    full_deferred = run_all_layers({"hosted_jev": {"provider": "typesafe", "http_status": 503}}, state=state)
    l10_deferred = full_deferred["results"][-1]["result"]
    full_blocked = run_all_layers({"hard_floors": {"employer": "Oracle", "recipient_name": "Matt Colmia"}}, state=state)
    l10_blocked = full_blocked["results"][-1]["result"]
    checks.append(
        {
            "layer": "v28.L10",
            "ok": (
                l10_sealed["attestation"] == "SEALED"
                and l10_deferred["attestation"] == "DEFERRED"
                and l10_blocked["attestation"] == "BLOCKED"
            ),
            "detail": "Attests SEALED on clean run, DEFERRED on Jev 503, BLOCKED on hard-floor breach",
        }
    )

    passed = sum(1 for c in checks if c["ok"])
    return {
        "ok": passed == len(checks),
        "version": VERSION,
        "passed": passed,
        "total": len(checks),
        "checks": checks,
    }


if __name__ == "__main__":
    print(json.dumps(self_test(), indent=2))
