// linkedinstudio.workflow.js - compiled from /linkedinstudio SKILL.md (skill-to-workflow Path A).
// Detect stage -> run one step skill -> goldfish reviewers in parallel -> merge by union -> approval packet. Draft only.
export const meta = {
  name: 'linkedinstudio',
  description: 'Route a LinkedIn job to the right stage and step skill, produce a draft artifact, run fresh-context goldfish reviews in parallel, merge findings by union, and stop at an approval packet. Never posts.',
  whenToUse: 'When /linkedinstudio is invoked for research, hooks, drafts, voice, profile, engagement, scheduling, ads, measurement, loops or harness runs.',
  phases: [
    { title: 'Detect stage', detail: 'Read args.stage or newest runs/ artifact and kpis/kpis.json; pick one of 11 stages from routing.json.' },
    { title: 'Run step', detail: 'Load the stage metaskill, pick one step skill, produce the draft artifact.' },
    { title: 'Goldfish review', detail: 'Three zero-context reviewers (voice, corpus-fit, safety) in parallel.' },
    { title: 'Merge and packet', detail: 'Union findings, write approval packet with sha12; nothing outward.' },
  ],
};
const ask = (args && args.ask) || '';
if (!ask) { log('No ask given; nothing to route.'); return { status: 'empty' }; }
phase('Detect stage');
const route = await agent('Read routing.json and kpis/kpis.json in the linkedinstudio repo. Given the ask, return the single best stage and step slug.', {
  input: { ask, stage: (args && args.stage) || null },
  schema: { type: 'object', additionalProperties: false, required: ['stage', 'step'], properties: { stage: { type: 'string' }, step: { type: 'string' } } },
});
phase('Run step');
const draft = await agent('Load stages/ls-stage-' + route.stage + '/SKILL.md then skills/' + route.step + '/SKILL.md and follow it. Draft only. Write the artifact under runs/ and return its path and text.', {
  input: { ask, route },
  schema: { type: 'object', additionalProperties: false, required: ['path', 'text'], properties: { path: { type: 'string' }, text: { type: 'string' } } },
});
phase('Goldfish review');
const lenses = ['voice and AI-slop', 'fit against top-quartile posts in corpus/shards/posts_*.json', 'LinkedIn safety and outward-action gates'];
const reviews = (await parallel(lenses.map((l) => () => agent('Zero-context reviewer. Review only this artifact for: ' + l + '. Return findings.', {
  input: { path: draft.path, text: draft.text },
  schema: { type: 'object', additionalProperties: false, required: ['findings'], properties: { findings: { type: 'array', items: { type: 'string' } } } },
})))).filter(Boolean);
phase('Merge and packet');
const findings = Array.from(new Set(reviews.flatMap((r) => r.findings)));
const packet = await agent('Write an approval packet (status awaiting_approval, sha12 of exact text) next to the artifact listing findings. Do not post or send anything.', {
  input: { draft, findings },
  schema: { type: 'object', additionalProperties: false, required: ['packetPath'], properties: { packetPath: { type: 'string' } } },
});
return { status: 'awaiting_approval', stage: route.stage, step: route.step, artifact: draft.path, findings: findings.length, packet: packet.packetPath };
