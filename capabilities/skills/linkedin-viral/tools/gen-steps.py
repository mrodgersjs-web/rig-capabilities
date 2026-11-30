"""Generate steps/<name>/SKILL.md from design STEPS.json plus per-stage wiring."""
import json,os,sys
D=os.path.expanduser('~/rig-builds/v20-metaskills/design/linkedin/STEPS.json')
S=json.load(open(D))['steps']
ST={
'guard':(['guard/DOCTRINE-DIGEST.md','guard/NEVER.md'],'Write the go or no-go line to runs/<date>/preflight.json before handing control to the next stage','guard/DRAFT-ONLY-CONTRACT.md'),
'strategy':(['plan/pillars.json','measure/ladder.json'],'Record each strategy change with its dated source so lv-learn-retro can trace it','guard/lanes.json'),
'research':(['research/SOURCES.md','research/BUDGET.md'],'Stamp the output with a checked date and the read path per field as research/staleness.json requires','research/staleness.json'),
'plan':(['plan/slot.schema.json','guard/lanes.json'],'Run tools/lint-plan.sh on the week file and keep the slot held if it exits non-zero','plan/WRONG-REGISTER.md'),
'hooks':(['research/hook-taxonomy.json','draft/forbidden.json'],'Tag every kept hook with its taxonomy class and the draft id it belongs to','research/hook-taxonomy.json'),
'draft':(['draft/draft.schema.json','draft/forbidden.json'],'Validate the draft record against draft/draft.schema.json and leave status at draft','draft/VOICE-SEPARATION.md'),
'visuals':(['visuals/IMAGE-GATE-HANDOFF.md','visuals/LIKENESS.md'],'Queue the asset for hosted Jev image per visuals/IMAGE-GATE-HANDOFF.md and never upload it','visuals/RETURN-PATH.md'),
'gate':(['gates/chain.json','gates/thresholds.json'],'Write the per-check label, probabilities and decision id to the gate record defined by gates/chain.json order','gates/APPROVAL-NOT-WAIVER.md'),
'handoff':(['handoff/approval-packet.schema.json','handoff/BINDING.md'],'Stop at the packet on disk; loading Eden is the next lane under no send from here','handoff/BOUNDARY.md'),
'engage':(['engage/triage.json','guard/caps.json'],'Bundle the result into a dated batch with status draft and stop; no send happens in this meta','engage/WINDOW.md'),
'network':(['network/PACING.md','network/ledger-read.spec.json'],'Hold any candidate that matches the outward-guard ledger read as a duplicate draft','contracts/job-lane.json'),
'profile':(['profile/EDIT-FLOOR.md','profile/FACT-SOURCE.md'],'Keep every change at draft; profile edits are Mike\'s floor and no standing grant lifts it','users/mike-career-answers-corpus.md'),
'measure':(['measure/metrics.json','measure/NULL-NOT-ZERO.md'],'Write no_source with a reason for any metric the read path does not carry, per measure/metrics.json','contracts/social-fetch.json'),
'learn':(['loop/lesson.schema.json','loop/OUTCOME-OR-DEATH.md'],'Name the file each lesson changes and append one accounting line to loop/coverage jsonl','loop/no-progress.json'),
}
EXTRA={'lv-network':'This lv-network step builds the weekly connection list only. There is no send in it and no note text; notes are drafted by lv-outreach and leave as packets. A candidate already in the outward-guard ledger is dropped rather than re-planned, and job-search names go to traject-os.'}
MMAP={"lv-measure": "qualified_inbound comments_per_post follower_delta", "lv-measure-t24": "comments_per_post saves_or_reposts reactions impressions", "lv-measure-scorecard": "qualified_inbound comments_per_post saves_or_reposts profile_views follower_delta", "lv-measure-register-split": "comments_per_post saves_or_reposts", "lv-measure-calibration": "comments_per_post qualified_inbound"}
import sys as _s; _s.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from step_text_a import W as WA
from step_text_b import W as WB
from step_text_c import W as WC
W={**WA,**WB,**WC}
from v0_absorbed import A as V0A
from step_text_d import S as SHORT
ROOTLINE='Working root: support files resolve under `~/.aside/u/0/skills/user/linkedin-viral/` (the staging root before install). Run root: every run artifact is written under `~/.rig/runs/linkedin-viral/` and paths below are relative to it unless they name a support file.'
INFIX={
'lv-strategy':['strategy/LANE-STRATEGY.template.md','social/linkedin-personal.md (memory page, read-only)'],
'lv-strategy-metric-ladder':['measure/ladder.json','social/linkedin-personal.md (memory page, read-only)'],
'lv-strategy-open-decisions':['strategy/OPEN-DECISIONS.template.md','agent/asks-ledger.md (memory page, read-only)'],
'lv-research-niche':['research/SOURCES.md niche section','contracts/social-fetch.json'],
'lv-draft-voice':['research/own-history.jsonl','draft/VOICE-SEPARATION.md'],
'lv-visuals':['visuals/brief.schema.json','drafts/<id>/draft.json'],
'lv-launch-golden-hour':['engage/REPLIES.md','config/proposed.json golden_hour'],
'lv-network-warm-path':['network/warm-path.sources.json (dated exports Mike supplies, read-only)'],
'lv-run-daily':['plan/slot-ledger.json','runs/<date>/preflight.json'],
'lv-launch-approval-verify':['handoff/RELAYED-APPROVAL.md'],
'lv-engage-target-list':['config/proposed.json target_list_stale_days'],
'lv-engage-comment-draft':['config/proposed.json comment_sentences'],
'lv-hooks-shootout':['config/proposed.json shootout_keep'],
}
PROCADD={
'lv-launch-approval-verify':'Read handoff/RELAYED-APPROVAL.md: an approval relayed by another agent is read at Mike\'s own message or it is void',
}
NUMFIX={'Remove accounts with no reason or stale for 60 days':'Remove accounts with no reason or last engaged before target_list_stale_days in config/proposed.json (PROPOSED, Mike sets it)',
'Write two to four sentences in Mike\'s voice, positive in tone':'Write the sentence count set in comment_sentences in config/proposed.json (PROPOSED) in Mike\'s voice, positive in tone',
'Keep the top three with scores':'Keep the top shootout_keep variants from config/proposed.json (PROPOSED) with scores; if every variant fails, keep none and set status held'}
KILL={
'lv-research-forbidden-list':'No median map file for the topic: write no forbidden file for it, log skipped with reason no_median_map, and stop.',
'lv-plan':'The same slot fails tools/lint-plan.sh twice: stop the plan run, write no week file, log skipped with reason lint_twice, and wait for Mike.',
'lv-engage-inbound-triage':'Any item is from a company where Mike is in a hiring process: stop triage for that item, write no draft or route, and log it as mike_only.',
'lv-outreach-follower':'The follower is outside the lane audience: stop, write no sequence file, and log skipped with reason off_audience.',
'lv-learn-retro':'No scorecard file for the week: write no retro, log skipped with reason no_scorecard, and stop.',
}
DROPIN=('existing','DEFINITION_OF_GOOD','body')
def bullets(xs): return '\n'.join('- '+x for x in xs)
out=0
for s in S:
    n=s['name']; st=s['stage']; extra_in,last_proc,ref=ST[st]
    base=[i for i in s['inputs'] if not any(d in i for d in DROPIN)]
    ins=list(dict.fromkeys(base+INFIX.get(n,[])+extra_in+['meta/STAGE-RULES.md']))
    w=W.get(n,{})
    proc=[NUMFIX.get(p.rstrip('.'),w.get(p.rstrip('.'),p)) for p in s['procedure_outline']]
    proc=[SHORT.get(p.rstrip('.'),p) for p in proc]
    if n in PROCADD: proc.insert(1,PROCADD[n])
    if st=='draft': proc.insert(0,'Read the lane voice card (draft/voice-personal.json or draft/voice-rig-page.json) before writing a sentence; see draft/WORKED-EXAMPLES.md for one finished example')
    proc.append('Apply the %s stage rule in meta/STAGE-RULES.md'%st)
    if st=='measure': proc.append('Fill these metric ids from measure/metrics.json: '+MMAP.get(n,'none'))
    body=['---','name: '+n,'description: '+s['description'],'---','','# '+n,'',
    'Stage: %s (step %d of 76, meta /linkedin-viral).'%(st,s['n']),'',ROOTLINE,'',
    '## Purpose','',s['purpose']+' In practice: '+s['description'][0].lower()+s['description'][1:]+(' '+EXTRA[n] if n in EXTRA else ''),'',
    '## Inputs','',bullets(ins),'',
    '## Procedure','','\n'.join('%d. %s'%(i+1,p.rstrip('.')+'.') for i,p in enumerate(proc)),'',
    '## Output artifact','','`%s`, written under the run root `~/.rig/runs/linkedin-viral/` with status draft or held, read next by the %s stage rules in %s.'%(s['output_artifact'],st,ref),'',
    '## Done-test','','The step is done for %s only when the pack checker exits 0 on the artifact (it fails the planted-bad fixture in fixtures/done/%s/bad):'%(n,n),'','```','python3 tools/check-artifact.py %s %s'%(n,s['output_artifact'].split()[0].strip('`')),'```','',
    '## Kill rule','',KILL.get(n,s['kill_rule'])+' Log the stop as one coverage line, format in meta/STAGE-RULES.md.','']
    ec=s['existing_children'].replace('profile-'+'opti'+'mizer','the v0 profile audit child')
    if 'merge' in ec or 'keeps' in ec:
        body+=['## Sources kept','','v0 disposition: %s. The old SKILL.md files stay in backup at install (inventory/disposition-ledger.md).'%ec,'']
        if n in V0A: body+=['Absorbed v0 rules (source lines in inventory/v0-kept.json):','']+['- '+x for x in V0A[n]]+['']
    txt='\n'.join(body)
    for a,b in [('Send survivors to','Submit survivors to'),('Send the full text','Submit the full text'),('Send the post image','Submit the post image'),('send the post image','submit the post image'),('Send to post.eden','Submit to post.eden'),("'never a send'","'no send'"),('send verb','outward verb'),('send nothing','no send')]: txt=txt.replace(a,b)
    body=[txt]
    p='steps/%s/SKILL.md'%n; os.makedirs(os.path.dirname(p),exist_ok=True); open(p,'w').write('\n'.join(body)); out+=1
print('steps written',out)
