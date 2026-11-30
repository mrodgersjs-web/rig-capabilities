# JakeBrain Phase 5: 22 Open-Source GitHub Cognitive Skill Adapters

Local, zero-dependency Python 3 (`stdlib` only) cognitive skill adapter pack wired into `/jakebrain` (`skills/user/jakebrain/integrations/github-cognitive-skills/`). Every adapter codifies a proven open-source memory, self-healing, governance, or multi-agent orchestration pattern against JakeBrain's durable SQLite + JSONL state model, without assuming live upstream repository clones or fabricating external benchmarks.

## Contents

- `registry.json`: Machine-readable catalog of all 22 adapters, mapped to JakeBrain's 4-tier Memory Bus (`working`, `episodic`, `semantic`, `procedural`), MetaSkills (`meta-01`..`meta-18`), 95-step stages, and Jake/Owen roles.
- `adapter_runner.py`: Executable stdlib-only CLI (`--list`, `--info <id>`, `--invoke <id> --payload '<json>'`, `--self-test`, `--json`) backed by durable SQLite (including FTS5) and append-only JSONL event receipts.
- `01-cognitive-core-skills.md` through `22-metagpt.md`: Full local sub-skill specifications with YAML frontmatter, architectural patterns absorbed, JakeBrain integration maps, JSON I/O contracts, exact CLI commands, and safety boundaries.

## Adapter Catalog (All 22 Wired)

| # | Adapter ID | Upstream Pattern Source | Cognitive Layer | Callable Verb | File |
|---:|---|---|---|---|---|
| 01 | `cognitive-core-skills` | `eli-labz/Cognitive-Core-Skills` | Governance & Skill Contracts | `validate-skill-card` | `01-cognitive-core-skills.md` |
| 02 | `omnimem` | `richarvey/OmniMem` | Experience & Graveyard Memory | `record-experience` | `02-omnimem.md` |
| 03 | `episodic-memory` | `obra/episodic-memory` | Episodic Transcript Recall | `index-and-recall-episode` | `03-episodic-memory.md` |
| 04 | `cognee` | `topoteretes/cognee` | Hybrid Semantic Graph | `upsert-and-traverse-graph` | `04-cognee.md` |
| 05 | `nmem` | `dayyanj/nmem` | 6-Tier Separation & `nmem-immune` | `screen-and-classify-memory` | `05-nmem.md` |
| 06 | `claude-mem` | `thedotmack/claude-mem` | Cross-Session Compression | `compress-session-context` | `06-claude-mem.md` |
| 07 | `agentic-memory` | `ALucek/agentic-memory` | CoALA 4-Tier Memory Router | `route-coala-memory` | `07-agentic-memory.md` |
| 08 | `reflexio` | `ReflexioAI/reflexio` | Correction-to-Playbook Patching | `compile-correction-patch` | `08-reflexio.md` |
| 09 | `hivemind` | `activeloopai/hivemind` | Cross-Agent Trace Distillation | `distill-shared-skill` | `09-hivemind.md` |
| 10 | `hindsight` | `vectorize-io/hindsight` | Outcome-Weighted Retrieval | `rank-by-outcome` | `10-hindsight.md` |
| 11 | `mnemory` | `fpytloun/mnemory` | Fact Dedup & Contradiction Resolution | `reconcile-facts` | `11-mnemory.md` |
| 12 | `agent-memory-mcp` | `ipiton/agent-memory-mcp` | SQLite FTS5 Runbook & ADR Recall | `query-runbook-fts` | `12-agent-memory-mcp.md` |
| 13 | `agent-orchestrator` | `OrchestratorInc/agent-orchestrator` | Isolated Worktree Supervision | `plan-worktree-batch` | `13-agent-orchestrator.md` |
| 14 | `agent-squad` | `2FastLabs/agent-squad` | Deterministic Intent Routing | `route-intent` | `14-agent-squad.md` |
| 15 | `self-improving-agent-ecosystem` | `Git-on-my-level/self-improving-agent-ecosystem` | Experiment Kernel & Health Observer | `evaluate-experiment` | `15-self-improving-agent-ecosystem.md` |
| 16 | `self-improving-agent` | `Alchedata/self-improving-agent` | Eval-Gated Drift Governance | `check-drift-and-gate-patch` | `16-self-improving-agent.md` |
| 17 | `paperclip` | `paperclipai/paperclip` | Executive Org Control & Budgets | `enforce-org-budget` | `17-paperclip.md` |
| 18 | `ruflo` | `ruvnet/ruflo` | Swarm State & Adaptive Routing | `sync-swarm-state` | `18-ruflo.md` |
| 19 | `memmachine` | `MemMachine/MemMachine` | Working-to-Profile SQL/Graph Bridge | `promote-working-buffer` | `19-memmachine.md` |
| 20 | `powercontext` | `oceanbase/powercontext` | Checksummed Context Handoff Packets | `build-handoff-packet` | `20-powercontext.md` |
| 21 | `reflection-rewoo-react` | `sanikacentric/Agents_Reflection_Rewoo_ReAct` | ReWOO DAG Planning & Reflection | `plan-rewoo-and-reflect` | `21-reflection-rewoo-react.md` |
| 22 | `metagpt` | `FoundationAgents/MetaGPT` | SOP Role Contracts (Jake -> Owen) | `emit-sop-envelope` | `22-metagpt.md` |

## Quick CLI Usage

```bash
RUNNER="/Users/rig128gb/.aside/u/0/skills/user/jakebrain/integrations/github-cognitive-skills/adapter_runner.py"

# List all 22 adapters
/usr/bin/python3 "$RUNNER" --list

# Inspect one adapter's metadata and contract path
/usr/bin/python3 "$RUNNER" --info nmem --json

# Invoke an adapter locally against durable SQLite/JSONL state
/usr/bin/python3 "$RUNNER" --invoke agentic-memory --payload '{"query":"How do we run the runbook?","intent":"procedure"}' --json

# Run full 22/22 end-to-end self-test in an isolated temporary state directory
/usr/bin/python3 "$RUNNER" --self-test --json
```

## Governance & Safety Floors

1. **Inward-Only / Gate-D Floor**: Every adapter runs locally on SQLite + JSONL (`--state-dir`). No adapter sends emails, posts to social channels, pushes git branches, spends money, or edits `app/jake_brain/**` or `~/.rig/live/jake-brain`.
2. **`nmem-immune` Memory-Poisoning Defense**: Untrusted web/tool payloads are screened for instruction overrides, fake `<system_message>` envelopes, Gate-D bypass phrases, and raw credential patterns (`sk-`, `wfx_`, `ghp_`) before durable writes.
3. **Jev Before Done & No Self-Certification**: Self-modification, experiment promotion, and skill card proposals emit deterministic SHA-256 hashes and require independent verification plus hosted Jev gating before live promotion.
4. **Honest Upstream Attribution**: All 22 adapters implement clean, local Python stdlib patterns inspired by the listed repositories without claiming live upstream clones or invented benchmark numbers.
