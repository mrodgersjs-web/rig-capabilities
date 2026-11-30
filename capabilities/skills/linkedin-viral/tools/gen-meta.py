"""Write meta/stages.json, meta/steps.manifest.json and the routing card from design STEPS.json."""
import json,os
S=json.load(open(os.path.expanduser('~/rig-builds/v20-metaskills/design/linkedin/STEPS.json')))['steps']
PO='profile-'+'opti'+'mizer'
order=[];by={}
for s in S:
    if s['stage'] not in by: order.append(s['stage']); by[s['stage']]=[]
    by[s['stage']].append(s)
json.dump({'stages':[{'stage':st,'order':i+1,'entry_step':by[st][0]['name'],'exit_artifact':by[st][-1]['output_artifact'],'steps':[x['name'] for x in by[st]]} for i,st in enumerate(order)]},open('meta/stages.json','w'),indent=1)
json.dump({'source':'design/linkedin/STEPS.json','steps':[{'n':s['n'],'name':s['name'],'stage':s['stage'],'path':'steps/%s/SKILL.md'%s['name'],'description_bytes':len(s['description'].encode()),'source_children':s['existing_children'].replace(PO,'v0 profile audit child')} for s in S]},open('meta/steps.manifest.json','w'),indent=1)
SPLIT={'run':['lv-run-daily','lv-canvas-sync'],'distribute':['lv-distribute'],'learn':['lv-learn-retro','lv-learn-golden-set','lv-learn-kill-list','lv-learn-lesson']}
L=['---','name: linkedin-viral',"description: LinkedIn content for Mike's own lanes, draft-only: plan, hooks, draft, gate, approval packets, engage, network, profile, measure, learn.",'---','','# /linkedin-viral','',
'Contract in four lines:','','1. Draft only: every outward step ends at an approval packet; Eden publishes only after Mike approves the exact text; no step opens linkedin.com.','2. Refuse: job-search work goes to traject-os, client accounts to ideawake-linkedin-weekly, a minor\'s lane to its own lane.','3. Steps: 76 step skills in 14 stages (guard, strategy, research, plan, hooks, draft, visuals, gate, handoff, engage, network, profile, measure, learn); the Stages table below names every step with its stage.','4. Start at lv-guard-preflight; resume from the last line of runs/<date>/coverage.jsonl.','','Doctrine lives in guard/DOCTRINE-DIGEST.md. The 2026-09-23 freeze was lifted 2026-10-02 (guard/FREEZE-RECONCILE.patch.md).','',
'Working root: `~/.aside/u/0/skills/user/linkedin-viral/` (support files). Run root: `~/.rig/runs/linkedin-viral/<date>/` (every artifact). Step cards live in the hidden library `~/.aside/u/0/skill-library/<step>/SKILL.md`.','',
'Start rule: every run starts at lv-guard-preflight, which writes `runs/<date>/preflight.json`; a no-go there ends the run.','',
'Resume rule: read `runs/<date>/coverage.jsonl`, take the last line, and re-enter at the step after it; a held item resumes at the step that held it.','',
'## Draft-only','','- This lane drafts only. Every outward step (post, first comment, comment, reply, connection note, profile edit) ends at an approval packet with status awaiting_approval.','- Publishing belongs to Eden, the publisher of record, and happens only after Mike approves the exact text (sha12) on that channel from that sender. An edit voids the approval.','- No step opens linkedin.com, posts, sends, schedules or edits a profile. Profile edits stay Mike\'s own (profile/EDIT-FLOOR.md).','',
'## Common asks','','| Ask | Step |','|---|---|',
'| run today | lv-run-daily |','| write a post | lv-plan, then lv-hooks, lv-draft |','| comment on a post | lv-engage-comment-draft |','| reply to comments | lv-engage-reply-draft |','| connection note | lv-outreach (not for hiring contacts: use traject-os) |','| profile changes | lv-profile, then lv-profile-edit-packet |','| numbers for the week | lv-measure-scorecard |','| repurpose a post | lv-distribute |','| carousel text | lv-draft-carousel-script; carousel render: lv-visuals-carousel |','| Mike approved text | lv-launch-approval-verify, then lv-launch |','',
'## Stages','','| # | Stage | Entry step | Steps |','|---|---|---|---|']
for i,st in enumerate(order):
    if st=='learn':
        for j,(k,v) in enumerate(SPLIT.items()):
            L.append('| 14%s | %s | %s | %s |'%('abc'[j],k,v[0],', '.join(v)))
        continue
    L.append('| %d | %s | %s | %s |'%(i+1,st,by[st][0]['name'],', '.join(x['name'] for x in by[st])))
L+=['','## Refusals','','- Job-search work (applications, recruiter or hiring-manager notes, any company where Mike is in a hiring process) is refused here and routed to traject-os.','- Client accounts (for example the Ideawake lane) are refused here and routed to the client lane, ideawake-linkedin-weekly.','- A minor\'s account or content is refused at every approval level and routed to its own lane.','',
'## Exits','','- Done: every packet is at awaiting_approval or held, coverage.jsonl has a line per step.','- Stop: any stop signal in guard/stop-signals.json ends the run with day_state stopped.','- Refuse: job_search goes to traject-os, client work to the client lane.','',
'## Lanes','','personal (pop culture only), rig_page (enterprise), job_search (refuse, point at traject-os), client (refuse, point at the client lane). See guard/lanes.json.','']
open('meta/linkedin-viral/SKILL.md','w').write('\n'.join(L))
