# CONVERSION-REPORT: socialmedia (SKILL.md -> socialmedia.workflow.js)

- Source skill: `/Users/rig128gb/.aside/u/0/skill-library/socialmedia/SKILL.md` (router metaskill, filed 2026-11-24 under `when-running-viral-lanes`)
- Companion files ingested: `references/router-table.md` (9,953 B), `references/overlay-precedence.md` (5,619 B), `scripts/sm_route.py` (9,687 B, stdlib)
- Output: `workflow/socialmedia.workflow.js`
- Tool: `skilltoworkflow` (democra-ai/skill-to-workflow v0.1.0, pin `f94c742f`, Node v24.18.0), Path A (direct 5-phase in Aside)
- Date: 2026-11-24

## Phase 1 Ingest

`skilltoworkflow inspect --skill socialmedia --json` -> `ok: true`, 1 SKILL.md + 3 companion files (2 references, 1 script).

## Phase 2 Decompose (SKILL_IR, from the skill's "The loop (every run)")

| Step in source | Agent or code | Typed output |
|---|---|---|
| 0 X request stops (rule 3) | code (`X_ASK_PATTERN`), before any agent | `{reason: 'x-retired'}` |
| 1 Intake: lane, platform, job; two lanes = split | agent `intake` | `{lane, platform, kind, multiLane, lanes}` |
| 2 Foundation: brand-profile/voice/audience exist or get built from real posts | agent `foundation-check` (+ `foundation-build` if missing) | `{brandProfile, voice, audience}` / `{built, source}` |
| 3 Route: `sm_route.py route` (deterministic, no model) | agent runs the script verbatim | `{ask, matched, chain, note, skill_root}` |
| 4 Write under the overlay; output to lane `out/<day>-<slug>/draft.md` | agent `writer` (overlay rules injected verbatim) | `{path, body, skillsUsed, unsourcedNumbersRemoved}` |
| Banned-word check (rule 7) | code (`BANNED`) | `bannedHits[]` |
| 5 Gate: rubric(s) per platform, before "ready" (rule 4) | `parallel()` of `gate-<rubric>` agents running `rig-s1gate` | `{rubric, verdict, decision_id, reasons}` |
| 6 Hand to Eden as a draft; read the id back | agent `eden-draft` then `eden-readback` | `{created, draftId, note}` / `{exists, bodyMatches, isDraft, note}` |
| 7 Done test | agent `verify` (zero-context) + agent `packet-write` | `{fileExists, gatesHaveIds, heldNotScheduled, noBannedWords, pass}` |

## Phase 3 Synthesize (hard rules preserved)

| Rule in source | Where in the workflow |
|---|---|
| R1 Eden is publisher; WoopSocial never used | `eden-draft` prompt: `draft: true`, no `scheduledFor`, no publish; overlay line 1 in `writer` |
| R2 Drafts only until exact-text approval | overlay line 2; `status: 'HELD'`; `heldNotScheduled` check in `verify` |
| R3 Lanes + identity; X retired | `X_ASK_PATTERN` short-circuit before any agent; `LANES` enum; one lane per run (`multiLane` stops) |
| R4 Jev gate per platform before ready; DEFERRED if down | `rubricsFor()` = the skill's rubric map; any non-PASS verdict returns `gate-not-pass` |
| R5 Numbers need a source or get cut | overlay line 3; `unsourcedNumbersRemoved` in the writer schema |
| R6 Voice read before writing | foundation step builds from REAL posts, refuses to fabricate (`no-foundation` return) |
| R7 Banned words, no bait, no AI portrait | `BANNED` check before the gate; overlay lines 4-5 |
| R8 No receipt + held packet = did not happen | `gatesHaveIds`, `edenReadback.isDraft`, `packet.json` written, `ok` requires all three |

Determinism: no `Date.now`/`Math.random`/arg-less `new Date`; `args.day` is a required input. No fs/process/network in the body; only agents do I/O. `.filter(Boolean)` after the one `parallel()` barrier. Top-level `return` summary object.

## Phase 4 Verify

- `skilltoworkflow check --file workflow/socialmedia.workflow.js --json`: **ok: true**, `syntaxOk: true`, `specErrors: 0`, `warnings: 0`, sha12 `7f848fab279c`. Two repair rounds: (1) a paren-count syntax error at the gate barrier; (2) a fidelity repair adding the Eden read-back (skill step 6) and making `ok` depend on it.
- Lens `syntax`: pass (checker + forbidden-built-in scan clean).
- Lens `fidelity`: pass after repair round 2 (read-back added; `ok` now depends on `edenReadback.isDraft`).
- Lens `parallel`: the two independent gate rubrics run in `parallel()`; the rest is a true dependency chain (intake -> foundation -> route -> write -> gate -> handoff -> verify), so no barrier is removable.
- Jev `code.review`: **ESCALATE**, decisions 341594 (pre-repair) and 341596 (final). Reason both times: `low confidence on 'severity' (0.00 < floor 0.30) -- distribution too flat to act on`. Sub-scores on the final file: dead_code 0.22, duplicate_logic 0.42, magic_values 0.77, name_lies 0.34, comment_useless 0.35, error_swallowed 0.17. Action taken: every literal path and rubric name was hoisted into a named constants block after the first review (the one material finding); the `magic_values` score did not move, so it is quoted, not chased. **This is ESCALATE-reviewed, not PASS.** The System-2 review (this session) found no defect above cosmetic.

## Phase 5 Emit

- `workflow/socialmedia.workflow.js` and this report exist on disk; `skilltoworkflow check` exits 0.
- Summary: `{ ok: true (checker), skill: 'socialmedia', syntaxOk: true, verifyRounds: 2, passedAllLenses: true, jevDecisionId: 341596 (ESCALATE, confidence-floor) }`.

## What the workflow does NOT do

It never posts, schedules, follows, DMs or comments; it never opens WoopSocial or any X account; it never creates an Aside routine. Scheduling stays Mike's, in Autark. A run that cannot build the foundation from real posts stops (`no-foundation`); a gate that is not PASS stops (`gate-not-pass`); an Eden draft that cannot be read back stops (`eden-not-confirmed`).
