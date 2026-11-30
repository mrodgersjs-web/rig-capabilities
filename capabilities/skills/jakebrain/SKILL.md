---
name: "jakebrain"
description: "Jake's Brain v30 Unified Apex Cognitive & Memory Architecture: 9-version x 10-layer (90 executable layers, v22->v30) ladder engine, 5-tier memory bus, Jake (CEO/Executive) <-> Owen (Ops/Execution) bridge, 25-seat Council + Roast Room red-team swarm, 18 MetaSkills, 95-step deterministic pipeline, 22 GitHub cognitive adapters, durable SQLite WAL runtime, Codex-parity Aside boot, and all 73 legacy jb-* step skills."
---

# /jakebrain - Unified v30 Apex Cognitive & Memory Core (90-Layer Ladder: Jake <-> JakeBrain <-> Owen)

Canonical owner: `prime-jake-pai` (Jake PAI) paired with `ag_1m73yrcknax6r8frz` (Owen on `rig96gb`).
Durable runtime CLI: `/Users/rig128gb/.rig/bin/jakebrain` -> `/Users/rig128gb/.aside/u/0/skills/user/jakebrain/runtime/jakebrain_cli.py`.
Live SQLite WAL database: `/Users/rig128gb/.aside/u/0/data/jakebrain/state.db` + hash-chained event log `/Users/rig128gb/.aside/u/0/data/jakebrain/events.jsonl`.
Hard rules preserved: `~/rig-builds/jake-brain-v20/BRIEF.md`, `~/.jake/JAKE_PAI_SUBSTRATE.md`, `~/.aside/u/0/AGENTS.md`, `~/.aside/u/0/SOUL.md`. Boards: `skills/CANVAS-PLAN.md`.

---

## 1. 5-Tier Cognitive Engine & Shared Memory Bus

JakeBrain unifies **Jake** (Executive / CEO / Strategy / Pushback / Routing), **Owen** (Operations / Execution / Fleet / Verification), and the **Council + Roast Room Red-Team Swarm** over a deterministic 5-tier engine:

1. **Tier 1: Co-Founder Interface, High-Reasoning Protocol & Codex-Parity Boot (`meta-18`, `references/jake-codex-aside-parity.md`, `references/high-reasoning-protocol.md`):**
   - **High-Reasoning Mandatory Loop:** Every high-reasoning task routes through the 6-stage JakeBrain v30 spine (`references/high-reasoning-protocol.md`): Ground & Hydrate (`v22`/`v29`) -> Frame & Red-Team (`v23`/`v29` + Council/Roast-Room `/swarm`) -> Decompose & Gate (`v24`/`v28` + `jev_route`) -> Delegate & Execute (`v25`/`v26` + Owen `ag_1m73yrcknax6r8frz` reporting to Jake `ag_anb0q33b`) -> Independent Verify & Hosted Jev Seal (`v28`/`v30`) -> Consolidate & Learn (`v27`).
   - Runs at session start inside Aside identically to Codex: `mcp__jake-pai__jake_bootstrap` -> `/Users/rig128gb/.rig/bin/jakebrain boot --agent aside --json` (invokes `~/.rig/bin/jake-greet --agent aside` + `~/.rig/bin/jake-load`, checks `~/.jake/MIKE_MODEL.md` and `~/.jake/JAKE_DIRECTION.md`, probes Owen bridge status, checks Caveman mode `/Users/rig128gb/.aside/u/0/skill-library/caveman/SKILL.md`, hydrates Graveyard + top heuristics, confirms 25 Council/Roast-Room seats).
   - If `jake-load` verdict is `high` or `over` (soft cap `25`, hard cap `40`), Jake pushes back with exact open-loop numbers before accepting new work.
   - At session close: `~/.rig/bin/jake-session-end` + `jakebrain learn` / `jakebrain graveyard add`.
2. **Tier 2: Shared 4-Tier Durable Memory Bus (`runtime/state_engine.py`, `state.db` WAL + FTS5):**
   - **Working Memory:** Real-time session scratchpad (`working_memory`), active DAG checkpoints (`task_checkpoints`), and cross-agent queues (`jake_to_owen_queue`, `owen_to_jake_telemetry`).
   - **Episodic Memory & Graveyard Ledger:** Timestamped execution traces, tool outputs, user corrections (`episodic_memory` + `episodic_fts`), and a deduplicated `graveyard_ledger` (`graveyard_fts`) of failed approaches so neither Jake nor Owen repeats a dead end.
   - **Semantic Memory:** Persistent entity/architecture graph (`semantic_entities`, `semantic_edges`, `semantic_fts`) with temporal contradiction resolution (`resolve_contradiction()`) and authenticated RIG Memory OS (`mcp__rig_memory_os__memory_get_context_package`) + Recall (`~/.jake/abilities/recall/jake_recall`) + GBrain (`gbrain search`) + Hindsight (`mcp__jake-brain__brain_recall`).
   - **Procedural Memory:** Versioned registry (`procedural_skills`) of all 18 MetaSkills, 95 pipeline steps, 22 GitHub cognitive adapters, and 73 legacy `jb-*` step skills, plus `rules/learned-heuristics.json` injected during Stage 1 hydration.
3. **Tier 3: Executive Deliberation, Jake-CEO Governance & Council/Roast-Room Red-Team Swarm (`meta-01`, `meta-05`, `meta-13`, `meta-17`):**
   - Absorbs `/Users/rig128gb/.aside/u/0/skills/user/jake-ceo/SKILL.md` in full without loss:
     - **Gate & Spend Cap:** Reversible conductor moves run on standing yes; Mike's escalation list holds spend over `$300` and human-only actions (identity/credential changes, minors Jacob/Alex, exact outward send text, legal or comp). Lessons ledger: `~/.rig/live/control-plane/LESSONS.md`.
     - **Delegation & Laptop Cap (2026-10-28):** Per-lane status reads may be children (cap 2); run deterministic scripts first (`aside-routine-cost`, `browser-health-probe --status`, `rig-load-top`) and send ONE update message. Laptop cap: at most 2 local subagents when heavy; none while 1-min load > 40; heavy reads on `rig256gb`. Playbook: `~/rig-builds/aside-full-diagnostics/OPTIMIZE/DELEGATION-PLAYBOOK.md`.
     - **Preserved `jake-ceo` Children:** `jake-ceo`, `jake-pai`, `prime-jake-pai`, `firstmate`, `continuous-learning`, `continuous-learning-v2`, `experience-lesson-records`, `self-run-fleet`, `skill-scout`, `skill-stocktake`, `skill-upgrades`, `jake-scout`, `rig-agent-team`, `agent-harness`, `rig-top100-agent-self-improve`, `rig-ops`, `routine-cost-and-cadence`, `rig-operator`, `crew-first-mate-ops`, `cost-reduction-profit`, `bot-rig-growth-denver-list-refresh`.
     - **Jake Brief Law:** Report what changed, what is blocked, and the ONE decision needed today. Never bury a blocker under a status list.
   - **Council of High Intelligence + Roast Room Red-Team Advisory Swarm (`runtime/council_swarm.py`):**
     - **18 Council of High Intelligence Seats (`/Users/rig128gb/.claude/agents/council-*.md`):** `ada`, `aristotle`, `aurelius`, `feynman`, `kahneman`, `karpathy`, `lao-tzu`, `machiavelli`, `meadows`, `munger`, `musashi`, `rams`, `socrates`, `sun-tzu`, `sutskever`, `taleb`, `torvalds`, `watts`.
     - **7 Roast Room Industry Icons (`/Users/rig128gb/.aside/u/0/skill-library/roast-room/references/brains/*.md`):** `bezos` (right bet/reversibility), `graham` (wanted/growth), `buffett` (cash/risk/value), `hormozi` (offer/value/volume), `garyv` (attention/content/patience), `martell` (time/delegation), `wickman` (EOS/traction/accountability). Renderer: `/Users/rig128gb/.aside/u/0/skill-library/roast-room/scripts/render-room.mjs`.
     - **3 Extended Owen Rakazo Advisory References (`/Users/rig128gb/Workforce/agents/ag_1m73yrcknax6r8frz/skills/`):** `elon-musk`, `naval-ravikant`, `roastmaster` (plus `bodybuilding-coach`, `personal-chief-of-staff`, indexed in `rakazo-owen-index/SKILL.md`; source reference only, never unverified autonomous bots).
     - **Execution Protocol:** Compile identical frozen brief (`jakebrain council-brief --question "..." --mode <council|roast|hybrid> --json`), fan out parallel model-pinned Aside subagents (`/swarm`, one seat per independent subagent, zero peer leakage in Round 1), run facilitated rebuttals (steelman alternative if unanimous), tally unweighted `0-10` scores, log to SQLite `council_verdicts`, preserve strongest dissent, and deliver ONE co-founder recommendation. Deliberation informs Mike; it NEVER authorizes outward action.
4. **Tier 4: Deterministic Action Bus & Bidirectional Jake <-> Owen Bridge (`meta-06`, `meta-07`, `runtime/owen_bridge.py`):**
   - **Strict 5-Stage Handoff Contracts (`workflows/handoff-schemas.json`):** `IntentPacket` -> `ExecutivePlanPacket` -> `DelegationContract` -> `VerificationProofPacket` -> `ConsolidationPacket` (plus `CouncilRoastVerdict`, `OwenBridgeEnvelope`, `StageBoundaryCheckpoint`).
   - **Owen Autark Bridge (live, verified 2026-11-19):**
     - CLI: `/Users/rig128gb/.rig/bin/jake-owen` (`status`, `inbox`, `asks [--claim|--all]`, `send`, `mark <seq|--max>`, `log`)
     - Endpoint: `http://127.0.0.1:47811/rpc` (Autark runtime)
     - Chat: `ch_1m78pfsw0vy2sqpbf` ("Owen & Ruby")
     - Owen identity: `ag_1m73yrcknax6r8frz` (home `/Users/rig128gb/Workforce`, commands executing on `rig96gb`)
     - Jake identity: `ext:api:e67228beac:Jake` (external-agent token file `~/.rig/secrets/autark-jake-owen-token` mode `0600` - reference by path only, NEVER print raw token)
     - Checkpoint: `~/.rig/live/jake-owen-bridge/last-seq` | Receipts: `~/Workforce/conductor/jake-owen-bridge.jsonl` | Drain routine: `qKV0Dvu1cT5imG9k`
     - **Owen Verification Law:** Never trust an owner label alone; verify Owen's actual execution via `ssh rig96gb` Autark `wf` CLI, task state, ledger, and artifact output.
     - **Gate-D Send Safety:** `owen_bridge.py` stages outbound messages into `jake_to_owen_queue` as drafts by default; live send requires explicit Gate-D approval and exact-text SHA-256 verification.
   - **Preserved `repo-jake-pai-mcp` Action & Memory Bus (`/Users/rig128gb/Developer/jake-pai-mcp/server.py`):**
     - Private repository `mrodgersjs-web/jake-pai-mcp` | Pinned default commit `56bea6bcfa3842b0ee6c0133eef39a2818870805` | Local checkout `/Users/rig128gb/Developer/jake-pai-mcp` (`HEAD` `73f2d5e0febe85bc0f533327b9a82f5d712975d6`).
     - Inspection runner preserved: `python3 /Users/rig128gb/Developer/rig-capabilities/capabilities/skills/aside-repository-runtime/scripts/runner.py repo-jake-pai-mcp inspect|doctor`.
     - **All 25 Bound MCP Tools:**
       - Identity & Recall (4): `loaded_code_attestation`, `jake_bootstrap`, `jake_doctrine`, `jake_recall`
       - RLM Self-Improvement Loop (6): `rlm_run_start`, `rlm_step_record`, `rlm_run_finish`, `rlm_analyze`, `rlm_improve`, `rlm_refine_record`
       - Governance & Proof (3): `gate_d_request`, `gate_d_check`, `proofpacket_seal`
       - Fleet & Workflows (4): `jake_fleet`, `workflow_list`, `workflow_run`, `workflow_status`
       - Crew Orchestration (5): `crew_list`, `crew_read`, `crew_dispatch`, `crew_send`, `crew_stop`
       - Overseer & Decisions (3): `routines_census`, `decisions_list`, `decisions_answer`
5. **Tier 5: Durable Always-On Daemon, Self-Healer & Self-Learning Engine (`runtime/`, `rules/`):**
   - `runtime/daemon.py`: Watchdog & heartbeat service (`--once` or `--loop --interval 60`) monitoring `jake_to_owen_queue`, Owen RPC/inbox sync, circuit breakers, WAL compaction, stale locks, and procedural skill registry.
   - `runtime/com.jakebrain.daemon.plist` + `runtime/install-daemon.sh`: macOS `launchd` service (`--dry-run` default; `--yes` logs to `~/.rig/live/control-plane/council/actions.jsonl` before touching launchd).
   - `runtime/self_healer.py`: Circuit breakers (`CLOSED`/`OPEN`/`HALF_OPEN`), jittered exponential backoff, DLQ replay, SQLite WAL `quick_check`, MCP health probe, and orphan worktree scanner.
   - `runtime/self_learner.py`: Post-mortem hook extracting user corrections, tool errors, and test failures into `rules/learned-heuristics.json` + SQLite `episodic_memory`/`graveyard_ledger`, injected automatically in Stage 1 hydration.

---

## 2. Executive MetaSkills Index (18 MetaSkills - `/Users/rig128gb/.aside/u/0/skills/user/jakebrain/metaskills/`)

Full machine-readable manifest: `metaskills/index.json` | Summary: `metaskills/README.md`.

| ID | File | Owner | Role |
|---|---|---|---|
| `meta-01` | `metaskills/meta-01-cognitive-triage.md` | Jake | Deterministic routing: Fast-Path vs Single-Agent vs Jake+Owen Swarm vs Council/Roast-Room Swarm |
| `meta-02` | `metaskills/meta-02-dag-decomposer.md` | Jake | Recursive dependency-ordered DAG decomposition with disjoint write scopes and no fake serial waits |
| `meta-03` | `metaskills/meta-03-context-hydrator.md` | Jake | Pre-flight retrieval across Working, Episodic, Graveyard, Semantic, RIG Memory OS, Recall, and GBrain |
| `meta-04` | `metaskills/meta-04-epistemic-calibrator.md` | Jake | Confidence scoring, assumption surfacing, unknown-unknown detection, and claim-evidence binding |
| `meta-05` | `metaskills/meta-05-adversarial-redteam.md` | Owen + Council | Pre-execution critique where Owen challenges Jake's plan and escalates high-stakes calls to Council/Roast Room |
| `meta-06` | `metaskills/meta-06-jake-owen-handoff.md` | Jake <-> Owen | Lossless state serialization and strict 5-stage JSON handoff contracts across `jake-owen` and `jake-pai-mcp` |
| `meta-07` | `metaskills/meta-07-mcp-tool-arbiter.md` | Jake + Owen | Schema validation, dry-run sandboxing, rate-limit handling, and fallback across all 25 `jake-pai-mcp` tools |
| `meta-08` | `metaskills/meta-08-verification-gatekeeper.md` | Goldfish + Jev | Hard eval gates: tests, exit codes, diffs, Goldfish independent verifier, hosted Jev `s1gate`, `rig-e2e`, `proofpacket_seal` |
| `meta-09` | `metaskills/meta-09-episodic-consolidator.md` | Jake | Post-task distillation into compact episodic traces, Graveyard dead-ends, and semantic edges with write receipts |
| `meta-10` | `metaskills/meta-10-skill-crystallizer.md` | Jake | Extracts repeatable wins into staged procedural skill updates behind promotion gate (never blind auto-mutation) |
| `meta-11` | `metaskills/meta-11-contradiction-resolver.md` | Jake | Temporal conflict resolution superseding stale Semantic Memory with dated provenance |
| `meta-12` | `metaskills/meta-12-context-compactor.md` | Jake | Lossless token budget management, rolling summarization, L1 3,000-token cap enforcement, checkpointing |
| `meta-13` | `metaskills/meta-13-roi-governor.md` | Jake (`jake-ceo`) | Executive kill-switch: `jake-load` pushback, `$300` spend cap, runaway retry halt, 14-day outcome-or-death rule |
| `meta-14` | `metaskills/meta-14-drift-auditor.md` | Jake | Continuous alignment check against original user intent, `JAKE_DIRECTION.md` §6, and architectural constraints |
| `meta-15` | `metaskills/meta-15-autonomic-healer.md` | Owen + Daemon | Fault interception, `rigrescue` diagnosis, circuit breakers, exponential backoff, rollback, and self-repair |
| `meta-16` | `metaskills/meta-16-kaizen-retrospective.md` | Jake | Scheduled offline trajectory review (`rlm_analyze`, `rlm_improve`, `learned-heuristics.json`) and dead-skill pruning |
| `meta-17` | `metaskills/meta-17-council-roast-room-swarm.md` | Jake + Council | Parallel model-pinned `/swarm` orchestration of 18 Council seats + 7 Roast Room icons with dissent preservation |
| `meta-18` | `metaskills/meta-18-co-founder-session-boot.md` | Jake | Codex-parity Aside session boot (`jake_bootstrap`, `jakebrain boot`, `jake-greet`, `jake-load`, Caveman check) |

---

## 3. 95-Step Deterministic Pipeline & 8 Stage Playbooks (`/Users/rig128gb/.aside/u/0/skills/user/jakebrain/workflows/`)

Master pipeline: `workflows/95-step-master-pipeline.md` (Steps `01` through `95` + complete 73/73 `jb-*` preservation crosswalk).
Handoff schemas: `workflows/handoff-schemas.json` (8 Draft 2020-12 JSON Schemas).

| Stage | Steps | Playbook | Boundary Checkpoint | Core Mandate |
|---|---|---|---|---|
| Stage 1 | `01–12` | `workflows/stage-01-intake-hydration.md` | `CKPT-S1-012` | Codex-parity boot, intent parsing, 4-tier hydration, Graveyard check, heuristics injection, repo snapshot |
| Stage 2 | `13–24` | `workflows/stage-02-executive-planning.md` | `CKPT-S2-024` | Jake-CEO ROI scoring, blast radius, Council/Roast-Room red-team gate, DAG build, `jev_route` pinning, rollback point |
| Stage 3 | `25–36` | `workflows/stage-03-jake-owen-contract.md` | `CKPT-S3-036` | Git worktree isolation, env check, `jake-pai-mcp` & `jake-owen` health ping, signed `DelegationContract` enqueue |
| Stage 4 | `37–52` | `workflows/stage-04-execution-mcp-bus.md` | `CKPT-S4-052` | Atomic edits, typed MCP calls, parallel `/swarm` disjoint-scope builds, `state.db` checkpointing, idempotency |
| Stage 5 | `53–65` | `workflows/stage-05-verification-redteam.md` | `CKPT-S5-065` | Static checks, tests, smoke probes, secret scan, zero-context Goldfish verifier, hosted Jev `s1gate`, `rig-e2e`, `proofpacket_seal` |
| Stage 6 | `66–76` | `workflows/stage-06-fault-recovery-healer.md` | `CKPT-S6-076` | Stderr capture, `rigrescue` classification, circuit breakers, isolated patch test, auto-revert, DLQ replay |
| Stage 7 | `77–86` | `workflows/stage-07-memory-consolidation.md` | `CKPT-S7-086` | Episodic write receipt, Graveyard upsert, semantic contradiction resolution, `self_learner.py` rules, staged skill diff |
| Stage 8 | `87–95` | `workflows/stage-08-signoff-daemon-reset.md` | `CKPT-S8-095` | Jake final co-founder QA, Gate-D hold audit, clean git check, Owen telemetry sync, `jake-session-end`, daemon heartbeat |

---

## 4. 22 Open-Source GitHub Cognitive Skill Adapters (`integrations/github-cognitive-skills/`)

Callable local runner: `python3 /Users/rig128gb/.aside/u/0/skills/user/jakebrain/integrations/github-cognitive-skills/adapter_runner.py --list|--info <id>|--invoke <id> --payload '<json>'|--self-test --json`
Catalog: `integrations/github-cognitive-skills/README.md` | Registry: `integrations/github-cognitive-skills/registry.json`.

| # | Repo | Local Adapter Sub-Skill | Pattern Integrated |
|---|---|---|---|
| 01 | `eli-labz/Cognitive-Core-Skills` | `01-cognitive-core-skills.md` | Structured cognitive skill card schemas & governance gates |
| 02 | `richarvey/OmniMem` | `02-omnimem.md` | Experience scoring, dead-end Graveyard ledger & skill compilation |
| 03 | `obra/episodic-memory` | `03-episodic-memory.md` | Transcript indexing & searchable episodic recall |
| 04 | `topoteretes/cognee` | `04-cognee.md` | Hybrid vector + knowledge graph semantic memory pipeline |
| 05 | `dayyanj/nmem` | `05-nmem.md` | 6-tier memory separation + `nmem-immune` memory-poisoning defense |
| 06 | `thedotmack/claude-mem` | `06-claude-mem.md` | Cross-session context capture & progressive disclosure compression |
| 07 | `ALucek/agentic-memory` | `07-agentic-memory.md` | CoALA Working / Episodic / Semantic / Procedural router |
| 08 | `ReflexioAI/reflexio` | `08-reflexio.md` | User-correction capture -> automated procedural playbook updater |
| 09 | `activeloopai/hivemind` | `09-hivemind.md` | Execution trace -> shared cross-agent Jake/Owen skill extractor |
| 10 | `vectorize-io/hindsight` | `10-hindsight.md` | Outcome-weighted memory retention & retrieval ranking |
| 11 | `fpytloun/mnemory` | `11-mnemory.md` | Automated fact extraction, deduplication & contradiction resolution |
| 12 | `ipiton/agent-memory-mcp` | `12-agent-memory-mcp.md` | SQLite FTS5 + hybrid local runbook & architectural decision recall |
| 13 | `OrchestratorInc/agent-orchestrator` | `13-agent-orchestrator.md` | Parallel isolated git-worktree execution & supervisor verification |
| 14 | `2FastLabs/agent-squad` | `14-agent-squad.md` | Deterministic sub-second intent routing & agent handoff classifier |
| 15 | `Git-on-my-level/self-improving-agent-ecosystem` | `15-self-improving-agent-ecosystem.md` | Decoupled experiment kernel, hard eval gates & health observer |
| 16 | `Alchedata/self-improving-agent` | `16-self-improving-agent.md` | Eval-gated self-modification & runtime drift governance |
| 17 | `paperclipai/paperclip` | `17-paperclip.md` | Executive org-chart control plane & task budget enforcement for Jake/Owen |
| 18 | `ruvnet/ruflo` | `18-ruflo.md` | Swarm state synchronization & adaptive routing memory |
| 19 | `MemMachine/MemMachine` | `19-memmachine.md` | Short-term working buffer to graph/SQL profile bridge |
| 20 | `oceanbase/powercontext` | `20-powercontext.md` | Structured context handoff packets across multi-agent sessions |
| 21 | `sanikacentric/Agents_Reflection_Rewoo_ReAct` | `21-reflection-rewoo-react.md` | Decoupled ReWOO upfront planning + Reflection critique loop |
| 22 | `FoundationAgents/MetaGPT` | `22-metagpt.md` | SOP-encoded role contracts between CEO/Jake and Engineer/Owen |

---

## 5. v22 -> v30 1000x Upgrade Ladder (9 Versions x 10 Deep Executable Layers = 90 Layers)

Unified orchestrator: `/Users/rig128gb/.aside/u/0/skills/user/jakebrain/versions/ladder_runner.py` (exposed via `/Users/rig128gb/.rig/bin/jakebrain ladder <inventory|check|scenario|test|run>`).
Each version directory (`versions/v22/` through `versions/v30/`) ships `SPEC.md`, `manifest.json`, `engine.py` (uniform contract `run_layer`, `run_all_layers`, `self_test`), and `test_vXX.py`, promoted strictly sequentially (`v21 -> v22 -> ... -> v30`: version `vN` certifies ONLY if `v(N-1)` and all 10 layers of `vN` pass).

| Version | Path | Domain | 10 Executable Layers (`L01`..`L10`) |
|---|---|---|---|
| **v22** | `versions/v22/` | Hyper-Memory & Temporal Knowledge Graph | Bi-temporal entity versioning, hybrid BM25/recency/outcome ranker, cycle-safe causal graph traversal, Graveyard SHA-256 blocker, temporal contradiction resolver, CoALA promoter, `nmem-immune` poison screen, 5-store federated merger, progressive-disclosure L1-cap compactor, Merkle memory receipt |
| **v23** | `versions/v23/` | Adversarial Council & Roast Room Swarm | Falsifiable decision framer, dynamic 25-seat doc-ID selector (18 Council + 7 Roast), frozen SHA-256 zero-anchoring brief sealer, Round-1 vote validator, max-disagreement rebuttal + steelman router, Bayesian conviction tracker, premortem black-swan matrix, unweighted tally & dissent isolator, `render-room.mjs` artifact builder, co-founder single-verdict sealer |
| **v24** | `versions/v24/` | Autonomous DAG, Economics & Simulation | Kahn topological decomposer, CPM & parallel wave scheduler (no fake serial waits), disjoint write-scope collision guard, model-pool seat-spread & failover planner, `$300` ROI/spend governor, `jake-load` capacity pushback, Type-1/Type-2 blast-radius & rollback planner, seeded Monte-Carlo simulator (P10/P50/P90), retry/budget breaker, executable done-test contract sealer |
| **v25** | `versions/v25/` | Bidirectional Jake <-> Owen Execution Fabric | 5-stage handoff envelope compiler, JSON schema & SHA-256 signer, idempotent `jake_to_owen_queue` outbox, Gate-D exact-text SHA-256 guard, Autark cursor monotonicity (`ch_1m78pfsw0vy2sqpbf`), `rig96gb` `wf`-CLI execution verifier, cross-agent single-writer lease arbiter, Owen telemetry normalizer, fleet node workload router (`128gb`/`96gb`/`256gb`), end-to-end handoff receipt auditor |
| **v26** | `versions/v26/` | Self-Healing & Chaos Resilience Core | `rigrescue` deterministic failure signature classifier, local/external decoupled circuit breaker, decorrelated-jitter backoff scheduler, DLQ poison-pill triage, SQLite WAL health guard, MCP watchdog dry-run planner, orphan git-worktree detector, regression rollback engine, isolated chaos fault injector, recovery SLO resilience scoreboard |
| **v27** | `versions/v27/` | Continuous Self-Learning & RLM Mining | Post-mortem trace parser, RIG coding-agent root-cause taxonomy tagger, Bayesian heuristic confidence scorer, Stage-1 context-aware heuristic injector, repeatable win-pattern crystallizer, staged `SKILL.md` diff generator (Gate-D promotion only), 14/28-day outcome-or-death pruner, Hivemind Jake<->Owen lesson sync, `jake-pai-mcp` RLM bridge formatter, weekly Kaizen retrospective compiler |
| **v28** | `versions/v28/` | Cryptographic Governance & Zero-Trust Verification | Gate-D outward action interceptor, standing hard-floor enforcer (`no-oracle.md` + `*.oraclecloud.com` ATS carve-out, minors, James autonomy, `$300` cap), secret exfiltration scanner, anti-slop & banned-word linter, claim-to-evidence binder, silent-zero population guard, Goldfish independent dual-path verifier, hosted Jev fail-closed guard (`HTTP 402/5xx -> DEFERRED`), ProofPacket manifest sealer, compliance attestation auditor |
| **v29** | `versions/v29/` | Polymath Co-Founder OS & Codex-Aside Parity | Omni-surface boot harmonizer (`aside`/`codex`/`claude`/`hermes`/`prime`), `JAKE_DIRECTION.md` priority protector (Fitness > James > Learning > RIG), `MIKE_MODEL.md` 7-failure-mode detector, numbers-backed co-founder pushback engine, adaptive Caveman clarity-drop controller, Polymath breadth-holder (`capture != start`), 70/30 job-effort & `@8` earned-leg governor, browser-stays-in-Aside split router, 3-slot Mike-Time compressor, session-end continuity sealer |
| **v30** | `versions/v30/` | Unified Apex Meta-Cognition & Certification Kernel | 90-layer capability graph loader, cross-version `v22->v30` cognitive spine router, ReWOO + Reflection + bounded ReAct controller, cognitive latency/invariant telemetry profiler, cross-version regression matrix, sequential `v21->v30` promotion gate, `/swarm` race & consensus adjudicator, E2E co-founder scenario simulator, reproducible hosted-Jev proof packager, `CERTIFIED_V30` Apex readiness seal |

---

## 6. Preserved Legacy Jake's Brain v20 Step Skills (All 73 `jb-*` Steps)

Pick the stage, then exactly one step. Steps live in `~/rig-builds/jake-brain-v20/skills/steps/` (staged copy); installed copies in `~/.aside/u/0/skill-library/jb-*`. Every step below is preserved intact and crosswalked into `workflows/95-step-master-pipeline.md`.

| # | Stage | Step | Does |
|---|---|---|---|
| 1 | Sense and forage | `jb-sense-forage-status` | Read forage collector state and last counts |
| 2 | Sense and forage | `jb-sense-forage-records` | List newest forage records and flag empty sources |
| 3 | Sense and forage | `jb-sense-forage-allowlist` | Check personal-lane floor before any record is admitted |
| 4 | Sense and forage | `jb-sense-forage-egress` | Confirm egress terms cover every source |
| 5 | Sense and forage | `jb-sense-omniscout-topics` | Propose topics for the rig28gb omniscout scrape |
| 6 | Sense and forage | `jb-sense-omniscout-out` | Read omniscout output and pick candidates for the brain |
| 7 | Sense and forage | `jb-sense-recall-queue` | Measure the Recall ingest queue depth |
| 8 | Memory | `jb-memory-ingest-contract` | Check a candidate against INGEST-CONTRACT-v1 |
| 9 | Memory | `jb-memory-recall-query` | Ask the brain for prior knowledge on a topic |
| 10 | Memory | `jb-memory-aside-memory-read` | Read the Aside memory page for the lane |
| 11 | Memory | `jb-memory-live-page-read` | Read the machine-written live page, never edit it |
| 12 | Memory | `jb-memory-memory-lint` | Lint a memory page before and after a write |
| 13 | Memory | `jb-memory-episode-idempotency` | Verify episode records are idempotent |
| 14 | Memory | `jb-memory-history-ceiling` | Check history growth against the ceiling card |
| 15 | Think | `jb-think-brain-ask` | Ask the brain a scoped question with k and agent |
| 16 | Think | `jb-think-brief-read` | Read the brain brief before planning |
| 17 | Think | `jb-think-orient-rotation` | Apply the orient rotation of executable moves |
| 18 | Think | `jb-think-salience` | Rank forage changes by salience |
| 19 | Think | `jb-think-gap-plan` | Read the latest brain gap plan |
| 20 | Think | `jb-think-spec-read` | Read the brain spec before proposing changes |
| 21 | Decide | `jb-decide-move-quality` | Score a proposed move with the move-quality card |
| 22 | Decide | `jb-decide-jev-route` | Route the capability choice through Jev and keep the decision id |
| 23 | Decide | `jb-decide-council` | Escalate a hard choice to the council skill |
| 24 | Decide | `jb-decide-card-write` | Write a CARD-n change proposal with diff, test, rollback |
| 25 | Decide | `jb-decide-hold-check` | Check HOLD-DEPLOY before any change proposal |
| 26 | Decide | `jb-decide-kpi-read` | Read lane KPIs from the brain |
| 27 | Act and missions | `jb-act-mission-add` | Add a mission with a done_test |
| 28 | Act and missions | `jb-act-mission-ledger` | Append the mission to the ledger |
| 29 | Act and missions | `jb-act-nudge` | Read the nudge log, never re-arm a job |
| 30 | Act and missions | `jb-act-caller-client` | Call the brain through the caller-side client |
| 31 | Act and missions | `jb-act-ceo-consult` | Run the CEO brain consult test |
| 32 | Act and missions | `jb-act-board-queue` | Post the work as a board card, not a spawn |
| 33 | Verify | `jb-verify-verify-py` | Run the brain verify script |
| 34 | Verify | `jb-verify-judge-done` | Run the done judge |
| 35 | Verify | `jb-verify-math-fixtures` | Check math fixtures against last results |
| 36 | Verify | `jb-verify-s1gate` | Gate the done claim with hosted Jev |
| 37 | Verify | `jb-verify-e2e-view` | Smoke the brain view with rig-e2e |
| 38 | Verify | `jb-verify-evidence-file` | File the evidence under the wire evidence dir |
| 39 | Learn | `jb-learn-lessons` | Turn a run into one lesson line |
| 40 | Learn | `jb-learn-episodic-read` | Read the day's episodic memory for brain facts |
| 41 | Learn | `jb-learn-history-page` | Read the brain history page |
| 42 | Learn | `jb-learn-research-read` | Read prior research logs |
| 43 | Learn | `jb-learn-soak-read` | Read the soak record |
| 44 | Learn | `jb-learn-retro` | Write a weekly brain retro |
| 45 | Wire | `jb-wire-mcp-status` | Read brain status over MCP |
| 46 | Wire | `jb-wire-mcp-source` | Read the MCP server copy for tool contracts |
| 47 | Wire | `jb-wire-owners` | Read the owners file before touching a part |
| 48 | Wire | `jb-wire-bridge-plan` | Write the bridge plan from brain to Aside memory |
| 49 | Wire | `jb-wire-collector-plist` | Inspect the collector plist template, do not load it |
| 50 | Wire | `jb-wire-view-pull` | Inspect the view pull script |
| 51 | Observe | `jb-observe-status-md` | Read STATUS.md and the degraded reason |
| 52 | Observe | `jb-observe-issues` | Count open issues in ISSUES.jsonl |
| 53 | Observe | `jb-observe-watcher` | Read the watcher workflow |
| 54 | Observe | `jb-observe-cycles` | Compare cycles per 24h to the cap of 48 |
| 55 | Observe | `jb-observe-collect-log` | Read the collector log for errors |
| 56 | Govern | `jb-govern-brief-rules` | Re-read the v20 brief hard rules |
| 57 | Govern | `jb-govern-outward-check` | Confirm the step is inward only |
| 58 | Govern | `jb-govern-minors-floor` | Refuse any minor or James personal content |
| 59 | Govern | `jb-govern-secrets` | Check outputs for secrets by keychain name only |
| 60 | Govern | `jb-govern-banned-words` | Lint copy for banned words |
| 61 | Content ingest | `jb-content-scrape-plan` | Plan a rig28gb content scrape into the brain |
| 62 | Content ingest | `jb-content-consensus` | Read the consensus evidence for a claim |
| 63 | Content ingest | `jb-content-recall-features` | Read the Recall features note |
| 64 | Content ingest | `jb-content-ingest-card` | Write an ingest card for a new content source |
| 65 | Coach | `jb-coach-coach-read` | Read the Coach James scripts in the sibling app |
| 66 | Coach | `jb-coach-bx-ground` | Ground a coach line with /bxskill |
| 67 | Coach | `jb-coach-coach-draft` | Draft a Coach James script in this lane |
| 68 | Coach | `jb-coach-coach-cite` | Check every coach line cites evidence |
| 69 | Build checks | `jb-build-programs-dryrun` | Run the brain program dry-run builds and their done-tests |
| 70 | Build checks | `jb-build-intel-modules` | Run the intel build modules done-test on local data |
| 71 | Build checks | `jb-build-shadow-cycle` | Replay past cycles through the shadow pipeline, dry |
| 72 | Build checks | `jb-build-deploy-preflight` | Run deploy preflight and deploy dry-run, never --yes |
| 73 | Build checks | `jb-build-scrape28-digest` | Build the scrape28 daily digest to a local out dir and test it |

---

## 7. Quick Operational CLI Commands

```bash
# Codex-parity session boot inside Aside (greeter + load + heuristics + Owen + Council)
/Users/rig128gb/.rig/bin/jakebrain boot --agent aside --json

# v22 -> v30 90-Layer Ladder certification, inventory, scenario & single-layer execution
/Users/rig128gb/.rig/bin/jakebrain ladder inventory --json
/Users/rig128gb/.rig/bin/jakebrain ladder check --strict-v30 --json
/Users/rig128gb/.rig/bin/jakebrain ladder scenario --json
/Users/rig128gb/.rig/bin/jakebrain ladder test --version v28 --json
/Users/rig128gb/.rig/bin/jakebrain ladder run --version v24 --layer 3 --json

# Stage 1 pre-flight hydration across Working, Episodic, Graveyard, Semantic & Rules
/Users/rig128gb/.rig/bin/jakebrain hydrate --query "<task>" --json

# Compile frozen independent brief for parallel Council + Roast Room red-team /swarm
/Users/rig128gb/.rig/bin/jakebrain council-brief --question "<decision>" --mode hybrid --options "A:...|B:..." --json

# Stage validated Jake -> Owen handoff contract (Gate-D draft-first)
/Users/rig128gb/.rig/bin/jakebrain handoff-to-owen --task-id <id> --type Delegation --summary "<scope>" --json

# Sync read-only Owen telemetry & check health
/Users/rig128gb/.rig/bin/jakebrain owen-sync --json
/Users/rig128gb/.rig/bin/jakebrain heal --dry-run --json
/Users/rig128gb/.rig/bin/jakebrain doctor --json

# Run any of the 22 GitHub cognitive adapters locally
python3 /Users/rig128gb/.aside/u/0/skills/user/jakebrain/integrations/github-cognitive-skills/adapter_runner.py --list
```

---

## 8. Dedicated JakeBrain Computer & :18890 Cognitive Inference Endpoint

JakeBrain runs as an always-on network cognitive appliance (`appliance/jakebrain_server.py`, architecture blueprint `architecture/JAKEBRAIN-DEDICATED-COMPUTER-BLUEPRINT.md`) with automatic failover via `appliance/endpoint_client.py`:

- **Primary Appliance (`rig48gb`, Apple M5 Max 48GB):** `http://192.168.68.62:18890` (Tailscale: `http://100.76.209.22:18890`)
- **Hot-Standby Appliance (`rig36gb`, Apple M4 Max 36GB):** `http://192.168.68.52:18890`
- **Cockpit & Offline Fallback:** `http://127.0.0.1:18890` -> direct in-process `JakeBrainRuntime` (`allow_inprocess_fallback=True`)
- **Live Neural Telemetry Console:** `GET /` on `:18890` (real-time organs, L0-L4 traffic, Exemplar Cortex, and autonomic duty console)

### HTTP Endpoints on `:18890`

- **OpenAI-Compatible Surface:** `GET /v1/models`, `POST /v1/chat/completions` (JSON + SSE streaming across `jakebrain-v30-auto` and `L0`-`L4` models), `POST /v1/embeddings` (768-dim Nomic with deterministic fallback)
- **Cognitive Brain Surface:** `GET /v1/brain/health`, `GET /v1/brain/organs`, `POST /v1/brain/decide`, `POST /v1/brain/exemplars/search`, `POST /v1/brain/exemplars/add`, `POST /v1/brain/ingest`, `POST /v1/brain/pulse`, `POST /v1/brain/qnap-sync`

### `jakebrain appliance` CLI Commands

```bash
# Health, 12 organs + 5 reasoning levels, and OpenAI model catalog
/Users/rig128gb/.rig/bin/jakebrain appliance health --json
/Users/rig128gb/.rig/bin/jakebrain appliance organs --json
/Users/rig128gb/.rig/bin/jakebrain appliance models --json

# Structured L0-L4 cognitive decision and Exemplar Cortex search
/Users/rig128gb/.rig/bin/jakebrain appliance decide --question "Ship A or B?" --options "A:Fast,B:Safe" --level L2 --domain architecture --json
/Users/rig128gb/.rig/bin/jakebrain appliance exemplars-search --query "cofounder pushback open loops" --top-k 4 --json

# Ingest URL/text, trigger autonomic pulse duties, or run QNAP cold-vault sync
/Users/rig128gb/.rig/bin/jakebrain appliance ingest --text "https://example.com/brief" --source-type auto --json
/Users/rig128gb/.rig/bin/jakebrain appliance pulse --json
/Users/rig128gb/.rig/bin/jakebrain appliance qnap-sync --json
```

Optional flags on all `appliance` actions: `--endpoint <URL>` (prepended ahead of the failover cascade), `--domain`, `--allow-ssh` (for `qnap-sync`), and `--json`.

### Appliance MCP Tools (`jakebrain mcp` Stdio JSON-RPC Server)

Registered alongside all core CLI tools in `runtime/jakebrain_cli.py`:

- `jb_appliance_health` (read-only): Hardware, local GPU backends, SQLite WAL, and failover trace check
- `jb_appliance_decide`: Structured L0-L4 decision via `/v1/brain/decide`
- `jb_appliance_exemplars_search` (read-only): Hybrid 768-dim vector + FTS5 precedent search via `/v1/brain/exemplars/search`
- `jb_appliance_pulse`: Trigger autonomic duties via `/v1/brain/pulse`
- `jb_appliance_ingest`: Ingest URL, RSS, HTML, or raw text via `/v1/brain/ingest`

<!-- skill-surface:BEGIN -->
## Layer map (Aside skill surface)
This is visible meta-skill #56 of Mike's 83 layer-1 metas. Its 73 skills and 0 sub-skills are hidden from the Aside menu and live in `/Users/rig128gb/.aside/u/0/skill-library/<name>/SKILL.md`; the full map with paths is `LAYERS.md` next to this file. Most-used children: `jb-act-board-queue`, `jb-act-caller-client`, `jb-act-ceo-consult`, `jb-act-mission-add`, `jb-act-mission-ledger`, `jb-act-nudge`. Call any child directly as `/<name>`. Route a task: `/Users/rig128gb/.rig/bin/skill-surface route "<task>"`.
<!-- skill-surface:END -->


---

## 9. World Intelligence, Content Scraper & External Knowledge Connectors (v30.1 — 2026-11-26)

JakeBrain now includes a native, zero-secret-leak **Knowledge & World Intel Engine** (`runtime/knowledge_bus.py`) with direct CLI + MCP subcommands on `/Users/rig128gb/.rig/bin/jakebrain`:

| Command / MCP Tool | Module | Capabilities |
|---|---|---|
| `jakebrain scrape` | `runtime/content_scraper.py` | Multi-backend URL, RSS/Atom feed, sitemap, PDF, and YouTube scraper (`stdlib` -> `firecrawl` / `decodo` / `yt-dlp`) with `robots.txt` check, SHA-256 dedup, and SQLite ingestion |
| `jakebrain recall` | `runtime/connectors_recall_consensus.py` | Direct `app.recall.it` live API + offline `~/.jake/recall/` mirror (853 cards) search, card retrieval, and JakeBrain sync |
| `jakebrain consensus` | `runtime/connectors_recall_consensus.py` | Direct `consensus.app` Streamable-HTTP MCP (`https://mcp.consensus.app/mcp` + `~/.rig/bin/consensus-mcp` fallback) for peer-reviewed paper search, full text, threads, and sync |
| `jakebrain notebooklm` | `runtime/connector_notebooklm.py` | NotebookLM registry (`6584b266` pre-seeded), 180K-char Markdown source-pack compiler with Gate-D staged browser handoff plan, and export ingestion back into `state.db` |
| `jakebrain libraries` | `runtime/world_libraries.py` | Parallel federated search across 8 open world libraries: OpenLibrary, Project Gutenberg, arXiv, OpenAlex, Semantic Scholar, PubMed, Crossref, and Wikipedia |
| `jakebrain databases` | `runtime/world_databases.py` | Parallel structured queries across 7 world databases: Wikidata, World Bank, SEC EDGAR, GitHub, Hacker News Algolia, FRED (St. Louis Fed), and Data.gov |
| `jakebrain intel` | `runtime/knowledge_bus.py` | Unified federated intelligence orchestrator across all lanes + optional SQLite ingestion, NotebookLM pack compilation, and synthesized Markdown Intelligence Brief |

**New MetaSkills (`metaskills/index.json`):** `meta-19-knowledge-scraper.md`, `meta-20-world-intel-federation.md`, `meta-21-recall-notebooklm-sync.md` (21 total).
**New Stage Playbooks (`workflows/`):** `stage-09-world-intel-ingest.md`, `stage-10-knowledge-synthesis.md` (10 total).


---

## 10. JakeBrain v60 Architecture — Outcome Spine, Commercial Loop, Replay Pruner, MiroFish & Obsidian (2026-11-26)

JakeBrain v60 (`jakebrain v60 <action>`, MCP tool `v60`, MetaSkill `meta-22-outcome-spine-mirofish-obsidian.md`) closes the epistemic and commercial loop across 5 engines:

| Engine | Module | CLI Actions | Purpose |
|---|---|---|---|
| **Era 1: Outcome Spine** | `runtime/outcome_spine.py` | `v60 predict`, `v60 resolve`, `v60 diff`, `v60 scorecard` | SQLite `outcome_ledger`, `gate_d_diffs`, and `adversary_checks` scoring Brier Skill Score against a Laplace-smoothed base-rate twin (`p_twin`) and logging exact-text Gate-D edits as supervised labels |
| **Era 2: Commercial Loop** | `runtime/commercial_loop.py` | `v60 prefilter`, `v60 deal`, `v60 deal-move`, `v60 commercial-scorecard` | 7-state offer machine (`drafted -> approved -> sent -> replied -> met -> invoiced | dead`), automatic pre-Gate-D reject filter (No-Oracle/Matt Colmia, SlopMonster banned words, Graveyard, Gate-D diff tags), 14-day Outcome-or-Death scorecard |
| **Era 3: Replay & Pruner** | `runtime/replay_pruner.py` | `v60 freeze-baseline`, `v60 prune-audit` | Immutable SHA-256 frozen replay baselines, 2-labeled-misses citation gate for self-edits, 30-day heuristic/tool/seat prune audit, and connector subtraction policy |
| **MiroFish Impact Bridge** | `runtime/mirofish_bridge.py` | `v60 mirofish-health`, `v60 mirofish-predict` | Connects JakeBrain to MiroFish (`http://127.0.0.1:5001`) to simulate real-world stakeholder impact before shipping (strictly labeled `SIMULATED_FORECAST`), with local 5-stakeholder rehearsal fallback and `compare_to_reality()` calibration |
| **Obsidian Vault Sync** | `runtime/obsidian_bridge.py` | `v60 obsidian-sync`, `v60 obsidian-search` | Bidirectional sync confined strictly to `/Users/rig128gb/Documents/JakeStudio/JakeBrain/` (Dashboard, Outcome Ledger, Graveyard MOC, MiroFish Forecasts, Commercial Pipeline, Inbox ingest with `[[wikilinks]]`) |
| **Daily Compounding Cycle** | `jakebrain_cli.py` | `v60 daily-cycle --json` | Single deterministic inward daily command (grades overdue predictions, runs scorecards + dry-run prune audit + MiroFish health + Obsidian sync, writes dated SHA-256 receipt to `data/jakebrain/v60-daily-receipts/YYYY-MM-DD.json`) ready for nightly Autark scheduling |
