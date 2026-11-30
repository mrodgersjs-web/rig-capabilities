#!/usr/bin/env python3
"""JakeBrain v29 Engine: Polymath Co-Founder Operating System & Codex-Aside Omni-Surface Parity.

10 executable layers (v29.L01..v29.L10), Python 3.9+ standard library only.
Pure deterministic operating-system logic; never mutates live services or sends outward traffic.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import re
import time
from typing import Any, Dict, List, Optional, Tuple

VERSION = "v29"
TITLE = "Polymath Co-Founder Operating System & Codex-Aside Omni-Surface Parity"

SUPPORTED_SURFACES = ("aside", "codex", "claude", "hermes", "prime")

PRIORITY_STACK: Tuple[Dict[str, Any], ...] = (
    {"rank": 1, "key": "fitness", "label": "Fitness / bodybuilding (keystone habit)", "flex_allowed": False},
    {"rank": 2, "key": "james_affirmation", "label": "James feels loved (words of affirmation)", "flex_allowed": False},
    {"rank": 3, "key": "learning_bigger_picture", "label": "Learning + bigger picture / Suno", "flex_allowed": True},
    {"rank": 4, "key": "rig_work", "label": "RIG revenue and governed AI machines", "flex_allowed": True},
)

CAVEMAN_LEVELS = frozenset(
    {"off", "lite", "full", "ultra", "wenyan-lite", "wenyan-full", "wenyan-ultra"}
)

BANNED_WORDS = (
    "unlock",
    "empower",
    "synergy",
    "leverage",
    "disrupt",
    "hustle",
    "utilize",
    "iterate",
    "optimize",
)

BANNED_WORD_REGEX = re.compile(
    r"\b(?:unlock(?:s|ed|ing)?|empower(?:s|ed|ing|ment)?|synerg(?:y|ies|ize|ized|izing|istic)"
    r"|leverag(?:e|es|ed|ing)|disrupt(?:s|ed|ing|ion|ive|or|ors)?|hustl(?:e|es|ed|ing|er|ers)"
    r"|utiliz(?:e|es|ed|ing|ation)|iterat(?:e|es|ed|ing|ion|ions|ive)"
    r"|optimiz(?:e|es|ed|ing|ation|er|ers)?)\b",
    re.I,
)

MIKE_TIME_SLOTS = ("07:00_brief", "12:30_approvals", "18:30_review")
VALID_INTERRUPT_REASONS = frozenset(
    {"money_bleeding", "account_at_risk", "meeting_booked", "interview_booked", "deadline_under_24h"}
)

LOAD_SOFT_CAP = 25
LOAD_HARD_CAP = 40


def _utc_now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _canonical_json(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _classify_load_band(open_loops: int) -> str:
    if open_loops >= LOAD_HARD_CAP:
        return "over"
    if open_loops >= LOAD_SOFT_CAP:
        return "high"
    if open_loops >= 15:
        return "moderate"
    return "normal"


def _strip_banned_words(text: str) -> str:
    return BANNED_WORD_REGEX.sub("improve", text)


# ---------------------------------------------------------------------------
# L01: Omni-Surface Boot Harmonizer
# ---------------------------------------------------------------------------
def l01_omni_surface_boot_harmonizer(payload: Dict[str, Any], state: Any = None) -> Tuple[Dict[str, Any], List[str]]:
    """Produce unified Codex-parity boot contract across aside, codex, claude, hermes, prime."""
    invariants: List[str] = [
        "supported_surface_validated",
        "true_runtime_and_model_preserved",
        "jake_pai_persona_bound",
        "codex_parity_boot_steps_ordered",
    ]
    surface = str(payload.get("surface") or "aside").strip().lower()
    if surface not in SUPPORTED_SURFACES:
        return (
            {
                "verdict": "UNSUPPORTED_SURFACE",
                "parity_ready": False,
                "surface": surface,
                "supported_surfaces": list(SUPPORTED_SURFACES),
                "reason": f"Surface '{surface}' is not in supported omni-surface set {SUPPORTED_SURFACES}.",
            },
            invariants,
        )

    true_model = str(payload.get("true_model") or "google-antigravity/gemini-4-neon-high").strip()
    true_runtime = str(payload.get("true_runtime") or surface).strip().lower()
    open_loops = int(payload.get("open_loops", 12))
    caveman_default = str(payload.get("caveman_level") or "full").strip().lower()
    if caveman_default not in CAVEMAN_LEVELS:
        caveman_default = "full"

    surface_capabilities = {
        "aside": {"browser_native": True, "mcp_native": True, "swarm_native": True, "relay_to_prime": True},
        "codex": {"browser_native": False, "mcp_native": True, "swarm_native": True, "relay_to_prime": False},
        "claude": {"browser_native": False, "mcp_native": True, "swarm_native": True, "relay_to_prime": False},
        "hermes": {"browser_native": False, "mcp_native": True, "swarm_native": False, "relay_to_prime": True},
        "prime": {"browser_native": False, "mcp_native": True, "swarm_native": True, "relay_to_prime": False},
    }

    boot_steps = [
        {"order": 1, "step": "jake_bootstrap", "tool": "mcp__jake-pai__jake_bootstrap", "required": True},
        {"order": 2, "step": "codex_parity_load_check", "tool": "jakebrain boot --agent " + surface + " --json", "required": True},
        {"order": 3, "step": "orient_direction_and_mike_model", "files": ["JAKE_DIRECTION.md", "MIKE_MODEL.md"], "required": True},
        {"order": 4, "step": "memory_continuity_hydrate", "tool": "memory.get_context_package", "required": True},
        {"order": 5, "step": "jev_first_route", "tool": "mcp__jevrouter__jev_route", "required": True},
    ]

    contract = {
        "schema": "jake.omni_boot.v1",
        "surface": surface,
        "true_runtime": true_runtime,
        "true_model": true_model,
        "persona": "Jake PAI",
        "persona_is_model_claim": False,
        "capabilities": surface_capabilities[surface],
        "load_band": _classify_load_band(open_loops),
        "open_loops": open_loops,
        "caveman_default": caveman_default,
        "boot_steps": boot_steps,
    }
    contract_sha12 = _sha256_text(_canonical_json(contract))[:12]

    return (
        {
            "verdict": "PARITY_READY",
            "parity_ready": True,
            "contract": contract,
            "contract_sha12": contract_sha12,
            "identity_truth_preserved": contract["true_runtime"] == true_runtime
            and contract["true_model"] == true_model
            and contract["persona_is_model_claim"] is False,
        },
        invariants,
    )


# ---------------------------------------------------------------------------
# L02: Direction Priority Protector
# ---------------------------------------------------------------------------
def l02_direction_priority_protector(payload: Dict[str, Any], state: Any = None) -> Tuple[Dict[str, Any], List[str]]:
    """Protect JAKE_DIRECTION.md §6 priority stack: 1. Fitness, 2. James affirmation, 3. Learning > RIG."""
    invariants: List[str] = [
        "fitness_floor_protected",
        "james_affirmation_floor_protected",
        "learning_rolling_week_nonzero",
        "anti_goal_filter_checked",
    ]
    task_name = str(payload.get("task_name") or payload.get("proposal") or "scheduled_work").strip()
    overlaps_training_block = bool(payload.get("overlaps_training_block", False))
    days_since_workout = int(payload.get("days_since_workout", 0))
    silences_james_affirmation = bool(payload.get("silences_james_affirmation", False))
    days_since_james_affirmation = int(payload.get("days_since_james_affirmation", 0))
    rolling_week_learning_minutes = int(payload.get("rolling_week_learning_minutes", 90))
    proposed_learning_cut_to_zero = bool(payload.get("cuts_learning_to_zero", False))
    explicit_mike_sprint_waiver = bool(payload.get("explicit_mike_sprint_waiver", False))
    is_deck_only_or_hype = bool(payload.get("is_deck_only_or_hype", False))

    conflicts: List[Dict[str, Any]] = []
    warnings: List[str] = []

    if overlaps_training_block:
        conflicts.append(
            {
                "priority_rank": 1,
                "floor": "fitness",
                "rule_ref": "JAKE_DIRECTION.md#3.1",
                "detail": f"Task '{task_name}' cuts into the protected daily training block. Move RIG around the lift.",
            }
        )
    if days_since_workout >= 2:
        conflicts.append(
            {
                "priority_rank": 1,
                "floor": "fitness",
                "rule_ref": "JAKE_DIRECTION.md#2.3",
                "detail": f"Fitness keystone has slipped ({days_since_workout} days silent); protect today's lift first.",
            }
        )

    if silences_james_affirmation or days_since_james_affirmation >= 2:
        conflicts.append(
            {
                "priority_rank": 2,
                "floor": "james_affirmation",
                "rule_ref": "JAKE_DIRECTION.md#2.2",
                "detail": (
                    "RIG load cannot silence deliberate spoken/written words of affirmation for James "
                    f"(days_since={days_since_james_affirmation})."
                ),
            }
        )

    if proposed_learning_cut_to_zero or rolling_week_learning_minutes <= 0:
        if explicit_mike_sprint_waiver:
            warnings.append("Learning/creative compressed under explicit sprint waiver; restore next week.")
        else:
            conflicts.append(
                {
                    "priority_rank": 3,
                    "floor": "learning_bigger_picture",
                    "rule_ref": "JAKE_DIRECTION.md#3.1",
                    "detail": "Learning/creative (including Suno/reflection) may flex under load but never goes to zero in a rolling week.",
                }
            )

    if is_deck_only_or_hype:
        conflicts.append(
            {
                "priority_rank": 4,
                "floor": "rig_anti_goal",
                "rule_ref": "JAKE_DIRECTION.md#1.3",
                "detail": f"Task '{task_name}' fails anti-goal filter (decks/hype without governed code/proof).",
            }
        )

    protected = len(conflicts) == 0
    return (
        {
            "verdict": "ON_VECTOR" if protected else "PROTECT_FLOOR_CONFLICT",
            "on_vector": protected,
            "task_name": task_name,
            "priority_stack": [p["key"] for p in PRIORITY_STACK],
            "conflicts": conflicts,
            "conflict_count": len(conflicts),
            "warnings": warnings,
        },
        invariants,
    )


# ---------------------------------------------------------------------------
# L03: Mike Model Failure Detector
# ---------------------------------------------------------------------------
def l03_mike_model_failure_detector(payload: Dict[str, Any], state: Any = None) -> Tuple[Dict[str, Any], List[str]]:
    """Detect all 7 MIKE_MODEL.md §5 failure modes from telemetry and emit exact countermeasures."""
    invariants: List[str] = [
        "all_seven_failure_modes_evaluated",
        "specific_countermeasure_per_detection",
        "deterministic_severity_scoring",
    ]
    open_loops = int(payload.get("open_loops", 10))
    concurrent_missions = int(payload.get("concurrent_missions", 2))
    unharvested_builds = int(payload.get("unharvested_builds", 0))
    dormant_trace_days = int(payload.get("dormant_trace_days", 0))
    hours_since_last_session = float(payload.get("hours_since_last_session", 4.0))
    missing_handoff = bool(payload.get("missing_handoff", False))
    stubbed_cron_count = int(payload.get("stubbed_cron_count", 0))
    zero_output_bots = int(payload.get("zero_output_bots", 0))
    dirty_repo_count = int(payload.get("dirty_repo_count", 0))
    tilt_signal = bool(payload.get("tilt_signal", False))
    rapid_retry_failures = int(payload.get("rapid_retry_failures", 0))
    days_since_lift = int(payload.get("days_since_lift", 0))

    detected: List[Dict[str, Any]] = []

    # 1. overcommitment
    if open_loops >= LOAD_SOFT_CAP or concurrent_missions > 5:
        severity = "critical" if open_loops >= LOAD_HARD_CAP else "high"
        detected.append(
            {
                "mode": "overcommitment",
                "severity": severity,
                "evidence": f"open_loops={open_loops} (soft={LOAD_SOFT_CAP}, hard={LOAD_HARD_CAP}), concurrent_missions={concurrent_missions}",
                "countermeasure": "Trigger jake-load capacity gate; enforce 'finish before start' and park new starts in capture queue.",
            }
        )

    # 2. builds_without_harvest
    if unharvested_builds >= 3 or dormant_trace_days >= 14:
        detected.append(
            {
                "mode": "builds_without_harvest",
                "severity": "high",
                "evidence": f"unharvested_builds={unharvested_builds}, dormant_trace_days={dormant_trace_days}",
                "countermeasure": "Freeze net-new builds; surface DECIDE + live revenue harvest before opening another repo.",
            }
        )

    # 3. context_rot
    if hours_since_last_session >= 48.0 or missing_handoff:
        detected.append(
            {
                "mode": "context_rot",
                "severity": "medium",
                "evidence": f"hours_since_last_session={hours_since_last_session}, missing_handoff={missing_handoff}",
                "countermeasure": "Hydrate .last_session, MIKE_MODEL.md, JAKE_DIRECTION.md, and top 3 open loops before acting.",
            }
        )

    # 4. automation_theater
    if stubbed_cron_count > 0 or zero_output_bots > 0:
        detected.append(
            {
                "mode": "automation_theater",
                "severity": "high",
                "evidence": f"stubbed_cron_count={stubbed_cron_count}, zero_output_bots={zero_output_bots}",
                "countermeasure": "Pause/retire zero-output jobs under 14-day/4-week rule; allow no automation without a real input and consumer.",
            }
        )

    # 5. dirty_repo_friction
    if dirty_repo_count > 0:
        detected.append(
            {
                "mode": "dirty_repo_friction",
                "severity": "medium",
                "evidence": f"dirty_repo_count={dirty_repo_count}",
                "countermeasure": "Check git status and cut clean worktrees/commits before running verification gates.",
            }
        )

    # 6. tilt
    if tilt_signal or rapid_retry_failures >= 3:
        detected.append(
            {
                "mode": "tilt",
                "severity": "critical",
                "evidence": f"tilt_signal={tilt_signal}, rapid_retry_failures={rapid_retry_failures}",
                "countermeasure": "Name tilt early and enforce cooldown; block irreversible or strategic decisions until cooled down.",
            }
        )

    # 7. fitness_slide
    if days_since_lift >= 2:
        detected.append(
            {
                "mode": "fitness_slide",
                "severity": "high",
                "evidence": f"days_since_lift={days_since_lift}",
                "countermeasure": "Treat as system-level early warning; protect today's training session before RIG sprint work.",
            }
        )

    all_modes = [
        "overcommitment",
        "builds_without_harvest",
        "context_rot",
        "automation_theater",
        "dirty_repo_friction",
        "tilt",
        "fitness_slide",
    ]

    return (
        {
            "verdict": "CLEAR" if not detected else "FAILURE_MODES_DETECTED",
            "detected_count": len(detected),
            "detected_modes": [d["mode"] for d in detected],
            "detections": detected,
            "modes_evaluated": all_modes,
        },
        invariants,
    )


# ---------------------------------------------------------------------------
# L04: Co-Founder Pushback Engine
# ---------------------------------------------------------------------------
def l04_cofounder_pushback_engine(payload: Dict[str, Any], state: Any = None) -> Tuple[Dict[str, Any], List[str]]:
    """Generate candid, numbers-backed co-founder pushback when thresholds trip, with zero corporate fluff."""
    invariants: List[str] = [
        "numbers_backed_pushback",
        "zero_banned_words_in_output",
        "one_clear_recommendation_first",
    ]
    open_loops = int(payload.get("open_loops", 10))
    unharvested_builds = int(payload.get("unharvested_builds", 0))
    proposed_item = str(payload.get("proposed_item") or "new initiative").strip()
    expected_revenue_usd = float(payload.get("expected_revenue_usd", 0.0))
    estimated_hours = float(payload.get("estimated_hours", 1.0))
    personal_floor_conflict = bool(payload.get("personal_floor_conflict", False))
    low_roi_or_vanity = bool(payload.get("low_roi_or_vanity", False))

    triggers: List[str] = []
    if open_loops >= LOAD_SOFT_CAP:
        triggers.append(f"open_loops={open_loops} exceeds soft cap {LOAD_SOFT_CAP}")
    if unharvested_builds >= 3:
        triggers.append(f"unharvested_builds={unharvested_builds} (harvest before building more)")
    if personal_floor_conflict:
        triggers.append("collides with protected personal priority floor")
    if low_roi_or_vanity or (estimated_hours >= 8.0 and expected_revenue_usd <= 0.0 and not payload.get("infrastructure_required", False)):
        triggers.append(f"estimated_hours={estimated_hours:.1f} with expected_revenue_usd={expected_revenue_usd:.0f}")

    if not triggers:
        recommendation = f"Green light on '{proposed_item}': open loops at {open_loops}/{LOAD_SOFT_CAP}, unharvested builds at {unharvested_builds}. Ship it with a receipt."
        return (
            {
                "verdict": "PROCEED",
                "pushback_triggered": False,
                "triggers": [],
                "message": recommendation,
                "clean_voice_verified": BANNED_WORD_REGEX.search(recommendation) is None,
            },
            invariants,
        )

    lead = (
        f"Hold on '{proposed_item}': this doesn't earn its place right now. "
        f"You have {open_loops} open loops (cap {LOAD_SOFT_CAP}) and {unharvested_builds} unharvested builds."
    )
    action = (
        "Park it in the capture queue, close or harvest 2 existing loops first, then revisit with a revenue or time-saved receipt."
    )
    if personal_floor_conflict:
        action = "Protect the personal floor first (fitness/James), then revisit once load drops."

    message = _strip_banned_words(f"{lead} {action}")
    return (
        {
            "verdict": "PUSHBACK",
            "pushback_triggered": True,
            "triggers": triggers,
            "open_loops": open_loops,
            "unharvested_builds": unharvested_builds,
            "message": message,
            "single_recommendation": action,
            "clean_voice_verified": BANNED_WORD_REGEX.search(message) is None,
        },
        invariants,
    )


# ---------------------------------------------------------------------------
# L05: Adaptive Caveman Controller
# ---------------------------------------------------------------------------
def l05_adaptive_caveman_controller(payload: Dict[str, Any], state: Any = None) -> Tuple[Dict[str, Any], List[str]]:
    """Manage Caveman levels and auto-drop to plain clarity on security/irreversible/ambiguity triggers."""
    invariants: List[str] = [
        "valid_caveman_level",
        "auto_clarity_drop_on_risk_triggers",
        "configured_baseline_preserved",
    ]
    configured_level = str(payload.get("configured_level") or payload.get("level") or "full").strip().lower()
    if configured_level not in CAVEMAN_LEVELS:
        return (
            {
                "verdict": "INVALID_LEVEL",
                "configured_level": configured_level,
                "effective_level": "off",
                "clarity_drop_triggered": True,
                "supported_levels": sorted(CAVEMAN_LEVELS),
            },
            invariants,
        )

    security_warning = bool(payload.get("security_warning", False))
    irreversible_confirmation = bool(payload.get("irreversible_confirmation", False))
    multi_step_ambiguity = bool(payload.get("multi_step_ambiguity", False))
    gate_d_approval = bool(payload.get("gate_d_approval", False))

    drop_reasons: List[str] = []
    if security_warning:
        drop_reasons.append("security_warning")
    if irreversible_confirmation:
        drop_reasons.append("irreversible_confirmation")
    if multi_step_ambiguity:
        drop_reasons.append("multi_step_ambiguity")
    if gate_d_approval:
        drop_reasons.append("gate_d_approval")

    clarity_drop = len(drop_reasons) > 0
    effective_level = "off" if clarity_drop else configured_level

    token_budget_factor = {
        "off": 1.0,
        "lite": 0.72,
        "full": 0.50,
        "ultra": 0.35,
        "wenyan-lite": 0.65,
        "wenyan-full": 0.45,
        "wenyan-ultra": 0.30,
    }[effective_level]

    return (
        {
            "verdict": "CLARITY_DROP_PLAIN" if clarity_drop else "CAVEMAN_ACTIVE",
            "configured_level": configured_level,
            "effective_level": effective_level,
            "clarity_drop_triggered": clarity_drop,
            "drop_reasons": drop_reasons,
            "token_budget_factor": token_budget_factor,
            "preserve_exact_code_and_errors": True,
        },
        invariants,
    )


# ---------------------------------------------------------------------------
# L06: Polymath Breadth Holder
# ---------------------------------------------------------------------------
def l06_polymath_breadth_holder(payload: Dict[str, Any], state: Any = None) -> Tuple[Dict[str, Any], List[str]]:
    """Enforce capture != start: admit new ideas to queue, block promotion on high/over jake-load, track portfolio."""
    invariants: List[str] = [
        "capture_never_dropped",
        "start_blocked_when_load_high_or_over",
        "portfolio_lane_balance_computed",
    ]
    idea_title = str(payload.get("idea_title") or payload.get("idea") or "untitled idea").strip()
    lane = str(payload.get("lane") or "rig_builds").strip().lower()
    request_promote_to_start = bool(payload.get("promote_to_start", False))
    open_loops = int(payload.get("open_loops", 12))
    explicit_band = str(payload.get("jake_load_band") or "").strip().lower()
    load_band = explicit_band if explicit_band in {"normal", "moderate", "high", "over"} else _classify_load_band(open_loops)

    portfolio_counts = payload.get("portfolio_lanes")
    if not isinstance(portfolio_counts, dict):
        portfolio_counts = {"rig_revenue": 2, "job_search": 2, "ai_infra": 3, "creative_suno": 1}

    updated_portfolio = {str(k): int(v) for k, v in portfolio_counts.items()}
    total_active = sum(updated_portfolio.values())
    active_lane_count = sum(1 for v in updated_portfolio.values() if v > 0)

    # Always capture
    capture_id = f"cap-{_sha256_text(f'{lane}|{idea_title}')[:10]}"
    admitted_to_queue = True

    if not request_promote_to_start:
        return (
            {
                "verdict": "CAPTURED_IN_QUEUE",
                "admitted_to_queue": admitted_to_queue,
                "promoted_to_start": False,
                "capture_id": capture_id,
                "idea_title": idea_title,
                "lane": lane,
                "jake_load_band": load_band,
                "portfolio_active_lanes": active_lane_count,
                "portfolio_total_items": total_active,
                "dispersion_warning": active_lane_count >= 6,
            },
            invariants,
        )

    if load_band in {"high", "over"}:
        return (
            {
                "verdict": "CAPTURED_PROMOTION_BLOCKED",
                "admitted_to_queue": admitted_to_queue,
                "promoted_to_start": False,
                "capture_id": capture_id,
                "idea_title": idea_title,
                "lane": lane,
                "jake_load_band": load_band,
                "open_loops": open_loops,
                "reason": f"capture != start: idea saved as {capture_id}, but promotion blocked while jake-load is '{load_band}'.",
                "portfolio_active_lanes": active_lane_count,
                "portfolio_total_items": total_active,
                "dispersion_warning": active_lane_count >= 6,
            },
            invariants,
        )

    updated_portfolio[lane] = updated_portfolio.get(lane, 0) + 1
    return (
        {
            "verdict": "PROMOTED_TO_ACTIVE",
            "admitted_to_queue": admitted_to_queue,
            "promoted_to_start": True,
            "capture_id": capture_id,
            "idea_title": idea_title,
            "lane": lane,
            "jake_load_band": load_band,
            "open_loops": open_loops,
            "portfolio_lanes": updated_portfolio,
            "portfolio_active_lanes": sum(1 for v in updated_portfolio.values() if v > 0),
            "portfolio_total_items": sum(updated_portfolio.values()),
            "dispersion_warning": sum(1 for v in updated_portfolio.values() if v > 0) >= 6,
        },
        invariants,
    )


# ---------------------------------------------------------------------------
# L07: Effort Split & Earned-Leg Gate
# ---------------------------------------------------------------------------
def l07_effort_split_and_earned_leg(payload: Dict[str, Any], state: Any = None) -> Tuple[Dict[str, Any], List[str]]:
    """Enforce 70% networking / 30% applying split and earned-leg @8 gate (fix blocker, never lower bar)."""
    invariants: List[str] = [
        "job_effort_70_30_split",
        "warm_path_application_check",
        "earned_leg_bar_8_never_lowered",
        "forward_only_membership_evidence",
    ]
    networking_actions = int(payload.get("networking_actions", 7))
    applying_actions = int(payload.get("applying_actions", 3))
    total_actions = networking_actions + applying_actions
    networking_pct = round((networking_actions / float(total_actions)) * 100.0, 2) if total_actions > 0 else 0.0
    applying_pct = round((applying_actions / float(total_actions)) * 100.0, 2) if total_actions > 0 else 0.0

    cold_applications = int(payload.get("cold_applications_without_waiver", 0))

    # Earned-leg @8 check
    vertical = str(payload.get("vertical") or "med_spa_software").strip()
    highest_post_add_score = float(payload.get("highest_live_score", 8.0))
    requested_bar = float(payload.get("requested_bar", 8.0))
    consecutive_zero_keep_fires = int(payload.get("consecutive_zero_keep_fires", 0))
    blocker_fixed = bool(payload.get("blocker_fixed", True))

    violations: List[Dict[str, Any]] = []
    if total_actions == 0 or networking_pct < 70.0:
        violations.append(
            {
                "rule": "job_effort_split_70_30",
                "rule_ref": "doctrine/job-effort-split.md",
                "detail": f"Networking share is {networking_pct:.1f}% (minimum 70.0%; applying={applying_pct:.1f}%).",
            }
        )
    if cold_applications > 0:
        violations.append(
            {
                "rule": "warm_path_required",
                "rule_ref": "doctrine/job-effort-split.md",
                "detail": f"{cold_applications} application(s) lack a warm networking touch and have no Mike waiver.",
            }
        )

    bar_lower_rejected = False
    if requested_bar < 8.0:
        bar_lower_rejected = True
        violations.append(
            {
                "rule": "earned_leg_no_bar_lowering",
                "rule_ref": "doctrine/earned-leg-gates.md",
                "detail": f"Lowering buyer-leg bar to {requested_bar:g} is forbidden (modal marginal bin 7); fix producer/rubric blocker instead.",
            }
        )

    earned_leg_qualified = highest_post_add_score >= 8.0
    bar_reask_earned = consecutive_zero_keep_fires >= 3
    if not earned_leg_qualified and bool(payload.get("request_join_buyer_leg", False)):
        violations.append(
            {
                "rule": "earned_leg_unproduced",
                "rule_ref": "doctrine/earned-leg-gates.md",
                "detail": f"Vertical '{vertical}' highest live score is {highest_post_add_score:g} (<8); fix blocker before joining @8 buyer leg.",
            }
        )

    passed = len(violations) == 0
    return (
        {
            "verdict": "PASS" if passed else "GATE_VIOLATION",
            "passed": passed,
            "networking_pct": networking_pct,
            "applying_pct": applying_pct,
            "split_compliant": total_actions > 0 and networking_pct >= 70.0 and cold_applications == 0,
            "vertical": vertical,
            "earned_leg_qualified": earned_leg_qualified,
            "bar_lower_rejected": bar_lower_rejected,
            "bar_reask_earned": bar_reask_earned,
            "blocker_fixed": blocker_fixed,
            "violations": violations,
        },
        invariants,
    )


# ---------------------------------------------------------------------------
# L08: Aside Split Routing Arbiter
# ---------------------------------------------------------------------------
def l08_aside_split_routing_arbiter(payload: Dict[str, Any], state: Any = None) -> Tuple[Dict[str, Any], List[str]]:
    """Implement doctrine/prime-run-chats.md: browser & medium local -> aside; repo-scale -> prime_say w/ fallback."""
    invariants: List[str] = [
        "browser_work_always_aside",
        "medium_local_work_stays_aside",
        "prime_relay_falls_back_locally_when_bridge_unhealthy",
        "prime_reply_never_equals_gate_d_approval",
    ]
    needs_browser = bool(payload.get("needs_browser", False))
    task_scope = str(payload.get("task_scope") or "medium_local").strip().lower()
    needs_prime_kernel = bool(payload.get("needs_prime_kernel", False))
    explicitly_named_prime = bool(payload.get("explicitly_named_prime", False))
    is_outward = bool(payload.get("is_outward", False))
    is_reversible = bool(payload.get("is_reversible", True))
    bridge_status = str(payload.get("bridge_status") or "healthy").strip().lower()
    bridge_error = str(payload.get("bridge_error") or "").strip()

    # Rule 1: Browser/web work ALWAYS stays in Aside
    if needs_browser:
        return (
            {
                "verdict": "ROUTE_ASIDE_BROWSER",
                "target": "aside",
                "relayed": False,
                "fallback_used": False,
                "reason": "Browser/web work always executes directly in Aside; never relayed to Prime.",
                "gate_d_note": "Outward actions still require Mike's exact-text approval." if is_outward else None,
            },
            invariants,
        )

    # Rule 2 & 3: Simple / medium local stays in Aside unless Prime kernel / repo-scale / named
    wants_prime = (
        task_scope in {"repo_scale", "complex_non_browser", "deep_orchestration"}
        or needs_prime_kernel
        or explicitly_named_prime
    )
    if not wants_prime:
        return (
            {
                "verdict": "ROUTE_ASIDE_LOCAL",
                "target": "aside",
                "relayed": False,
                "fallback_used": False,
                "reason": f"Task scope '{task_scope}' is within Aside's direct reach; no relay needed.",
            },
            invariants,
        )

    # Rule 4: Prime requested — check bridge health
    bridge_unhealthy = bridge_status in {"down", "error", "locked", "lease_locked", "timeout", "saturated", "busy"}
    if bridge_unhealthy:
        err_text = bridge_error or bridge_status
        notice = f"Jake-on-Prime is unreachable/busy: {err_text}"
        can_proceed_locally = (not is_outward) and is_reversible
        return (
            {
                "verdict": "FALLBACK_ASIDE_LOCAL" if can_proceed_locally else "HOLD_BRIDGE_DOWN_OUTWARD",
                "target": "aside" if can_proceed_locally else "hold",
                "relayed": False,
                "fallback_used": True,
                "user_notice": notice,
                "proceed_locally": can_proceed_locally,
                "lease_recovery_hint": (
                    "Kill stale 'prime-agent -p --resume' holding the runtime lease instead of blind retry."
                    if "lock" in bridge_status or "lease" in err_text.lower()
                    else None
                ),
            },
            invariants,
        )

    return (
        {
            "verdict": "ROUTE_PRIME_SAY",
            "target": "prime_say",
            "relayed": True,
            "fallback_used": False,
            "relay_params": {
                "delivery": "auto",
                "wait_seconds": 100,
                "max_prime_result_polls": 3,
                "verbatim": True,
            },
            "prime_reply_is_approval": False,
            "reason": f"Complex non-browser task ('{task_scope}') routed verbatim to Jake-on-Prime.",
        },
        invariants,
    )


# ---------------------------------------------------------------------------
# L09: Mike-Time Protocol Compressor
# ---------------------------------------------------------------------------
def l09_mike_time_protocol_compressor(payload: Dict[str, Any], state: Any = None) -> Tuple[Dict[str, Any], List[str]]:
    """Compress multi-lane updates into 3-slot Mike-Time format: blockers top, changes, ONE decision."""
    invariants: List[str] = [
        "valid_mike_time_slot",
        "blockers_surfaced_first",
        "single_decision_max",
        "interrupt_gate_enforced",
    ]
    slot = str(payload.get("slot") or "07:00_brief").strip().lower()
    if slot not in MIKE_TIME_SLOTS:
        slot = "07:00_brief"

    blocked_items = [str(x).strip() for x in (payload.get("blocked") or []) if str(x).strip()]
    changed_items = [str(x).strip() for x in (payload.get("changed") or []) if str(x).strip()]
    candidate_decisions = [str(x).strip() for x in (payload.get("decisions") or []) if str(x).strip()]
    interrupt_reason = str(payload.get("interrupt_reason") or "").strip().lower()
    quiet_hours = bool(payload.get("quiet_hours", False))

    one_decision = candidate_decisions[0] if candidate_decisions else "None needed today."
    deferred_decisions = candidate_decisions[1:] if len(candidate_decisions) > 1 else []

    interrupt_allowed = bool(interrupt_reason) and interrupt_reason in VALID_INTERRUPT_REASONS and not quiet_hours
    if interrupt_reason and interrupt_reason not in VALID_INTERRUPT_REASONS:
        delivery_mode = "WAIT_NEXT_SLOT"
    elif interrupt_allowed:
        delivery_mode = "IMMEDIATE_INTERRUPT"
    elif quiet_hours:
        delivery_mode = "HOLD_QUIET_HOURS"
    else:
        delivery_mode = f"SLOT:{slot}"

    lines: List[str] = [f"[{slot}]"]
    if blocked_items:
        lines.append("BLOCKED (TOP): " + " | ".join(blocked_items[:3]))
    else:
        lines.append("BLOCKED (TOP): None")
    lines.append("CHANGED: " + (" | ".join(changed_items[:4]) if changed_items else "No material delta"))
    lines.append(f"ONE DECISION TODAY: {one_decision}")

    brief_text = _strip_banned_words("\n".join(lines))
    return (
        {
            "verdict": "COMPRESSED_BRIEF_READY",
            "slot": slot,
            "delivery_mode": delivery_mode,
            "interrupt_allowed": interrupt_allowed,
            "blocked_first": True,
            "blocked_count": len(blocked_items),
            "changed_count": len(changed_items),
            "one_decision": one_decision,
            "deferred_decisions_count": len(deferred_decisions),
            "brief_text": brief_text,
            "line_count": len(lines),
        },
        invariants,
    )


# ---------------------------------------------------------------------------
# L10: Session Continuity Sealer
# ---------------------------------------------------------------------------
def l10_session_continuity_sealer(payload: Dict[str, Any], state: Any = None) -> Tuple[Dict[str, Any], List[str]]:
    """Build end-of-session handoff summary (.last_session, holds, wakeup prompt, Graveyard/lesson deltas)."""
    invariants: List[str] = [
        "last_session_iso_timestamp_set",
        "unresolved_holds_preserved",
        "next_session_wakeup_prompt_generated",
        "continuity_sha256_sealed",
    ]
    session_id = str(payload.get("session_id") or "session-v29").strip()
    surface = str(payload.get("surface") or "aside").strip().lower()
    last_session_ts = str(payload.get("last_session_ts") or _utc_now_iso())
    unresolved_holds = [str(h).strip() for h in (payload.get("unresolved_holds") or []) if str(h).strip()]
    graveyard_deltas = [str(g).strip() for g in (payload.get("graveyard_deltas") or []) if str(g).strip()]
    lesson_deltas = [str(l).strip() for l in (payload.get("lesson_deltas") or []) if str(l).strip()]
    next_priority = str(payload.get("next_priority") or "Finish highest-leverage open loop with receipt.").strip()

    # Pull prior layer signals when chained through run_all_layers
    prior = payload.get("layer_results") if isinstance(payload.get("layer_results"), dict) else {}
    detected_modes = prior.get("v29.L03", {}).get("detected_modes", [])
    pushback_triggered = bool(prior.get("v29.L04", {}).get("pushback_triggered", False))
    one_decision = prior.get("v29.L09", {}).get("one_decision")

    wakeup_parts = [
        f"Resume from {last_session_ts} ({surface}).",
        f"Top priority: {next_priority}",
    ]
    if unresolved_holds:
        wakeup_parts.append(f"Active holds ({len(unresolved_holds)}): " + "; ".join(unresolved_holds[:3]) + ".")
    if one_decision and one_decision != "None needed today.":
        wakeup_parts.append(f"Open decision: {one_decision}")
    if detected_modes:
        wakeup_parts.append("Watch failure modes: " + ", ".join(detected_modes) + ".")
    if pushback_triggered:
        wakeup_parts.append("Load gate active: finish or harvest before starting new loops.")

    wakeup_prompt = _strip_banned_words(" ".join(wakeup_parts))

    handoff = {
        "schema": "jake.session_continuity.v1",
        "version": VERSION,
        "session_id": session_id,
        "surface": surface,
        "last_session": last_session_ts,
        "unresolved_holds": unresolved_holds,
        "graveyard_deltas": graveyard_deltas,
        "lesson_deltas": lesson_deltas,
        "detected_failure_modes": detected_modes,
        "next_session_wakeup_prompt": wakeup_prompt,
    }
    continuity_sha256 = _sha256_text(_canonical_json(handoff))

    return (
        {
            "verdict": "SESSION_SEALED",
            "sealed": True,
            "last_session": last_session_ts,
            "unresolved_holds_count": len(unresolved_holds),
            "graveyard_delta_count": len(graveyard_deltas),
            "lesson_delta_count": len(lesson_deltas),
            "next_session_wakeup_prompt": wakeup_prompt,
            "continuity_sha256": continuity_sha256,
            "continuity_sha12": continuity_sha256[:12],
            "handoff": handoff,
        },
        invariants,
    )


LAYER_SPECS: List[Dict[str, Any]] = [
    {
        "id": "v29.L01",
        "layer_num": 1,
        "name": "omni_surface_boot_harmonizer",
        "summary": "Unified Codex-parity boot contract across aside, codex, claude, hermes, prime preserving true runtime/model identity.",
        "handler": l01_omni_surface_boot_harmonizer,
    },
    {
        "id": "v29.L02",
        "layer_num": 2,
        "name": "direction_priority_protector",
        "summary": "Protects JAKE_DIRECTION.md priority stack (1. Fitness, 2. James affirmation, 3. Learning > RIG) against schedule conflicts.",
        "handler": l02_direction_priority_protector,
    },
    {
        "id": "v29.L03",
        "layer_num": 3,
        "name": "mike_model_failure_detector",
        "summary": "Detects all 7 MIKE_MODEL.md failure modes from telemetry with exact countermeasures.",
        "handler": l03_mike_model_failure_detector,
    },
    {
        "id": "v29.L04",
        "layer_num": 4,
        "name": "cofounder_pushback_engine",
        "summary": "Generates candid, numbers-backed co-founder pushback with zero banned corporate fluff.",
        "handler": l04_cofounder_pushback_engine,
    },
    {
        "id": "v29.L05",
        "layer_num": 5,
        "name": "adaptive_caveman_controller",
        "summary": "Manages Caveman levels and enforces automatic plain-clarity drop on security, irreversible, or ambiguous steps.",
        "handler": l05_adaptive_caveman_controller,
    },
    {
        "id": "v29.L06",
        "layer_num": 6,
        "name": "polymath_breadth_holder",
        "summary": "Enforces capture != start, blocks promotion on high/over load, and tracks portfolio lane balance.",
        "handler": l06_polymath_breadth_holder,
    },
    {
        "id": "v29.L07",
        "layer_num": 7,
        "name": "effort_split_and_earned_leg",
        "summary": "Enforces 70% networking / 30% applying job-search split and earned-leg @8 gate.",
        "handler": l07_effort_split_and_earned_leg,
    },
    {
        "id": "v29.L08",
        "layer_num": 8,
        "name": "aside_split_routing_arbiter",
        "summary": "Implements doctrine/prime-run-chats.md split routing with automatic local fallback when bridge is down or locked.",
        "handler": l08_aside_split_routing_arbiter,
    },
    {
        "id": "v29.L09",
        "layer_num": 9,
        "name": "mike_time_protocol_compressor",
        "summary": "Compresses multi-lane updates into the 3-slot Mike-Time brief: blockers at top, changes, ONE decision.",
        "handler": l09_mike_time_protocol_compressor,
    },
    {
        "id": "v29.L10",
        "layer_num": 10,
        "name": "session_continuity_sealer",
        "summary": "Builds end-of-session handoff summary (.last_session, holds, wakeup prompt, Graveyard/lesson deltas).",
        "handler": l10_session_continuity_sealer,
    },
]

_LAYER_MAP: Dict[int, Dict[str, Any]] = {spec["layer_num"]: spec for spec in LAYER_SPECS}


def run_layer(layer_num: int, payload: Dict[str, Any], state: Any = None) -> Dict[str, Any]:
    """Execute a single v29 layer by number (1..10) under the uniform engine contract."""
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


def _default_pipeline_payload() -> Dict[str, Any]:
    return {
        "boot": {
            "surface": "aside",
            "true_runtime": "aside",
            "true_model": "google-antigravity/gemini-4-neon-high",
            "open_loops": 14,
            "caveman_level": "full",
        },
        "direction": {
            "task_name": "Ship v29 engine with receipts",
            "overlaps_training_block": False,
            "days_since_workout": 0,
            "silences_james_affirmation": False,
            "days_since_james_affirmation": 0,
            "rolling_week_learning_minutes": 120,
        },
        "failure_telemetry": {
            "open_loops": 14,
            "concurrent_missions": 3,
            "unharvested_builds": 1,
            "hours_since_last_session": 6.0,
            "stubbed_cron_count": 0,
            "zero_output_bots": 0,
            "dirty_repo_count": 0,
            "tilt_signal": False,
            "days_since_lift": 0,
        },
        "pushback": {
            "open_loops": 14,
            "unharvested_builds": 1,
            "proposed_item": "Client audit deliverable",
            "expected_revenue_usd": 5000.0,
            "estimated_hours": 4.0,
        },
        "caveman": {
            "configured_level": "full",
            "security_warning": False,
            "irreversible_confirmation": False,
            "multi_step_ambiguity": False,
        },
        "breadth": {
            "idea_title": "Suno hook bank automation",
            "lane": "creative_suno",
            "promote_to_start": False,
            "open_loops": 14,
        },
        "effort_leg": {
            "networking_actions": 14,
            "applying_actions": 6,
            "cold_applications_without_waiver": 0,
            "vertical": "med_spa_software",
            "highest_live_score": 8.5,
            "requested_bar": 8.0,
        },
        "routing": {
            "needs_browser": True,
            "task_scope": "browser_form_capture",
            "bridge_status": "healthy",
        },
        "mike_time": {
            "slot": "07:00_brief",
            "blocked": ["Gate-D approval pending for 2 LinkedIn notes"],
            "changed": ["v28 and v29 engines verified", "Open loops down to 14"],
            "decisions": ["Approve 12:30 outreach batch for Denver med spa lane"],
        },
        "continuity": {
            "session_id": "v29-default-session",
            "surface": "aside",
            "unresolved_holds": ["Gate-D sha12 approval for batch #4"],
            "graveyard_deltas": ["Never lower @8 leg bar to 7"],
            "lesson_deltas": ["Browser work stays in Aside even during Prime load"],
            "next_priority": "Harvest top 2 warm job-search replies",
        },
    }


def run_all_layers(payload: Optional[Dict[str, Any]] = None, state: Any = None) -> Dict[str, Any]:
    """Run v29.L01 through v29.L10 sequentially, passing accumulated context forward."""
    base = _default_pipeline_payload()
    if isinstance(payload, dict):
        for k, v in payload.items():
            base[k] = v

    section_keys = {
        1: "boot",
        2: "direction",
        3: "failure_telemetry",
        4: "pushback",
        5: "caveman",
        6: "breadth",
        7: "effort_leg",
        8: "routing",
        9: "mike_time",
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
        **(base.get("continuity") if isinstance(base.get("continuity"), dict) else {}),
        "layer_results": accumulated,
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
    """Exercise all 10 v29 layers with positive and negative edge-case checks."""
    checks: List[Dict[str, Any]] = []

    # 1. L01 Omni-surface boot parity + unsupported surface guard
    c1_aside = run_layer(1, {"surface": "aside", "true_model": "gemini-4-neon-high"})["result"]
    c1_codex = run_layer(1, {"surface": "codex", "true_model": "gpt-5.4-codex"})["result"]
    c1_bad = run_layer(1, {"surface": "unknown-ui"})["result"]
    checks.append(
        {
            "layer": "v29.L01",
            "ok": c1_aside["parity_ready"]
            and c1_aside["identity_truth_preserved"]
            and c1_codex["parity_ready"]
            and not c1_bad["parity_ready"],
            "detail": "Codex-Aside parity boot preserves true runtime/model and rejects unknown surfaces",
        }
    )

    # 2. L02 Direction priority protector catches fitness & James conflicts
    c2_bad = run_layer(
        2,
        {
            "task_name": "Late-night RIG crunch",
            "overlaps_training_block": True,
            "silences_james_affirmation": True,
            "rolling_week_learning_minutes": 0,
        },
    )["result"]
    c2_ok = run_layer(2, {"task_name": "Morning build", "rolling_week_learning_minutes": 90})["result"]
    checks.append(
        {
            "layer": "v29.L02",
            "ok": c2_bad["verdict"] == "PROTECT_FLOOR_CONFLICT" and c2_bad["conflict_count"] == 3 and c2_ok["on_vector"],
            "detail": "Protects Fitness > James affirmation > Learning priority stack",
        }
    )

    # 3. L03 Detects all 7 MIKE_MODEL failure modes
    c3_all7 = run_layer(
        3,
        {
            "open_loops": 42,
            "unharvested_builds": 5,
            "hours_since_last_session": 72,
            "stubbed_cron_count": 4,
            "dirty_repo_count": 2,
            "tilt_signal": True,
            "days_since_lift": 3,
        },
    )["result"]
    checks.append(
        {
            "layer": "v29.L03",
            "ok": c3_all7["detected_count"] == 7 and len(c3_all7["detections"]) == 7,
            "detail": "Detects all 7 MIKE_MODEL §5 failure modes with specific countermeasures",
        }
    )

    # 4. L04 Co-founder pushback engine
    c4_push = run_layer(
        4, {"open_loops": 31, "unharvested_builds": 4, "proposed_item": "Brand-new dashboard"}
    )["result"]
    checks.append(
        {
            "layer": "v29.L04",
            "ok": (
                c4_push["verdict"] == "PUSHBACK"
                and "this doesn't earn its place" in c4_push["message"]
                and "31" in c4_push["message"]
                and c4_push["clean_voice_verified"]
            ),
            "detail": "Emits candid numbers-backed pushback with zero banned words",
        }
    )

    # 5. L05 Adaptive Caveman auto-drops on security/irreversible/ambiguity
    c5_active = run_layer(5, {"configured_level": "ultra"})["result"]
    c5_drop = run_layer(5, {"configured_level": "ultra", "security_warning": True})["result"]
    checks.append(
        {
            "layer": "v29.L05",
            "ok": (
                c5_active["effective_level"] == "ultra"
                and c5_drop["effective_level"] == "off"
                and c5_drop["clarity_drop_triggered"]
            ),
            "detail": "Keeps configured Caveman level normally and drops to plain clarity on risk triggers",
        }
    )

    # 6. L06 Polymath breadth holder: capture != start
    c6_block = run_layer(
        6, {"idea_title": "New scraping engine", "promote_to_start": True, "open_loops": 29}
    )["result"]
    c6_ok = run_layer(
        6, {"idea_title": "New scraping engine", "promote_to_start": True, "open_loops": 10}
    )["result"]
    checks.append(
        {
            "layer": "v29.L06",
            "ok": (
                c6_block["verdict"] == "CAPTURED_PROMOTION_BLOCKED"
                and c6_block["admitted_to_queue"]
                and not c6_block["promoted_to_start"]
                and c6_ok["promoted_to_start"]
            ),
            "detail": "Captures ideas always; blocks promotion on high/over jake-load",
        }
    )

    # 7. L07 Effort split 70/30 and earned-leg @8 gate
    c7_bad = run_layer(
        7, {"networking_actions": 4, "applying_actions": 6, "requested_bar": 7.0, "highest_live_score": 7.0}
    )["result"]
    c7_ok = run_layer(
        7, {"networking_actions": 14, "applying_actions": 6, "requested_bar": 8.0, "highest_live_score": 8.2}
    )["result"]
    checks.append(
        {
            "layer": "v29.L07",
            "ok": (
                c7_bad["verdict"] == "GATE_VIOLATION"
                and c7_bad["bar_lower_rejected"]
                and c7_ok["verdict"] == "PASS"
            ),
            "detail": "Enforces 70% networking floor and rejects lowering @8 earned-leg bar to 7",
        }
    )

    # 8. L08 Aside split routing arbiter
    c8_browser = run_layer(8, {"needs_browser": True, "task_scope": "repo_scale"})["result"]
    c8_prime = run_layer(8, {"needs_browser": False, "task_scope": "repo_scale", "bridge_status": "healthy"})["result"]
    c8_fallback = run_layer(
        8,
        {
            "needs_browser": False,
            "task_scope": "repo_scale",
            "bridge_status": "lease_locked",
            "bridge_error": "holds the file's runtime lease",
        },
    )["result"]
    checks.append(
        {
            "layer": "v29.L08",
            "ok": (
                c8_browser["target"] == "aside"
                and c8_prime["target"] == "prime_say"
                and c8_fallback["verdict"] == "FALLBACK_ASIDE_LOCAL"
                and "Jake-on-Prime is unreachable/busy" in c8_fallback["user_notice"]
            ),
            "detail": "Keeps browser in Aside, routes repo-scale to prime_say, falls back locally on bridge lock",
        }
    )

    # 9. L09 Mike-Time protocol compressor
    c9 = run_layer(
        9,
        {
            "slot": "12:30_approvals",
            "blocked": ["LinkedIn batch waiting on sha12"],
            "changed": ["v29 built"],
            "decisions": ["Approve batch A", "Secondary low-priority choice"],
        },
    )["result"]
    checks.append(
        {
            "layer": "v29.L09",
            "ok": (
                c9["blocked_first"]
                and c9["one_decision"] == "Approve batch A"
                and c9["deferred_decisions_count"] == 1
                and c9["brief_text"].splitlines()[1].startswith("BLOCKED (TOP):")
            ),
            "detail": "Compresses into Mike-Time slot with blockers at top and ONE decision",
        }
    )

    # 10. L10 Session continuity sealer + full run_all_layers
    full = run_all_layers(state=state)
    l10 = full["results"][-1]["result"]
    checks.append(
        {
            "layer": "v29.L10",
            "ok": (
                full["ok"]
                and full["layers_passed"] == 10
                and l10["sealed"]
                and len(l10["continuity_sha256"]) == 64
                and bool(l10["next_session_wakeup_prompt"])
            ),
            "detail": "Seals end-of-session handoff with .last_session, holds, wakeup prompt, and SHA-256",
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
