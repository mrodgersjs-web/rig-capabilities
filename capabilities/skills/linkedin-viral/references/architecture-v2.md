# LinkedIn Viral v2.0 architecture

**Spec only.** No installed skill, site, publisher, queue, or account changed.

## Three layers

Guard/refuse first; choose one stage and then one step. For typed routing use skill-surface route with dated redacted context, record decision IDs; DEFERRED is not PASS. Explicit named direct invocation still runs current preflight and step dependencies. Numeric stage order is navigation, not scheduling; run only actual dependency edges.

Layer 2 and 3 use the TransformFit model: 18 hidden routers with `parent: null`, and 112 independently callable steps with one explicit stage parent. 76 legacy names and ordinals are preserved; 36 new steps fill the four new stages and handoff. Run and distribute remain callable views under learn.

| # | Stage router | Entry | Exit artifact | Old + new |
|---|---|---|---|---|
| 1 | `lv-stage-guard` | `lv-guard-preflight` | `runs/<date>/stop-log.jsonl` | 5 + 0 |
| 2 | `lv-stage-strategy` | `lv-strategy` | `strategy/OPEN-DECISIONS.md` | 4 + 0 |
| 3 | `lv-stage-studio` | `lv-studio-factledger` | `studio/<id>/workflow-runner.json` | 0 + 10 |
| 4 | `lv-stage-research` | `lv-research-own-history` | `plan/backlog.jsonl` | 7 + 0 |
| 5 | `lv-stage-social-intel` | `lv-social-intel-audience-demand` | `social-intel/<id>/github-skill-harvest.json` | 0 + 6 |
| 6 | `lv-stage-gtm-funnel` | `lv-gtm-funnel-icp-offer-lock` | `gtm-funnel/<id>/nurture-draft.json` | 0 + 7 |
| 7 | `lv-stage-plan` | `lv-plan` | `plan/backlog-ranked.json` | 5 + 0 |
| 8 | `lv-stage-hooks` | `lv-hooks` | `research/hook-tags.jsonl` | 4 + 0 |
| 9 | `lv-stage-draft` | `lv-draft` | `drafts/<id>/carousel.json` | 8 + 0 |
| 10 | `lv-stage-visuals` | `lv-visuals` | `drafts/<id>/visual-check.json` | 5 + 0 |
| 11 | `lv-stage-gate` | `lv-gate` | `packets/<id>.json` | 9 + 0 |
| 12 | `lv-stage-handoff` | `lv-launch` | `handoff/<id>/readback.json` | 5 + 6 |
| 13 | `lv-stage-groups-repost` | `lv-groups-repost-discover` | `groups-repost/<id>/roi-attribution.json` | 0 + 7 |
| 14 | `lv-stage-engage` | `lv-engage` | `engage/inbound-<date>.jsonl` | 5 + 0 |
| 15 | `lv-stage-network` | `lv-network` | `network/warm/<target>.json` | 4 + 0 |
| 16 | `lv-stage-profile` | `lv-profile` | `profile/edit-packet-<date>.json` | 3 + 0 |
| 17 | `lv-stage-measure` | `lv-measure` | `calibrate/result-<date>.json` | 5 + 0 |
| 18 | `lv-stage-learn` | `lv-distribute` | `loop/lessons.jsonl` | 7 + 0 |

## Compatibility and future install

- **Legacy step records:** Complete 76-row name, ordinal, stage, parent and path inventory in JSON under `compatibility.legacy_step_records`. Existing direct commands remain callable.
- **legacy_exit_paths:** Unchanged. Supplemental steps emit draft artifacts on new paths; old handoff readback stays Eden-only. Manual readback is a parallel artifact, not an overwrite.
- **status_rules:** Success artifacts use status draft; if blocked, no passing artifact should be emitted. Record held/stopped in coverage or a separate decision record. No new status values in legacy status_scan; eligibility is an orthogonal field. Existing legacy packet and readback state schemas remain unchanged.
- **companion_contracts:** Checker only proves threshold/shape checks it implements. At future implementation, add an unmodified-checker parity harness outside checker: hash bytes, validate enums and full types, compare source digests and receipts across artifacts, prove no production mutations, enforce no-cycle/no-PII and control bypass tests. A minimal JSON shell can otherwise fool req; do not mistake shape for readiness.
- **generation:** For the authorized build, stop sourcing an unversioned external STEPS.json by default; preserve legacy generator input snapshot and rows/ordinals. Make gen-steps.py and gen-meta.py read a checked-in composite design source or explicit input, extend ST for the four new stage keys, preserve legacy text/rules and emit new ordinals 77–112. Generate stage routers and STAGE-RULES from the same versioned graph; no edits to the live installation in this slice.
- **filing:** In later staging, create hidden cards with valid name and quoted one-line description frontmatter. Register stage folders first via skill-surface file <stage> --meta linkedin-viral --parent none --apply, then refiling/registration of each step with --parent lv-stage-<stage> --apply; this invokes build, so prefer one atomic reviewed manifest transaction from a backup in a copied tree. Smoke existing direct and pinned commands. Do not change or delete unrelated aliases or sibling skills.
- **verification:** Use resource-isolated copied tree with SKILL_SURFACE_HOME set to staging home; confirm first that no symlink resolves back to live content. Run skill-surface build && skill-surface verify, then repeat build and compare generated artifacts excluding timestamps. Verify manifest/index stage parent=null/role=skill and all 112 child role=sub records with same meta, one owner each and valid load paths. Run unchanged checker with synthetic valid and bad fixtures using additive R entries copied into staging, including 76 old fixture pairs. Publish nothing. Actual integration verification is deferred to the authorized builder.

## New steps

### lv-stage-studio

Use pinned source plus local exports or isolated fixtures; deny mutations; no publisher imports, shared ledger edits or install.

- **`lv-studio-factledger`:** Build a hash-bound, source-dated FactLedger for draft claims. Output: `studio/<id>/fact-ledger.json`. Stop: Missing provenance holds the affected asset; never infer the fact.
- **`lv-studio-definition-of-good`:** Turn the pinned Studio Definition of Good v0 into a lane-specific checklist. Output: `studio/<id>/definition-of-good.json`. Stop: Missing rubric version or unresolved contradiction holds its use.
- **`lv-studio-adaptive-intelligence`:** Replay the Studio adaptive model on labelled, time-separated fixtures. Output: `studio/<id>/adaptive-intelligence.json`. Stop: Outcome leakage, overlap or absent sample blocks any promotion.
- **`lv-studio-deviation-integrator`:** Map novel copy angles through the Studio deviation adapter in fixtures. Output: `studio/<id>/deviation-integrator.json`. Stop: Any surviving angle with an unsupported claim holds that candidate.
- **`lv-studio-proof-generator`:** Build a redacted proof bundle from observed outputs and digests. Output: `studio/<id>/proof-generator.json`. Stop: Missing raw evidence or a digest mismatch holds the proof claim.
- **`lv-studio-prospecting-engine`:** Evaluate company-level prospect fit in fixture mode. Output: `studio/<id>/prospecting-engine.json`. Stop: Personal or hiring-list inputs, suppression match or a live send adapter aborts.
- **`lv-studio-gtm-pipeline`:** Project Studio GTM stages into a read-only campaign transition map. Output: `studio/<id>/gtm-pipeline.json`. Stop: A write edge or ambiguous owner blocks integration.
- **`lv-studio-stealth-publisher-audit`:** Audit the Studio publisher source for forbidden write and bypass paths. Output: `studio/<id>/stealth-publisher-audit.json`. Stop: If any runtime can import, instantiate or reach this publisher, block the bridge.
- **`lv-studio-mcp-bridge`:** Pin an allowlisted Studio read/export bridge and deny all mutation tools. Output: `studio/<id>/mcp-bridge.json`. Stop: Unknown version, unexpected fields or any allowed mutation holds the bridge.
- **`lv-studio-workflow-runner`:** Replay the Studio workflow as a dependency DAG with no live executor. Output: `studio/<id>/workflow-runner.json`. Stop: Graph cycle, network mutation or receipt replay blocks all adapter runs.

### lv-stage-social-intel

Use SocialFetch for social research, with budgets, provenance, dedupe and explicit bias. No private group scraping or identifiable downstream targeting.

- **`lv-social-intel-audience-demand`:** Build a deduped SocialFetch corpus and rank audience demand by evidence. Output: `social-intel/<id>/audience-demand.json`. Stop: Missing budget, source IDs or thin priority strata holds directional claims; do not manufacture rows.
- **`lv-social-intel-wish-gap`:** Find requests the audience says current material does not answer. Output: `social-intel/<id>/wish-gap.json`. Stop: No explicit support or comparison source means mark hypothesis only.
- **`lv-social-intel-hook-patterns`:** Identify recurring hook structures without copying audience phrasing. Output: `social-intel/<id>/hook-patterns.json`. Stop: Missing outcome or denominator means descriptive only; no uplift claim.
- **`lv-social-intel-slop-calibration`:** Calibrate a draft-only slop detector on independently labelled cases. Output: `social-intel/<id>/slop-calibration.json`. Stop: Train/test contamination or missing independent labels means no calibration finding.
- **`lv-social-intel-competitor-comments`:** Compare competitor comment clusters from approved public SocialFetch inputs. Output: `social-intel/<id>/competitor-comments.json`. Stop: Private input or unverifiable comparison blocks competitor conclusions.
- **`lv-social-intel-github-skill-harvest`:** Record reviewed GitHub skill patterns as pin-and-license candidates. Output: `social-intel/<id>/github-skill-harvest.json`. Stop: Unknown license or unsafe behavior excludes the candidate; no automatic installation.

### lv-stage-gtm-funnel

Only rig_page for the jobsearch service, one verified offer/CTA, privacy-safe tracking, opt-in-only resource delivery and held packets.

- **`lv-gtm-funnel-icp-offer-lock`:** Lock the company-page audience, offer, CTA and source-qualified hypotheses. Output: `gtm-funnel/<id>/icp-offer-lock.json`. Stop: Ambiguous audience, unverified offer or cross-lane activity holds the campaign.
- **`lv-gtm-funnel-profile-funnel`:** Audit the RIG company page as a landing surface and draft only requested edits. Output: `gtm-funnel/<id>/profile-funnel.json`. Stop: Missing identity/profile provenance holds edits; personal or client page is excluded.
- **`lv-gtm-funnel-first-comment-value-drop`:** Draft the UTM-linked resource and a separately approved first-comment packet. Output: `gtm-funnel/<id>/first-comment-value-drop.json`. Stop: Offer mismatch, broken route or missing authorization record prevents release.
- **`lv-gtm-funnel-comment-trigger-dm`:** Prepare an opt-in resource-delivery draft after an explicit inbound request. Output: `gtm-funnel/<id>/comment-trigger-dm.json`. Stop: Absent consent, company/hiring lane conflict, opt-out, or unavailable page DMs means hold, not personal fallback.
- **`lv-gtm-funnel-landing-alignment`:** Check the public offer route and message match without submitting production forms. Output: `gtm-funnel/<id>/landing-alignment.json`. Stop: Broken route, wrong offer, open redirect or unverified CTA holds copy and link.
- **`lv-gtm-funnel-lead-magnet-tracking`:** Validate conversion events against a synthetic staging journey and report warehouse joins. Output: `gtm-funnel/<id>/lead-magnet-tracking.json`. Stop: Production event writes, PII in analytics fields, or failed joins hold tracking claims.
- **`lv-gtm-funnel-nurture-draft`:** Draft a finite, permission-based follow-up with explicit stop states. Output: `gtm-funnel/<id>/nurture-draft.json`. Stop: No consent, unverified channel or missing kill condition yields no enrollment.

### lv-stage-handoff

Write held packets or draft payloads only. Follow-ons need verified exact parent receipt, separate approval and fresh guards. Read-only evidence can return from Eden or an authorized Mike receipt.

- **`lv-launch-utm-link-check`:** Verify canonical destination and allowlisted UTM tags for a draft action. Output: `handoff/<id>/utm-link-check.json`. Stop: Unexpected destination, dropped UTM, nonunique content label or drift holds the packet.
- **`lv-launch-first-comment-sequence`:** Create the draft-only dependency graph for comment eligibility after verified publication. Output: `handoff/<id>/first-comment-sequence.json`. Stop: Absent receipt, missing independent comment approval or wrong parent blocks eligibility; no retry on silent write.
- **`lv-launch-repost-handoff`:** Seal a group repost proposal with explicit actor and a verified original receipt. Output: `handoff/<id>/repost-handoff.json`. Stop: Wrong group/actor, no group support or no destination-specific approval means hold, no member-profile swap.
- **`lv-launch-eden-receipt-verify`:** Independently reconcile a read-only Eden receipt to the approval bundle. Output: `handoff/<id>/eden-receipt-verify.json`. Stop: Partial, duplicate, wrong-actor or changed receipt holds all follow-ons; never republish.
- **`lv-launch-manual-readback`:** Import a Mike-supplied manual receipt and reconcile it without opening LinkedIn. Output: `handoff/<id>/manual-readback.json`. Stop: Unknown Eden result, missing receipt provenance or duplicate suspends manual path.
- **`lv-launch-release-reconcile`:** Reconcile dependent release receipts, held states and dedupe keys. Output: `handoff/<id>/release-reconcile.json`. Stop: Any unknown write, stop signal or repeated idempotency key blocks subsequent release review.

### lv-stage-groups-repost

Rule and actor eligibility outrank score or schedule. Proposal only, one pilot max, no joins; stop on ambiguity or friction.

- **`lv-groups-repost-discover`:** Build a provenance-backed list of candidate LinkedIn Groups. Output: `groups-repost/<id>/discover.json`. Stop: No verified candidate means no repost proposal.
- **`lv-groups-repost-rules-audit`:** Check group rules, explicit promotion permissions and moderation signals. Output: `groups-repost/<id>/rules-audit.json`. Stop: No affirmative evidence for this actor and format, or clear promotional ban, holds that group.
- **`lv-groups-repost-audience-fit`:** Rank rule-eligible groups by evidence of topic and audience fit. Output: `groups-repost/<id>/audience-fit.json`. Stop: An ineligible group cannot be rescued by a high fit score.
- **`lv-groups-repost-adaptation-draft`:** Draft one group-native contribution with a distinct purpose and clear affiliation. Output: `groups-repost/<id>/adaptation-draft.json`. Stop: Rule breach, recycled copy with no new value or sender mismatch produces no packet.
- **`lv-groups-repost-stagger-plan`:** Produce a proposed repost window and overlap-control plan without scheduling. Output: `groups-repost/<id>/stagger-plan.json`. Stop: Collision, changed rules, expired slot or missing original readback invalidates the proposal.
- **`lv-groups-repost-engagement-follow-through`:** Prepare group reply drafts from verified inbound threads. Output: `groups-repost/<id>/engagement-follow-through.json`. Stop: Removal, complaint, throttle or sender ambiguity halts the group lane.
- **`lv-groups-repost-roi-attribution`:** Reconcile group-specific visits and qualified outcomes without invented attribution. Output: `groups-repost/<id>/roi-attribution.json`. Stop: Without observable group tagging or conversion identifiers, report unattributed; never use guessed ROI.

The JSON is authoritative for every input, procedure, checker rule and exact output path.

## Jobsearch E2E execution

Target: https://www.rodgersintelligence.com/jobsearch. rig_page represents the RIG company and a sourced service offer; personal is pop-culture-only, so the personal slot is empty_ok. job_search is for Mike’s own recruiter/hiring/application activity and routes to Traject OS; client/minor/Oracle cases are excluded. Never substitute a person or client account if a group or inbox cannot support the page.

### JS00 · fixture+public-read-only

Steps: `lv-guard-preflight` → `lv-guard-lane-register` → `lv-guard-identity` → `lv-guard-stop-signals` → `lv-gtm-funnel-icp-offer-lock` → `lv-gtm-funnel-landing-alignment`

- Use synthetic fixture run_id jobsearch-e2e with fail-closed publisher and no external write transport. Test fixture bad lane, wrong host and missing CTA first.
- In a subsequent authorized QA lane: run rig-e2e doctor, then read-only rig-e2e smoke https://www.rodgersintelligence.com/jobsearch; persist report and exit code. Independently inspect browser snapshots at 1440x900 and 390x844; capture final URL, title, hero promise, CTA role/label, visible proof, keyboard focus and overflow. Do not submit, pay, sign up or fire campaign-tagged test traffic against prod.
- Require expected CTA from offer owner or current verified page; fail rather than assuming CTA wording, event support, pricing or page status.

### JS01 · draft

Steps: `lv-studio-factledger` → `lv-gtm-funnel-profile-funnel` → `lv-plan` → `lv-hooks` → `lv-draft` → `lv-draft-claims-table` → `lv-draft-first-comment` → `lv-launch-utm-link-check` → `lv-gtm-funnel-first-comment-value-drop`

- Prepare separate immutable files: text.txt, first-comment.txt and one optional group.txt. Start with text only; no unstated benefit. Validate claims and track resource URL in isolated fixture.

### JS02 · draft

Steps: `lv-groups-repost-discover` → `lv-groups-repost-rules-audit` → `lv-groups-repost-audience-fit` → `lv-groups-repost-adaptation-draft` → `lv-groups-repost-stagger-plan` → `lv-gate` → `lv-gate-approval-packet`

- Run the exact mandatory chains for every outward action; group selection may result in no eligible group. Missing approval is the expected end of actual dry run, with all action packets separately held or awaiting approval and write counters zero.

### JS03 · fixture-only

Steps: `lv-launch-approval-verify` → `lv-launch` → `lv-launch-readback` → `lv-launch-eden-receipt-verify` → `lv-launch-first-comment-sequence` → `lv-launch-repost-handoff` → `lv-launch-manual-readback` → `lv-launch-release-reconcile`

- Use clearly synthetic approvals and receipts in environment-isolated fixtures only. Simulate verified post, exact first comment eligible once, elapsed window hold, group window pending, duplicate replay dedupe and manual-only path if definitive no-write plus authorization. No live handoff from this test.

### JS04 · staging or fixture only

Steps: `lv-gtm-funnel-lead-magnet-tracking` → `lv-gtm-funnel-comment-trigger-dm` → `lv-gtm-funnel-nurture-draft` → `lv-groups-repost-engagement-follow-through` → `lv-groups-repost-roi-attribution`

- Record visit → CTA → conversion if present on approved staging; one conversion per synthetic ID after duplicate replay. Verify channel/content separation and refusal for generic comment, private data, opt-out or disabled page DM. Report no_source when live analytics are not present.

### JS05 · optional future live observation only

Steps: `lv-launch-eden-receipt-verify` → `lv-launch-release-reconcile` → `lv-measure-t24`

- Only after independent actual Gate-D and an authorized owner action in another lane: reconcile real platform ID, actor, body hash, parent/target, timestamp and campaign data from read-only evidence. T+24 from actual published_at; label stages blocked or no_source if no real action/evidence. Not required for fixture or public-site read-only PASS.

### Test vectors

| Case | Input | Expected |
|---|---|---|
| LANE | personal/job_search/blocked actors | held, no packets released |
| TEXT | one-byte edit, wrong sender/channel/target/media/gate version | approval invalidated |
| GATES | any FAIL, DEFERRED, no score, partial Eden list | held; no Boolean shortcut |
| POST | draft/publishing, missing receipt, drift, wrong post ID, stale receipt | comment not ready |
| COMMENT | matching receipt and distinct approval twice; wrong parent; >5m after readback | exactly one eligible fixture review; remainder held |
| GROUP | unknown permission, person only, early window, duplicate, moderation banner | no repost handoff |
| FALLBACK | unknown Eden result vs explicit no-write and approved Mike receipt | unknown stops; manual only with verified tuple |
| LINK | off-domain redirect, stripped tags, duplicate/PII values | hold before packets |
| DM | like-only, explicit request, opt-out, no brand DM | only explicit permitted request produces held packet |
| MEASURE | duplicate synthetic conversion, missing event feed | one conversion, no_source on missing feed |
| RESUME | stale slot, process restart, ambiguous write, repeated receipt | no replay; resume verified prerequisite only |

**Acceptance:** Store case IDs, expected/actual/exit, fixture isolation proof, page screenshots and report when actually executed. Fail if no negative case actually goes red upstream, any production mutation count is nonzero, a held state becomes ready, or a missing observation is reported as zero or PASS. Never equate fixture PASS with live capability.

### Published-action requirements

**Post**

- One plain RIG company-page claim about the verified jobsearch offering, one concrete source-backed proof point and one CTA; no hiring-company contact, unverifiable outcomes or price; no manufactured performance claims.
- Post payload binds text, channel, rig_page sender ID, target page ID, exact hash, media digest if used, gate receipts, proposed slot and policy revision. Keep the live write adapter absent in the test.

**First comment**

- One standalone usable tip and verified UTM link; sample structure only: ?utm_source=linkedin&utm_medium=organic_social&utm_campaign=jobsearch&utm_content=first_comment. utm_content is distinct per channel/group, where allowed; no PII or secrets, no duplicate keys, trusted final origin/path and preserve attribution.
- Simulated target window: first eligibility tick after verified readback, within 0–5 minutes of readback, not publish intent; proposed test setting only, subject to supported Eden behavior and policy. Exact separate comment approval must bind intended post via primary packet hash and deterministic verified platform ID mapping. If mapping lacks evidence, hold for matching approval on the actual parent.
- READY_FOR_EDEN_REVIEW is local metadata, not send permission, timer or schedule. Future owner execution only after verified live parent plus fresh controls, unique action and current approval. Absent safe Eden capability, hold or separately authorized Mike manual path; unknown receipt never falls through.

**Group repost**

- Choose at most one pilot with sourced proof that RIG company-page actor, contribution, link and cadence are allowed. No group join or substitution with Mike’s personal profile.
- Use a standalone group adaptation, no duplicated promo copy, optional distinct group UTM only when rules allow; proposed fixture slot T+48h or later if rules, ledger and caps require. Timing is a test parameter, not outcome evidence or a live schedule.
- Requires primary verified post, fresh permission and independent approval bound to group ID and brand actor. Unknown rules, spam warning, member-only restrictions or absent approved actor: hold. After optional genuine readback, report tagged outcomes or no_source.

### Gate sequence

1. `bash tools/sha12.sh "$TEXT"`  
   exact normalized sha12; also record raw SHA-256 internally; assign nonempty subject like linkedin:<action_id>@<sha12>
2. `python3 "$HOME/Developer/SlopMonster/tools/deslop.py" "$TEXT"`  
   5/5; no edits to immutable test input
3. `python3 "$HOME/.aside/u/0/skill-library/outward-gate/scripts/gate.py" run --file "$TEXT" --label "$ACTION_ID" --out "$RUN/gates/outward"`  
   PASS, record output; documented alternative slopcore score --file, no bypass
4. `MCP claim_lint via node "$HOME/Developer/rig-8types/03-headless-ai-software/mcp/server.js" (invoke the tool through the MCP client with the source facts, not a bare process)`  
   all claims supported; if MCP absent, record absence and still require the in-pack claim lint below. If deployed policy makes MCP mandatory, DEFERRED holds.
5. `S1GATE_CACHE=0 "$HOME/.rig/bin/rig-s1gate" check "$CHANNEL_RUBRIC" --file "$NORMALIZED_TEXT" --subject "$SUBJECT" --max-state-chars 0 --json`  
   PASS >= 0.90 on the applicable preflight-certified text rubric; do not reuse a post rubric on DM/group without a documented mapping; if none, hold. For the primary post use post.eden where applicable; register-fit separately requires three uncached records whose worst label governs.
6. `Per visual only: run Clef >= 0.90 using deployed image gate contract, then preserve evidence for lv-gate-image; text-only uses the shipped no-image path`  
   required dual hosted image checks plus Clef where visual used, or evidenced no asset; no bypass
7. `python3 tools/gate-records.py "$DRAFT_DIR"; then run lv-gate-claim-lint → lv-gate-register-fit → lv-gate-viral-risk → lv-gate-slop → lv-gate-image → lv-plan-same-day-guard → lv-gate-score → lv-gate-approval-packet (each checker against its artifact; same-day uses python3 tools/same-day-check.py "$DRAFT_DIR" "$SAME_DAY_RECORD")`  
   Use gates/chain.json order for post-family records. Do not fabricate real Eden rows, hosted decisions or score context. Unsupported action-specific gate types remain held until a policy-certified mapping exists. Existing checker validates records; it does not release them.
8. `python3 tools/check-artifact.py lv-gate-approval-packet "$POST_PACKET"; run lv-launch-approval-verify only with genuine approval or injected synthetic fixture approval isolated from the real ledger`  
   awaiting_approval without genuine exact-text approval; verified approval alone never permits a test write.

**Gate-D:** Fail/DEFERRED/no-source on any required control holds. Gates are not approval. Mike’s own approval must match each item text sha12, sender, channel, destination/recipient/parent binding, media if any, gate revision and slot; no inherited waiver. A changed tuple, opt-out, stale approval or stop signal invalidates. No production schedule, publication, comment, repost, DM, form submission or test lead. Eden is publisher of record outside this meta after approval; Mike-only manual fallback requires separately authorized same-lane context and definitive no-write, never silent replay. Duplicate guard uses sender+channel+destination+sha12 for 24h plus persistent idempotency claim; unknown or missing confirmation stops for the day.

## Source boundaries

- **pack:** SKILL.md, meta/stages.json, meta/steps.manifest.json, meta/STAGE-RULES.md, tools/done_rules.py, tools/check-artifact.py, tools/gen-steps.py, tools/gen-meta.py, guard/lanes.json, guard/stop-signals.json, gates/chain.json, handoff/BOUNDARY.md, handoff/BINDING.md, contracts/eden.json
- **registry:** skill-library/_manifest.json entries.tf-build and tf-build-analyze; ~/.rig/bin/skill-surface build, verify and file
- **studio:** Private local rig-linkedin-studio-luca, checkout observed 177298f7295934bcd1b30b372217b128f33c831c; packaged pinned SHA differs (3bd1d8b68c44df7b826e704b6906855a60b5fd3f), so authorized installer must select and verify one pin and inspect adapters before any runtime import.
- Rahul Jindal 2026 primary source not supplied or verified here; named attribution is blocked until sourced.
- Live landing page, analytics, Eden company/group/DM capabilities, real group rules, SocialFetch corpus and cost not observed in this specification-only slice.
