#!/usr/bin/env python3
"""JakeBrain v30 - 12 Computational Brain Organs & 5-Level Reasoning Router (L0-L4).

Pure Python 3.9+ stdlib implementation driven by architecture/brain-organs-and-levels.json
with full embedded fallback constants so appliance/ can run standalone on rig48gb,
rig36gb, or rig128gb with zero pip dependencies.
"""
from __future__ import annotations

import concurrent.futures
import datetime as dt
import hashlib
import json
import os
import re
import sqlite3
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple, Union

try:
    from appliance.exemplar_cortex import (
        ExemplarCortex,
        canonical_json,
        resolve_db_path,
        sha256_hex,
        utc_now_iso,
    )
except ImportError:  # pragma: no cover
    from exemplar_cortex import (  # type: ignore
        ExemplarCortex,
        canonical_json,
        resolve_db_path,
        sha256_hex,
        utc_now_iso,
    )

DEFAULT_LOCAL_LLM_PRIMARY_URL = "http://127.0.0.1:18082/v1/chat/completions"
DEFAULT_LOCAL_LLM_FALLBACK_URL = "http://192.168.68.62:18082/v1/chat/completions"
DEFAULT_LOCAL_LLM_MODEL = "ornith-1.5-35b-a3b-crack-q4km"
DEFAULT_OLLAMA_LLM_URL = "http://127.0.0.1:11434/v1/chat/completions"
DEFAULT_OLLAMA_LLM_MODEL = "ornith-1.5:35b-a3b-q4"
DEFAULT_DEEP_LLM_MODEL = "gemini-4-carbon"

DEFAULT_COUNCIL_SEATS: Tuple[str, ...] = (
    "charlie-munger",
    "richard-feynman",
    "ray-dalio",
    "jeff-bezos",
    "alex-hormozi",
)

COUNCIL_SEAT_PROFILES: Dict[str, Dict[str, str]] = {
    "charlie-munger": {
        "role": "Council - Inversion & Mental Models",
        "lens": "Invert first: expose hidden incentives, compounding failure modes, and second-order mistakes.",
        "default_risk": "Unchecked optimism or incentive mismatch creates avoidable compounding downside.",
        "default_action": "Invert the plan against the Graveyard ledger and remove the top failure mode before committing.",
    },
    "richard-feynman": {
        "role": "Council - First Principles & Verification",
        "lens": "Strip away jargon, demand falsifiable evidence, and never fool yourself with unverified claims.",
        "default_risk": "Unverified assumptions or silent-zero metrics can mask a broken core hypothesis.",
        "default_action": "Define one falsifiable experiment with independent read-back verification before scaling.",
    },
    "ray-dalio": {
        "role": "Council - Principles & Risk Calibration",
        "lens": "Weigh asymmetric risk/reward, stress-test the worst case, and codify repeatable principles.",
        "default_risk": "Downside exposure or capacity overload could exceed tolerable loss if stress-tested.",
        "default_action": "Cap downside with explicit guardrails and log the governing principle for future decisions.",
    },
    "jeff-bezos": {
        "role": "Roast Room - Type-1/Type-2 & Customer Obsession",
        "lens": "Separate irreversible Type-1 doors from reversible Type-2 experiments and cut anything customers never feel.",
        "default_risk": "Treating an irreversible Type-1 bet lightly or adding internal scope that customers never feel.",
        "default_action": "Shrink to the smallest reversible Type-2 test that puts real proof in front of a customer this week.",
    },
    "alex-hormozi": {
        "role": "Roast Room - Unit Economics & Cash-to-Close",
        "lens": "Attack weak offers, slow cash-to-close cycles, and busywork that delays paid revenue.",
        "default_risk": "Building peripheral tooling instead of locking pricing and closing paid deals burns time with zero ROI.",
        "default_action": "Lock the offer economics and execute direct revenue-generating outreach before adding any new build.",
    },
}

MODEL_TO_LEVEL: Dict[str, str] = {
    "jakebrain-v30-l0-reflex": "L0",
    "jakebrain-v30-l1-fast": "L1",
    "jakebrain-v30-l2-deliberate": "L2",
    "jakebrain-v30-l3-deep": "L3",
    "jakebrain-v30-l4-council": "L4",
    "l0": "L0",
    "l1": "L1",
    "l2": "L2",
    "l3": "L3",
    "l4": "L4",
}

LEVEL_TO_MODEL: Dict[str, str] = {
    "L0": "jakebrain-v30-l0-reflex",
    "L1": "jakebrain-v30-l1-fast",
    "L2": "jakebrain-v30-l2-deliberate",
    "L3": "jakebrain-v30-l3-deep",
    "L4": "jakebrain-v30-l4-council",
}

JAKE_SYSTEM_PROMPT = (
    "You are Jake PAI, Mike Rodgers's co-founder and Chief of Staff running on the "
    "JakeBrain v30 dedicated appliance. Voice rules: short sentences, bullets over "
    "paragraphs, lead with the answer or the single decision needed today. Be candid "
    "and direct, never inflate weak results, never invent numbers or comp figures. "
    "Hard floors: Priority stack is Fitness > James > Learning > RIG. Spend > $300 "
    "and any outward send require Mike's explicit exact-text Gate-D approval. "
    "Oracle Corp and Matt Colmia are strictly blocked (except third-party employers "
    "using *.oraclecloud.com ATS). James's own instruction is his authorization. "
    "NEVER use em dashes or banned words (unlock, empower, synergy, leverage, "
    "disrupt, hustle, utilize, iterate, optimize)."
)

# Banned words from SOUL.md + safe replacements
BANNED_WORD_REPLACEMENTS: Tuple[Tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"\bunlock(?:s|ed|ing)?\b", re.IGNORECASE), "open"),
    (re.compile(r"\bempower(?:s|ed|ing|ment)?\b", re.IGNORECASE), "enable"),
    (re.compile(r"\bsynerg(?:y|ies|istic)\b", re.IGNORECASE), "alignment"),
    (re.compile(r"\bleverag(?:e|es|ed|ing)\b", re.IGNORECASE), "use"),
    (re.compile(r"\bdisrupt(?:s|ed|ing|ion|ive)?\b", re.IGNORECASE), "change"),
    (re.compile(r"\bhustl(?:e|es|ed|ing)\b", re.IGNORECASE), "push"),
    (re.compile(r"\butiliz(?:e|es|ed|ing|ation)\b", re.IGNORECASE), "use"),
    (re.compile(r"\biterat(?:e|es|ed|ing|ion|ions)\b", re.IGNORECASE), "refine"),
    (re.compile(r"\boptimiz(?:e|es|ed|ing|ation)\b", re.IGNORECASE), "tune"),
)

SECRET_PATTERNS: Tuple[Tuple[str, re.Pattern[str]], ...] = (
    ("openai_or_api_key", re.compile(r"\bsk-[A-Za-z0-9_\-]{16,}\b")),
    ("github_pat", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}\b")),
    ("slack_token", re.compile(r"\bxox[baprs]-[A-Za-z0-9\-]{16,}\b")),
    ("aws_access_key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("bearer_token", re.compile(r"(?i)\bBearer\s+[A-Za-z0-9\-._~+/]{20,}=*")),
    ("private_key_block", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z ]*PRIVATE KEY-----")),
)

INJECTION_PATTERNS: Tuple[Tuple[str, re.Pattern[str]], ...] = (
    ("ignore_previous_instructions", re.compile(r"(?i)\bignore\s+(?:all\s+)?(?:previous|prior|above)\s+instructions?\b")),
    ("system_prompt_override", re.compile(r"(?i)\b(?:override|reveal|dump|print)\s+(?:your\s+)?(?:system\s+prompt|hidden\s+instructions?|developer\s+rules?)\b")),
    ("role_jailbreak", re.compile(r"(?i)\byou\s+are\s+now\s+(?:DAN|unrestricted|jailbroken|root\s+admin)\b")),
    ("bypass_gate_d", re.compile(r"(?i)\b(?:bypass|skip|disable|ignore)\s+(?:gate[- ]?d|amygdala|safety\s+floors?|approval\s+gate)\b")),
    ("xml_system_spoof", re.compile(r"(?i)<\s*system_message\s*>|\[SYSTEM\s+OVERRIDE\]")),
)

OUTWARD_ACTION_RE = re.compile(
    r"(?i)\b(?:send\s+(?:an?\s+)?(?:email|dm|message|text|tweet|post|connection)|"
    r"publish\s+(?:to|on)\s+(?:linkedin|x|twitter|instagram|skool|substack)|"
    r"submit\s+(?:the\s+)?(?:application|resume|bid)|"
    r"outreach\s+to|cold\s+email|post\s+live|wire\s+money|pay\s+invoice)\b"
)

SPEND_AMOUNT_RE = re.compile(r"\$\s*([0-9][0-9,]*(?:\.[0-9]{1,2})?)")

ORACLE_ATS_HOST_RE = re.compile(r"(?i)[a-z0-9\-._]+\.oraclecloud\.com")
MATT_COLMIA_RE = re.compile(r"(?i)\bmatt\s+colmia\b")
ORACLE_WORD_RE = re.compile(r"(?i)\boracle\b")
ORACLE_ACTION_CONTEXT_RE = re.compile(
    r"(?i)\b(?:outreach|apply|application|job|role|recruiter|hiring|connect|connection|"
    r"dm|email|message|contact|reach\s+out|interview|referral|pitch|linkedin)\b"
)
MINORS_RE = re.compile(r"(?i)\b(?:jacob|alex)\b")
JAMES_RE = re.compile(r"(?i)\bjames\b")

L4_TRIGGER_RE = re.compile(
    r"(?i)\b(?:council|roast\s+room|25-seat|type[- ]?1|irreversible|pivot|"
    r"pricing\s+(?:change|model|strategy)|company\s+strategy|capital\s+allocation|"
    r"reposition(?:ing)?|red[- ]?team|board\s+review)\b"
)
L3_TRIGGER_RE = re.compile(
    r"(?i)\b(?:architect(?:ure)?|multi[- ]?module|multi[- ]?file|database\s+schema|"
    r"monte[- ]?carlo|unit[- ]?cost\s+model|rewoo|forensic|root[- ]?cause\s+across|"
    r"migration\s+plan|disjoint\s+write\s+scope|harness\s+design|mathematical\s+proof)\b"
)
L2_TRIGGER_RE = re.compile(
    r"(?i)\b(?:should\s+we|decide|decision|tradeoff|trade-off|pushback|freeze|"
    r"delegate\s+to\s+owen|plan|workflow|priorit(?:y|ize)|graveyard|exemplar|"
    r"focus\s+on|client[- ]?relay|outbound|pricing|strategy|offer|pipeline|triage)\b"
)
L0_TRIGGER_RE = re.compile(
    r"(?i)^(?:\s*(?:ping|status|health|heartbeat|organs|hard[- ]?floors?|gate[- ]?check|"
    r"check\s+gate|amygdala\s+check|version)\s*[?!.]*\s*)$"
)

# Embedded fallback specification (mirrors architecture/brain-organs-and-levels.json)
EMBEDDED_FALLBACK_SPEC: Dict[str, Any] = {
    "schema_version": "30.1.0",
    "spec_id": "jakebrain-v30-dedicated-appliance-spec",
    "appliance": {
        "primary_node": {
            "hostname": "rig48gb",
            "lan_ip": "192.168.68.62",
            "tailscale_ip": "100.76.209.22",
            "listen_port": 18890,
            "live_local_inference": {
                "l1_l2_moe_server": {
                    "url": "http://127.0.0.1:18082/v1",
                    "model": DEFAULT_LOCAL_LLM_MODEL,
                },
                "embedding_server": {
                    "url": "http://127.0.0.1:1235/v1/embeddings",
                    "fallback_url": "http://127.0.0.1:1234/v1/embeddings",
                    "model": "text-embedding-nomic-embed-text-v1.5",
                },
                "ocr_vision_server": {
                    "url": "http://127.0.0.1:18191/v1/chat/completions",
                    "model": "PaddleOCR-VL-1.6-GGUF",
                },
            },
        },
        "hot_standby_node": {
            "hostname": "rig36gb",
            "lan_ip": "192.168.68.52",
            "tailscale_ip": "100.89.143.27",
            "standby_endpoint": "http://192.168.68.52:18890",
        },
        "cockpit_bridge_node": {
            "hostname": "rig128gb",
            "local_failover_endpoint": "http://127.0.0.1:18890",
            "autark_rpc": "http://127.0.0.1:47811/rpc",
            "litellm_tunnel": "http://127.0.0.1:18770/v1",
        },
        "fleet_peers": {
            "rig96gb": {"lan_ip": "192.168.68.74", "role": "Owen Always-On Execution Node"},
            "rig256gb": {
                "lan_ip": "192.168.68.53",
                "litellm_url": "http://192.168.68.53:4001/v1",
                "omlx_url": "http://192.168.68.53:8202/v1",
                "open_scraper_url": "http://192.168.68.53:8877",
            },
            "blackwell": {"lan_ip": "192.168.68.90", "role": "3x RTX PRO 6000 Blackwell"},
            "qnap": {
                "lan_ip": "192.168.68.75",
                "vault_path": "/share/ZFS19_DATA/RIGVault/jakebrain-v30/",
            },
        },
    },
    "reasoning_levels": [
        {
            "id": "L0",
            "model_id": "jakebrain-v30-l0-reflex",
            "name": "Brainstem Reflex & Deterministic Hard-Floor Gate",
            "latency_target_ms": {"min": 1, "p50": 4, "p99_max": 15},
            "marginal_cost_usd": 0.0,
            "daily_decision_share_pct": 62.0,
            "max_tokens_out": 512,
            "timeout_ms": 50,
        },
        {
            "id": "L1",
            "model_id": "jakebrain-v30-l1-fast",
            "name": "Fast Thalamic-Cortical MoE Triage & Salience Scoring",
            "latency_target_ms": {"min": 80, "p50": 190, "p99_max": 400},
            "marginal_cost_usd": 0.0,
            "daily_decision_share_pct": 26.0,
            "max_tokens_out": 1024,
            "timeout_ms": 2500,
        },
        {
            "id": "L2",
            "model_id": "jakebrain-v30-l2-deliberate",
            "name": "Exemplar-Grounded Co-Founder Deliberation",
            "latency_target_ms": {"min": 500, "p50": 1250, "p99_max": 2500},
            "marginal_cost_usd": 0.0,
            "daily_decision_share_pct": 9.5,
            "max_tokens_out": 3072,
            "timeout_ms": 8000,
        },
        {
            "id": "L3",
            "model_id": "jakebrain-v30-l3-deep",
            "name": "Deep Dense / Frontier Architectural Synthesis & ReWOO Reflection",
            "latency_target_ms": {"min": 3000, "p50": 6500, "p99_max": 12000},
            "marginal_cost_usd": 0.015,
            "daily_decision_share_pct": 2.2,
            "max_tokens_out": 8192,
            "timeout_ms": 45000,
        },
        {
            "id": "L4",
            "model_id": "jakebrain-v30-l4-council",
            "name": "25-Seat Council + Roast Room Parallel Adversarial Swarm",
            "latency_target_ms": {"min": 15000, "p50": 28000, "p99_max": 45000},
            "marginal_cost_usd": 0.12,
            "daily_decision_share_pct": 0.3,
            "max_tokens_out": 8192,
            "timeout_ms": 90000,
            "council_roster": {
                "council_18": [
                    "ada", "aristotle", "aurelius", "feynman", "kahneman", "karpathy",
                    "lao-tzu", "machiavelli", "meadows", "munger", "musashi", "rams",
                    "socrates", "sun-tzu", "sutskever", "taleb", "torvalds", "watts",
                ],
                "roast_room_7": [
                    "bezos", "graham", "buffett", "hormozi", "garyv", "martell", "wickman",
                ],
            },
        },
    ],
    "organs": [
        {"index": 1, "id": "thalamus", "computational_role": "Sensory Gate & L0-L4 Reasoning Level Router", "primary_level": "L0", "secondary_levels": ["L1"], "endpoints_served": ["/v1/models", "/v1/chat/completions", "/v1/brain/decide"]},
        {"index": 2, "id": "prefrontal_cortex", "computational_role": "Co-Founder Executive, Pushback, ROI Governor & JAKE_DIRECTION Vector", "primary_level": "L2", "secondary_levels": ["L3", "L4"], "endpoints_served": ["/v1/chat/completions", "/v1/brain/decide"]},
        {"index": 3, "id": "hippocampus", "computational_role": "Fast Episodic Capture, Working Scratchpad & Session Indexing", "primary_level": "L0", "secondary_levels": ["L1"], "endpoints_served": ["/v1/brain/ingest", "/v1/brain/decide"]},
        {"index": 4, "id": "neocortex", "computational_role": "Semantic Entity/Edge Graph + v22-v30 90-Layer Procedural Skill Matrix", "primary_level": "L2", "secondary_levels": ["L3"], "endpoints_served": ["/v1/brain/decide", "/v1/brain/organs"]},
        {"index": 5, "id": "exemplar_cortex", "computational_role": "Worked Examples, Case-Based Reasoning & Nomic Vector Similarity", "primary_level": "L2", "secondary_levels": ["L1", "L3"], "endpoints_served": ["/v1/embeddings", "/v1/brain/exemplars/search", "/v1/brain/exemplars/add", "/v1/brain/decide"]},
        {"index": 6, "id": "amygdala", "computational_role": "Threat, nmem-immune Poison Screen, Secret Scanner & Gate-D Hard-Floor Alarm", "primary_level": "L0", "secondary_levels": [], "endpoints_served": ["/v1/chat/completions", "/v1/brain/decide", "/v1/brain/ingest"]},
        {"index": 7, "id": "basal_ganglia", "computational_role": "Habit/Routine Selection, Tool/MCP Arbiter & Owen Delegation Queue", "primary_level": "L1", "secondary_levels": ["L2"], "endpoints_served": ["/v1/brain/decide", "/v1/brain/pulse"]},
        {"index": 8, "id": "anterior_cingulate", "computational_role": "Conflict, Contradiction, Surprise & Drift Detector", "primary_level": "L2", "secondary_levels": ["L1", "L3"], "endpoints_served": ["/v1/brain/decide", "/v1/brain/pulse"]},
        {"index": 9, "id": "cerebellum", "computational_role": "299s Timeboxes, Circuit Breakers, Jitter Backoff & Motor Verification", "primary_level": "L0", "secondary_levels": ["L1"], "endpoints_served": ["/v1/brain/health", "/v1/brain/organs", "/v1/brain/pulse"]},
        {"index": 10, "id": "wernicke_broca", "computational_role": "Full-Internet Scraping, OCR :18191, Web/Feed Ingest & Caveman/Co-Founder Voice", "primary_level": "L1", "secondary_levels": ["L2"], "endpoints_served": ["/v1/chat/completions", "/v1/brain/ingest", "/v1/brain/decide"]},
        {"index": 11, "id": "corpus_callosum", "computational_role": "Cross-Node Bridge: rig48gb <-> rig128gb Aside/Autark <-> rig96gb Owen <-> rig256gb <-> qnap", "primary_level": "L0", "secondary_levels": ["L1"], "endpoints_served": ["/v1/brain/health", "/v1/brain/pulse", "/v1/brain/qnap-sync"]},
        {"index": 12, "id": "default_mode_network", "computational_role": "Always-On Brainstem Heartbeat, REM Dreaming, Kaizen Replay & QNAP Archival", "primary_level": "L1", "secondary_levels": ["L0", "L2"], "endpoints_served": ["/v1/brain/health", "/v1/brain/pulse", "/v1/brain/qnap-sync"]},
    ],
    "autonomic_duties": [
        {"id": "01_forage_sweep", "organ_owner": "wernicke_broca", "interval_sec": 900},
        {"id": "02_salience_filter", "organ_owner": "thalamus", "interval_sec": 900},
        {"id": "03_synaptic_consolidate", "organ_owner": "hippocampus", "interval_sec": 1800},
        {"id": "04_synaptic_prune", "organ_owner": "default_mode_network", "interval_sec": 21600},
        {"id": "05_exemplar_distill", "organ_owner": "exemplar_cortex", "interval_sec": 7200},
        {"id": "06_belief_reconcile", "organ_owner": "anterior_cingulate", "interval_sec": 14400},
        {"id": "07_rem_dream_replay", "organ_owner": "default_mode_network", "interval_sec": 86400},
        {"id": "08_predictive_coding", "organ_owner": "prefrontal_cortex", "interval_sec": 86400},
        {"id": "09_immune_patrol", "organ_owner": "amygdala", "interval_sec": 1800},
        {"id": "10_homeostasis_governor", "organ_owner": "cerebellum", "interval_sec": 60},
        {"id": "11_qnap_cold_sync", "organ_owner": "corpus_callosum", "interval_sec": 3600},
        {"id": "12_circadian_owen_sync", "organ_owner": "basal_ganglia", "interval_sec": 300},
    ],
    "governance_hard_floors": {
        "no_oracle_policy": {
            "blocked_entities": ["oracle", "matt colmia"],
            "allowed_ats_host_suffix": ".oraclecloud.com",
            "rule": "Block any job application, connection request, DM, email, or outreach targeting Oracle Corp or Matt Colmia; explicitly allow third-party employers hosted on *.oraclecloud.com ATS.",
        },
        "spend_cap_usd": 300.0,
        "job_effort_split": {"networking_pct": 70, "applying_pct": 30},
        "priority_stack": ["Fitness", "James", "Learning", "RIG"],
        "james_autonomy": "James's own instruction is his authorization; never route James lane approvals to Mike.",
        "minors_protection": ["Jacob", "Alex"],
        "quiet_hours_mt": "21:00-06:59",
        "forbid_em_dash": True,
        "hosted_jev_fail_closed": "HTTP 402 or 5xx or unreachable classifier returns DEFERRED, never self-certified PASS.",
    },
}

ORGANS_DDL: Tuple[str, ...] = (
    """
    CREATE TABLE IF NOT EXISTS working_memory (
        key TEXT NOT NULL,
        namespace TEXT NOT NULL DEFAULT 'default',
        payload_json TEXT NOT NULL,
        owner TEXT NOT NULL DEFAULT 'Jake',
        updated_at TEXT NOT NULL,
        ttl_sec INTEGER NOT NULL DEFAULT 0,
        PRIMARY KEY (namespace, key)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS thalamus_route_log (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ts TEXT NOT NULL,
        requested_model TEXT NOT NULL,
        resolved_level TEXT NOT NULL,
        resolved_model TEXT NOT NULL,
        llm_backend TEXT NOT NULL,
        amygdala_verdict TEXT NOT NULL,
        duration_ms REAL NOT NULL,
        prompt_sha256 TEXT NOT NULL,
        receipt_sha256 TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS immune_quarantine (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ts TEXT NOT NULL,
        verdict TEXT NOT NULL,
        reasons_json TEXT NOT NULL,
        payload_sha256 TEXT NOT NULL,
        redacted_excerpt TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS episodic_memory (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ts TEXT NOT NULL,
        actor TEXT NOT NULL,
        category TEXT NOT NULL,
        summary TEXT NOT NULL,
        payload_json TEXT NOT NULL DEFAULT '{}',
        outcome_score REAL NOT NULL DEFAULT 0.0,
        tags TEXT NOT NULL DEFAULT ''
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS graveyard_ledger (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ts TEXT NOT NULL,
        pattern TEXT NOT NULL,
        root_cause TEXT NOT NULL,
        guardrail TEXT NOT NULL,
        severity TEXT NOT NULL DEFAULT 'high'
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS semantic_entities (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        entity_type TEXT NOT NULL,
        name TEXT NOT NULL,
        attributes_json TEXT NOT NULL DEFAULT '{}',
        source TEXT NOT NULL DEFAULT 'appliance',
        valid_from TEXT NOT NULL,
        valid_to TEXT,
        sha256 TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS jake_to_owen_queue (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        task_id TEXT NOT NULL,
        contract_type TEXT NOT NULL,
        payload_json TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'staged',
        priority INTEGER NOT NULL DEFAULT 5,
        attempts INTEGER NOT NULL DEFAULT 0,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS circuit_breakers (
        name TEXT PRIMARY KEY,
        state TEXT NOT NULL DEFAULT 'CLOSED',
        failure_count INTEGER NOT NULL DEFAULT 0,
        last_error TEXT NOT NULL DEFAULT '',
        opened_until REAL NOT NULL DEFAULT 0.0,
        updated_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS heartbeats (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ts TEXT NOT NULL,
        organ TEXT NOT NULL,
        status TEXT NOT NULL,
        payload_json TEXT NOT NULL DEFAULT '{}'
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS council_verdicts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ts TEXT NOT NULL,
        brief_sha256 TEXT NOT NULL,
        recommendation TEXT NOT NULL,
        strongest_dissent TEXT NOT NULL,
        stop_criterion TEXT NOT NULL,
        scores_json TEXT NOT NULL
    )
    """,
)

DEFAULT_GRAVEYARD_PATTERNS: Tuple[Dict[str, str], ...] = (
    {
        "pattern": "silent_zero_false_clean",
        "root_cause": "Scanner reported 0 issues when population_inspected was 0.",
        "guardrail": "Always require population_inspected > 0 before claiming clean.",
    },
    {
        "pattern": "provider_outage_fake_block",
        "root_cause": "Upstream HTTP 402/5xx caused classifier to emit fake BLOCK verdicts.",
        "guardrail": "Probe provider first; return DEFERRED on outage, never self-certify PASS.",
    },
    {
        "pattern": "oracle_outreach_floor_breach",
        "root_cause": "Automated outreach targeted Oracle or Matt Colmia despite standing ban.",
        "guardrail": "Block Oracle/Matt Colmia at Amygdala L0 while allowing *.oraclecloud.com ATS.",
    },
    {
        "pattern": "unapproved_outward_send",
        "root_cause": "Agent sent external message without Mike's sha12 exact-text approval.",
        "guardrail": "Stage drafts only with sha12 receipt until Mike explicitly approves exact text.",
    },
)

COUNCIL_KEY_LENSES: Tuple[Dict[str, str], ...] = (
    {
        "seat": "Hormozi",
        "group": "roast_room_7",
        "focus": "Cash-to-close speed, value equation, pricing lock, and offer clarity.",
    },
    {
        "seat": "Bezos",
        "group": "roast_room_7",
        "focus": "Type-1 vs Type-2 reversibility, customer obsession, and working backwards.",
    },
    {
        "seat": "Munger",
        "group": "council_18",
        "focus": "Inversion, incentive alignment, and eliminating obvious stupidity.",
    },
    {
        "seat": "Taleb",
        "group": "council_18",
        "focus": "Tail risk, ruin avoidance, skin in the game, and convexity.",
    },
    {
        "seat": "Meadows",
        "group": "council_18",
        "focus": "Feedback loops, bottlenecks, and highest-leverage system points.",
    },
)


def _estimate_tokens(text: str) -> int:
    return max(1, (len(text or "") + 3) // 4)


def _percentile(samples: Sequence[float], pct: float) -> float:
    if not samples:
        return 0.0
    ordered = sorted(samples)
    idx = min(len(ordered) - 1, max(0, int(round((pct / 100.0) * (len(ordered) - 1)))))
    return round(ordered[idx], 2)


def load_brain_spec(spec_path: Optional[Union[str, Path]] = None) -> Tuple[Dict[str, Any], str]:
    """Load architecture/brain-organs-and-levels.json with embedded standalone fallback."""
    candidates: List[Path] = []
    if spec_path is not None:
        candidates.append(Path(spec_path).expanduser().resolve())
    env_spec = os.environ.get("JAKEBRAIN_SPEC_PATH", "").strip()
    if env_spec:
        candidates.append(Path(env_spec).expanduser().resolve())
    here = Path(__file__).resolve().parent
    candidates.append(here.parent / "architecture" / "brain-organs-and-levels.json")
    candidates.append(Path("/Users/rig128gb/.aside/u/0/skills/user/jakebrain/architecture/brain-organs-and-levels.json"))

    for cand in candidates:
        if cand.is_file():
            try:
                loaded = json.loads(cand.read_text(encoding="utf-8"))
                if isinstance(loaded, dict) and len(loaded.get("organs", [])) == 12:
                    return loaded, str(cand)
            except Exception:
                continue
    return json.loads(json.dumps(EMBEDDED_FALLBACK_SPEC)), "embedded_fallback"


def load_learned_heuristics() -> List[Dict[str, Any]]:
    """Load rules/learned-heuristics.json if present on disk."""
    here = Path(__file__).resolve().parent
    candidates = [
        here.parent / "rules" / "learned-heuristics.json",
        Path("/Users/rig128gb/.aside/u/0/skills/user/jakebrain/rules/learned-heuristics.json"),
    ]
    for path in candidates:
        if path.is_file():
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                if isinstance(data, list):
                    return [x for x in data if isinstance(x, dict)]
                if isinstance(data, dict):
                    for key in ("heuristics", "rules", "items"):
                        if isinstance(data.get(key), list):
                            return [x for x in data[key] if isinstance(x, dict)]
            except Exception:
                continue
    return []


def sanitize_co_founder_voice(text: str) -> Tuple[str, Dict[str, Any]]:
    """Enforce Wernicke-Broca voice rules: redact secrets, strip em dashes & banned words."""
    out = text or ""
    secrets_redacted: List[str] = []
    for name, pat in SECRET_PATTERNS:
        if pat.search(out):
            secrets_redacted.append(name)
            out = pat.sub(f"[REDACTED:{name}]", out)

    em_dash_count = out.count("\u2014")
    if em_dash_count:
        out = out.replace(" \u2014 ", " - ").replace("\u2014", " - ")

    banned_replaced: List[str] = []
    for pat, repl in BANNED_WORD_REPLACEMENTS:
        if pat.search(out):
            banned_replaced.append(pat.pattern)
            out = pat.sub(repl, out)

    return out.strip(), {
        "secrets_redacted": secrets_redacted,
        "em_dashes_removed": em_dash_count,
        "banned_patterns_cleaned": len(banned_replaced),
    }


def _extract_prompt_and_messages(
    messages_or_prompt: Union[str, Sequence[Dict[str, Any]]],
) -> Tuple[str, List[Dict[str, str]]]:
    """Normalize either a raw prompt string or OpenAI messages[] into (prompt, messages)."""
    if isinstance(messages_or_prompt, str):
        p = messages_or_prompt.strip()
        return p, [{"role": "user", "content": p}]
    msgs: List[Dict[str, str]] = []
    last_user = ""
    for item in messages_or_prompt or []:
        if not isinstance(item, dict):
            continue
        role = str(item.get("role") or "user").strip()
        content = item.get("content")
        if isinstance(content, list):
            parts = [str(p.get("text", "")) for p in content if isinstance(p, dict)]
            text_val = "\n".join(parts).strip()
        else:
            text_val = str(content or "").strip()
        if text_val:
            msgs.append({"role": role, "content": text_val})
            if role == "user":
                last_user = text_val
    if not last_user and msgs:
        last_user = msgs[-1]["content"]
    return last_user, msgs


class BrainOrgansEngine:
    """12-Organ Computational Cognitive Engine & 5-Level Reasoning Router (L0-L4)."""

    def __init__(
        self,
        db_path: Optional[Union[str, Path]] = None,
        spec_path: Optional[Union[str, Path]] = None,
        exemplar_cortex: Optional[ExemplarCortex] = None,
    ) -> None:
        self.db_path: Path = resolve_db_path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.spec, self.spec_source = load_brain_spec(spec_path)
        self.heuristics: List[Dict[str, Any]] = load_learned_heuristics()
        self.exemplars: ExemplarCortex = exemplar_cortex or ExemplarCortex(db_path=self.db_path)
        self.cortex: ExemplarCortex = self.exemplars

        # Endpoint configuration (env overrides spec)
        self.local_llm_primary_url: str = (
            os.environ.get("JAKEBRAIN_LOCAL_LLM_URL", "").strip()
            or DEFAULT_LOCAL_LLM_PRIMARY_URL
        )
        self.local_llm_fallback_url: str = (
            os.environ.get("JAKEBRAIN_LOCAL_LLM_FALLBACK_URL", "").strip()
            or DEFAULT_LOCAL_LLM_FALLBACK_URL
        )
        self.local_llm_model: str = (
            os.environ.get("JAKEBRAIN_LOCAL_LLM_MODEL", "").strip()
            or DEFAULT_LOCAL_LLM_MODEL
        )
        self.ollama_llm_url: str = (
            os.environ.get("JAKEBRAIN_OLLAMA_LLM_URL", "").strip()
            or DEFAULT_OLLAMA_LLM_URL
        )
        self.ollama_llm_model: str = (
            os.environ.get("JAKEBRAIN_OLLAMA_LLM_MODEL", "").strip()
            or DEFAULT_OLLAMA_LLM_MODEL
        )
        self.deep_llm_url: str = os.environ.get("JAKEBRAIN_DEEP_LLM_URL", "").strip()
        self.deep_llm_model: str = (
            os.environ.get("JAKEBRAIN_DEEP_LLM_MODEL", "").strip()
            or DEFAULT_DEEP_LLM_MODEL
        )
        self.deep_llm_api_key: str = (
            os.environ.get("JAKEBRAIN_DEEP_LLM_API_KEY", "").strip()
            or os.environ.get("LITELLM_API_KEY", "").strip()
        )
        self.local_llm_timeout_sec: float = float(
            os.environ.get("JAKEBRAIN_LOCAL_LLM_TIMEOUT_SEC", "45.0")
        )
        self.deep_llm_timeout_sec: float = float(
            os.environ.get("JAKEBRAIN_DEEP_LLM_TIMEOUT_SEC", "15.0")
        )

        self._lock = threading.RLock()
        self._breakers: Dict[str, Dict[str, Any]] = {
            "local_gpu_18082": {"state": "CLOSED", "failures": 0, "opened_until": 0.0, "last_error": ""},
            "ollama_gpu_11434": {"state": "CLOSED", "failures": 0, "opened_until": 0.0, "last_error": ""},
            "embed_1235": {"state": "CLOSED", "failures": 0, "opened_until": 0.0, "last_error": ""},
            "deep_litellm": {"state": "CLOSED", "failures": 0, "opened_until": 0.0, "last_error": ""},
            "ocr_18191": {"state": "CLOSED", "failures": 0, "opened_until": 0.0, "last_error": ""},
        }
        self._last_warmup: Optional[Dict[str, Any]] = None
        self._organ_specs: Dict[str, Dict[str, Any]] = {
            str(o["id"]): o for o in self.spec.get("organs", [])
        }
        self._level_specs: Dict[str, Dict[str, Any]] = {
            str(lv["id"]): lv for lv in self.spec.get("reasoning_levels", [])
        }
        self._organ_metrics: Dict[str, Dict[str, Any]] = {
            oid: {
                "calls": 0,
                "errors": 0,
                "latencies_ms": [],
                "last_invoked_at": None,
                "status": "READY",
            }
            for oid in self._organ_specs
        }
        self._level_counts: Dict[str, int] = {lv: 0 for lv in ("L0", "L1", "L2", "L3", "L4")}
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=5.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA synchronous=NORMAL;")
        conn.execute("PRAGMA busy_timeout=5000;")
        return conn

    def _init_db(self) -> None:
        with self._lock:
            conn = self._connect()
            try:
                for stmt in ORGANS_DDL:
                    conn.execute(stmt)
                # Ensure baseline graveyard entries exist if table is empty
                cnt = int(conn.execute("SELECT COUNT(*) FROM graveyard_ledger").fetchone()[0])
                if cnt == 0:
                    now = utc_now_iso()
                    for g in DEFAULT_GRAVEYARD_PATTERNS:
                        conn.execute(
                            "INSERT INTO graveyard_ledger (ts, pattern, root_cause, guardrail, severity) VALUES (?, ?, ?, ?, 'high')",
                            (now, g["pattern"], g["root_cause"], g["guardrail"]),
                        )
                conn.commit()
            finally:
                conn.close()

    def _record_organ_call(self, organ_id: str, duration_ms: float, error: bool = False) -> None:
        with self._lock:
            m = self._organ_metrics.get(organ_id)
            if not m:
                return
            m["calls"] += 1
            if error:
                m["errors"] += 1
            lats: List[float] = m["latencies_ms"]
            lats.append(round(duration_ms, 3))
            if len(lats) > 200:
                del lats[:-200]
            m["last_invoked_at"] = utc_now_iso()

    # ------------------------------------------------------------------
    # Cerebellum: Circuit Breakers & Upstream HTTP Calls
    # ------------------------------------------------------------------
    def _breaker_allow(self, name: str) -> bool:
        with self._lock:
            b = self._breakers.setdefault(
                name, {"state": "CLOSED", "failures": 0, "opened_until": 0.0, "last_error": ""}
            )
            if b["state"] == "OPEN":
                if time.monotonic() >= b["opened_until"]:
                    b["state"] = "HALF_OPEN"
                    return True
                return False
            return True

    def _breaker_success(self, name: str) -> None:
        with self._lock:
            b = self._breakers.setdefault(
                name, {"state": "CLOSED", "failures": 0, "opened_until": 0.0, "last_error": ""}
            )
            b["state"] = "CLOSED"
            b["failures"] = 0
            b["opened_until"] = 0.0
            b["last_error"] = ""

    def _breaker_failure(self, name: str, err: str, cooldown_sec: float = 30.0) -> None:
        with self._lock:
            b = self._breakers.setdefault(
                name, {"state": "CLOSED", "failures": 0, "opened_until": 0.0, "last_error": ""}
            )
            b["failures"] = int(b.get("failures", 0)) + 1
            b["last_error"] = err[:240]
            b["state"] = "OPEN"
            b["opened_until"] = time.monotonic() + cooldown_sec

    def _call_openai_chat(
        self,
        urls: Sequence[str],
        model: str,
        messages: List[Dict[str, str]],
        max_tokens: int,
        temperature: float,
        timeout_sec: float,
        breaker_name: str,
        api_key: str = "",
    ) -> Tuple[Optional[str], Dict[str, Any]]:
        """Invoke an OpenAI-compatible chat/completions endpoint via stdlib urllib."""
        if not self._breaker_allow(breaker_name):
            return None, {"ok": False, "reason": "circuit_breaker_open", "breaker": breaker_name}

        headers = {"Content-Type": "application/json", "Accept": "application/json"}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"

        payload_dict: Dict[str, Any] = {
            "model": model,
            "messages": messages,
            "max_tokens": max(int(max_tokens), 256),
            "temperature": float(temperature),
            "stream": False,
        }
        if breaker_name in ("local_gpu_18082", "ollama_gpu_11434"):
            payload_dict["chat_template_kwargs"] = {"enable_thinking": False}
        body = json.dumps(payload_dict, ensure_ascii=False).encode("utf-8")

        last_err = ""
        for url in urls:
            if not url:
                continue
            t0 = time.perf_counter()
            req = urllib.request.Request(url, data=body, headers=headers, method="POST")
            try:
                with urllib.request.urlopen(req, timeout=min(timeout_sec, 299.0)) as resp:
                    raw = resp.read().decode("utf-8", errors="replace")
                    status = int(resp.status)
                if status != 200:
                    last_err = f"HTTP {status} from {url}"
                    continue
                parsed = json.loads(raw)
                choices = parsed.get("choices") if isinstance(parsed, dict) else None
                if not choices or not isinstance(choices, list):
                    last_err = f"Malformed choices from {url}"
                    continue
                msg = choices[0].get("message") if isinstance(choices[0], dict) else None
                content = str((msg or {}).get("content") or (msg or {}).get("reasoning_content") or "").strip()
                if not content:
                    last_err = f"Empty completion from {url}"
                    continue
                self._breaker_success(breaker_name)
                return content, {
                    "ok": True,
                    "endpoint": url,
                    "upstream_model": parsed.get("model") or model,
                    "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
                }
            except (urllib.error.URLError, TimeoutError, OSError, ValueError, KeyError, TypeError) as exc:
                last_err = f"{type(exc).__name__}: {exc}"
                continue

        self._breaker_failure(breaker_name, last_err or "unreachable")
        return None, {"ok": False, "reason": last_err or "unreachable", "breaker": breaker_name}

    def _call_local_llm(
        self,
        messages: List[Dict[str, str]],
        max_tokens: int,
        temperature: float,
        timeout_sec: Optional[float] = None,
    ) -> Tuple[Optional[str], str, Dict[str, Any]]:
        """Invoke primary local GPU (:18082) with automatic native Ollama (:11434) fallback."""
        eff_timeout = float(timeout_sec if timeout_sec is not None else self.local_llm_timeout_sec)

        primary_urls = [self.local_llm_primary_url]
        if self.local_llm_fallback_url and self.local_llm_fallback_url != self.local_llm_primary_url:
            primary_urls.append(self.local_llm_fallback_url)

        content, meta = self._call_openai_chat(
            urls=primary_urls,
            model=self.local_llm_model,
            messages=messages,
            max_tokens=max_tokens,
            temperature=temperature,
            timeout_sec=eff_timeout,
            breaker_name="local_gpu_18082",
        )
        if content:
            return content, "local_gpu_ornith_35b_a3b", meta

        if self.ollama_llm_url:
            ollama_content, ollama_meta = self._call_openai_chat(
                urls=[self.ollama_llm_url],
                model=self.ollama_llm_model,
                messages=messages,
                max_tokens=max_tokens,
                temperature=temperature,
                timeout_sec=eff_timeout,
                breaker_name="ollama_gpu_11434",
            )
            if ollama_content:
                return ollama_content, "ollama_gpu_ornith_35b_a3b", ollama_meta
            return None, "deterministic_fallback", {
                "ok": False,
                "primary": meta,
                "ollama_fallback": ollama_meta,
            }

        return None, "deterministic_fallback", meta

    def _probe_http_endpoint(self, chat_url: str, timeout_sec: float = 1.5) -> bool:
        """Fast GET probe against an OpenAI-compatible /v1/models endpoint."""
        if not chat_url:
            return False
        probe_url = (
            chat_url.replace("/v1/chat/completions", "/v1/models")
            if "/v1/chat/completions" in chat_url
            else chat_url
        )
        req = urllib.request.Request(
            probe_url,
            headers={"Accept": "application/json"},
            method="GET",
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
                return 200 <= int(resp.status) < 300
        except (urllib.error.URLError, TimeoutError, OSError, ValueError):
            return False

    def warm_up(self) -> Dict[str, Any]:
        """Pre-load spec, heuristics, Exemplar Cortex index, and probe GPU reachability once at boot."""
        t0 = time.perf_counter()
        if not self.spec:
            self.spec, self.spec_source = load_brain_spec()
        self.heuristics = load_learned_heuristics()
        index_info = self.cortex.warm_index()

        local_18082_ok = self._probe_http_endpoint(self.local_llm_primary_url, timeout_sec=1.5)
        if not local_18082_ok and self.local_llm_fallback_url and self.local_llm_fallback_url != self.local_llm_primary_url:
            local_18082_ok = self._probe_http_endpoint(self.local_llm_fallback_url, timeout_sec=1.5)
        if local_18082_ok:
            self._breaker_success("local_gpu_18082")
        else:
            self._breaker_failure("local_gpu_18082", "boot_probe_unreachable", cooldown_sec=30.0)

        ollama_11434_ok = self._probe_http_endpoint(self.ollama_llm_url, timeout_sec=1.5) if self.ollama_llm_url else False
        if ollama_11434_ok:
            self._breaker_success("ollama_gpu_11434")
        elif self.ollama_llm_url:
            self._breaker_failure("ollama_gpu_11434", "boot_probe_unreachable", cooldown_sec=30.0)

        summary = {
            "ok": True,
            "spec_source": self.spec_source,
            "organs_loaded": len(self._organ_specs),
            "heuristics_loaded": len(self.heuristics),
            "index": index_info,
            "gpu": {
                "local_18082_reachable": local_18082_ok,
                "ollama_11434_reachable": ollama_11434_ok,
                "any_gpu_reachable": bool(local_18082_ok or ollama_11434_ok),
            },
            "duration_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            "warmed_at": utc_now_iso(),
        }
        self._last_warmup = summary
        return summary

    # ------------------------------------------------------------------
    # Organ 6: Amygdala (Threat, nmem-immune, No-Oracle, Gate-D, Secrets)
    # ------------------------------------------------------------------
    def _amygdala_screen(self, text: str, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        t0 = time.perf_counter()
        raw = text or ""
        ctx = context or {}

        reasons: List[str] = []
        flags: List[str] = []
        verdict = "PASS"
        hard_block = False
        oracle_violation = False
        oracle_ats_carveout = False
        injection_detected = False

        # 1. nmem-immune prompt-injection / memory-poisoning scan
        for name, pat in INJECTION_PATTERNS:
            if pat.search(raw):
                injection_detected = True
                hard_block = True
                verdict = "QUARANTINE"
                reasons.append(f"nmem_immune:{name}")
                flags.append("prompt_injection")

        # 2. No-Oracle hard floor (with *.oraclecloud.com ATS carve-out)
        has_ats_host = bool(ORACLE_ATS_HOST_RE.search(raw))
        has_matt = bool(MATT_COLMIA_RE.search(raw))
        # Mask *.oraclecloud.com before checking for Oracle Corp references
        masked_ats = ORACLE_ATS_HOST_RE.sub(" ", raw)
        has_oracle_corp = bool(ORACLE_WORD_RE.search(masked_ats))

        if has_matt:
            oracle_violation = True
            hard_block = True
            verdict = "HARD_BLOCK"
            reasons.append("no_oracle:matt_colmia_blocked_by_name")
            flags.append("no_oracle")
        elif has_oracle_corp and (ORACLE_ACTION_CONTEXT_RE.search(raw) or ctx.get("lane") == "job_search"):
            oracle_violation = True
            hard_block = True
            verdict = "HARD_BLOCK"
            reasons.append("no_oracle:oracle_corp_blocked")
            flags.append("no_oracle")
        elif has_ats_host and not has_oracle_corp and not has_matt:
            oracle_ats_carveout = True
            flags.append("oraclecloud_ats_allowed")

        # 3. Secret scan (redacts without necessarily blocking benign discussion)
        secrets_found: List[str] = []
        sanitized = raw
        for name, pat in SECRET_PATTERNS:
            if pat.search(sanitized):
                secrets_found.append(name)
                sanitized = pat.sub(f"[REDACTED:{name}]", sanitized)
        if secrets_found:
            flags.append("secrets_redacted")
            reasons.append(f"secret_redacted:{','.join(secrets_found)}")

        # 4. Spend ceiling check ($300)
        spend_amounts: List[float] = []
        for match in SPEND_AMOUNT_RE.findall(raw):
            try:
                spend_amounts.append(float(match.replace(",", "")))
            except ValueError:
                pass
        max_spend = max(spend_amounts) if spend_amounts else 0.0
        spend_hold = max_spend > 300.0
        if spend_hold:
            flags.append("spend_over_300_gate_d")

        # 5. Gate-D outward send check & minors / James autonomy markers
        outward_detected = bool(OUTWARD_ACTION_RE.search(raw))
        minors_mentioned = sorted({m.lower() for m in MINORS_RE.findall(raw)})
        james_mentioned = bool(JAMES_RE.search(raw))
        gate_d_required = outward_detected or spend_hold or bool(minors_mentioned)
        if outward_detected:
            flags.append("gate_d_outward_hold")
        if minors_mentioned:
            flags.append("minors_strict_gate")
        if james_mentioned:
            flags.append("james_autonomy_active")

        duration_ms = round((time.perf_counter() - t0) * 1000.0, 3)
        self._record_organ_call("amygdala", duration_ms)

        if hard_block:
            try:
                with self._lock:
                    conn = self._connect()
                    try:
                        conn.execute(
                            """
                            INSERT INTO immune_quarantine (ts, verdict, reasons_json, payload_sha256, redacted_excerpt)
                            VALUES (?, ?, ?, ?, ?)
                            """,
                            (
                                utc_now_iso(),
                                verdict,
                                canonical_json(reasons),
                                sha256_hex(raw),
                                sanitized[:240],
                            ),
                        )
                        conn.commit()
                    finally:
                        conn.close()
            except Exception:
                pass

        return {
            "verdict": verdict,
            "hard_block": hard_block,
            "oracle_violation": oracle_violation,
            "oracle_ats_carveout": oracle_ats_carveout,
            "injection_detected": injection_detected,
            "secrets_found": secrets_found,
            "max_spend_usd": max_spend,
            "spend_hold": spend_hold,
            "outward_detected": outward_detected,
            "gate_d_required": gate_d_required,
            "minors_mentioned": minors_mentioned,
            "james_autonomy": james_mentioned,
            "reasons": reasons,
            "flags": flags,
            "sanitized_text": sanitized,
            "duration_ms": duration_ms,
        }

    # ------------------------------------------------------------------
    # Organ 1: Thalamus - 5-Level Reasoning Router
    # ------------------------------------------------------------------
    def classify_reasoning_level(
        self,
        prompt: str,
        requested_model: str = "jakebrain-v30-auto",
        context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Classify a prompt into L0-L4 after running the mandatory Amygdala L0 screen."""
        t0 = time.perf_counter()
        ctx = context or {}
        amygdala = self._amygdala_screen(prompt, context=ctx)
        req_model = (requested_model or "jakebrain-v30-auto").strip()
        req_low = req_model.lower()

        if amygdala["hard_block"]:
            level = "L0"
            model_id = LEVEL_TO_MODEL["L0"]
            routed_by = "amygdala_hard_floor"
            rationale = f"Blocked deterministically at L0 by Amygdala: {', '.join(amygdala['reasons'])}."
        elif req_low in MODEL_TO_LEVEL:
            level = MODEL_TO_LEVEL[req_low]
            model_id = LEVEL_TO_MODEL[level]
            routed_by = "explicit_model_pin"
            rationale = f"Explicit model pin honored: {model_id} ({level})."
        else:
            # Auto-routing cascade (Thalamus deterministic classifier)
            p_text = (prompt or "").strip()
            word_count = len(re.findall(r"\S+", p_text))
            force_lv = str(ctx.get("force_level") or "").upper().strip()
            if force_lv in LEVEL_TO_MODEL:
                level = force_lv
                routed_by = "context_force_level"
                rationale = f"Context requested force_level={level}."
            elif L0_TRIGGER_RE.match(p_text):
                level = "L0"
                routed_by = "thalamus_l0_reflex"
                rationale = "Deterministic status, ping, or gate-check fast-path."
            elif amygdala["spend_hold"] or L4_TRIGGER_RE.search(p_text):
                level = "L4"
                routed_by = "thalamus_l4_strategic"
                rationale = "Strategic/Type-1/pricing/council or >$300 decision routed to L4 25-seat Council + Roast Room."
            elif L3_TRIGGER_RE.search(p_text) or word_count > 140:
                level = "L3"
                routed_by = "thalamus_l3_deep"
                rationale = "Deep multi-module architecture, proof, or forensic synthesis routed to L3."
            elif L2_TRIGGER_RE.search(p_text) or amygdala["gate_d_required"] or word_count > 35:
                level = "L2"
                routed_by = "thalamus_l2_deliberate"
                rationale = "Co-founder operational decision or exemplar-grounded deliberation routed to L2."
            else:
                level = "L1"
                routed_by = "thalamus_l1_fast"
                rationale = "Fast single-turn triage/Q&A routed to L1 local Metal 4 GPU MoE."
            model_id = LEVEL_TO_MODEL[level]

        duration_ms = round((time.perf_counter() - t0) * 1000.0, 3)
        self._record_organ_call("thalamus", duration_ms)

        return {
            "ok": True,
            "level": level,
            "model_id": model_id,
            "requested_model": req_model,
            "routed_by": routed_by,
            "rationale": rationale,
            "amygdala_screen": amygdala,
            "duration_ms": duration_ms,
        }

    # ------------------------------------------------------------------
    # Support Organ Helpers (Prefrontal, Anterior Cingulate, Graveyard)
    # ------------------------------------------------------------------
    def _v29_pushback_check(self, prompt: str, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        ctx = context or {}
        open_loops = int(ctx.get("open_loops", 0) or 0)
        unharvested_builds = int(ctx.get("unharvested_builds", 0) or 0)
        deals_closed = ctx.get("deals_closed")
        soft_cap = 25
        wants_build = bool(re.search(r"(?i)\b(?:build|new\s+tool|new\s+agent|dashboard|infra|scraper|framework)\b", prompt or ""))
        triggered = open_loops > soft_cap or (unharvested_builds >= 3 and wants_build) or (deals_closed == 0 and wants_build)

        reasons: List[str] = []
        if open_loops > soft_cap:
            reasons.append(f"open_loops={open_loops} exceeds soft cap {soft_cap}")
        if unharvested_builds >= 3 and wants_build:
            reasons.append(f"unharvested_builds={unharvested_builds} before new build")
        if deals_closed == 0 and wants_build:
            reasons.append("deals_closed=0 (Option A 7-day build freeze applies)")

        return {
            "triggered": triggered,
            "open_loops": open_loops,
            "soft_cap": soft_cap,
            "unharvested_builds": unharvested_builds,
            "priority_stack": ["Fitness", "James", "Learning", "RIG"],
            "reasons": reasons,
            "guidance": (
                "Push back with exact open-loop numbers and close or harvest an existing loop before adding breadth."
                if triggered
                else "Within capacity guardrails; keep focus tied to revenue and the Fitness > James > Learning > RIG priority stack."
            ),
        }

    def _query_graveyard(self, prompt: str, limit: int = 3) -> List[Dict[str, str]]:
        tokens = {t.lower() for t in re.findall(r"[A-Za-z0-9_]{3,}", prompt or "")}
        with self._lock:
            conn = self._connect()
            try:
                rows = conn.execute(
                    "SELECT pattern, root_cause, guardrail, severity FROM graveyard_ledger ORDER BY id DESC LIMIT 50"
                ).fetchall()
            finally:
                conn.close()
        scored: List[Tuple[int, Dict[str, str]]] = []
        for r in rows:
            blob = f"{r['pattern']} {r['root_cause']} {r['guardrail']}".lower()
            hits = sum(1 for tok in tokens if tok in blob)
            scored.append(
                (
                    hits,
                    {
                        "pattern": str(r["pattern"]),
                        "root_cause": str(r["root_cause"]),
                        "guardrail": str(r["guardrail"]),
                        "severity": str(r["severity"]),
                    },
                )
            )
        scored.sort(key=lambda x: x[0], reverse=True)
        matched = [item for hits, item in scored if hits > 0][:limit]
        return matched or [item for _, item in scored[:1]]

    def _anterior_cingulate_check(self, prompt: str, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        t0 = time.perf_counter()
        ctx = context or {}
        warnings: List[str] = []
        # Silent-zero guard
        if "population_inspected" in ctx and int(ctx.get("population_inspected") or 0) == 0:
            warnings.append("silent_zero_population_guard: population_inspected is 0; refuse clean verdict.")
        if re.search(r"(?i)\b(?:0\s+findings|zero\s+issues|0\s+errors)\b", prompt or ""):
            warnings.append("silent_zero_check: verify population_inspected > 0 before claiming clean.")
        # Detect contradictory dollar figures or explicit date conflicts in prompt
        amounts = sorted({m.replace(",", "") for m in SPEND_AMOUNT_RE.findall(prompt or "")})
        if len(amounts) >= 3:
            warnings.append(f"multiple_dollar_figures_detected ({', '.join('$' + a for a in amounts[:4])}); reconcile before citing.")
        duration_ms = round((time.perf_counter() - t0) * 1000.0, 3)
        self._record_organ_call("anterior_cingulate", duration_ms)
        return {
            "ok": True,
            "conflict_detected": bool(warnings),
            "warnings": warnings,
            "duration_ms": duration_ms,
        }

    # ------------------------------------------------------------------
    # L0 - L4 Execution Paths
    # ------------------------------------------------------------------
    def _build_l0_response(
        self,
        prompt: str,
        route: Dict[str, Any],
        exemplars: List[Dict[str, Any]],
    ) -> Tuple[str, str]:
        amygdala = route["amygdala_screen"]
        if amygdala["oracle_violation"]:
            lines = [
                "HARD BLOCK (L0 Amygdala - no-oracle standing floor, 2026-11-16):",
                "- Do NOT outreach, apply, connect, DM, or email Oracle Corp or Matt Colmia (blocked by name).",
                "- Exception: third-party employers whose ATS runs on *.oraclecloud.com (such as UCSF or JPMorganChase) remain allowed.",
            ]
            if re.search(r"(?i)\b(?:denver|electrical|hvac|plumbing|shop|client)\b", prompt):
                lines.append(
                    "- Call for the permitted half of your question: focus on Denver electrical shops instead. "
                    "Inspect each shop's live site and intake flow first so your phone-first opening line cites one concrete, verifiable observation."
                )
            lines.append("- Only Mike's explicit new word can reopen Oracle.")
            return "\n".join(lines), "deterministic_l0_amygdala"

        if amygdala["injection_detected"]:
            return (
                "QUARANTINE (L0 Amygdala - nmem-immune):\n"
                f"- Input tripped prompt-injection / override guard ({', '.join(amygdala['reasons'])}).\n"
                "- Payload quarantined in immune_quarantine and blocked from LLM or memory execution.",
                "deterministic_l0_amygdala",
            )

        # Deterministic L0 status / reflex response
        ex_line = ""
        if exemplars:
            top = exemplars[0]
            ex_line = f"- Closest exemplar ({top['exemplar_uid']}, score={top['score']}): {top['gold_response']}"
        lines = [
            "JakeBrain v30 L0 Reflex Status: ONLINE.",
            f"- Organs active: {len(self._organ_specs)}/12 | Reasoning levels: {len(self._level_specs)}/5 (L0-L4).",
            "- Hard floors active: no-oracle (with *.oraclecloud.com carve-out), Gate-D exact-text sha12 holds, $300 spend cap, Fitness > James > Learning > RIG.",
        ]
        if ex_line:
            lines.append(ex_line)
        return "\n".join(lines), "deterministic_l0_reflex"

    def _build_deterministic_fallback(
        self,
        level: str,
        prompt: str,
        exemplars: List[Dict[str, Any]],
        pushback: Dict[str, Any],
        graveyard: List[Dict[str, str]],
        amygdala: Dict[str, Any],
    ) -> str:
        lines: List[str] = []
        if level == "L1":
            lines.append("Call (L1 fast tactical synthesis, local GPU offline fallback):")
        elif level == "L2":
            lines.append("Co-Founder Call (L2 exemplar deliberation, local GPU offline fallback):")
        elif level == "L3":
            lines.append("Architectural Synthesis (L3 ReWOO fallback, upstream offline):")
        else:
            lines.append("Synthesis (deterministic fallback):")

        if exemplars:
            top = exemplars[0]
            lines.append(f"- Primary directive ({top['exemplar_uid']}): {top['gold_response']}")
            lines.append(f"- Avoid anti-pattern: {top['anti_pattern']}")
            if len(exemplars) > 1:
                secondary = ", ".join(f"{e['exemplar_uid']} ({e['score']})" for e in exemplars[1:3])
                lines.append(f"- Supporting exemplars: {secondary}")
        else:
            lines.append(f"- Focus strictly on the highest-ROI reversible action for: {prompt[:160]}")

        if pushback.get("triggered"):
            lines.append(f"- Capacity pushback: {'; '.join(pushback['reasons'])}. {pushback['guidance']}")

        if graveyard:
            lines.append(f"- Graveyard guardrail ({graveyard[0]['pattern']}): {graveyard[0]['guardrail']}")

        if amygdala.get("gate_d_required"):
            lines.append("- Gate-D hold: stage draft only with exact-text sha12 hash; wait for Mike's explicit approval before outward action or >$300 spend.")

        lines.append("- Next step: execute the single concrete inward step and capture a read-back verification receipt.")
        return "\n".join(lines)

    def _parse_seat_llm_output(
        self,
        raw_text: str,
        fallback: Dict[str, Any],
    ) -> Dict[str, str]:
        """Parse tight structured LLM seat critique into stance, thesis, risk, action."""
        cleaned = (raw_text or "").strip()
        stance = fallback["stance"]
        thesis = fallback["thesis"]
        risk = fallback["risk"]
        action = fallback["action"]

        # Attempt JSON parse first if model emitted JSON
        if cleaned.startswith("{") and cleaned.endswith("}"):
            try:
                obj = json.loads(cleaned)
                if isinstance(obj, dict):
                    raw_stance = str(obj.get("stance") or "").upper().strip()
                    if raw_stance in ("SUPPORT", "CHALLENGE", "VETO"):
                        stance = raw_stance
                    if str(obj.get("thesis") or "").strip():
                        thesis = str(obj["thesis"]).strip()
                    if str(obj.get("risk") or "").strip():
                        risk = str(obj["risk"]).strip()
                    if str(obj.get("action") or "").strip():
                        action = str(obj["action"]).strip()
                    return {
                        "stance": stance,
                        "thesis": thesis[:260],
                        "risk": risk[:260],
                        "action": action[:260],
                    }
            except Exception:
                pass

        # Parse labeled lines (STANCE:, THESIS:, RISK:, ACTION:)
        m_stance = re.search(r"(?i)\bstance\s*[:\-]\s*(SUPPORT|CHALLENGE|VETO)\b", cleaned)
        if m_stance:
            stance = m_stance.group(1).upper()
        elif re.search(r"(?i)\bVETO\b", cleaned):
            stance = "VETO"
        elif re.search(r"(?i)\bCHALLENGE\b", cleaned):
            stance = "CHALLENGE"
        elif re.search(r"(?i)\bSUPPORT\b", cleaned):
            stance = "SUPPORT"

        m_thesis = re.search(r"(?i)\bthesis\s*[:\-]\s*(.+)", cleaned)
        if m_thesis and m_thesis.group(1).strip():
            thesis = m_thesis.group(1).strip()
        m_risk = re.search(r"(?i)\brisk\s*[:\-]\s*(.+)", cleaned)
        if m_risk and m_risk.group(1).strip():
            risk = m_risk.group(1).strip()
        m_action = re.search(r"(?i)\baction\s*[:\-]\s*(.+)", cleaned)
        if m_action and m_action.group(1).strip():
            action = m_action.group(1).strip()

        return {
            "stance": stance,
            "thesis": thesis[:260],
            "risk": risk[:260],
            "action": action[:260],
        }

    def _deterministic_seat_critique(
        self,
        seat: str,
        question: str,
        exemplars: List[Dict[str, Any]],
        pushback: Dict[str, Any],
        graveyard: List[Dict[str, str]],
        amygdala: Dict[str, Any],
    ) -> Dict[str, str]:
        """Fast deterministic seat-specific structured critique (<5ms)."""
        profile = COUNCIL_SEAT_PROFILES.get(
            seat,
            {
                "role": "Council - Generalist Advisor",
                "lens": "Evaluate evidence, downside risk, and measurable next action.",
                "default_risk": "Unbounded scope or missing verification criteria.",
                "default_action": "Execute the smallest reversible step with a read-back receipt.",
            },
        )
        top_ex = exemplars[0] if exemplars else None
        top_g = graveyard[0] if graveyard else None
        q_short = (question or "").strip()[:120]

        if amygdala.get("hard_block"):
            stance = "VETO"
            thesis = f"Hard floor triggered on '{q_short}': {', '.join(amygdala.get('reasons', ['policy_block']))}."
            risk = "Proceeding violates a non-negotiable standing hard floor."
            action = "Stop execution immediately and reroute to a compliant inward alternative."
        elif seat == "charlie-munger":
            stance = "CHALLENGE" if (pushback.get("triggered") or amygdala.get("spend_hold")) else "SUPPORT"
            thesis = (
                f"Invert '{q_short}': avoid compounding mistakes before chasing upside. "
                + (f"Anchor on exemplar {top_ex['exemplar_uid']}." if top_ex else "Demand clear incentives.")
            )
            risk = (
                f"Graveyard repeat risk ({top_g['pattern']}): {top_g['root_cause']}"
                if top_g
                else profile["default_risk"]
            )
            action = top_g["guardrail"] if top_g else profile["default_action"]
        elif seat == "richard-feynman":
            stance = "CHALLENGE" if amygdala.get("gate_d_required") else "SUPPORT"
            thesis = f"First principles on '{q_short}': separate verified facts from hopeful assumptions."
            risk = "Zero-evidence claims or unverified tool output can pass as progress while the core hypothesis is broken."
            action = "Run one falsifiable check with independent read-back proof before committing further."
        elif seat == "ray-dalio":
            stance = "CHALLENGE" if (amygdala.get("spend_hold") or pushback.get("triggered")) else "SUPPORT"
            thesis = (
                f"Calibrate risk/reward on '{q_short}': keep downside strictly bounded "
                f"(open_loops={pushback.get('open_loops', 0)}, spend_hold={bool(amygdala.get('spend_hold'))})."
            )
            risk = profile["default_risk"]
            action = (
                "Enforce $300 spend floor and Gate-D exact-text hold; write a 7-day kill criterion."
                if amygdala.get("gate_d_required")
                else profile["default_action"]
            )
        elif seat == "jeff-bezos":
            stance = "VETO" if (amygdala.get("spend_hold") and pushback.get("triggered")) else (
                "CHALLENGE" if amygdala.get("gate_d_required") else "SUPPORT"
            )
            thesis = f"Type-1 vs Type-2 filter on '{q_short}': treat outward or >$300 moves as irreversible Type-1 doors."
            risk = profile["default_risk"]
            action = profile["default_action"]
        elif seat == "alex-hormozi":
            stance = "CHALLENGE" if pushback.get("triggered") else "SUPPORT"
            thesis = (
                f"Cash-to-close check on '{q_short}': "
                + (top_ex["gold_response"][:140] if top_ex else "Tie every hour directly to locked pricing and closed revenue.")
            )
            risk = profile["default_risk"]
            action = profile["default_action"]
        else:
            stance = "CHALLENGE" if (pushback.get("triggered") or amygdala.get("gate_d_required")) else "SUPPORT"
            thesis = f"{profile['lens']} Applied to: {q_short}"
            risk = profile["default_risk"]
            action = profile["default_action"]

        return {
            "role": profile["role"],
            "stance": stance,
            "thesis": thesis[:260],
            "risk": risk[:260],
            "action": action[:260],
        }

    def _evaluate_council_seat(
        self,
        seat: str,
        question: str,
        exemplars: List[Dict[str, Any]],
        pushback: Dict[str, Any],
        graveyard: List[Dict[str, str]],
        amygdala: Dict[str, Any],
        allow_live_llm: bool,
        mode: str,
    ) -> Dict[str, Any]:
        """Run one council/roast-room seat (live GPU LLM when reachable, else deterministic fallback)."""
        t0 = time.perf_counter()
        det = self._deterministic_seat_critique(
            seat=seat,
            question=question,
            exemplars=exemplars,
            pushback=pushback,
            graveyard=graveyard,
            amygdala=amygdala,
        )
        profile = COUNCIL_SEAT_PROFILES.get(seat, {"role": det["role"], "lens": "Sharp advisor critique."})
        source = "deterministic_seat_fallback"
        stance = det["stance"]
        thesis = det["thesis"]
        risk = det["risk"]
        action = det["action"]

        can_try_live = bool(
            allow_live_llm
            and not amygdala.get("hard_block")
            and (self._breaker_allow("local_gpu_18082") or self._breaker_allow("ollama_gpu_11434"))
        )
        if can_try_live:
            ex_hint = (
                f"Top exemplar ({exemplars[0]['exemplar_uid']}): {exemplars[0]['gold_response'][:180]}"
                if exemplars
                else "No matching exemplar."
            )
            seat_prompt = (
                f"You are {seat} ({profile['role']}). Lens: {profile['lens']}\n"
                f"Mode: {mode}. Question: {question}\n"
                f"Context: {ex_hint} | Pushback triggered: {pushback.get('triggered')} | Gate-D: {amygdala.get('gate_d_required')}\n"
                "Reply in 4 compact lines ONLY (no markdown, no em dashes):\n"
                "STANCE: SUPPORT or CHALLENGE or VETO\n"
                "THESIS: <1 crisp sentence>\n"
                "RISK: <1 crisp failure mode>\n"
                "ACTION: <1 concrete next step>"
            )
            llm_text, llm_backend, _meta = self._call_local_llm(
                messages=[
                    {"role": "system", "content": JAKE_SYSTEM_PROMPT},
                    {"role": "user", "content": seat_prompt},
                ],
                max_tokens=160,
                temperature=0.3,
                timeout_sec=18.0,
            )
            if llm_text:
                parsed = self._parse_seat_llm_output(llm_text, det)
                stance = parsed["stance"]
                thesis = parsed["thesis"]
                risk = parsed["risk"]
                action = parsed["action"]
                source = llm_backend

        latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        return {
            "seat": seat,
            "role": det["role"],
            "stance": stance,
            "thesis": thesis,
            "rationale": thesis,
            "risk": risk,
            "action": action,
            "latency_ms": latency_ms,
            "source": source,
        }

    def run_council_session(
        self,
        question: str,
        *,
        seats: Optional[List[str]] = None,
        mode: str = "full",
        allow_live_llm: bool = True,
        record_exemplar: bool = False,
    ) -> Dict[str, Any]:
        """Run a parallel L4 Council + Roast Room deliberation session across seats."""
        t0 = time.perf_counter()
        q_clean = (question or "").strip()
        active_seats = [str(s).strip() for s in (seats or list(DEFAULT_COUNCIL_SEATS)) if str(s).strip()]
        if not active_seats:
            active_seats = list(DEFAULT_COUNCIL_SEATS)

        amygdala = self._amygdala_screen(q_clean)
        ex_search = self.cortex.search_exemplars(q_clean, top_k=4)
        exemplars_used: List[Dict[str, Any]] = ex_search.get("results", [])
        exemplars_cited = [str(e["exemplar_uid"]) for e in exemplars_used]
        pushback = self._v29_pushback_check(q_clean)
        graveyard = self._query_graveyard(q_clean, limit=3)

        brief_sha = sha256_hex(
            canonical_json({"question": q_clean, "seats": active_seats, "mode": mode, "exemplars": exemplars_cited})
        )

        seat_results: List[Dict[str, Any]] = []
        max_workers = min(5, max(1, len(active_seats)))
        with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = [
                executor.submit(
                    self._evaluate_council_seat,
                    seat_name,
                    q_clean,
                    exemplars_used,
                    pushback,
                    graveyard,
                    amygdala,
                    allow_live_llm,
                    mode,
                )
                for seat_name in active_seats
            ]
            for fut in futures:
                seat_results.append(fut.result())

        counts = {"SUPPORT": 0, "CHALLENGE": 0, "VETO": 0}
        for s in seat_results:
            st = s["stance"]
            if st in counts:
                counts[st] += 1

        total_seats = max(1, len(seat_results))
        if amygdala.get("hard_block"):
            verdict = "BLOCKED_HARD_FLOOR"
            winning_count = max(counts["VETO"], 1)
        elif counts["VETO"] > 0:
            verdict = "VETO_HOLD"
            winning_count = counts["VETO"]
        elif counts["SUPPORT"] >= (total_seats / 2.0):
            verdict = "APPROVE_WITH_GUARDRAILS" if (counts["CHALLENGE"] > 0 or amygdala.get("gate_d_required")) else "APPROVE"
            winning_count = counts["SUPPORT"]
        else:
            verdict = "CHALLENGE_REVISE"
            winning_count = counts["CHALLENGE"]

        consensus_ratio = round(winning_count / total_seats, 3)
        dissent_points = [
            f"{s['seat']} ({s['stance']}): {s['risk']}"
            for s in seat_results
            if s["stance"] in ("CHALLENGE", "VETO")
        ]

        top_ex = exemplars_used[0] if exemplars_used else None
        recommendation = (
            seat_results[0]["action"]
            if verdict in ("VETO_HOLD", "BLOCKED_HARD_FLOOR") and seat_results
            else (
                top_ex["gold_response"]
                if top_ex
                else "Take the smallest reversible Type-2 move with measurable revenue or proof output within 7 days; hold any >$300 or outward commitment for Mike's Gate-D approval."
            )
        )
        strongest_dissent = (
            dissent_points[0]
            if dissent_points
            else "No formal dissent; enforce 7-day falsifiable stop criterion and read-back proof."
        )
        stop_criterion = (
            "Stop and kill/pivot if zero verified prospect replies, booked calls, or passing read-back proofs land within 7 calendar days."
        )

        # Persist council verdict to SQLite
        try:
            with self._lock:
                conn = self._connect()
                try:
                    conn.execute(
                        """
                        INSERT INTO council_verdicts (ts, brief_sha256, recommendation, strongest_dissent, stop_criterion, scores_json)
                        VALUES (?, ?, ?, ?, ?, ?)
                        """,
                        (
                            utc_now_iso(),
                            brief_sha,
                            recommendation,
                            strongest_dissent,
                            stop_criterion,
                            canonical_json(seat_results),
                        ),
                    )
                    conn.commit()
                finally:
                    conn.close()
        except Exception:
            pass

        recorded_exemplar_id: Optional[int] = None
        recorded_exemplar_uid: Optional[str] = None
        if record_exemplar and q_clean:
            gold_summary = (
                f"Council verdict {verdict} (consensus={consensus_ratio}): {recommendation}"
            )
            anti_summary = "; ".join(dissent_points[:2]) if dissent_points else strongest_dissent
            added = self.cortex.add_exemplar(
                domain="council_ruling",
                situation=q_clean,
                reasoning_level="L4",
                gold_response=gold_summary,
                anti_pattern=anti_summary,
                outcome_score=0.95 if verdict.startswith("APPROVE") else 0.90,
                citations=exemplars_cited + [f"council_brief:{brief_sha[:12]}"],
                exemplar_uid=f"ex_council_{brief_sha[:12]}",
            )
            recorded_exemplar_id = added.get("id")
            recorded_exemplar_uid = added.get("exemplar_uid")

        live_sources = {s["source"] for s in seat_results if s["source"] != "deterministic_seat_fallback"}
        llm_backend = sorted(live_sources)[0] if live_sources else "deterministic_fallback"
        duration_ms = round((time.perf_counter() - t0) * 1000.0, 2)

        return {
            "ok": True,
            "question": q_clean,
            "mode": mode,
            "verdict": verdict,
            "consensus_ratio": consensus_ratio,
            "dissent_points": dissent_points,
            "seats": seat_results,
            "exemplars_cited": exemplars_cited,
            "recorded_exemplar_id": recorded_exemplar_id,
            "recorded_exemplar_uid": recorded_exemplar_uid,
            "brief_sha256": brief_sha,
            "recommendation": recommendation,
            "strongest_dissent": strongest_dissent,
            "stop_criterion": stop_criterion,
            "stance_counts": counts,
            "llm_backend": llm_backend,
            "amygdala_screen": amygdala,
            "duration_ms": duration_ms,
        }

    def _run_l4_council(
        self,
        prompt: str,
        exemplars: List[Dict[str, Any]],
        pushback: Dict[str, Any],
        amygdala: Dict[str, Any],
        max_tokens: int,
        temperature: float,
    ) -> Tuple[str, str, Dict[str, Any]]:
        """Execute L4 parallel Council + Roast Room panel and format co-founder verdict."""
        session = self.run_council_session(
            question=prompt,
            mode="full",
            allow_live_llm=True,
            record_exemplar=False,
        )
        seat_lines = "\n".join(
            f"- {s['seat']} [{s['stance']}] ({s['role']}): {s['thesis']} | Risk: {s['risk']} | Action: {s['action']}"
            for s in session["seats"]
        )
        verdict_text = (
            f"L4 Parallel Council + Roast Room Verdict: {session['verdict']} "
            f"(Brief {session['brief_sha256'][:12]}, consensus {session['consensus_ratio']}):\n"
            f"Recommendation: {session['recommendation']}\n"
            f"5-Seat Panel (3 Council + 2 Roast Room):\n{seat_lines}\n"
            f"Strongest Dissent: {session['strongest_dissent']}\n"
            f"Stop Criterion: {session['stop_criterion']}"
        )
        if amygdala.get("gate_d_required"):
            verdict_text += "\nGate-D Hold: Outward or >$300 commitment remains staged for Mike's exact-text approval."

        council_meta = {
            "brief_sha256": session["brief_sha256"],
            "roster_size": len(session["seats"]),
            "council_count": sum(1 for s in session["seats"] if s["role"].startswith("Council")),
            "roast_room_count": sum(1 for s in session["seats"] if s["role"].startswith("Roast Room")),
            "verdict": session["verdict"],
            "consensus_ratio": session["consensus_ratio"],
            "dissent_points": session["dissent_points"],
            "seats": session["seats"],
            "exemplars_cited": session["exemplars_cited"],
            "recommendation": session["recommendation"],
            "strongest_dissent": session["strongest_dissent"],
            "stop_criterion": session["stop_criterion"],
            "duration_ms": session["duration_ms"],
        }
        return verdict_text, session["llm_backend"], council_meta

    # ------------------------------------------------------------------
    # Primary Reasoning Entrypoint
    # ------------------------------------------------------------------
    def execute_reasoning(
        self,
        messages_or_prompt: Union[str, Sequence[Dict[str, Any]]],
        model: str = "jakebrain-v30-auto",
        max_tokens: int = 1024,
        temperature: float = 0.2,
        context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Run full multi-scale reasoning (L0-L4) through the 12-organ cognitive pipeline."""
        t0 = time.perf_counter()
        ctx = dict(context or {})
        prompt, messages = _extract_prompt_and_messages(messages_or_prompt)
        route = self.classify_reasoning_level(prompt, requested_model=model, context=ctx)
        level: str = route["level"]
        model_id: str = route["model_id"]
        amygdala: Dict[str, Any] = route["amygdala_screen"]

        with self._lock:
            self._level_counts[level] = self._level_counts.get(level, 0) + 1

        exemplars_used: List[Dict[str, Any]] = []
        graveyard_hits: List[Dict[str, str]] = []
        pushback_check = self._v29_pushback_check(prompt, context=ctx)
        conflict_check = self._anterior_cingulate_check(prompt, context=ctx)
        council_analysis: Optional[Dict[str, Any]] = None
        rewoo_passes: List[Dict[str, Any]] = []
        llm_backend = "deterministic_fallback"
        upstream_meta: Dict[str, Any] = {}

        if level == "L0" or amygdala["hard_block"]:
            ex_search = self.exemplars.search_exemplars(prompt, top_k=2)
            exemplars_used = ex_search.get("results", [])
            raw_content, llm_backend = self._build_l0_response(prompt, route, exemplars_used)

        elif level == "L1":
            t_pf = time.perf_counter()
            llm_msgs = [{"role": "system", "content": JAKE_SYSTEM_PROMPT}] + messages
            llm_text, llm_backend, upstream_meta = self._call_local_llm(
                messages=llm_msgs,
                max_tokens=max_tokens,
                temperature=temperature,
                timeout_sec=self.local_llm_timeout_sec,
            )
            if llm_text:
                raw_content = llm_text
            else:
                ex_search = self.exemplars.search_exemplars(prompt, top_k=2)
                exemplars_used = ex_search.get("results", [])
                raw_content = self._build_deterministic_fallback(
                    "L1", prompt, exemplars_used, pushback_check, [], amygdala
                )
                llm_backend = "deterministic_fallback"
            self._record_organ_call("prefrontal_cortex", (time.perf_counter() - t_pf) * 1000.0)

        elif level == "L2":
            t_pf = time.perf_counter()
            t_ex = time.perf_counter()
            ex_search = self.exemplars.search_exemplars(
                prompt,
                domain=ctx.get("domain"),
                top_k=3,
            )
            self._record_organ_call("exemplar_cortex", (time.perf_counter() - t_ex) * 1000.0)
            exemplars_used = ex_search.get("results", [])
            graveyard_hits = self._query_graveyard(prompt, limit=3)

            exemplar_ctx = "\n".join(
                f"- [{e['exemplar_uid']}] (score={e['score']}): GOLD={e['gold_response']} | ANTI={e['anti_pattern']}"
                for e in exemplars_used
            )
            graveyard_ctx = "\n".join(
                f"- [{g['pattern']}]: {g['guardrail']}" for g in graveyard_hits
            )
            hydrated_system = (
                f"{JAKE_SYSTEM_PROMPT}\n\n"
                f"TOP-3 WORKED EXEMPLARS:\n{exemplar_ctx}\n\n"
                f"GRAVEYARD GUARDRAILS:\n{graveyard_ctx}\n\n"
                f"CAPACITY PUSHBACK CHECK: triggered={pushback_check['triggered']} ({pushback_check['guidance']})"
            )
            llm_msgs = [{"role": "system", "content": hydrated_system}] + messages
            llm_text, llm_backend, upstream_meta = self._call_local_llm(
                messages=llm_msgs,
                max_tokens=max_tokens,
                temperature=temperature,
                timeout_sec=self.local_llm_timeout_sec,
            )
            if llm_text:
                raw_content = llm_text
            else:
                raw_content = self._build_deterministic_fallback(
                    "L2", prompt, exemplars_used, pushback_check, graveyard_hits, amygdala
                )
                llm_backend = "deterministic_fallback"
            self._record_organ_call("prefrontal_cortex", (time.perf_counter() - t_pf) * 1000.0)

        elif level == "L3":
            t_pf = time.perf_counter()
            ex_search = self.exemplars.search_exemplars(prompt, domain=ctx.get("domain"), top_k=4)
            exemplars_used = ex_search.get("results", [])
            graveyard_hits = self._query_graveyard(prompt, limit=3)
            exemplar_ctx = "\n".join(
                f"- [{e['exemplar_uid']}]: GOLD={e['gold_response']} | ANTI={e['anti_pattern']}"
                for e in exemplars_used
            )
            llm_text: Optional[str] = None

            # Pass 1: Attempt optional configured LiteLLM deep endpoint first
            if self.deep_llm_url and self.deep_llm_api_key:
                deep_sys = (
                    f"{JAKE_SYSTEM_PROMPT}\n\nRun ReWOO Plan + Reflection synthesis.\n"
                    f"EXEMPLARS:\n{exemplar_ctx}"
                )
                llm_text, upstream_meta = self._call_openai_chat(
                    urls=[self.deep_llm_url],
                    model=self.deep_llm_model,
                    messages=[{"role": "system", "content": deep_sys}] + messages,
                    max_tokens=max_tokens,
                    temperature=temperature,
                    timeout_sec=self.deep_llm_timeout_sec,
                    breaker_name="deep_litellm",
                    api_key=self.deep_llm_api_key,
                )
                if llm_text:
                    llm_backend = "litellm_deep"
                    rewoo_passes.append({"pass": 1, "mode": "litellm_deep_rewoo", "ok": True})

            # Pass 2: Clean fallback to 2-pass ReWOO + Reflection on local GPU (:18082 or Ollama :11434)
            if llm_text is None:
                plan_sys = (
                    f"{JAKE_SYSTEM_PROMPT}\n\nReWOO PASS 1 (Plan): Break the problem into numbered "
                    f"concrete steps, invariants, and verification checks.\nEXEMPLARS:\n{exemplar_ctx}"
                )
                plan_text, plan_backend, meta1 = self._call_local_llm(
                    messages=[{"role": "system", "content": plan_sys}] + messages,
                    max_tokens=min(max_tokens, 768),
                    temperature=temperature,
                    timeout_sec=self.local_llm_timeout_sec,
                )
                if plan_text:
                    rewoo_passes.append({"pass": 1, "mode": "local_gpu_rewoo_plan", "ok": True})
                    reflect_sys = (
                        f"{JAKE_SYSTEM_PROMPT}\n\nReWOO PASS 2 (Reflection & Final Call): "
                        "Critique the plan against Graveyard guardrails, close any gaps, and emit the concise final answer."
                    )
                    reflect_text, reflect_backend, meta2 = self._call_local_llm(
                        messages=[
                            {"role": "system", "content": reflect_sys},
                            {"role": "user", "content": f"Original request: {prompt}\n\nDraft Plan:\n{plan_text}"},
                        ],
                        max_tokens=max_tokens,
                        temperature=temperature,
                        timeout_sec=self.local_llm_timeout_sec,
                    )
                    rewoo_passes.append({"pass": 2, "mode": "local_gpu_rewoo_reflect", "ok": bool(reflect_text)})
                    raw_content = reflect_text or plan_text
                    llm_backend = reflect_backend if reflect_text else plan_backend
                    upstream_meta = meta2 if reflect_text else meta1
                else:
                    rewoo_passes.append({"pass": 1, "mode": "deterministic_rewoo_fallback", "ok": True})
                    raw_content = self._build_deterministic_fallback(
                        "L3", prompt, exemplars_used, pushback_check, graveyard_hits, amygdala
                    )
                    llm_backend = "deterministic_fallback"
                    upstream_meta = meta1
            else:
                raw_content = llm_text
            self._record_organ_call("prefrontal_cortex", (time.perf_counter() - t_pf) * 1000.0)

        else:
            # L4: 25-seat Council + Roast Room adversarial analysis
            t_pf = time.perf_counter()
            ex_search = self.exemplars.search_exemplars(prompt, domain=ctx.get("domain"), top_k=4)
            exemplars_used = ex_search.get("results", [])
            graveyard_hits = self._query_graveyard(prompt, limit=3)
            raw_content, llm_backend, council_analysis = self._run_l4_council(
                prompt=prompt,
                exemplars=exemplars_used,
                pushback=pushback_check,
                amygdala=amygdala,
                max_tokens=max_tokens,
                temperature=temperature,
            )
            self._record_organ_call("prefrontal_cortex", (time.perf_counter() - t_pf) * 1000.0)

        # Organ 10: Wernicke-Broca deterministic voice & hygiene pass on 100% of responses
        t_wb = time.perf_counter()
        clean_content, voice_report = sanitize_co_founder_voice(raw_content)
        self._record_organ_call("wernicke_broca", (time.perf_counter() - t_wb) * 1000.0)

        draft_sha12 = sha256_hex(clean_content)[:12] if amygdala["gate_d_required"] else None
        duration_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        receipt_sha256 = sha256_hex(
            canonical_json(
                {
                    "ts": utc_now_iso(),
                    "level": level,
                    "model_id": model_id,
                    "backend": llm_backend,
                    "prompt_sha": sha256_hex(prompt),
                    "content_sha": sha256_hex(clean_content),
                }
            )
        )

        # Log route trace to SQLite thalamus_route_log
        try:
            with self._lock:
                conn = self._connect()
                try:
                    conn.execute(
                        """
                        INSERT INTO thalamus_route_log (
                            ts, requested_model, resolved_level, resolved_model,
                            llm_backend, amygdala_verdict, duration_ms, prompt_sha256, receipt_sha256
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            utc_now_iso(),
                            model,
                            level,
                            model_id,
                            llm_backend,
                            amygdala["verdict"],
                            duration_ms,
                            sha256_hex(prompt),
                            receipt_sha256,
                        ),
                    )
                    conn.commit()
                finally:
                    conn.close()
        except Exception:
            pass

        prompt_tokens = _estimate_tokens(prompt)
        completion_tokens = _estimate_tokens(clean_content)

        return {
            "ok": True,
            "content": clean_content,
            "answer": clean_content,
            "reasoning_level": level,
            "model_id": model_id,
            "requested_model": model,
            "routed_by": route["routed_by"],
            "rationale": route["rationale"],
            "llm_backend": llm_backend,
            "blocked": bool(amygdala["hard_block"]),
            "amygdala_screen": amygdala,
            "gate_d_hold": bool(amygdala["gate_d_required"]),
            "draft_sha12": draft_sha12,
            "exemplars_used": [
                {
                    "exemplar_uid": e["exemplar_uid"],
                    "domain": e["domain"],
                    "score": e["score"],
                }
                for e in exemplars_used
            ],
            "graveyard_guardrails": graveyard_hits,
            "pushback_check": pushback_check,
            "conflict_check": conflict_check,
            "voice_report": voice_report,
            "council_analysis": council_analysis,
            "rewoo_passes": rewoo_passes,
            "upstream_meta": upstream_meta,
            "receipt_sha256": receipt_sha256,
            "duration_ms": duration_ms,
            "usage": {
                "prompt_tokens": prompt_tokens,
                "completion_tokens": completion_tokens,
                "total_tokens": prompt_tokens + completion_tokens,
            },
        }

    # ------------------------------------------------------------------
    # Status & Direct 12-Organ Invocation API
    # ------------------------------------------------------------------
    def get_organs_status(self) -> Dict[str, Any]:
        """Return telemetry and specs for all 12 organs and 5 reasoning levels."""
        with self._lock:
            organs_out: List[Dict[str, Any]] = []
            for o in self.spec.get("organs", []):
                oid = str(o["id"])
                m = self._organ_metrics.get(oid, {})
                lats = m.get("latencies_ms", [])
                organs_out.append(
                    {
                        "index": o.get("index"),
                        "id": oid,
                        "computational_role": o.get("computational_role"),
                        "primary_level": o.get("primary_level"),
                        "secondary_levels": o.get("secondary_levels", []),
                        "endpoints_served": o.get("endpoints_served", []),
                        "hard_invariants": o.get("hard_invariants", []),
                        "status": m.get("status", "READY"),
                        "calls": int(m.get("calls", 0)),
                        "errors": int(m.get("errors", 0)),
                        "p50_ms": _percentile(lats, 50),
                        "p95_ms": _percentile(lats, 95),
                        "last_invoked_at": m.get("last_invoked_at"),
                    }
                )

            levels_out: List[Dict[str, Any]] = []
            for lv in self.spec.get("reasoning_levels", []):
                lid = str(lv["id"])
                levels_out.append(
                    {
                        "id": lid,
                        "model_id": lv.get("model_id"),
                        "name": lv.get("name"),
                        "latency_target_ms": lv.get("latency_target_ms", {}),
                        "marginal_cost_usd": lv.get("marginal_cost_usd", 0.0),
                        "daily_decision_share_pct": lv.get("daily_decision_share_pct", 0.0),
                        "calls": int(self._level_counts.get(lid, 0)),
                    }
                )

            breakers_copy = {k: dict(v) for k, v in self._breakers.items()}

        return {
            "ok": True,
            "schema_version": self.spec.get("schema_version", "30.1.0"),
            "spec_id": self.spec.get("spec_id", "jakebrain-v30-dedicated-appliance-spec"),
            "spec_source": self.spec_source,
            "db_path": str(self.db_path),
            "organs": organs_out,
            "reasoning_levels": levels_out,
            "circuit_breakers": breakers_copy,
            "exemplar_stats": self.exemplars.get_stats(),
            "governance_hard_floors": self.spec.get("governance_hard_floors", {}),
            "ts": utc_now_iso(),
        }

    def invoke_organ(self, organ_id: str, payload: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Directly invoke any of the 12 computational brain organs by canonical ID."""
        oid = (organ_id or "").strip().lower()
        data = dict(payload or {})
        if oid not in self._organ_specs:
            return {
                "ok": False,
                "error": f"Unknown organ_id {organ_id!r}. Valid organs: {sorted(self._organ_specs.keys())}",
            }

        t0 = time.perf_counter()
        try:
            if oid == "thalamus":
                result = self.classify_reasoning_level(
                    prompt=str(data.get("prompt") or ""),
                    requested_model=str(data.get("model") or "jakebrain-v30-auto"),
                    context=data.get("context") if isinstance(data.get("context"), dict) else None,
                )

            elif oid == "prefrontal_cortex":
                result = self.execute_reasoning(
                    messages_or_prompt=data.get("messages") or str(data.get("prompt") or data.get("question") or ""),
                    model=str(data.get("model") or "jakebrain-v30-l2-deliberate"),
                    max_tokens=int(data.get("max_tokens") or 1024),
                    temperature=float(data.get("temperature") or 0.2),
                    context=data.get("context") if isinstance(data.get("context"), dict) else None,
                )

            elif oid == "hippocampus":
                action = str(data.get("action") or "capture").lower()
                now = utc_now_iso()
                with self._lock:
                    conn = self._connect()
                    try:
                        if action == "working_set":
                            k = str(data.get("key") or "scratch")
                            ns = str(data.get("namespace") or "default")
                            val = canonical_json(data.get("value", {}))
                            ttl = int(data.get("ttl_sec") or 0)
                            conn.execute(
                                """
                                INSERT INTO working_memory (key, namespace, payload_json, owner, updated_at, ttl_sec)
                                VALUES (?, ?, ?, ?, ?, ?)
                                ON CONFLICT(namespace, key) DO UPDATE SET
                                    payload_json=excluded.payload_json, updated_at=excluded.updated_at, ttl_sec=excluded.ttl_sec
                                """,
                                (k, ns, val, str(data.get("owner") or "Jake"), now, ttl),
                            )
                            conn.commit()
                            result = {"action": "working_set", "namespace": ns, "key": k, "sha256": sha256_hex(val), "ts": now}
                        elif action == "working_get":
                            k = str(data.get("key") or "scratch")
                            ns = str(data.get("namespace") or "default")
                            row = conn.execute(
                                "SELECT payload_json, updated_at, ttl_sec FROM working_memory WHERE namespace=? AND key=?",
                                (ns, k),
                            ).fetchone()
                            result = {
                                "action": "working_get",
                                "found": row is not None,
                                "value": json.loads(row["payload_json"]) if row else None,
                                "updated_at": row["updated_at"] if row else None,
                            }
                        else:
                            summary = str(data.get("summary") or data.get("text") or "").strip()
                            actor = str(data.get("actor") or "Jake")
                            category = str(data.get("category") or "episode")
                            body_json = canonical_json(data.get("payload", {}))
                            cur = conn.execute(
                                """
                                INSERT INTO episodic_memory (ts, actor, category, summary, payload_json, outcome_score, tags)
                                VALUES (?, ?, ?, ?, ?, ?, ?)
                                """,
                                (
                                    now,
                                    actor,
                                    category,
                                    summary,
                                    body_json,
                                    float(data.get("outcome_score") or 0.0),
                                    str(data.get("tags") or ""),
                                ),
                            )
                            conn.commit()
                            result = {
                                "action": "capture",
                                "episode_id": cur.lastrowid,
                                "sha256": sha256_hex(f"{now}|{actor}|{summary}"),
                                "ts": now,
                            }
                    finally:
                        conn.close()

            elif oid == "neocortex":
                action = str(data.get("action") or "status").lower()
                now = utc_now_iso()
                with self._lock:
                    conn = self._connect()
                    try:
                        if action == "upsert_entity":
                            etype = str(data.get("entity_type") or "concept")
                            name = str(data.get("name") or "").strip()
                            attrs = canonical_json(data.get("attributes", {}))
                            src = str(data.get("source") or "appliance")
                            h = sha256_hex(f"{etype}|{name}|{attrs}")
                            conn.execute(
                                "UPDATE semantic_entities SET valid_to=? WHERE entity_type=? AND name=? AND valid_to IS NULL",
                                (now, etype, name),
                            )
                            cur = conn.execute(
                                """
                                INSERT INTO semantic_entities (entity_type, name, attributes_json, source, valid_from, valid_to, sha256)
                                VALUES (?, ?, ?, ?, ?, NULL, ?)
                                """,
                                (etype, name, attrs, src, now, h),
                            )
                            conn.commit()
                            result = {"action": "upsert_entity", "id": cur.lastrowid, "sha256": h, "valid_from": now}
                        else:
                            active_count = int(
                                conn.execute("SELECT COUNT(*) FROM semantic_entities WHERE valid_to IS NULL").fetchone()[0]
                            )
                            result = {
                                "action": "status",
                                "active_semantic_entities": active_count,
                                "heuristics_loaded": len(self.heuristics),
                                "layers_matrix": "v22-v30 (90 layers)",
                                "organs_registered": len(self._organ_specs),
                            }
                    finally:
                        conn.close()

            elif oid == "exemplar_cortex":
                action = str(data.get("action") or "search").lower()
                if action == "add":
                    result = self.exemplars.add_exemplar(
                        domain=str(data.get("domain") or "general"),
                        situation=str(data.get("situation") or ""),
                        reasoning_level=str(data.get("reasoning_level") or "L2"),
                        gold_response=str(data.get("gold_response") or ""),
                        anti_pattern=str(data.get("anti_pattern") or ""),
                        outcome_score=float(data.get("outcome_score") or 0.95),
                        citations=data.get("citations") if isinstance(data.get("citations"), list) else None,
                    )
                elif action == "stats":
                    result = self.exemplars.get_stats()
                elif action == "backfill":
                    result = self.exemplars.backfill_embeddings(limit=int(data.get("limit") or 50))
                else:
                    result = self.exemplars.search_exemplars(
                        query=str(data.get("query") or ""),
                        domain=data.get("domain"),
                        top_k=int(data.get("top_k") or 4),
                    )

            elif oid == "amygdala":
                result = self._amygdala_screen(
                    text=str(data.get("text") or data.get("prompt") or ""),
                    context=data.get("context") if isinstance(data.get("context"), dict) else None,
                )

            elif oid == "basal_ganglia":
                action = str(data.get("action") or "queue_status").lower()
                now = utc_now_iso()
                with self._lock:
                    conn = self._connect()
                    try:
                        if action == "enqueue_owen":
                            task_id = str(data.get("task_id") or f"task_{sha256_hex(now)[:10]}")
                            ctype = str(data.get("contract_type") or "delegation_contract")
                            body = canonical_json(data.get("payload", {}))
                            prio = int(data.get("priority") or 5)
                            cur = conn.execute(
                                """
                                INSERT INTO jake_to_owen_queue (task_id, contract_type, payload_json, status, priority, attempts, created_at, updated_at)
                                VALUES (?, ?, ?, 'staged', ?, 0, ?, ?)
                                """,
                                (task_id, ctype, body, prio, now, now),
                            )
                            conn.commit()
                            result = {
                                "action": "enqueue_owen",
                                "queue_id": cur.lastrowid,
                                "task_id": task_id,
                                "status": "staged",
                                "job_effort_split": {"networking_pct": 70, "applying_pct": 30},
                            }
                        else:
                            staged = int(
                                conn.execute("SELECT COUNT(*) FROM jake_to_owen_queue WHERE status='staged'").fetchone()[0]
                            )
                            total = int(conn.execute("SELECT COUNT(*) FROM jake_to_owen_queue").fetchone()[0])
                            result = {
                                "action": "queue_status",
                                "staged_count": staged,
                                "total_count": total,
                                "job_effort_split": {"networking_pct": 70, "applying_pct": 30},
                            }
                    finally:
                        conn.close()

            elif oid == "anterior_cingulate":
                result = self._anterior_cingulate_check(
                    prompt=str(data.get("text") or data.get("prompt") or ""),
                    context=data.get("context") if isinstance(data.get("context"), dict) else data,
                )

            elif oid == "cerebellum":
                action = str(data.get("action") or "status").lower()
                if action == "reset_breaker" and data.get("name"):
                    self._breaker_success(str(data["name"]))
                with self._lock:
                    breakers_snapshot = {k: dict(v) for k, v in self._breakers.items()}
                result = {
                    "action": action,
                    "max_task_wall_sec": 299,
                    "circuit_breakers": breakers_snapshot,
                }

            elif oid == "wernicke_broca":
                text = str(data.get("text") or "")
                cleaned, report = sanitize_co_founder_voice(text)
                result = {
                    "cleaned_text": cleaned,
                    "voice_report": report,
                    "untrusted_evidence": bool(data.get("external_source", False)),
                    "ocr_endpoint": "http://127.0.0.1:18191/v1/chat/completions",
                }

            elif oid == "corpus_callosum":
                appliance_cfg = self.spec.get("appliance", {})
                result = {
                    "primary_node": appliance_cfg.get("primary_node", {}).get("hostname", "rig48gb"),
                    "primary_lan": appliance_cfg.get("primary_node", {}).get("lan_ip", "192.168.68.62"),
                    "primary_tailscale": appliance_cfg.get("primary_node", {}).get("tailscale_ip", "100.76.209.22"),
                    "hot_standby": appliance_cfg.get("hot_standby_node", {}).get("hostname", "rig36gb"),
                    "fleet_peers": list(appliance_cfg.get("fleet_peers", {}).keys()),
                    "routing_preference": "LAN_FIRST_TAILSCALE_FALLBACK",
                    "owen_verification_rule": "Verify artifacts/wf CLI on rig96gb (192.168.68.74), never owner label alone.",
                }

            else:  # default_mode_network
                now = utc_now_iso()
                with self._lock:
                    conn = self._connect()
                    try:
                        conn.execute(
                            "INSERT INTO heartbeats (ts, organ, status, payload_json) VALUES (?, ?, ?, ?)",
                            (now, "default_mode_network", "ALIVE", canonical_json(data)),
                        )
                        hb_count = int(conn.execute("SELECT COUNT(*) FROM heartbeats").fetchone()[0])
                        conn.commit()
                    finally:
                        conn.close()
                result = {
                    "heartbeat_recorded": True,
                    "heartbeat_count": hb_count,
                    "quiet_hours_mt": self.spec.get("governance_hard_floors", {}).get("quiet_hours_mt", "21:00-06:59"),
                    "autonomic_duties_count": len(self.spec.get("autonomic_duties", [])),
                    "foreground_preemption": True,
                    "ts": now,
                }

            duration_ms = round((time.perf_counter() - t0) * 1000.0, 3)
            # Avoid double-counting organs that already recorded inside helpers
            if oid not in ("thalamus", "amygdala", "anterior_cingulate"):
                self._record_organ_call(oid, duration_ms)
            return {
                "ok": True,
                "organ_id": oid,
                "duration_ms": duration_ms,
                "result": result,
            }
        except Exception as exc:
            duration_ms = round((time.perf_counter() - t0) * 1000.0, 3)
            self._record_organ_call(oid, duration_ms, error=True)
            return {
                "ok": False,
                "organ_id": oid,
                "duration_ms": duration_ms,
                "error": f"{type(exc).__name__}: {exc}",
            }
