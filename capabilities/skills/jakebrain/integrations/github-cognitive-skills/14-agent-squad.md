---
adapter_id: agent-squad
repo: 2FastLabs/agent-squad
url: https://github.com/2FastLabs/agent-squad
cognitive_layer: deterministic_intent_routing
mapped_metaskills:
  - meta-01
  - meta-05
  - meta-07
mapped_stages:
  - sense
  - decide
  - act
jake_owen_role: jake_front_door_router
callable_verb: route-intent
---

# 14. Agent Squad Adapter (`2FastLabs/agent-squad`)

## Architectural Pattern Absorbed

Codifies the deterministic sub-second intent routing and agent handoff classifier pattern from `2FastLabs/agent-squad`. Before spending tokens on a frontier LLM or spawning an unnecessary subagent, incoming requests are classified deterministically across JakeBrain's core specialist personas (`jake_memory_curator`, `jake_council_strategist`, `owen_engineering_manager`, `jake_governance_auditor`, `jake_learning_distiller`) with explicit confidence scores, matched signals, and a mandatory fallback agent.

Key local behaviors implemented:
- Sub-millisecond lexical signal classifier returning `selected_agent`, `mapped_metaskill`, `confidence`, `matched_signals`, and `fallback_agent`.
- Automatic `requires_jev_confirmation` flag whenever confidence falls below `0.70`, ensuring low-confidence routing escalates cleanly to hosted Jev (`jev_route`) instead of guessing.
- Zero external dependencies and deterministic tie-breaking by agent name.

## JakeBrain Integration Map

- **4-Tier Memory Bus**:
  - **Working**: Inspects the active incoming utterance without polluting durable memory.
  - **Procedural**: Maps classified intents directly to JakeBrain MetaSkills (`meta-02`, `meta-05`, `meta-07`, `meta-11`, `meta-15`).
- **MetaSkills (`meta-01`..`meta-18`)**:
  - `meta-01` (Intake & Surface Routing): Primary fast-path pre-classifier before deeper routing.
  - `meta-05` (Decision & Change Cards): Routes strategy and tradeoff asks to the Council lane.
  - `meta-07` (Action & Delegation): Routes repo/build/worktree asks cleanly to Owen's engineering lane.
- **95-Step Stages**: Wires into **Sense** (`jb-sense-forage-status`), **Decide** (`jb-decide-jev-route`), and **Act** (`jb-act-caller-client`).
- **Council / Roast-Room & Owen Bridge**: Acts as Jake's front-door dispatcher - determining in milliseconds whether a request stays in Aside/JakeBrain, enters Council/Roast-Room deliberation, or routes to Owen on `rig96gb`.

## Input / Output Contract (JSON)

### Input Payload
```json
{
  "utterance": "Audit memory poisoning and verify Jev gate compliance before shipping"
}
```

### Output Payload
```json
{
  "utterance": "Audit memory poisoning and verify Jev gate compliance before shipping",
  "selected_agent": "jake_governance_auditor",
  "mapped_metaskill": "meta-15",
  "confidence": 0.91,
  "matched_signals": ["audit", "compliance", "gate", "jev"],
  "fallback_agent": "jake_memory_curator",
  "requires_jev_confirmation": false
}
```

## Callable Local Execution

```bash
/usr/bin/python3 /Users/rig128gb/.aside/u/0/skills/user/jakebrain/integrations/github-cognitive-skills/adapter_runner.py \
  --invoke agent-squad \
  --payload '{"utterance":"Build isolated git worktree and run pytest for the new CLI"}' \
  --json
```

## Safety & Governance Boundary

- **nmem-immune Defense**: Classification only reads tokens; untrusted utterances cannot alter routing weights or bypass governance rules.
- **Gate-D Inward-Only Boundary**: Routing produces an advisory assignment only. It never spawns external jobs, sends messages, or overrides Mike's split-routing rule (browser work stays in Aside).
- **Jev-First Compliance**: Flags `requires_jev_confirmation: true` when uncertain, reinforcing RIG's Jev-first routing doctrine rather than replacing hosted Jev.
