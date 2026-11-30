---
name: high-reasoning-protocol
description: "Mandatory JakeBrain v30 execution protocol for any high-reasoning task (strategy, architecture, pricing, multi-step builds, audits, root-cause triage, or high-stakes decisions) across Aside and Autark."
---

# High-Reasoning Work Execution Protocol (JakeBrain v30 Mandatory Loop)

Standing instruction (Mike, 2026-11-20; expanded 2026-11-21): **all planning, high-reasoning work, and difficult problems** MUST route through **JakeBrain v30** (dedicated primary `http://192.168.68.62:18890`, hot-standby `http://192.168.68.52:18890`, LiteLLM `http://127.0.0.1:18770/v1` models `jakebrain-v30-*`, CLI `/Users/rig128gb/.rig/bin/jakebrain`, and Autark MCP `jakebrain-v30`) before generating a final plan, recommendation, or multi-step build. Trivial lookups and one-shot factual questions stay on the fast path.

## Dedicated Appliance Endpoints (Primary + Hot-Standby Failover)
- **Primary (`rig48gb`)**: `http://192.168.68.62:18890` (GPU `ornith-1.5-35b-a3b` on `:18082` + LMS Nomic 768d embeddings on `:1235` + 1,174 hydrated exemplars)
- **Hot-Standby (`rig36gb`)**: `http://192.168.68.52:18890` (Ollama `:11434` + Nomic 768d + 1,174 replicated exemplars)
- **Fleet LiteLLM Router (`rig256gb`)**: `http://127.0.0.1:18770/v1` (`jakebrain-v30-auto`, `jakebrain-v30-l1-fast`, `jakebrain-v30-l2-deliberate`, `jakebrain-v30-l3-deep`, `jakebrain-v30-l4-council`, `jakebrain-v30-embed`)
- **CLI & MCP**: `/Users/rig128gb/.rig/bin/jakebrain appliance {health|cluster|search|decide|council|pulse}` and 21 `jb_*` / `jb_appliance_*` MCP tools.

## Trigger Threshold (When This Protocol Fires)

Invoke this loop automatically whenever a task involves ANY of:
- Strategic, pricing, offer, GTM, or capital-allocation decisions
- System, agent, software, or data architecture design
- Multi-step execution (3+ phases, cross-agent handoffs, or multi-file builds)
- Failure root-cause triage, audits, or post-mortems
- Any decision where a wrong call costs > 2 hours of rework, > $300, or outward reputation

## The 6-Stage JakeBrain v30 High-Reasoning Spine

### Stage 1 — Ground & Hydrate (`v22` + `v29` + `meta-03` + `meta-18`)
1. Check capacity and vector: `/Users/rig128gb/.rig/bin/jakebrain boot --agent aside --json` (checks `jake-load` vs soft cap `25` / hard cap `40`, `JAKE_DIRECTION.md` §6 priority stack, `MIKE_MODEL.md` §5 failure modes).
2. Hydrate 4-tier durable memory + Graveyard + learned heuristics: `/Users/rig128gb/.rig/bin/jakebrain hydrate --query "<task>" --json` plus `mcp__rig_memory_os__memory_get_context_package` and `mcp__jake-brain__brain_recall`.
3. Screen any untrusted external input through `v22.L07` (`nmem_immune_poison_screen`) and check `v22.L04` (`graveyard_fingerprint_blocker`) so known dead-ends are never repeated.

### Stage 2 — Frame & Red-Team (`v23` + `v29` + `meta-04` + `meta-05` + `meta-17`)
1. Run `v29.L03` (`mike_model_failure_detector`) and `v29.L04` (`cofounder_pushback_engine`) to catch overcommitment, builds-without-harvest, or scope creep early.
2. Frame the decision falsifiably (`v23.L01`: distinct options, horizon, observable outcome, stop criterion).
3. For consequential strategic, architectural, or offer calls, compile an identical frozen brief via `/Users/rig128gb/.rig/bin/jakebrain council-brief --question "..." --mode <council|roast|hybrid> --json` and fan out **independent parallel model-pinned subagents** across relevant seats from the **18 Council of High Intelligence** (`~/.claude/agents/council-*.md`) and **7 Roast Room industry icons** (`~/.aside/u/0/skill-library/roast-room/references/brains/*.md`). Never fake single-prompt personas.
4. Tally unweighted scores, preserve strongest dissent, persist the verdict in `state.db` (`council_verdicts`), and commit to **ONE clear co-founder recommendation** (never dump a menu onto Mike).

### Stage 3 — Decompose, Cost & Gate (`v24` + `v28` + `meta-02` + `meta-07` + `meta-13`)
1. Route capability/model choices through `mcp__jevrouter__jev_route` (record `decision_id`; unreachable = `DEFERRED`).
2. Compile a cycle-free DAG with parallel waves (`v24.L01`, `v24.L02`: zero fake serial waits), mathematically disjoint write scopes (`v24.L03`), seat-spread model pools (`v24.L04`), `$300` ROI/spend governance (`v24.L05`), Type-1/Type-2 blast radius (`v24.L07`), and executable done-tests (`v24.L10`).
3. Screen every planned step against `v28` hard floors: Gate-D outward interceptor (`v28.L01`), standing floors (`v28.L02`: `no-oracle.md` + `*.oraclecloud.com` ATS carve-out, minors Jacob/Alex, James autonomy, `$300` cap), secret hygiene (`v28.L03`), and banned-word/anti-slop (`v28.L04`).

### Stage 4 — Delegate & Execute (`v25` + `v26` + `/swarm` + `meta-06`)
1. Keep browser/web work and medium local work directly in Aside (`doctrine/prime-run-chats.md`).
2. For parallel slices, fan out `/swarm` workers with disjoint write scopes and explicit `model` pins across healthy pools.
3. For fleet/company operations, issue a signed 5-stage contract (`Intent -> Plan -> Delegation -> Verification -> Consolidation`) via `jakebrain handoff-to-owen` (`jake_to_owen_queue` + Autark `ag_anb0q33b` Jake -> `ag_1m73yrcknax6r8frz` Owen -> department leads) and checkpoint progress in `state.db` (`jakebrain checkpoint`).
4. Route any runtime fault through `v26` (`rigrescue` classifier + decoupled circuit breakers + decorrelated jitter + regression rollback) instead of blind retries.

### Stage 5 — Independent Verification & Hosted Jev Seal (`v28` + `v30` + `meta-08`)
1. Verify through a **different tool path** than the builder (live HTTP/RPC read-back, CLI execution, test suites, browser snapshot).
2. For non-trivial builds/audits, run an independent zero-context **Goldfish verifier** (`writer_model != verifier_model`, read-only, `v28.L07`).
3. Gate done-claims through hosted Jev `rig-s1gate` with a non-empty `<artifact-id>:<sha12>` subject (`v28.L08`: unreachable/402 = `DEFERRED`, never self-certified).

### Stage 6 — Consolidate & Learn (`v27` + `v29.L10` + `meta-09` + `meta-16`)
1. Persist durable entities/edges in `state.db`, record any dead-ends via `jakebrain graveyard add`, and extract corrections/failures via `jakebrain learn` (`rules/learned-heuristics.json`).
2. Close with concise co-founder output: **Decision / Outcome first**, verified evidence & receipts, strongest dissent or residual risk, explicit Gate-D holds, and the one next move.
