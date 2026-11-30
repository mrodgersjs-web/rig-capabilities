"""Same-day guard against Eden, read only.
Usage: python3 tools/same-day-check.py <drafts/<id> dir> <out json> [--now-ms N] [--eden-rpc PATH]
Reads Eden's own rows with eden_list_scheduled_posts (one call per status: scheduled, publishing, posted; limit 100, mode full).
Only list tools are called (eden_list_scheduled_posts, eden_list_schedules); nothing is scheduled, edited or cancelled.
A LinkedIn row inside +/- window_hours of now whose first line equals the draft hook (case and space folded), or which
shares a headline entity, makes the result duplicate. A full workspace page (100 rows) is re-read per schedule (eden_list_schedules). Any failed, unfiltered or still-full read makes the result DEFERRED,
never clear. Exit 0 clear, 1 duplicate, 3 deferred."""
import hashlib, json, os, re, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
a = sys.argv[1:]; d, out = a[0], a[1]
now = int(a[a.index('--now-ms') + 1]) if '--now-ms' in a else int(time.time() * 1000)
rpc = a[a.index('--eden-rpc') + 1] if '--eden-rpc' in a else os.path.expanduser('~/.rig/bin/eden-rpc')
cfg = json.load(open(os.path.join(ROOT, 'gates/same-day-guard.json'))); win = cfg['window_hours'] * 3600 * 1000
dr = json.load(open(os.path.join(d, 'draft.json'))); text = dr['text']
fold = lambda s: re.sub(r'\s+', ' ', s.strip().strip('"').lower())
hook = fold(text.split('\n')[0])
STOP = {'The', 'A', 'An', 'I', 'No', 'Just', 'What', 'That', 'Most', 'They', 'It', 'This', 'We'}
ents = lambda s: {m for m in re.findall(r"\b[A-Z][a-z]+(?:\s+(?:the|of|to|[A-Z][a-z]+))*(?:\s+[A-Z][a-z]+)?", s) if m not in STOP}
mine = ents(text.split('\n\n')[0] + ' ' + text.split('\n')[0])
rec = {'draft_id': dr['draft_id'], 'sha12': dr.get('sha12'), 'hook': hook, 'entities': sorted(mine), 'window_hours': cfg['window_hours'],
       'now_ms': now, 'source': 'eden_list_scheduled_posts (read only)', 'emitted_by': 'tools/same-day-check.py', 'reads': [], 'rows_checked': 0, 'matches': []}
deferred = []
def read(args):
    p = subprocess.run([rpc, args[0], json.dumps(args[1])], capture_output=True, text=True, timeout=150)
    r = json.loads(p.stdout)
    if p.returncode or not r.get('ok'): raise ValueError('eden read not ok: rc=%s keys=%s' % (p.returncode, list(r)[:5]))
    return r
rows = []; raw = []
for st in ('scheduled', 'publishing', 'posted'):
    try:
        r = read(('eden_list_scheduled_posts', {'status': st, 'limit': 100, 'mode': 'full'}))
        if not isinstance(r.get('posts'), list): raise ValueError('no posts list')
        raw.append({'call': [st, 'workspace'], 'reply': r}); got = r['posts']; how = 'workspace'
        if len(got) >= 100:
            # The workspace page is full (rows are not time ordered), so re-read per schedule; each page must come back under the limit.
            sch = read(('eden_list_schedules', {})).get('schedules') or []
            if not sch: raise ValueError('page at limit 100 and no schedules to page by')
            got = []; how = 'per schedule (%d)' % len(sch)
            for x in sch:
                rr = read(('eden_list_scheduled_posts', {'status': st, 'scheduleId': x['id'], 'limit': 100, 'mode': 'full'})); raw.append({'call': [st, x['id']], 'reply': rr})
                if len(rr.get('posts') or []) >= 100: deferred.append('%s: schedule %s page at limit 100, may be incomplete' % (st, x['id'][:8]))
                got += rr.get('posts') or []
    except Exception as e:
        deferred.append('%s: %s' % (st, str(e)[:160])); rec['reads'].append({'status': st, 'ok': False}); continue
    bad = [x.get('status') for x in got if x.get('status') != st]
    if bad: deferred.append('%s: filter not applied (%d rows of other status)' % (st, len(bad))); rec['reads'].append({'status': st, 'ok': False}); continue
    rec['reads'].append({'status': st, 'ok': True, 'rows': len(got), 'read': how}); rows += got
seen = set()
for x in rows:
    if x['id'] in seen: continue
    seen.add(x['id'])
    if not any(t.get('platform') == 'linkedin' for t in x.get('targets') or []): continue
    when = int(x.get('postedAt') or x.get('scheduledFor') or 0)
    if abs(when - now) > win: continue
    rec['rows_checked'] += 1
    body = (x.get('content') or {}).get('text') or ''
    why = []
    if fold(body.split('\n')[0]) == hook: why.append('same hook line')
    sh = sorted(mine & ents(body.split('\n\n')[0]))
    if sh: why.append('shared entities %s' % sh)
    if why: rec['matches'].append({'row_id': x['id'], 'status': x['status'], 'when_ms': when, 'why': why})
if deferred: rec['result'] = 'DEFERRED'; rec['deferred_reasons'] = deferred; rec['status'] = 'held'
elif rec['matches']: rec['result'] = 'duplicate'; rec['status'] = 'held'
else: rec['result'] = 'clear'; rec['status'] = 'draft'
# Keep the raw Eden replies beside the record; the done test re-hashes them and re-derives rows_checked and matches.
rp = out[:-5] + '.raw.json' if out.endswith('.json') else out + '.raw.json'
json.dump({'rows': rows, 'calls': [c['call'] for c in raw]}, open(rp, 'w'))
rec['raw_file'] = os.path.basename(rp); rec['raw_sha256'] = hashlib.sha256(open(rp, 'rb').read()).hexdigest()
rec['tool_sha256'] = hashlib.sha256(open(os.path.abspath(__file__), 'rb').read()).hexdigest()
json.dump(rec, open(out, 'w'), indent=1)
print('same-day %s rows_checked=%d matches=%d reads=%s' % (rec['result'], rec['rows_checked'], len(rec['matches']), [(x['status'], x['ok'], x.get('rows')) for x in rec['reads']]))
sys.exit({'clear': 0, 'duplicate': 1}.get(rec['result'], 3))
