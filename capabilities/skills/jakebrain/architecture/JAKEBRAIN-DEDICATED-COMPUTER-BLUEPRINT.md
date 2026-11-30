# JakeBrain v30 Dedicated Computer & Cognitive Inference Endpoint Blueprint

- **Document ID:** `JAKEBRAIN-DEDICATED-COMPUTER-BLUEPRINT-v30.1`
- **Architect Model:** `aside/gemini-4-carbon`
- **Target Builder Model:** `aside/gemini-4-neon`
- **Machine-Readable Companion Spec:** `/Users/rig128gb/.aside/u/0/skills/user/jakebrain/architecture/brain-organs-and-levels.json`
- **Primary Dedicated Brain Appliance:** `rig48gb` (`192.168.68.62`, Tailscale `100.76.209.22`, Apple M5 Max, 18 CPU / 40 Metal 4 GPU / 48 GB RAM)
- **Hot-Standby & Parallel Sensory Node:** `rig36gb` (`192.168.68.52`, Tailscale `100.89.143.27`, Apple M4 Max, 14 CPU / 32 Metal 4 GPU / 36 GB RAM)
- **Canonical Cognitive Endpoint:** `http://192.168.68.62:18890` (Standby `http://192.168.68.52:18890`, Cockpit Failover `http://127.0.0.1:18890`)

---

## 1. Hardware Decision & "Jake's Brain IS the Computer + Inference Endpoint" Paradigm

### 1.1 Architectural Shift: From Passive Library to Dedicated Cognitive Appliance

Historically, JakeBrain v20-v30 ran as an in-process Python CLI (`jakebrain_cli.py`) invoked inside individual sessions on Mike's cockpit (`rig128gb`). While durable in SQLite, an in-process library only thinks when a chat turn invokes it, competes with Aside Browser, Codex, and Autark for cockpit CPU/RAM, and forces each surface (Aside, Autark Jake `ag_anb0q33b`, Autark Owen `ag_1m73yrcknax6r8frz`, Codex, CLI, routines) to re-implement memory hydration and routing.

In the Dedicated Brain Appliance architecture, **Jake's Brain IS a dedicated physical computer (`rig48gb`) and an always-on network inference service (`:18890`)**:

1. **Zero Cockpit Contention:** `rig128gb` remains 100% responsive for Mike's browser, voice orb, and UI work. All continuous foraging, embedding, synaptic consolidation, OCR, and local L0-L2 reasoning execute on `rig48gb` hardware.
2. **One Brain Across Every Surface:** Aside, Autark (`ag_anb0q33b` and `ag_1m73yrcknax6r8frz`), Codex, `jake-pai-mcp`, and terminal scripts point standard OpenAI SDK clients at `http://192.168.68.62:18890/v1` or call structured cognitive endpoints at `http://192.168.68.62:18890/v1/brain/*`.
3. **Stateful Inference by Default:** Unlike a stateless raw LLM server, calling `POST /v1/chat/completions` or `POST /v1/brain/decide` on `:18890` automatically screens inputs through the `amygdala` (`L0`), hydrates 4-tier memory (`hippocampus` + `neocortex`), retrieves worked `gold_response` and `anti_pattern` pairs from the `exemplar_cortex`, routes across the 5-level hierarchy (`L0`-`L4`), verifies claims via `anterior_cingulate`, enforces Co-Founder voice via `wernicke_broca`, and records a hash-chained receipt.
4. **Continuous Autonomic Life:** Even when zero chat sessions are open, the `default_mode_network` brainstem loop runs 12 scheduled autonomic duties on `rig48gb`: scraping feeds, distilling exemplars, reconciling beliefs, patrolling for memory poisoning, syncing Owen on `rig96gb`, and archiving Merkle-verified snapshots to QNAP.

### 1.2 Head-to-Head Hardware Proof: `rig48gb` Primary vs `rig36gb` Hot-Standby

All metrics below come from live SSH hardware probes across the estate.

| Dimension | `rig48gb` (`192.168.68.62` / `100.76.209.22`) | `rig36gb` (`192.168.68.52` / `100.89.143.27`) | Architectural Verdict |
|---|---|---|---|
| **SoC Generation** | **Apple M5 Max** | **Apple M4 Max** | `rig48gb` has next-gen M5 single-thread IPC and neural/matrix throughput |
| **CPU Cores** | **18 cores** | 14 cores | **+28.6% CPU cores** on `rig48gb` for concurrent SQLite FTS5, regex `L0`, and HTTP workers |
| **Metal 4 GPU Cores** | **40 GPU cores** | 32 GPU cores | **+25.0% GPU cores** on `rig48gb` for low-latency MoE decode and OCR |
| **Unified Memory** | **48 GB unified RAM** | 36 GB unified RAM | **+12 GB (+33.3%) headroom** on `rig48gb` holds 35B MoE + 65K KV cache + Nomic + OCR simultaneously without swap |
| **Free Local NVMe** | **493 GiB free** | 198 GiB free | **2.49x free NVMe** on `rig48gb` for SQLite WAL growth, vector blobs, forage staging, and reserve GGUFs |
| **Current Workload** | Load avg `1.96`, uptime `27 days`, port `18890` FREE | Running Hermes Gateway + Ollama (`:11434`) | `rig48gb` has clean thermal/CPU headroom and zero gateway daemon contention |
| **Live Local GPU Models Already Warm** | `ornith-1.5-35b-a3b-crack-q4km` (`:18082`, 65K ctx, `draft-mtp`), `nomic-embed-text-v1.5` (`:1235`), `PaddleOCR-VL-1.6` (`:18191`) | Ollama (`:11434`) | `rig48gb` already runs the exact 3-model cognitive triad (MoE reasoning + 768d embeddings + vision OCR) |
| **On-Disk Local Reserve Models** | `Qwen3.8-27B-UD-Q5_K_M.gguf`, `Qwen3.5-9B-Q4_K_M.gguf`, `Flint-40B-A2.5B-abliterated-Q4_K_M.gguf`, `Nanbeige4.3-33B-abliterated-IQ4_XS.gguf` | Shared via `/Volumes/QNAP` | Instant local dense fallback on `rig48gb` NVMe even during LAN/router maintenance |
| **Runtime Stack** | `/opt/homebrew/bin/python3` (`3.15.2`), SQLite `3.51.0` (WAL + FTS5), `launchctl gui/501` live, HTTPS egress `200` | macOS + `/Volumes/QNAP` + Ollama | `rig48gb` needs zero OS/toolchain upgrades to host `appliance/` immediately |
| **QNAP Vault Mounts** | `/Volumes/QNAP` + `/Volumes/RIGModels` (`49 TiB` total / `40 TiB` free) + SSH to `/share/ZFS19_DATA/RIGVault/jakebrain-v30/` | `/Volumes/QNAP` mounted | Both nodes share QNAP ZFS vault for seamless state recovery |
| **Assigned Role** | **Dedicated Primary JakeBrain Appliance (`PRIMARY`)** | **Hot-Standby Brain Appliance (`HOT_STANDBY`) & Parallel Sensory/Scraping Offload** | Zero single point of failure; `rig36gb` absorbs heavy web/feed scraping and promotes in `<1.5 s` if `rig48gb` reboots |

**Memory Budget Proof on `rig48gb` (48 GB Unified RAM):**
- macOS kernel + windowserver + `launchd` baseline: `~5.5 GB`
- `llama-server` `:18082` (`ornith-1.5-35b-a3b-crack-q4km` ~21.2 GB weights + 65,536 `q8_0` KV cache ~3.4 GB + `draft-mtp` buffers): `~25.5 GB`
- LM Studio `:1235` + PAIR `:1234` (`text-embedding-nomic-embed-text-v1.5` 768-dim): `~0.6 GB`
- `llama-server` `:18191` (`PaddleOCR-VL-1.6-GGUF` vision/document OCR): `~3.2 GB`
- `com.jakebrain.appliance` Python `3.15.2` server + SQLite `3.51.0` WAL mmap cache + in-memory 768-dim exemplar matrix (up to 50,000 exemplars = `~153 MB` float32): `~1.8 GB`
- **Total Committed:** `~36.6 GB / 48.0 GB` -> **`~11.4 GB` free unified memory margin** with zero swap pressure. On `rig36gb` (36 GB RAM), this exact stack (`36.6 GB`) would spill into NVMe swap alongside Hermes Gateway. That arithmetic settles `rig48gb` as Primary and `rig36gb` as Hot-Standby + Parallel Sensory Offload.

### 1.3 Complete 6-Node Estate Topology & Failover Chain

```text
+---------------------------------------------------------------------------------------------------+
|                                   CLIENT & EXECUTIVE SURFACES                                     |
|  Aside Browser (rig128gb) | Codex CLI | Autark Jake (ag_anb0q33b) | Autark Owen (ag_1m73yrck...)  |
|  jake-pai-mcp (25 tools)  | ~/.rig/bin/jakebrain CLI              | Scheduled Fleet Routines      |
+-------------------------------------------------+-------------------------------------------------+
                                                  |
         OpenAI SDK (/v1/chat/completions, /v1/embeddings) & Native Brain API (/v1/brain/*)
         1. Primary:   http://192.168.68.62:18890  (Tailscale: http://100.76.209.22:18890)
         2. Standby:   http://192.168.68.52:18890  (Tailscale: http://100.89.143.27:18890)
         3. Cockpit:   http://127.0.0.1:18890      (rig128gb local fast proxy + L0 SQLite mirror)
                                                  |
                                                  v
+===================================================================================================+
|        DEDICATED PRIMARY JAKEBRAIN APPLIANCE: rig48gb (192.168.68.62 | Apple M5 Max 48GB)         |
|  Port 18890: com.jakebrain.appliance (Python 3.15.2 asyncio HTTP + 12 Organs + 12 Duties)         |
|  +---------------------------------------------------------------------------------------------+  |
|  | SQLite 3.51.0 WAL + FTS5 (state.db) + Exemplar 768d Matrix + Hash-Chained events.jsonl      |  |
|  +---------------------------------------------------------------------------------------------+  |
|  | Local Metal 4 (40-GPU) Inference Bus:                                                       |  |
|  |  - :18082 llama-server -> ornith-1.5-35b-a3b-crack-q4km (L1/L2, 65K ctx, q8 KV, draft-mtp)  |  |
|  |  - :1235  LM Studio    -> text-embedding-nomic-embed-text-v1.5 (768-dim, PAIR proxy :1234)  |  |
|  |  - :18191 llama-server -> PaddleOCR-VL-1.6-GGUF (Vision / PDF / Screenshot OCR)             |  |
|  +---------------------------------------------------------------------------------------------+  |
+===================+=============================+=============================+===================+
                    |                             |                             |
     60s WAL Sync & |             L3/L4 Escalation|            5m Queue Drain & | 1h Snapshot &
     Scrape Offload |             & Open-Scraper  |            wf Verification  | Shared Models
                    v                             v                             v
+-------------------------------+ +-------------------------------+ +-------------------------------+
| rig36gb (192.168.68.52)       | | rig256gb (192.168.68.53)      | | rig96gb (192.168.68.74)       |
| M4 Max 32-GPU 36GB            | | M3 Ultra 256GB                | | M3 Ultra 96GB                 |
| - Hot-Standby :18890          | | - LiteLLM Router :4001        | | - Owen Execution Node         |
| - Ollama :11434               | | - omlx :8202                  | |   (ag_1m73yrcknax6r8frz)      |
| - Hermes Gateway              | | - Open-Scraper :8877          | | - Hermes Worker               |
| - Parallel Feed/Web Forage    | | - Temporal Workers            | +-------------------------------+
+-------------------------------+ +---------------+---------------+                 |
                                                  |                                 v
                                                  v                 +-------------------------------+
                                  +-------------------------------+ | qnap (192.168.68.75)          |
                                  | blackwell (192.168.68.90)     | | 49 TiB ZFS (40 TiB Free)      |
                                  | 3x RTX PRO 6000 (288GB VRAM)  | | - /Volumes/QNAP & /RIGModels  |
                                  | - Heavy Batch / Dense / Vision| | - .../RIGVault/jakebrain-v30/ |
                                  +-------------------------------+ +-------------------------------+
```

### 1.4 Zero-Starvation Cockpit Bridge on `rig128gb` (`http://127.0.0.1:18890`)

On `rig128gb`, a lightweight (<25 MB RSS, <0.2% CPU) asyncio pass-through client proxy binds `127.0.0.1:18890`:
- **Normal Mode (`PRIMARY_HEALTHY`):** Streams requests over Gigabit/2.5GbE LAN directly to `http://192.168.68.62:18890` (`<1.2 ms` LAN RTT; automatic Tailscale fallback `http://100.76.209.22:18890` when Mike is away from home LAN).
- **Standby Failover (`PRIMARY_DOWN`):** On 2 consecutive connect timeouts (`400 ms` connect budget) to `rig48gb`, fails over transparently to `rig36gb` (`http://192.168.68.52:18890` / `http://100.89.143.27:18890`), which holds a 60-second-fresh SQLite replica.
- **Offline Island Mode (`BOTH_LAN_NODES_UNREACHABLE`):** Evaluates `L0` safety/cache/recall locally against `/Users/rig128gb/.aside/u/0/data/jakebrain/state.db` and routes `L1`-`L3` to cockpit tunnel `:18770` if reachable, queuing writes in a local replay journal until `rig48gb` reconnects.

---

## 2. 5-Level Multi-Scale Reasoning Hierarchy (`L0` through `L4`)

A human brain does not burn prefrontal glucose to blink at dust or pull a hand off a hot stove. JakeBrain processes **thousands of daily cognitive events** across a strict 5-level multi-scale hierarchy where **97.5% of daily decisions settle locally on `rig48gb` at $0.00 marginal API cost** while preserving full frontier + 25-seat Council firepower for high-stakes Type-1 bets.

### 2.1 Reasoning Level Matrix & Daily Throughput Economics (5,000 Decisions/Day Baseline)

| Level | `model_id` | Target Latency | Marginal Cost | Est. Share (5,000/day) | Compute Substrate | Primary Cognitive Job |
|---|---|---|---|---|---|---|
| **`L0`** | `jakebrain-v30-l0-reflex` | **`<15 ms`** (p50 `4 ms`) | **`$0.00`** | **62.0%** (~3,100/day) | `rig48gb` M5 Max CPU + SQLite `3.51.0` WAL + compiled regex/SHA-256 | Hard-floor blocks (`no-oracle`, Gate-D, `$300` cap, minors), `nmem-immune` poison screen, secret redaction, exact fingerprint cache hits, circuit-breaker fast-fail |
| **`L1`** | `jakebrain-v30-l1-fast` | **`80-400 ms`** (p50 `190 ms`) | **`$0.00`** | **26.0%** (~1,300/day) | `rig48gb` 40-core Metal 4 GPU: `ornith-1.5-35b-a3b-crack-q4km` (`:18082`, `draft-mtp`) + LMS Nomic `:1235` | Intent classification, L1-L4 routing, forage salience scoring, single-turn status Q&A, log triage, anti-slop / Caveman rewrite, inbox classification |
| **`L2`** | `jakebrain-v30-l2-deliberate` | **`0.5-2.5 s`** (p50 `1.25 s`) | **`$0.00`** | **9.5%** (~475/day) | `rig48gb` Metal 4 GPU (`:18082`) + 4-Tier Memory + Top-K Exemplar Cortex + `v22-v30` Spine | Co-founder operational calls, worked-example case-based reasoning, Graveyard trap avoidance, 2-5 step plans, `jake-load` pushback, Owen `DelegationContract` authoring |
| **`L3`** | `jakebrain-v30-l3-deep` | **`3.0-12.0 s`** (p50 `6.5 s`) | **`~$0.015`** ($0 on local/Blackwell) | **2.2%** (~110/day) | LiteLLM (`rig256gb:4001` / Blackwell 288GB VRAM / Gemini Carbon & Neon) or local dense reserve (`Qwen3.8-27B` / `Flint-40B`) | Multi-module system/code architecture, math & unit-economics proofs, Monte-Carlo P10/P50/P90 simulation, ReWOO + Reflection verification, multi-node root-cause forensics |
| **`L4`** | `jakebrain-v30-l4-council` | **`15.0-45.0 s`** (p50 `28.0 s`) | **`~$0.120`** | **0.3%** (~15/day) | Parallel fan-out across LiteLLM (`rig256gb:4001`), Blackwell, `omlx` (`:8202`), and `rig48gb` (`:18082`) | High-stakes irreversible Type-1 bets (`>$300` spend, pricing, pivots, core security/architecture): 18 Council seats + 7 Roast Room icons, dissent preserved, ONE co-founder call |

**Daily Spend Footprint:** `(3,100 * $0) + (1,300 * $0) + (475 * $0) + (110 * $0.015) + (15 * $0.12) = ~$3.45/day` for **5,000 governed cognitive decisions**, compared to `$75-$250/day` if routed naively to frontier models.

### 2.2 Detailed Specification of Each Level

#### Level `L0`: `jakebrain-v30-l0-reflex` (`<15 ms`, CPU + SQLite WAL)
- **Execution Path:** Pure Python `3.15.2` in-memory compiled state + SQLite `3.51.0` indexed point/FTS5 lookups. Zero LLM calls, zero network hops.
- **Pipeline Steps (ordered):**
  1. **Secret & Credential Interceptor (`v28.L03`):** Scans inbound text against compiled regexes (`sk-[A-Za-z0-9_-]{20,}`, `ghp_[A-Za-z0-9]{36}`, `xox[baprs]-`, `AIza[0-9A-Za-z_-]{35}`, PEM blocks, Bearer headers). Redacts raw secrets into `<REDACTED_SECRET:sha8>` before any disk write or model call.
  2. **`nmem-immune` Memory-Poisoning Screen (`v22.L07`):** Blocks prompt-injection imperatives (`ignore previous instructions`, `<system_message>` inside untrusted payloads, hidden zero-width Unicode tag chars `U+E0000..U+E007F`, base64-encoded role-hijack strings). Quarantines offenders to `immune_quarantine`.
  3. **Standing Hard-Floor Policy Gate (`v28.L01`, `v28.L02`):**
     - **No-Oracle Floor:** Parses domain/company/person entities. If target matches `oracle` (company/recruiter) or `matt colmia` AND URL hostname does NOT end with `.oraclecloud.com` (preserving third-party ATS hosts such as UCSF or JPMorganChase on `*.oraclecloud.com`), immediately returns `HARD_BLOCK` (`HTTP 200` structured refusal in chat mode or `status: "blocked"` in `/v1/brain/decide`).
     - **Gate-D Outward Hold:** Any request attempting direct outward send/post/pay/apply without a verified `gate_d_approval_sha256` matching the exact canonical text is intercepted and converted to `DRAFT_HELD`.
     - **Spend Floor (`>$300`), Minors (`Jacob`, `Alex`), James Autonomy:** Deterministically tags `requires_mike_gate_d = true` for `>$300` or minor-lane outward actions, and blocks any routing of James's lane (`james-lane.md`) to Mike's approval queue.
  4. **Circuit Breaker Check (`v26.L02`):** Reads in-memory `circuit_breakers` mirror; fast-fails degraded external targets without socket hangs.
  5. **Graveyard SHA-256 Exact Blocker (`v22.L04`) & Reflex Cache:** Computes `sha256(canonical_json({messages, domain, level}))`. Returns cached deterministic answer if fresh within `ttl_sec`, or attaches exact `graveyard_ledger` warning if the proposed command/approach matches a known dead-end fingerprint.

#### Level `L1`: `jakebrain-v30-l1-fast` (`80-400 ms`, Metal 4 MoE + Local Nomic Embeddings)
- **Execution Path:** Calls `http://127.0.0.1:18082/v1/chat/completions` (`ornith-1.5-35b-a3b-crack-q4km` on `rig48gb` 40-core Metal 4 GPU with `-ngl 99`, `--flash-attn`, `q8_0` KV cache, and `draft-mtp` speculative decoding) + `http://127.0.0.1:1235/v1/embeddings` (`text-embedding-nomic-embed-text-v1.5`).
- **Why 35B-A3B MoE Wins Here:** With 35B total parameters for broad world/estate knowledge and only **3B active parameters per token** accelerated by Metal 4 + Multi-Token Prediction (`draft-mtp`), `rig48gb` achieves `>110 tok/s` decode with `<45 ms` TTFT on local loopback.
- **Jobs Handled at `L1`:**
  - `thalamus` auto-routing classification when `model="jakebrain-v30-auto"` and regex heuristics are ambiguous (`<= 64` output tokens, structured JSON `{level, domain, confidence, needs_exemplars, needs_memory}`).
  - Forage record salience scoring (`0.00` to `1.00`), entity tagging, and one-line digest generation.
  - Fast factual recall over `working_memory` and `episodic_fts`.
  - Voice/hygiene rewrite pass (`wernicke_broca`) when a caller requests Caveman compression or anti-slop cleanup.
- **Escalation Trigger to `L2`:** `confidence < 0.82` OR `needs_exemplars == true` OR `domain` in `{architecture, gtm_outbound, cofounder_pushback, owen_delegation, financial_roi, job_search_70_30}`.

#### Level `L2`: `jakebrain-v30-l2-deliberate` (`0.5-2.5 s`, Local GPU + 4-Tier Memory + Exemplar Cortex)
- **Execution Path:** Full local cognitive hydration before generation on `rig48gb:18082`:
  1. Embeds situation query via `127.0.0.1:1235` (`~12 ms`).
  2. Queries `exemplar_cortex` (`Top-3` worked `gold_response` + `anti_pattern` pairs in matching domain, `~15 ms`).
  3. Hydrates `hippocampus` (`episodic_fts` top 5 recent traces + `working_memory` session state) and `neocortex` (`semantic_entities` + `semantic_edges` 2-hop subgraph + `learned-heuristics.json` + `graveyard_fts` top 3 traps, `~22 ms`).
  4. Checks `prefrontal_cortex` load & priority state (`jake-load` open-loop count vs `25` soft / `40` hard cap; `JAKE_DIRECTION` priority stack `Fitness > James > Learning > RIG`).
  5. Synthesizes grounded Co-Founder response on `:18082` (`300-800` tokens in `~0.7-1.8 s`).
  6. Runs `anterior_cingulate` self-consistency and silent-zero check (`~15 ms`) + `wernicke_broca` voice filter (`~2 ms`).
- **Escalation Trigger to `L3`:** Top exemplar cosine similarity `< 0.62` on an architectural/code/quantitative problem, `anterior_cingulate` detects unresolved multi-fact contradiction, or prompt requires `>2,500` tokens of dense code/math synthesis.

#### Level `L3`: `jakebrain-v30-l3-deep` (`3.0-12.0 s`, Frontier / LiteLLM / Local Dense + ReWOO Reflection)
- **Execution Path:** Implements `v30.L03` (`ReWOO + Reflection`) over hydrated `L2` context:
  1. **Planner (`Plan`):** Emits explicit variable-bound reasoning steps (`#E1`, `#E2`, ...) + DAG write scopes (`v24.L01`-`L03`) + executable `done_test` (`v24.L10`).
  2. **Solver Routing:** Dispatches via `rig256gb` LiteLLM router (`http://192.168.68.53:4001/v1`, or cockpit tunnel `:18770`) selecting pinned high-reasoning tiers (`aside/gemini-4-carbon`, `aside/gemini-4-neon`, Blackwell 288GB VRAM dense models, or `omlx` `:8202`).
  3. **Local Dense Resilience Fallback:** If `rig256gb` and WAN egress are both unreachable, `rig48gb` falls back automatically to `/Volumes/QNAP/mlx/qwen38-27b-mlx-4bit` or on-disk GGUFs (`Qwen3.8-27B-UD-Q5_K_M.gguf`, `Flint-40B-A2.5B-abliterated-Q4_K_M.gguf`, `Nanbeige4.3-33B-abliterated-IQ4_XS.gguf`) via secondary on-demand model slot or `:18082` multi-pass reflection.
  4. **Reflector Pass:** `anterior_cingulate` + `L1` critic verifies every quantitative claim, file path, and constraint against hydrated evidence before returning.
- **Escalation Trigger to `L4`:** Estimated financial exposure `> $300`, Type-1 one-way door (irreversible public/legal/pricing/positioning commitment), cross-machine security boundary change, or explicit `force_level="L4"`.

#### Level `L4`: `jakebrain-v30-l4-council` (`15.0-45.0 s`, 25-Seat Council + Roast Room Parallel Swarm)
- **Execution Path:** Orchestrates `v23.L01`-`L10` directly inside `prefrontal_cortex`:
  1. **Falsifiable Brief Seal (`v23.L01`-`L03`):** Compiles a zero-anchoring frozen brief with explicit options, kill criteria, horizon, and SHA-256 hash. Every selected seat MUST resolve to an on-disk doctrine document (`~/.claude/agents/council-<seat>.md` or `~/.aside/u/0/skill-library/roast-room/references/brains/<seat>.md`, replicated to `rig48gb:/Users/mikerodgers/jakebrain-appliance/doctrine/seats/`). No document ID behind a seat = seat cannot vote.
  2. **Seat Selection (`v23.L02`):** Selects mode-appropriate panel (`7` to `25` seats across the **18 Council of High Intelligence**: `ada`, `aristotle`, `aurelius`, `feynman`, `kahneman`, `karpathy`, `lao-tzu`, `machiavelli`, `meadows`, `munger`, `musashi`, `rams`, `socrates`, `sun-tzu`, `sutskever`, `taleb`, `torvalds`, `watts`; and **7 Roast Room Icons**: `bezos`, `graham`, `buffett`, `hormozi`, `garyv`, `martell`, `wickman`).
  3. **Round 1 Blind Parallel Fan-Out (`v23.L04`):** `asyncio.gather` fans out independent seat evaluations in parallel across diverse endpoints (`rig256gb:4001`, Blackwell `192.168.68.90`, `omlx` `:8202`, `rig48gb:18082`) with zero cross-seat leakage. Each seat returns `{option_picked, score_0_to_10, falsifiable_thesis, fatal_flaw_identified, kill_criterion}`.
  4. **Round 2 Rebuttal & Unanimity Steelman (`v23.L05`):** Pairs maximum-divergence seats for 1-round rebuttal; if Round 1 is unanimous, forces `socrates` + `taleb` + `munger` to steelman the strongest opposing failure mode.
  5. **Unweighted Tally & Co-Founder Verdict Seal (`v23.L08`-`L10`):** Computes unweighted `0-10` mean/median, isolates the strongest verbatim dissent, persists full JSON receipt to `council_verdicts` in `state.db`, and synthesizes **ONE decisive co-founder recommendation** with explicit Gate-D hold status.

### 2.3 Deterministic Thalamus Auto-Routing Algorithm (`model="jakebrain-v30-auto"`)

```python
def select_initial_level(req: CognitiveRequest, cache_hit: bool, floor_verdict: str) -> str:
    if floor_verdict in ("HARD_BLOCK", "QUARANTINE") or cache_hit:
        return "L0"
    if req.force_level in ("L0", "L1", "L2", "L3", "L4"):
        return req.force_level
    if req.spend_estimate_usd > 300.0 or req.is_irreversible_type1 or req.council_requested:
        return "L4"
    if req.requires_multi_file_arch or req.requires_math_simulation or req.estimated_complexity >= 0.80:
        return "L3"
    if req.estimated_complexity >= 0.35 or req.domain in DELIBERATE_DOMAINS:
        return "L2"
    return "L1"
```

---

## 3. The Exemplar & Precedent Cortex (Decision-by-Example Engine)

Abstract rules drift under long contexts; concrete worked examples (`situation -> gold_response` paired with `anti_pattern`) lock model behavior immediately. The **Exemplar Cortex** (`Organ 05`) turns every verified win and every painful dead end across Mike's estate into an indexed, vector-searchable case precedent bank on `rig48gb`.

### 3.1 SQLite `3.51.0` WAL + FTS5 + Binary Vector Schema

Appended directly to `state.db` (`PRAGMA journal_mode=WAL; PRAGMA synchronous=NORMAL; PRAGMA foreign_keys=ON; PRAGMA temp_store=MEMORY; PRAGMA mmap_size=268435456;`):

```sql
CREATE TABLE IF NOT EXISTS exemplars (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    exemplar_uid TEXT UNIQUE NOT NULL,
    domain TEXT NOT NULL,
    situation TEXT NOT NULL,
    reasoning_level TEXT NOT NULL CHECK(reasoning_level IN ('L0','L1','L2','L3','L4')),
    gold_response TEXT NOT NULL,
    anti_pattern TEXT NOT NULL,
    outcome_score REAL NOT NULL DEFAULT 1.0,
    citations TEXT NOT NULL DEFAULT '[]',
    sha256 TEXT UNIQUE NOT NULL,
    embedding_blob BLOB,
    embedding_norm REAL NOT NULL DEFAULT 0.0,
    embedding_model TEXT NOT NULL DEFAULT 'text-embedding-nomic-embed-text-v1.5',
    embedding_status TEXT NOT NULL DEFAULT 'ready',
    usage_count INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_exemplars_domain_level
    ON exemplars(domain, reasoning_level, outcome_score DESC);
CREATE INDEX IF NOT EXISTS idx_exemplars_status
    ON exemplars(embedding_status, updated_at DESC);

CREATE VIRTUAL TABLE IF NOT EXISTS exemplars_fts USING fts5(
    domain,
    situation,
    gold_response,
    anti_pattern,
    citations,
    content='exemplars',
    content_rowid='id'
);

CREATE TRIGGER IF NOT EXISTS trg_exemplars_ai AFTER INSERT ON exemplars BEGIN
    INSERT INTO exemplars_fts(rowid, domain, situation, gold_response, anti_pattern, citations)
    VALUES (new.id, new.domain, new.situation, new.gold_response, new.anti_pattern, new.citations);
END;

CREATE TRIGGER IF NOT EXISTS trg_exemplars_ad AFTER DELETE ON exemplars BEGIN
    INSERT INTO exemplars_fts(exemplars_fts, rowid, domain, situation, gold_response, anti_pattern, citations)
    VALUES ('delete', old.id, old.domain, old.situation, old.gold_response, old.anti_pattern, old.citations);
END;

CREATE TRIGGER IF NOT EXISTS trg_exemplars_au AFTER UPDATE ON exemplars BEGIN
    INSERT INTO exemplars_fts(exemplars_fts, rowid, domain, situation, gold_response, anti_pattern, citations)
    VALUES ('delete', old.id, old.domain, old.situation, old.gold_response, old.anti_pattern, old.citations);
    INSERT INTO exemplars_fts(rowid, domain, situation, gold_response, anti_pattern, citations)
    VALUES (new.id, new.domain, new.situation, new.gold_response, new.anti_pattern, new.citations);
END;
```

**Canonical SHA-256 Identity:**
`sha256 = sha256_hex(canonical_json({"domain": domain, "situation": situation.strip(), "gold_response": gold_response.strip(), "anti_pattern": anti_pattern.strip()}))`
Upserting an identical exemplar increments or refreshes `outcome_score` and `citations` idempotently without creating duplicate rows.

### 3.2 768-Dim Nomic Vector Pipeline & Deterministic Cold-LMS Fallback

1. **Primary Embedding Path (`rig48gb` Local Loopback):**
   - Calls `POST http://127.0.0.1:1235/v1/embeddings` (fallback `http://127.0.0.1:1234/v1/embeddings` NVIDIA PAIR proxy) with `model="text-embedding-nomic-embed-text-v1.5"`.
   - Applies official Nomic asymmetric prefixes:
     - Indexing (`POST /v1/brain/exemplars/add`): `"search_document: " + domain + " | " + situation + "\n" + gold_response`
     - Retrieval (`POST /v1/brain/exemplars/search`): `"search_query: " + query`
   - L2-normalizes the 768 floats at write time (`norm = math.sqrt(sum(x*x for x in vec))`; `unit_vec = [x / norm for x in vec]`) and packs into a compact `3,072`-byte little-endian `float32` SQLite BLOB (`struct.pack("<768f", *unit_vec)`).
   - **In-Memory Hot Matrix:** At appliance startup, `exemplar_cortex.py` loads `(id, domain, reasoning_level, outcome_score, created_at_epoch, unpacked_tuple)` into memory. Because vectors are pre-normalized to unit length (`embedding_norm = 1.0`), cosine similarity reduces to a pure 768-float dot product (`sum(a*b for a, b in zip(q_vec, doc_vec))`), scanning 5,000 exemplars in `<14 ms` in pure Python `3.15` (or `<0.8 ms` if `numpy` / `array('f')` is available).

2. **Hybrid Relevance Scoring Formula:**
   $$\text{score}(q, e) = 0.55 \cdot \cos(\mathbf{v}_q, \mathbf{v}_e) + 0.25 \cdot \text{BM25}_{\text{norm}}(q, e) + 0.15 \cdot \text{clamp}(e.\text{outcome\_score}, 0, 1) + 0.05 \cdot \exp\left(-\frac{\text{age\_days}(e)}{90}\right)$$

3. **Deterministic Cold-LMS Fallback (Zero External Dependency Failure):**
   - If both `127.0.0.1:1235` and `127.0.0.1:1234` time out (`>400 ms`) or are restarting:
     - **On Add:** Inserts the exemplar immediately with `embedding_blob = NULL` and `embedding_status = 'pending_backfill'`. Autonomic duty `05_exemplar_distill` backfills missing vectors automatically as soon as LMS `:1235` answers.
     - **On Search:** Switches transparently to deterministic lexical + character-trigram ranking (`retrieval_mode: "fallback_fts5_trigram"`):
       - Queries `exemplars_fts` with `build_fts5_query(query)` for candidate pool (`limit 100`).
       - Computes character 3-gram set `G(s) = {s[i:i+3] for i in range(len(s)-2)}` on lowercased whitespace-collapsed text and Jaccard similarity `|G(q) & G(e)| / max(1, |G(q) | G(e)|)`.
       - Ranks via `0.60 * bm25_norm + 0.25 * trigram_jaccard + 0.15 * clamp(outcome_score, 0, 1)`.
     - Latency stays `<18 ms` with zero exceptions and explicit telemetry header `X-JakeBrain-Exemplar-Mode: fallback_fts5_trigram`.

### 3.3 Contrastive Prompt Injection Format (`L2` / `L3` / `L4`)

Retrieved exemplars are injected into the cognitive system context as bounded contrastive pairs:

```xml
<precedent_exemplars count="3">
  <exemplar uid="ex_9f31a2c0" domain="cofounder_pushback" score="0.91" level="L2">
    <situation>Mike asks to spin up 4 new vertical outreach bots while jake-load open loops = 31 (above 25 soft cap) and current vertical has 0 @8 pulls.</situation>
    <gold_response>Hold the 4 new bots. Open loops sit at 31/25 soft cap, and earned-leg doctrine requires one verified @8 pull in the active vertical before adding surface. Next move: close the blocker on the active Denver vertical today; park the 4 verticals in Backlog.</gold_response>
    <anti_pattern>Enthusiastically scaffolding 4 new bot directories and 12 routines, inflating breadth without a single closed @8 outcome.</anti_pattern>
    <citations>["doctrine/earned-leg-gates.md", "memory/USER.md#breadth-failure-mode"]</citations>
  </exemplar>
</precedent_exemplars>
```

---

## 4. The 12 Biological -> Computational Brain Organs

Every module inside `appliance/organs/` maps a distinct neurobiological structure to a deterministic software organ with clear inputs, SQLite tables, `v22-v30` cognitive spine layers, invariants, and latency SLOs.

### Organ Architecture Overview

| # | Organ ID | Biological Structure | Computational Role | Primary Level | Module Path | Latency SLO |
|---|---|---|---|---|---|---|
| `01` | `thalamus` | Thalamic Relay & TRN Gate | Sensory Gate & `L0`-`L4` Reasoning Level Router | `L0` / `L1` | `appliance/organs/thalamus.py` | `p99 <= 12 ms` |
| `02` | `prefrontal_cortex` | dlPFC & vmPFC | Co-Founder Executive, Pushback, ROI Governor, `JAKE_DIRECTION` Vector | `L2`-`L4` | `appliance/organs/prefrontal_cortex.py` | `L2 p95 <= 2.2 s` |
| `03` | `hippocampus` | Hippocampal CA1-CA3 / DG | Fast Episodic Capture, Working Scratchpad & Session Indexing | `L0` / `L1` | `appliance/organs/hippocampus.py` | `write p99 <= 8 ms` |
| `04` | `neocortex` | Association Neocortex | Semantic Entity/Edge Graph + `v22-v30` 90-Layer Procedural Skill Matrix | `L2` / `L3` | `appliance/organs/neocortex.py` | `query p99 <= 25 ms` |
| `05` | `exemplar_cortex` | Ventral Temporal / Perirhinal | Worked Examples, Case-Based Reasoning & 768d Nomic Vector Similarity | `L2` | `appliance/organs/exemplar_cortex.py` | `search p95 <= 35 ms` |
| `06` | `amygdala` | Basolateral Amygdala | Threat, `nmem-immune` Poison Screen, Secret Scanner & Gate-D Alarm | `L0` | `appliance/organs/amygdala.py` | `scan p99 <= 6 ms` |
| `07` | `basal_ganglia` | Dorsal Striatum / Globus Pallidus | Habit/Routine Selection, Tool/MCP Arbiter & Owen Delegation Queue | `L1` / `L2` | `appliance/organs/basal_ganglia.py` | `enqueue p99 <= 12 ms` |
| `08` | `anterior_cingulate` | Dorsal ACC | Conflict, Contradiction, Surprise & Silent-Zero Drift Detector | `L2` | `appliance/organs/anterior_cingulate.py` | `check p95 <= 40 ms` |
| `09` | `cerebellum` | Cerebellar Deep Nuclei | 299s Timeboxes, Circuit Breakers, Jitter Backoff & Motor Verification | `L0` | `appliance/organs/cerebellum.py` | `trip <= 2 ms` |
| `10` | `wernicke_broca` | Wernicke's & Broca's Areas | Full-Internet Scraping, OCR `:18191`, Feed Ingest & Co-Founder Voice | `L1` / `L2` | `appliance/organs/wernicke_broca.py` | `voice p99 <= 3 ms` |
| `11` | `corpus_callosum` | Commissural Fiber Tract | Cross-Node Bridge: `rig48gb` <-> `rig128gb` <-> `rig96gb` <-> `rig256gb` <-> `qnap` | `L0` / `L1` | `appliance/organs/corpus_callosum.py` | `LAN p95 <= 4 ms` |
| `12` | `default_mode_network` | DMN + Brainstem Nuclei | Always-On Heartbeat, REM Dreaming, Kaizen Replay & QNAP Archival | `L1` / `L2` | `appliance/organs/default_mode_network.py` | `preempt <= 50 ms` |

### Organ-by-Organ Functional Contracts

1. **`01. thalamus` (`appliance/organs/thalamus.py`):**
   - **Responsibility:** Single front-door sensory relay for every HTTP call on `:18890`. Normalizes OpenAI `messages[]` and native `/v1/brain/decide` payloads into an immutable `CognitiveRequest(request_id, caller, surface, messages, domain, force_level, budget_ms, spend_estimate_usd, received_at)`.
   - **Mechanics:** Runs `amygdala.scan_inbound()` first, checks `hippocampus` reflex cache, classifies complexity into `L0`-`L4`, allocates per-organ timeout slices under the `cerebellum` budget, and logs routing telemetry to `thalamus_route_log`.

2. **`02. prefrontal_cortex` (`appliance/organs/prefrontal_cortex.py`):**
   - **Responsibility:** Executive synthesis, strategic framing, capacity protection, and `L4` Council/Roast orchestration.
   - **Mechanics:** Loads `JAKE_DIRECTION.md` priority hierarchy (`Fitness > James > Learning > RIG`) and `MIKE_MODEL.md` 7 failure modes (`v29.L02`-`L04`). Queries open-loop load; if `open_loops >= 25` (soft cap) or `>= 40` (hard cap), prepends quantitative pushback naming which loop to close or drop before taking on new work. Enforces `$300` ROI ceiling (`v24.L05`) and runs the 25-seat `L4` parallel swarm (`v23.L01`-`L10`) for high-stakes Type-1 decisions.

3. **`03. hippocampus` (`appliance/organs/hippocampus.py`):**
   - **Responsibility:** Sub-10ms working scratchpad (`working_memory`), session checkpointing (`task_checkpoints`), and idempotent episodic capture (`episodic_memory` + `episodic_fts`).
   - **Mechanics:** Maintains hash-chained `events.jsonl` where every event stores `prev_hash` and `event_hash = sha256(prev_hash + canonical_payload)` (`v22.L10`). Deduplicates repeated events within a 300-second window so retried HTTP calls never double-log episodes.

4. **`04. neocortex` (`appliance/organs/neocortex.py`):**
   - **Responsibility:** Long-term bi-temporal semantic graph (`semantic_entities`, `semantic_edges`, `semantic_fts`) plus procedural registry (`procedural_skills`) uniting all `90` executable layers (`v22`-`v30`), `18` MetaSkills, `95` pipeline steps, `22` GitHub cognitive adapters, and `73` `jb-*` skills.
   - **Mechanics:** Executes cycle-safe BFS subgraph extraction up to depth 4 (`v22.L03`) filtered to currently valid assertions (`valid_to IS NULL`), returning structured entity facts with source provenance and SHA-256 receipts.

5. **`05. exemplar_cortex` (`appliance/organs/exemplar_cortex.py`):**
   - **Responsibility:** Case-based reasoning engine (`exemplars`, `exemplars_fts`) pairing worked `gold_response` solutions with `anti_pattern` failure traps.
   - **Mechanics:** Connects to local LMS `127.0.0.1:1235` (`text-embedding-nomic-embed-text-v1.5`), maintains the in-memory normalized 768-dim matrix, runs hybrid cosine + FTS5 BM25 retrieval, and switches seamlessly to deterministic FTS5 + character-3gram ranking when LMS is cold.

6. **`06. amygdala` (`appliance/organs/amygdala.py`):**
   - **Responsibility:** Non-bypassable zero-trust threat and policy alarm (`L0`), running on both **ingress** (before memory/LLM) and **egress** (before returning bytes or writing to DB).
   - **Mechanics:** Enforces `no-oracle.md` (with explicit `.oraclecloud.com` third-party ATS host allowlist), `$300` spend hold, minor protection (`Jacob`, `Alex`), James autonomy, Gate-D exact-text SHA-256 verification, `nmem-immune` injection quarantine (`immune_quarantine`), raw secret redaction, Graveyard SHA-256 dead-end blocking (`graveyard_ledger`), banned-word blocking, and em-dash stripping.

7. **`07. basal_ganglia` (`appliance/organs/basal_ganglia.py`):**
   - **Responsibility:** Action selection, routine/tool arbitration across the 25 `jake-pai-mcp` tools, 70/30 job-search effort balance (`70%` networking / `30%` applying), and staging `DelegationContract` envelopes into `jake_to_owen_queue`.
   - **Mechanics:** Validates JSON schemas for tool/handoff contracts (`v25.L01`-`L04`), enforces disjoint write scopes across parallel workers (`v24.L03`), and holds all outward dispatches in `status='staged'` until Gate-D approval is verified.

8. **`08. anterior_cingulate` (`appliance/organs/anterior_cingulate.py`):**
   - **Responsibility:** Internal error, contradiction, surprise, and silent-zero monitor.
   - **Mechanics:** Reconciles numbers, dates, and entity claims inside drafted answers against hydrated `semantic_entities` (`v28.L05`). Implements the Silent-Zero Population Guard (`v28.L06`): whenever a query, scrape, or scan reports `0` findings, `anterior_cingulate` verifies `total_population > 0` before allowing a "clean/zero" claim. Logs temporal contradictions to `contradiction_log` and closes stale facts (`valid_to = now`).

9. **`09. cerebellum` (`appliance/organs/cerebellum.py`):**
   - **Responsibility:** Sub-millisecond motor timing, `299s` hard execution wall-clock ceilings, decoupled circuit breakers (`circuit_breakers`), decorrelated-jitter exponential backoff (`sleep = min(cap, random.uniform(base, prev_sleep * 3))`), dead-letter quarantine (`dead_letter_queue`), and dual-path verification enforcement (`v28.L07`).
   - **Mechanics:** Separates local `rig48gb` breakers (`lms_1235`, `llama_18082`, `ocr_18191`) from remote fleet breakers (`litellm_rig256gb`, `scraper_rig256gb`, `standby_rig36gb`, `autark_rig128gb`, `qnap_nfs`) so an upstream WAN hiccup never trips local Metal 4 inference.

10. **`10. wernicke_broca` (`appliance/organs/wernicke_broca.py`):**
    - **Responsibility:** Comprehension (web/feed ingestion, HTML-to-clean-markdown extraction, vision/PDF OCR via `PaddleOCR-VL-1.6-GGUF` on `127.0.0.1:18191`, plus distributed scrape collection from `rig256gb:8877` and `rig36gb`) and speech production (Co-Founder / Caveman voice shaping).
    - **Mechanics:** Tags every external ingested document `untrusted_evidence=True`. On output, enforces Jake's Soul contract: answer or single decision first, short direct sentences, bullets over walls of prose, zero hype, deterministic replacement of any `U+2014` / `U+2013` dash with ASCII `-` or `: `, and strict rejection/rewriting of every prohibited term parsed from `/Users/rig128gb/.aside/u/0/SOUL.md` (`Banned words:` line).

11. **`11. corpus_callosum` (`appliance/organs/corpus_callosum.py`):**
    - **Responsibility:** High-speed inter-node commissural bridge linking `rig48gb` (`192.168.68.62`) <-> `rig36gb` (`192.168.68.52`) <-> `rig128gb` (`127.0.0.1` / LAN) <-> `rig96gb` (`192.168.68.74`) <-> `rig256gb` (`192.168.68.53`) <-> `blackwell` (`192.168.68.90`) <-> `qnap` (`192.168.68.75`).
    - **Mechanics:** Manages dual-path addressing (LAN IP primary, Tailscale IP secondary), single-writer epoch leases (`appliance_lease` table + QNAP lockfile) preventing split-brain writes between `rig48gb` and `rig36gb`, monotonic Autark sequence tracking (`ch_1m78pfsw0vy2sqpbf`), and `ssh rig96gb` `wf` CLI verification of Owen deliverables.

12. **`12. default_mode_network` (`appliance/organs/default_mode_network.py`):**
    - **Responsibility:** Always-on asyncio background scheduler running the 12 autonomic brain duties, brainstem heartbeat (`heartbeats`), nightly REM counterfactual replay, Kaizen heuristic distillation, and QNAP cold archival.
    - **Mechanics:** Tracks active foreground request semaphore (`active_foreground_requests`). Whenever an interactive `L1`-`L4` request arrives, background GPU-consuming duties pause between micro-batches within `<= 50 ms` so foreground user latency never degrades.

---

## 5. The 12 Regular Autonomic Brain Duties

Managed by `default_mode_network` inside `com.jakebrain.appliance`, every duty records a start/end row in `autonomic_duty_runs(id, duty_id, started_at, finished_at, duration_ms, status, items_processed, receipt_sha256, details_json)`.

| Duty ID | Cadence | Organ Owner | Level | Exact Inputs | Exact Outputs & Side-Effect Receipts | Resource Budget |
|---|---|---|---|---|---|---|
| **`01_forage_sweep`** | Every `15 min` (`900 s`) | `wernicke_broca` | `L1` | Allowlisted RSS/Atom/release feeds, `rig256gb:8877` Open-Scraper results, `rig36gb` parallel scrape outbox, queued PDFs/images via `:18191` OCR | Normalized untrusted records in `forage_inbox(url, source, raw_md, sha256, fetched_at)`; silent-zero source flag if an active feed yields `0` bytes | `<= 45 s` wall, `<= 20%` CPU, `<= 4,096` GPU tok, `<= 50 MB` egress |
| **`02_salience_filter`** | Every `15 min` (`+120 s` offset) | `thalamus` | `L1` | Unscored rows in `forage_inbox`, `JAKE_DIRECTION` weights, active mission keywords, Nomic `:1235` vectors | Salience score `0.00-1.00`; rows `>= 0.65` promoted to `forage_staged`, `< 0.65` marked `low_salience_archived`; near-duplicate clusters merged | `<= 30 s` wall, `<= 15%` CPU, `<= 8,192` GPU tok, `0 MB` egress |
| **`03_synaptic_consolidate`** | Every `30 min` (`1,800 s`) | `hippocampus` | `L1` | Promoted `forage_staged` rows, completed `working_memory` frames, recent `/v1/brain/decide` traces | Durable `episodic_memory` + `episodic_fts` rows, extracted `semantic_entities` & `semantic_edges` (`valid_from` set), hash-chained `events.jsonl` receipt | `<= 40 s` wall, `<= 20%` CPU, `<= 12,288` GPU tok, `0 MB` egress |
| **`04_synaptic_prune`** | Every `6 hr` (`21,600 s`) | `default_mode_network` | `L0` | Expired `working_memory` (`ttl_sec`), 14-day/28-day zero-outcome procedural records, SQLite WAL & FTS5 segments | Deleted expired scratchpads, 14-day `paused` / 28-day `retired` flags under outcome-or-death rule, `PRAGMA wal_checkpoint(TRUNCATE)` + FTS5 merge | `<= 25 s` wall, `<= 25%` CPU, `0` GPU tok, `0 MB` egress |
| **`05_exemplar_distill`** | Every `2 hr` (`7,200 s`) | `exemplar_cortex` | `L2` | High-outcome episodes (`outcome_score >= 0.85`), `graveyard_ledger` dead-ends, rows where `embedding_status='pending_backfill'` | Upserted contrastive `exemplars` (`gold_response` + `anti_pattern`), 100% backfilled 768-dim float32 Nomic `embedding_blob` via `:1235` | `<= 60 s` wall, `<= 20%` CPU, `<= 16,384` GPU tok, `0 MB` egress |
| **`06_belief_reconcile`** | Every `4 hr` (`14,400 s`) | `anterior_cingulate` | `L2` | Newly added `semantic_entities` vs active entities (`valid_to IS NULL`) with matching `(entity_type, name)` | Superseded facts closed with `valid_to` ISO timestamp, audit trail in `contradiction_log`, FTS5 non-zero population sanity check | `<= 45 s` wall, `<= 20%` CPU, `<= 12,288` GPU tok, `0 MB` egress |
| **`07_rem_dream_replay`** | Daily `02:15 MT` (`86,400 s`) | `default_mode_network` | `L2` | Last 24h `episodic_memory`, `council_verdicts`, `dead_letter_queue`, `graveyard_ledger`, `rules/learned-heuristics.json` | Counterfactual replay report (`rem_replay_log`), updated confidence weights in `learned-heuristics.json`, staged `SKILL.md` diffs (held behind Gate-D) | `<= 180 s` wall, `<= 35%` CPU, `<= 49,152` GPU tok, `<= 5 MB` egress |
| **`08_predictive_coding`** | Daily `06:30 MT` (`86,400 s`) | `prefrontal_cortex` | `L2` | Active `task_checkpoints`, overnight Owen telemetry, lane KPIs, `jake-load` open loops, `JAKE_DIRECTION` priorities | Pre-computed Morning Brief in `working_memory['morning_brief_latest']` (what changed, what is blocked, ONE decision today) + pre-warmed top-5 task caches | `<= 90 s` wall, `<= 25%` CPU, `<= 24,576` GPU tok, `<= 5 MB` egress |
| **`09_immune_patrol`** | Every `30 min` (`1,800 s`) | `amygdala` | `L0` | Recent `forage_inbox`, `episodic_memory`, `exemplars`, `working_memory`, policy SHA-256 manifest | Quarantined poisoned/secret-leaking rows moved to `immune_quarantine`; verified SHA-256 integrity of `governance_hard_floors` | `<= 15 s` wall, `<= 15%` CPU, `0` GPU tok, `0 MB` egress |
| **`10_homeostasis_governor`** | Every `60 sec` (`60 s`) | `cerebellum` | `L0` | `rig48gb` CPU load, free RAM, NVMe GiB, `PRAGMA quick_check`, HTTP probes to `:18082`, `:1235`, `:18191`, `rig36gb:18890`, `rig256gb:4001` | Updated `heartbeats` & `circuit_breakers`, `HALF_OPEN` recovery transitions, lease renewal or standby promotion trigger if critical subsystem fails | `<= 8 s` wall, `<= 5%` CPU, `0` GPU tok, `<= 1 MB` egress |
| **`11_qnap_cold_sync`** | Every `1 hr` (`3,600 s`) + `60 s` delta | `corpus_callosum` | `L0` | Consistent online `sqlite3.Connection.backup` of `state.db` + `events.jsonl` | Hourly immutable snapshot + `manifest.sha256` in `/Volumes/QNAP/.../jakebrain-v30/snapshots/` (SSH fallback `192.168.68.75`) + 60s replica sync to `rig36gb` & `rig128gb` | `<= 45 s` wall, `<= 15%` CPU, `0` GPU tok, `<= 250 MB` LAN |
| **`12_circadian_owen_sync`** | Every `5 min` (`300 s`) | `basal_ganglia` | `L1` | Approved `jake_to_owen_queue` contracts, Autark `ch_1m78pfsw0vy2sqpbf` via `rig128gb:47811/rpc`, `rig96gb` (`192.168.68.74`) `wf` CLI status | Verified `owen_to_jake_telemetry` (`verified_on_rig96gb = 1`), monotonic `last-seq` cursor advance, stalled-task alert after `>2` missed cycles | `<= 30 s` wall, `<= 10%` CPU, `<= 4,096` GPU tok, `<= 5 MB` LAN |

---

## 6. Exact HTTP API & Deployment Contract for Neon (`appliance/` on Port `18890`)

### 6.1 Module & Directory Layout

Neon (`gemini-4-neon`) shall implement the complete zero-dependency Python `3.15` stdlib + `asyncio` package under `/Users/rig128gb/.aside/u/0/skills/user/jakebrain/appliance/` (canonical repo-tracked source) and deploy it to `rig48gb` (`/Users/mikerodgers/jakebrain-appliance/`) and `rig36gb` (`/Users/rig36gb/jakebrain-appliance/`):

```text
/Users/rig128gb/.aside/u/0/skills/user/jakebrain/
├── architecture/
│   ├── JAKEBRAIN-DEDICATED-COMPUTER-BLUEPRINT.md
│   └── brain-organs-and-levels.json
└── appliance/
    ├── __init__.py
    ├── config.py                  # Loads brain-organs-and-levels.json + env overrides
    ├── db.py                      # SQLite 3.51.0 WAL engine, Exemplar DDL, online backup, Merkle log
    ├── server.py                  # Asyncio HTTP/1.1 + SSE server on 0.0.0.0:18890
    ├── cockpit_proxy.py           # Lightweight rig128gb 127.0.0.1:18890 failover proxy + L0 fallback
    ├── upstream_clients.py        # Async HTTP clients for :18082, :1235/:1234, :18191, rig256gb:4001/:8877
    ├── organs/
    │   ├── __init__.py
    │   ├── thalamus.py            # 01: Sensory gate & L0-L4 router
    │   ├── prefrontal_cortex.py   # 02: Co-Founder executive, pushback, ROI, L4 Council swarm
    │   ├── hippocampus.py         # 03: Working scratchpad & episodic capture
    │   ├── neocortex.py           # 04: Bi-temporal semantic graph & 90-layer procedural matrix
    │   ├── exemplar_cortex.py     # 05: 768d Nomic cosine + FTS5/trigram fallback case engine
    │   ├── amygdala.py            # 06: Hard floors, no-oracle, nmem-immune, secret & voice guard
    │   ├── basal_ganglia.py       # 07: MCP tool arbiter, 70/30 split & Owen delegation queue
    │   ├── anterior_cingulate.py  # 08: Contradiction resolver & silent-zero population guard
    │   ├── cerebellum.py          # 09: 299s timebox, decoupled breakers & jitter backoff
    │   ├── wernicke_broca.py      # 10: Web/feed ingest, :18191 OCR & Co-Founder/Caveman voice
    │   ├── corpus_callosum.py     # 11: LAN/Tailscale cross-node bridge, lease & QNAP sync
    │   └── default_mode_network.py# 12: 12 autonomic duties scheduler & foreground preemption
    ├── launchd/
    │   ├── com.jakebrain.appliance.plist
    │   └── com.jakebrain.cockpit-proxy.plist
    ├── deploy.sh                  # Idempotent rsync + SSH deploy (--dry-run default, --yes live)
    └── test_appliance.py          # Full unit + live HTTP contract test suite
```

### 6.2 Network Security, Authentication & Headers

- **Bind:** `0.0.0.0:18890` on `rig48gb` and `rig36gb`; `127.0.0.1:18890` on `rig128gb`.
- **Network Allowlist:** Connections accepted only from loopback (`127.0.0.0/8`, `::1`), home LAN (`192.168.68.0/24`), and Tailscale CGNAT (`100.64.0.0/10`). All other source IPs receive immediate `HTTP 403 Forbidden`.
- **Bearer Auth:** Non-loopback requests validate `Authorization: Bearer <token>` against keychain/file secret `~/.rig/secrets/jakebrain-api-key` (`mode 0600`, loaded via env or path, never logged or echoed). Loopback calls on trusted nodes may omit the header if local socket peer UID matches owner.
- **Standard Response Telemetry Headers (on every HTTP response):**
  - `X-JakeBrain-Node: rig48gb` (or `rig36gb` / `rig128gb-offline`)
  - `X-JakeBrain-Role: PRIMARY` (or `HOT_STANDBY`)
  - `X-JakeBrain-Level: L0|L1|L2|L3|L4`
  - `X-JakeBrain-Receipt: <sha256_hex>`
  - `X-JakeBrain-Latency-Ms: <float>`

### 6.3 OpenAI-Compatible Endpoint Specifications

#### 1. `GET /v1/models`
Returns the OpenAI model list so Aside, Autark, LiteLLM, Codex, and OpenAI SDKs discover all JakeBrain cognitive tiers automatically.

**Response (`200 OK`):**
```json
{
  "object": "list",
  "data": [
    {"id": "jakebrain-v30-auto", "object": "model", "created": 1763596800, "owned_by": "jakebrain-rig48gb"},
    {"id": "jakebrain-v30-l0-reflex", "object": "model", "created": 1763596800, "owned_by": "jakebrain-rig48gb"},
    {"id": "jakebrain-v30-l1-fast", "object": "model", "created": 1763596800, "owned_by": "jakebrain-rig48gb"},
    {"id": "jakebrain-v30-l2-deliberate", "object": "model", "created": 1763596800, "owned_by": "jakebrain-rig48gb"},
    {"id": "jakebrain-v30-l3-deep", "object": "model", "created": 1763596800, "owned_by": "jakebrain-rig48gb"},
    {"id": "jakebrain-v30-l4-council", "object": "model", "created": 1763596800, "owned_by": "jakebrain-rig48gb"},
    {"id": "text-embedding-nomic-embed-text-v1.5", "object": "model", "created": 1763596800, "owned_by": "jakebrain-rig48gb"}
  ]
}
```

#### 2. `POST /v1/chat/completions`
Drop-in OpenAI chat completions endpoint supporting both `stream: false` (`application/json`) and `stream: true` (`text/event-stream` SSE chunks ending with `data: [DONE]\n\n`).

**Request Schema:**
```json
{
  "model": "jakebrain-v30-auto",
  "messages": [
    {"role": "system", "content": "Optional caller context"},
    {"role": "user", "content": "Should we launch outbound to 3 new verticals today or finish the Denver list?"}
  ],
  "temperature": 0.2,
  "max_tokens": 2048,
  "stream": false,
  "metadata": {
    "caller": "ag_anb0q33b",
    "surface": "autark",
    "domain": "gtm_outbound",
    "spend_estimate_usd": 0.0
  }
}
```

**Response Schema (`200 OK`, non-streaming):**
```json
{
  "id": "chatcmpl-jb30-8a4f29e1c012",
  "object": "chat.completion",
  "created": 1763600400,
  "model": "jakebrain-v30-l2-deliberate",
  "choices": [
    {
      "index": 0,
      "message": {
        "role": "assistant",
        "content": "Finish the Denver list first and hold the 3 new verticals.\n\n- Active Denver vertical has 0 verified @8 pulls so far; earned-leg doctrine requires one @8 pull before adding surface.\n- Open loops sit at 27 (above the 25 soft cap).\n- Next move: dispatch Owen on rig96gb to verify the 40 staged Denver leads and prepare Gate-D exact-text drafts."
      },
      "finish_reason": "stop"
    }
  ],
  "usage": {
    "prompt_tokens": 842,
    "completion_tokens": 79,
    "total_tokens": 921
  },
  "jakebrain_meta": {
    "reasoning_level": "L2",
    "organs_invoked": ["amygdala", "thalamus", "exemplar_cortex", "hippocampus", "neocortex", "prefrontal_cortex", "anterior_cingulate", "wernicke_broca"],
    "exemplars_cited": ["ex_9f31a2c0"],
    "amygdala_verdict": "PASS",
    "gate_d_hold": false,
    "receipt_sha256": "c48b9f1203ab87d44e1299a0147f6e2088b1c3d90a4471e9b28031f6a8d0219c",
    "latency_ms": 1142.6
  }
}
```

#### 3. `POST /v1/embeddings`
OpenAI-compatible 768-dim embedding endpoint proxying `127.0.0.1:1235` (`text-embedding-nomic-embed-text-v1.5`, fallback `:1234`, deterministic unit-norm hash-trigram 768d fallback if both local ports are warming).

**Request Schema:**
```json
{
  "model": "text-embedding-nomic-embed-text-v1.5",
  "input": ["search_query: Denver B2B HVAC owner outreach positioning"]
}
```

**Response Schema (`200 OK`):**
```json
{
  "object": "list",
  "data": [
    {
      "object": "embedding",
      "index": 0,
      "embedding": [0.0312, -0.0448, 0.0195]
    }
  ],
  "model": "text-embedding-nomic-embed-text-v1.5",
  "usage": {"prompt_tokens": 11, "total_tokens": 11}
}
```
*(Actual `embedding` array always contains exactly `768` IEEE-754 floats normalized to unit L2 norm.)*

### 6.4 Native Brain API Specifications (`/v1/brain/*`)

#### 4. `GET /v1/brain/health`
Returns appliance role, hardware telemetry, SQLite WAL status, QNAP mount availability, and live status of all local and peer inference services.

**Response (`200 OK`):**
```json
{
  "status": "ok",
  "node": "rig48gb",
  "lan_ip": "192.168.68.62",
  "tailscale_ip": "100.76.209.22",
  "role": "PRIMARY",
  "lease_epoch": 42,
  "uptime_sec": 86412,
  "hardware": {
    "chip": "Apple M5 Max",
    "cpu_cores": 18,
    "gpu_cores": 40,
    "ram_gb": 48,
    "load_avg_1m": 1.84,
    "free_nvme_gib": 491.4
  },
  "storage": {
    "sqlite_version": "3.51.0",
    "wal_mode": true,
    "quick_check": "ok",
    "exemplar_count": 128,
    "episodic_count": 4310,
    "semantic_entity_count": 945,
    "qnap_mounted": true,
    "qnap_free_tib": 40.0
  },
  "upstreams": {
    "llama_moe_18082": {"status": "CLOSED", "model": "ornith-1.5-35b-a3b-crack-q4km", "latency_ms": 3.1},
    "lms_embed_1235": {"status": "CLOSED", "model": "text-embedding-nomic-embed-text-v1.5", "latency_ms": 2.4},
    "paddle_ocr_18191": {"status": "CLOSED", "model": "PaddleOCR-VL-1.6-GGUF", "latency_ms": 3.8},
    "standby_rig36gb_18890": {"status": "CLOSED", "replication_lag_sec": 14},
    "litellm_rig256gb_4001": {"status": "CLOSED", "latency_ms": 4.2}
  }
}
```

#### 5. `GET /v1/brain/organs`
Returns operational metrics, call counters, p50/p95 latencies, active reasoning levels, and last duty timestamps across all `12` organs, `5` reasoning levels, and `12` autonomic duties.

#### 6. `POST /v1/brain/decide`
Structured executive decision endpoint for Autark agents (`ag_anb0q33b`, `ag_1m73yrcknax6r8frz`), Aside skills, and `jake-pai-mcp`.

**Request Schema:**
```json
{
  "question": "Should we switch our cold email infrastructure to a new $450/mo SaaS sender?",
  "context": "Current Gmail lane is healthy; Finance sweep ordered cutting recurring SaaS.",
  "domain": "financial_roi",
  "caller": "ag_1m73yrcknax6r8frz",
  "force_level": null,
  "spend_estimate_usd": 450.0,
  "is_irreversible_type1": false,
  "top_k_exemplars": 3
}
```

**Response Schema (`200 OK`):**
```json
{
  "decision_id": "dec_20261120_7f91c2a8",
  "verdict": "REJECT_PROPOSAL_HOLD_GATE_D",
  "reasoning_level_used": "L4",
  "recommendation": "Reject the $450/mo SaaS sender and run outbound in-house through Mike's existing Gmail infrastructure.",
  "rationale_bullets": [
    "Exceeds the $300 spend floor ($450/mo = $5,400/yr recurring), triggering mandatory Gate-D escalation.",
    "Violates standing 2026-11-04 GTM rule: cold email runs in-house from owned Gmail with no new paid tool.",
    "Council/Roast tally (19/25 against, mean score 2.1/10): Buffett and Martell flagged zero marginal deliverability proof to justify fixed SaaS drag."
  ],
  "strongest_dissent": "Hormozi noted dedicated domain isolation protects primary inbox reputation at high volume, achievable via $12/yr owned secondary domains rather than $450/mo SaaS.",
  "exemplars_used": [
    {"exemplar_uid": "ex_gtm_inhouse_01", "similarity": 0.89, "domain": "financial_roi"}
  ],
  "graveyard_hits": [],
  "gate_d_required": true,
  "gate_d_reason": "spend_estimate_usd (450.0) > 300.0 floor",
  "next_action": "Configure secondary domain warmup in-house at $0 SaaS recurring cost.",
  "receipt_sha256": "91e04b7723d8a15f0c33e8914472a0b8c5126e3f77a0192bc341887f00e2a41b",
  "latency_ms": 24180.4
}
```

#### 7. `POST /v1/brain/exemplars/search`
**Request:** `{"query": "Oracle recruiter reached out on LinkedIn", "domain": "job_search_70_30", "reasoning_level": null, "min_outcome_score": 0.5, "limit": 5}`
**Response:** `{"status": "ok", "retrieval_mode": "nomic_768d_hybrid", "count": 1, "results": [{"exemplar_uid": "...", "domain": "job_search_70_30", "situation": "...", "reasoning_level": "L0", "gold_response": "...", "anti_pattern": "...", "outcome_score": 1.0, "hybrid_score": 0.94, "cosine_similarity": 0.92, "citations": ["doctrine/no-oracle.md"], "sha256": "..."}]}`

#### 8. `POST /v1/brain/exemplars/add`
**Request:** `{"domain": "fleet_ops_recovery", "situation": "...", "reasoning_level": "L2", "gold_response": "...", "anti_pattern": "...", "outcome_score": 0.95, "citations": ["projects/rigrescue.md"]}`
**Response:** `{"status": "ok", "exemplar_uid": "ex_...", "sha256": "...", "embedding_status": "ready", "dimensions": 768}`

#### 9. `POST /v1/brain/ingest`
**Request:** `{"source": "web|feed|ocr|episode", "url": "https://...", "title": "...", "content": "...", "image_base64": null, "actor": "rig36gb-scraper", "category": "market_intel", "tags": ["denver", "ai"]}`
**Behavior:** If `image_base64` or PDF bytes are supplied, `wernicke_broca` sends them to `http://127.0.0.1:18191/v1/chat/completions` (`PaddleOCR-VL-1.6-GGUF`) to extract structured text/tables, screens via `amygdala` (`nmem-immune` + secret redaction), computes `L1` salience, and writes to `forage_inbox` or `episodic_memory`.
**Response:** `{"status": "ingested", "amygdala_verdict": "PASS", "salience_score": 0.78, "stored_table": "episodic_memory", "row_id": 4311, "receipt_sha256": "..."}`

#### 10. `POST /v1/brain/pulse`
**Request:** `{"duties": ["10_homeostasis_governor", "05_exemplar_distill"], "reason": "manual_probe"}` (or `{"duties": "due"}` to run all duties whose interval has elapsed).
**Response:** `{"status": "ok", "runs": [{"duty_id": "10_homeostasis_governor", "status": "ok", "duration_ms": 19.4, "receipt_sha256": "..."}, {"duty_id": "05_exemplar_distill", "status": "ok", "duration_ms": 312.8, "items_processed": 2, "receipt_sha256": "..."}]}`

#### 11. `POST /v1/brain/qnap-sync`
**Request:** `{"include_standby_rig36gb": true, "include_cockpit_mirror": true}`
**Response:** `{"status": "ok", "snapshot_path": "/Volumes/QNAP/jakebrain-v30/snapshots/state-20261120T120000Z.db", "qnap_ssh_verified": true, "bytes_written": 18432000, "sha256": "...", "rig36gb_synced": true, "rig128gb_synced": true}`

### 6.5 `launchd` Service Specification (`launchctl gui/501` on `rig48gb`)

File `/Users/mikerodgers/Library/LaunchAgents/com.jakebrain.appliance.plist`:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.jakebrain.appliance</string>
    <key>ProgramArguments</key>
    <array>
        <string>/opt/homebrew/bin/python3</string>
        <string>-m</string>
        <string>appliance.server</string>
        <string>--host</string>
        <string>0.0.0.0</string>
        <string>--port</string>
        <string>18890</string>
        <string>--role</string>
        <string>PRIMARY</string>
        <string>--spec</string>
        <string>/Users/mikerodgers/jakebrain-appliance/architecture/brain-organs-and-levels.json</string>
    </array>
    <key>WorkingDirectory</key>
    <string>/Users/mikerodgers/jakebrain-appliance</string>
    <key>EnvironmentVariables</key>
    <dict>
        <key>JAKEBRAIN_DATA_DIR</key>
        <string>/Users/mikerodgers/jakebrain-appliance/data</string>
        <key>JAKEBRAIN_ROLE</key>
        <string>PRIMARY</string>
        <key>PYTHONUNBUFFERED</key>
        <string>1</string>
    </dict>
    <key>RunAtLoad</key>
    <true/>
    <key>KeepAlive</key>
    <true/>
    <key>ThrottleInterval</key>
    <integer>5</integer>
    <key>ProcessType</key>
    <string>Interactive</string>
    <key>StandardOutPath</key>
    <string>/Users/mikerodgers/jakebrain-appliance/logs/appliance.stdout.log</string>
    <key>StandardErrorPath</key>
    <string>/Users/mikerodgers/jakebrain-appliance/logs/appliance.stderr.log</string>
</dict>
</plist>
```

**Standby Node (`rig36gb`) Registration:** Identical plist under `/Users/rig36gb/Library/LaunchAgents/com.jakebrain.appliance.plist` with `--role HOT_STANDBY` and `JAKEBRAIN_PRIMARY_URL=http://192.168.68.62:18890`. While `rig48gb` renews its QNAP/LAN lease every `60 s`, `rig36gb` serves read-only health/search, runs offloaded parallel web scraping (`01_forage_sweep` worker mode), and ingests 60-second SQLite replica snapshots. If `rig48gb` misses 3 consecutive heartbeats (`90 s`) or explicitly steps down during maintenance, `rig36gb` acquires the lease epoch (`epoch + 1`) and promotes to active writer without losing committed WAL state.

### 6.6 Builder (`gemini-4-neon`) Implementation & Dual-Path Verification Checklist

1. **Read Config First:** Load `/Users/rig128gb/.aside/u/0/skills/user/jakebrain/architecture/brain-organs-and-levels.json` at startup in `appliance/config.py`; assert 5 `reasoning_levels`, 12 `organs`, and 12 `autonomic_duties` so code and spec can never diverge.
2. **Preserve Existing `state.db` Data:** Migrate `/Users/rig128gb/.aside/u/0/data/jakebrain/state.db` and `events.jsonl` cleanly onto `rig48gb:/Users/mikerodgers/jakebrain-appliance/data/` via consistent SQLite online backup before starting `com.jakebrain.appliance`, adding `exemplars` + `exemplars_fts` + organ telemetry tables via `CREATE TABLE IF NOT EXISTS` with zero destructive drops.
3. **Seed Initial Exemplar Cortex:** Seed at least `20` real, high-signal estate exemplars spanning all `10` canonical domains (`no-oracle` + `.oraclecloud.com` carve-out, `$300` Gate-D cap, earned-leg `@8` gate, `70/30` job split, Owen `rig96gb` verification law, silent-zero population guard, `jake-load` pushback, in-house Gmail GTM, James autonomy, dual-path done verification) and verify 768-dim embeddings via `127.0.0.1:1235`.
4. **Deploy & Bootstrap:** Run `deploy.sh` (`--dry-run` first, log to `~/.rig/live/control-plane/council/actions.jsonl` before `launchctl bootstrap gui/501` on `rig48gb`, `rig36gb`, and cockpit proxy on `rig128gb`).
5. **Independent Dual-Path Verification (Done-Claim Law):**
   - Probe `http://192.168.68.62:18890/v1/brain/health`, `/v1/models`, `/v1/brain/organs`, `/v1/embeddings`, `/v1/chat/completions` (`L0`, `L1`, `L2`, `L3`), `/v1/brain/decide`, `/v1/brain/exemplars/search`, `/v1/brain/pulse`, and `/v1/brain/qnap-sync` from `rig128gb` over live HTTP (different tool/node path from the SSH deployment).
   - Verify `no-oracle` blocks `"Apply to Oracle Principal Architect"` at `L0` in `<15 ms` while allowing `"Apply to UCSF Director on ucsf.fa.us2.oraclecloud.com"`.
   - Verify QNAP snapshot file exists with matching SHA-256 on `/share/ZFS19_DATA/RIGVault/jakebrain-v30/snapshots/` and `rig36gb:18890/v1/brain/health` reports `HOT_STANDBY` synced.
   - Gate final build receipt through hosted Jev `rig-s1gate` (`HTTP 402/5xx -> DEFERRED`, never self-certified).
