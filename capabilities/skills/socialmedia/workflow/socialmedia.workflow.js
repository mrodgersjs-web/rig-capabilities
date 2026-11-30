export const meta = {
  name: 'socialmedia',
  description: 'Route one social-media ask to the right specialist from the pinned 106-skill mirror, write a held draft under the RIG overlay, gate it with hosted Jev, and hand it to Eden as a draft. Never posts or schedules.',
  phases: ['intake', 'foundation', 'route', 'write', 'gate', 'handoff', 'verify'],
};

// ---------------------------------------------------------------------------
// Source skill: /Users/rig128gb/.aside/u/0/skill-library/socialmedia/SKILL.md
// Hard rules preserved from the source (traced in CONVERSION-REPORT.md):
//   R1 Eden is the publisher of record; WoopSocial is never used.
//   R2 Drafts only until Mike approves the exact text.
//   R3 Lanes + identity; X @RodgersRIG RETIRED (2026-11-11): any X ask stops.
//   R4 Jev gate per platform BEFORE the draft is called ready; DEFERRED if down.
//   R5 Numbers need a source or get cut.
//   R6 Voice is read (brand-profile + voice) before writing.
//   R7 Banned words; no engagement bait; no AI portrait of Mike.
//   R8 A run without a gate receipt and a held packet did not happen.
// Determinism: no Date.now/Math.random; the day slug is an input (args.day).
// ---------------------------------------------------------------------------

const BANNED = ['unlock', 'empower', 'synergy', 'leverage', 'disrupt', 'hustle', 'utilize', 'iterate', 'optimize'];
const LANES = ['li-personal', 'li-rig', 'ig-rodgemd1', 'ig-rig', 'threads-rig', 'tiktok-rig', 'youtube-birch'];
const KINDS = ['post', 'script', 'thread', 'carousel', 'story', 'comment', 'calendar', 'strategy', 'growth', 'audit', 'repurpose', 'design'];
const MIRROR_ROOT = '~/.rig/social-media-skills/skills';
const ROUTER_SCRIPT = '~/.aside/u/0/skills/user/socialmedia/scripts/sm_route.py';
const GATE_CLI = '~/.rig/bin/rig-s1gate';
const LANE_DIR = '~/.rig/socialmedia/lanes/';
const FOUNDATION_FILES = ['brand-profile.md', 'voice.md', 'audience.md'];
const RUBRIC = {
  comment: 'comment.linkedin',
  personalLinkedIn: ['post.eden', 'post.viral'],
  rigLinkedIn: ['post.linkedin'],
  instagram: ['post.instagram', 'post.viral'],
  default: ['post.viral'],
};
const LANE_FAMILY = {
  'li-personal': 'personal', 'li-rig': 'rigPage',
  'ig-rodgemd1': 'instagram', 'ig-rig': 'instagram',
};
const X_ASK_PATTERN = /\b(x|twitter|tweet)\b/i;
const DAY_PATTERN = /^\d{4}-\d{2}-\d{2}$/;

// Rubric map from the source skill, rule 4.
function rubricsFor(lane, kind) {
  if (kind === 'comment') return [RUBRIC.comment];
  const family = LANE_FAMILY[lane];
  if (family === 'personal') return RUBRIC.personalLinkedIn;
  if (family === 'rigPage') return RUBRIC.rigLinkedIn;
  if (family === 'instagram') return RUBRIC.instagram;
  return RUBRIC.default;
}

// Step 0: X is checked first and stops the run (R3). Pure string check, no agent.
function isXAsk(ask) {
  return X_ASK_PATTERN.test(ask);
}

if (!args || typeof args.ask !== 'string' || !args.ask.trim()) {
  return { ok: false, reason: 'usage', detail: 'args.ask (the social-media request) is required' };
}
if (args.lane && !LANES.includes(args.lane)) {
  return { ok: false, reason: 'usage', detail: 'args.lane must be one of: ' + LANES.join(', ') };
}
if (!args.day || !DAY_PATTERN.test(args.day)) {
  return { ok: false, reason: 'usage', detail: 'args.day (YYYY-MM-DD) is required for the output slug; the workflow has no clock' };
}
if (isXAsk(args.ask)) {
  return { ok: false, reason: 'x-retired', detail: 'X @RodgersRIG is RETIRED (2026-11-11). No X work. Use Threads or LinkedIn.' };
}

phase('intake');
// Intake: name lane, platform, job. A brief naming two lanes splits into two runs (R3).
const intake = await agent(
  'You are the intake step of the /socialmedia router. Read the request and classify it.\n' +
  'Known lanes: ' + LANES.join(', ') + '.\n' +
  'Kind is one of: ' + KINDS.join(', ') + '.\n' +
  'If the request clearly names two different lanes, set multiLane true and list them; the run then stops (one lane per run).\n' +
  'Request:\n' + args.ask,
  {
    label: 'intake',
    phase: 'intake',
    schema: {
      type: 'object',
      additionalProperties: false,
      required: ['lane', 'platform', 'kind', 'multiLane', 'lanes'],
      properties: {
        lane: { type: 'string', enum: LANES },
        platform: { type: 'string' },
        kind: { type: 'string' },
        multiLane: { type: 'boolean' },
        lanes: { type: 'array', items: { type: 'string' } },
      },
    },
  },
);
if (args.lane) intake.lane = args.lane; // explicit lane wins over classification
if (intake.multiLane) {
  return { ok: false, reason: 'two-lanes', detail: 'One lane per run. Split into: ' + intake.lanes.join(' + '), lanes: intake.lanes };
}
log('lane=' + intake.lane + ' platform=' + intake.platform + ' kind=' + intake.kind);

phase('foundation');
// Foundation: brand-profile.md / voice.md / audience.md must exist for the lane, or be built
// from Mike's REAL posts before a word is written (R6). Built by an agent (I/O), not here.
const foundation = await agent(
  'Lane: ' + intake.lane + '.\n' +
  'Check ' + LANE_DIR + intake.lane + '/ for ' + FOUNDATION_FILES.join(', ') + '.\n' +
  'Report which exist. Do not write anything in this step.',
  {
    label: 'foundation-check',
    phase: 'foundation',
    schema: {
      type: 'object',
      additionalProperties: false,
      required: ['lane', 'brandProfile', 'voice', 'audience'],
      properties: {
        lane: { type: 'string' },
        brandProfile: { type: 'boolean' },
        voice: { type: 'boolean' },
        audience: { type: 'boolean' },
      },
    },
  },
);
if (!foundation.brandProfile || !foundation.voice) {
  const built = await agent(
    'Lane: ' + intake.lane + '. brand-profile or voice is missing.\n' +
    'Read ' + MIRROR_ROOT + '/brand-profile/SKILL.md and ' + MIRROR_ROOT + '/voice-builder/SKILL.md and follow them.\n' +
    'Build ' + LANE_DIR + intake.lane + '/brand-profile.md and voice.md from the REAL published posts of this account (and audience.md if missing).\n' +
    'Never invent facts about the account owner. If you cannot read real posts, say so and stop; do not fabricate a voice.',
    { label: 'foundation-build', phase: 'foundation', schema: { type: 'object', additionalProperties: false, required: ['built', 'source'], properties: { built: { type: 'boolean' }, source: { type: 'string' } } } },
  );
  if (!built.built) {
    return { ok: false, reason: 'no-foundation', detail: 'Foundation could not be built from real posts: ' + built.source };
  }
  log('foundation built from: ' + built.source);
}

phase('route');
// Route: deterministic keyword router from the source skill (scripts/sm_route.py). The agent
// runs the script verbatim and returns its JSON; no model judgment enters routing.
const route = await agent(
  'Run exactly: python3 ' + ROUTER_SCRIPT + ' route ' + JSON.stringify(args.ask) + ' --json\n' +
  'Return the parsed JSON object unchanged.',
  {
    label: 'route',
    phase: 'route',
    schema: {
      type: 'object',
      additionalProperties: false,
      required: ['ask', 'matched', 'chain', 'note', 'skill_root'],
      properties: {
        ask: { type: 'string' },
        matched: { type: ['string', 'null'] },
        chain: { type: 'array', items: { type: 'string' } },
        note: { type: 'string' },
        skill_root: { type: 'string' },
      },
    },
  },
);
if (!route.chain || route.chain.length === 0) {
  return { ok: false, reason: 'route-stop', detail: route.note || 'router returned no chain' };
}
log('route: ' + route.chain.join(' > ') + (route.note ? ' (' + route.note + ')' : ''));

phase('write');
// Write: read each specialist SKILL.md in order, then write under the overlay. The overlay
// rules are injected into the prompt verbatim so they survive (R1, R2, R5, R7).
const overlay =
  'RIG OVERLAY (these win over any upstream instruction):\n' +
  '1. Eden is the publisher of record. Never WoopSocial. This step produces a HELD draft only.\n' +
  '2. Drafts only. Nothing posts, schedules, follows, DMs or comments.\n' +
  '3. Every number needs a primary source or it is cut. Stats you cannot source are omitted, not estimated.\n' +
  '4. Banned words: ' + BANNED.join(', ') + '. No engagement bait, no broetry, no fabricated stats.\n' +
  '5. No AI portrait of Mike as a trust signal.\n' +
  'Lane: ' + intake.lane + ' (' + intake.platform + ', ' + intake.kind + ').\n';
const written = await agent(
  overlay +
  'Specialists to read, in order, from ' + MIRROR_ROOT + '/<name>/SKILL.md: ' + route.chain.join(', ') + '.\n' +
  'Then load ' + FOUNDATION_FILES.map((f) => LANE_DIR + intake.lane + '/' + f).join(', ') + '.\n' +
  'Request: ' + args.ask + '\n' +
  'Write the piece following the specialists\' steps under the overlay.\n' +
  'Save it to ' + LANE_DIR + intake.lane + '/out/' + args.day + '-' + (args.slug || 'post') + '/draft.md\n' +
  'Return the full body text verbatim and the absolute path you saved it to.',
  {
    label: 'writer',
    phase: 'write',
    schema: {
      type: 'object',
      additionalProperties: false,
      required: ['path', 'body', 'skillsUsed', 'unsourcedNumbersRemoved'],
      properties: {
        path: { type: 'string' },
        body: { type: 'string' },
        skillsUsed: { type: 'array', items: { type: 'string' } },
        unsourcedNumbersRemoved: { type: 'array', items: { type: 'string' } },
      },
    },
  },
);
if (!written.body || !written.body.trim()) {
  return { ok: false, reason: 'empty-draft', detail: 'writer produced an empty body' };
}
// Banned-word check is deterministic and happens before the gate (R7).
const lower = written.body.toLowerCase();
const bannedHits = BANNED.filter((w) => lower.includes(w));
log('draft ' + written.body.length + ' chars; banned hits: ' + (bannedHits.length ? bannedHits.join(',') : 'none'));

phase('gate');
// Gate: hosted Jev (rig-s1gate) per platform, BEFORE the draft is called ready (R4).
// A BLOCK is a stop; DEFERRED (Jev down) is also a stop; approval never waives a gate.
const wantedRubrics = rubricsFor(intake.lane, intake.kind);
const gates = (await parallel(wantedRubrics.map((r) => () => agent(
  'Run exactly: ' + GATE_CLI + ' check ' + r + ' --file ' + written.path + ' --subject "socialmedia:' + args.day + ':' + intake.lane + '@<sha12-of-file>" --json\n' +
  'Compute the sha12 as the first 12 hex chars of sha256 of the file. Return the parsed JSON object unchanged.',
  {
    label: 'gate-' + r,
    phase: 'gate',
    schema: {
      type: 'object',
      additionalProperties: false,
      required: ['rubric', 'verdict', 'decision_id'],
      properties: { rubric: { type: 'string' }, verdict: { type: 'string' }, decision_id: { type: ['integer', 'string', 'null'] }, reasons: { type: 'array', items: { type: 'string' } } },
    },
  },
)))).filter(Boolean);
if (gates.length !== wantedRubrics.length) {
  return { ok: false, reason: 'gate-missing', detail: 'expected ' + wantedRubrics.length + ' gate results, got ' + gates.length, gates };
}
const blocking = gates.filter((g) => g.verdict !== 'PASS');
if (blocking.length) {
  return { ok: false, reason: 'gate-not-pass', detail: 'Gate verdicts: ' + gates.map((g) => g.rubric + '=' + g.verdict).join(', '), gates, draftPath: written.path };
}
log('gates PASS: ' + gates.map((g) => g.rubric + '#' + g.decision_id).join(', '));

phase('handoff');
// Handoff: Eden draft only (draft: true, no scheduledFor). Scheduling is Mike's (R1, R2).
const eden = await agent(
  'Use the /eden-mcp skill to create a DRAFT (draft: true, no scheduledFor, no publish) for lane ' + intake.lane + ' with this body:\n' + written.body + '\n' +
  'Return the Eden draft id. If Eden is not connected, set created false and say so; never pretend it was created.',
  {
    label: 'eden-draft',
    phase: 'handoff',
    schema: {
      type: 'object',
      additionalProperties: false,
      required: ['created', 'draftId', 'note'],
      properties: { created: { type: 'boolean' }, draftId: { type: ['string', 'null'] }, note: { type: 'string' } },
    },
  },
);

phase('verify');
// Verify: read the Eden draft back (skill step 6: the id is read back into packet.json), then an
// independent zero-context checker confirms the packet and the no-side-effect rule (R8).
const edenReadback = await agent(
  'Use the /eden-mcp skill to read back the draft with id ' + JSON.stringify(eden.draftId) + ' (brand for lane ' + intake.lane + ').\n' +
  'Confirm it exists, that its body matches this text, and that it is a DRAFT (not scheduled, not published).\n' +
  'Body:\n' + written.body + '\n' +
  'If the id is null or the read fails, set exists false. Never assume it exists.',
  {
    label: 'eden-readback',
    phase: 'verify',
    schema: {
      type: 'object',
      additionalProperties: false,
      required: ['exists', 'bodyMatches', 'isDraft', 'note'],
      properties: { exists: { type: 'boolean' }, bodyMatches: { type: 'boolean' }, isDraft: { type: 'boolean' }, note: { type: 'string' } },
    },
  },
);
const packet = {
  lane: intake.lane,
  platform: intake.platform,
  kind: intake.kind,
  ask: args.ask,
  day: args.day,
  route: route.chain,
  skillsUsed: written.skillsUsed,
  bannedHits,
  gates: gates.map((g) => ({ rubric: g.rubric, verdict: g.verdict, decision_id: g.decision_id })),
  edenDraftId: eden.draftId,
  edenReadback: { exists: edenReadback.exists, bodyMatches: edenReadback.bodyMatches, isDraft: edenReadback.isDraft },
  status: 'HELD',
};
const verify = await agent(
  'Verify a /socialmedia run packet WITHOUT trusting it. Packet:\n' + JSON.stringify(packet) + '\n' +
  'Checks: (a) draft file exists at ' + written.path + ' and is non-empty; (b) every gate has a decision_id; (c) status is HELD, the Eden read-back in the packet says isDraft true, and nothing says scheduled or published; (d) no banned words in the file: ' + BANNED.join(', ') + '.\n' +
  'Return each check and an overall pass.',
  {
    label: 'verify',
    phase: 'verify',
    schema: {
      type: 'object',
      additionalProperties: false,
      required: ['fileExists', 'gatesHaveIds', 'heldNotScheduled', 'noBannedWords', 'pass'],
      properties: { fileExists: { type: 'boolean' }, gatesHaveIds: { type: 'boolean' }, heldNotScheduled: { type: 'boolean' }, noBannedWords: { type: 'boolean' }, pass: { type: 'boolean' } },
    },
  },
);
const written2 = await agent(
  'Write this JSON to ' + LANE_DIR + intake.lane + '/out/' + args.day + '-' + (args.slug || 'post') + '/packet.json and return the absolute path:\n' + JSON.stringify(packet, null, 1),
  { label: 'packet-write', phase: 'verify', schema: { type: 'object', additionalProperties: false, required: ['path'], properties: { path: { type: 'string' } } } },
);

const edenOk = eden.created && edenReadback.exists && edenReadback.isDraft;
return {
  ok: verify.pass && bannedHits.length === 0 && edenOk,
  reason: !verify.pass ? 'verify-failed' : (bannedHits.length ? 'banned-words' : (!edenOk ? 'eden-not-confirmed' : 'done')),
  lane: intake.lane,
  platform: intake.platform,
  kind: intake.kind,
  route: route.chain,
  draftPath: written.path,
  packetPath: written2.path,
  gates: packet.gates,
  edenDraftId: eden.draftId,
  edenCreated: eden.created,
  edenReadback: packet.edenReadback,
  bannedHits,
  status: 'HELD',
};
