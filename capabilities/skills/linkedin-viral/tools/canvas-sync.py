"""Seed and read back the lane board. Usage:
  python3 tools/canvas-sync.py --store file [--out <dir>]   (default; writes a file store, no network)
  python3 tools/canvas-sync.py --store live                 (held for Mike: refuses unless LV_LIVE_BOARD_OK=1)
Every node has a stable id (lv-col-<n> or lv-card-<slug>); seeding twice yields the same store (idempotent).
Read-back asserts every expected id, title and data key; exit 0 only if all match."""
import json, os, re, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
J = lambda p: json.load(open(os.path.join(R, p)))
COLS = [('Guard',0),('Strategy',460),('Research',920),('Plan',1380),('Hooks+Draft',1840),('Visuals',2300),('Gate',2760),('Awaiting Mike',3220),('Handoff to Eden',3680),('Engage+Network',4140),('Profile',4600),('Measure',5060),('Learn',5520)]
X = {'Lane objective and banner':0,'The draft-only contract':0,'Stop signals':0,'Lanes and registers':460,'Gate chain':2760,'Metric ladder':5060,'Step index':5520,'V0 to V20':5520,'Definition of done':3220}
def slug(t): return re.sub(r'[^a-z0-9]+','-',t.lower()).strip('-')
def card_data(c):
    t = c['title']
    if t == 'Lane objective and banner': return {'title': t, 'text': J('canvas/banner.json')['text']}
    if t == 'The draft-only contract': return {'title': t, 'text': 'Every outward step ends at a packet with status awaiting_approval; Eden publishes. File of record: guard/DRAFT-ONLY-CONTRACT.md.'}
    if t == 'Stop signals': return {'title': t, 'items': [{'text': s['signal'] + ' -> ' + s['action'], 'done': False} for s in J('guard/stop-signals.json')['signals']]}
    if t == 'Lanes and registers': return {'title': t, 'header': ['lane','register','publisher'], 'rows': [[l['id'], l['register'], l.get('publisher','none')] for l in J('guard/lanes.json')['lanes']]}
    if t == 'Gate chain': return {'title': t, 'header': ['check','step'], 'rows': [[g['id'], g['step']] for g in J('gates/chain.json')['chain']]}
    if t == 'Metric ladder': return {'title': t, 'header': ['order','metric'], 'rows': [[str(r['order']), r['metric']] for r in J('measure/ladder.json')['rungs']]}
    if t == 'Step index': return {'title': t, 'header': ['n','step','stage'], 'rows': [[str(s['n']), s['name'], s['stage']] for s in J('meta/steps.manifest.json')['steps']]}
    if t == 'V0 to V20': return {'title': t, 'text': 'v0: 50 children, no gates on disk. v20: 76 steps, 14 stages, done checker with planted-bad fixtures (receipts/done-sweep.json).'}
    if t == 'Definition of done': return {'title': t, 'items': [{'text': x, 'done': False} for x in ['judge exit 0','done-sweep good_pass and bad_fail equal steps','cmd-sweep resolved equals commands','board read-back matches','Mike approves the live board']]}
    raise KeyError(t)
def expected():
    spec = J('canvas/board.spec.json'); nodes = []
    for i,(name,x) in enumerate(COLS):
        nodes.append({'id':'lv-col-%02d'%i,'kind':'note','x':x,'y':0,'w':420,'data':{'title':name,'text':'Column: '+name}})
    for c in spec['fixed_cards']:
        nodes.append({'id':'lv-card-'+slug(c['title']),'kind':c['type'],'x':X[c['title']],'y':c['y'],'w':c['w'],'data':card_data(c)})
    return spec['title'], nodes
def seed_file(out):
    title, nodes = expected(); os.makedirs(out, exist_ok=True)
    p = os.path.join(out,'store.json'); st = json.load(open(p)) if os.path.exists(p) else {'canvas':{'id':'lv-board-file','title':title},'nodes':{}}
    for n in nodes: st['nodes'][n['id']] = n
    json.dump(st, open(p,'w'), indent=1, sort_keys=True); return p
def readback(p):
    st = json.load(open(p)); title, nodes = expected(); bad = []
    for n in nodes:
        h = st['nodes'].get(n['id'])
        if not h: bad.append('missing id '+n['id']); continue
        if h['data'].get('title') != n['data']['title']: bad.append('title '+n['id'])
        if sorted(h['data']) != sorted(n['data']): bad.append('keys '+n['id'])
        if h['x'] != n['x']: bad.append('x '+n['id'])
        for k in ('rows','items'):
            if k in n['data'] and not h['data'][k]: bad.append('empty %s %s'%(k,n['id']))
    if len(st['nodes']) != len(nodes): bad.append('node_count %d != %d'%(len(st['nodes']),len(nodes)))
    return st['canvas']['id'], len(st['nodes']), len(nodes), bad
API = 'http://127.0.0.1:4912'
def http(path, body=None):
    import urllib.request
    req = urllib.request.Request(API + path, data=json.dumps(body).encode() if body is not None else None, headers={'Content-Type': 'application/json'}, method='POST' if body is not None else 'GET')
    with urllib.request.urlopen(req, timeout=10) as r:
        if r.status // 100 != 2: raise RuntimeError('status %d on %s' % (r.status, path))
        return json.loads(r.read() or b'{}')
def live():
    """Adopt the board by exact title (never a duplicate), add only nodes whose lv_id is absent, never delete.
    The service assigns its own node ids; the stable key is data.lv_id. One request per node, no retry loop."""
    title, nodes = expected(); kinds = J('canvas/card-templates.json')['templates']
    hits = [c['id'] for c in http('/api/canvases')['canvases'] if c['title'] == title]
    if len(hits) > 1: print('more than one board titled %r: %s; stopping' % (title, hits)); sys.exit(1)
    cid = hits[0] if hits else http('/api/canvases', {'title': title})['id']
    have = http('/api/state?canvas=' + cid).get('nodes', [])
    by = {(n.get('data') or {}).get('lv_id'): n for n in have if (n.get('data') or {}).get('lv_id')}
    untagged = {(n.get('data') or {}).get('title') for n in have if not (n.get('data') or {}).get('lv_id')}
    added = 0
    for n in nodes:
        if n['id'] in by or n['data']['title'] in untagged: continue
        k = kinds.get(n['kind'], {}).get('kind', n['kind'])
        http('/api/nodes/add', {'canvas': cid, 'kind': k, 'x': n['x'], 'y': n['y'], 'w': n['w'], 'data': dict(n['data'], lv_id=n['id'])}); added += 1
    st = http('/api/state?canvas=' + cid); got = st.get('nodes', []); bad = []
    gl = {(g.get('data') or {}).get('lv_id') or ('title:' + str((g.get('data') or {}).get('title'))): g for g in got}
    for n in nodes:
        g = gl.get(n['id']) or gl.get('title:' + n['data']['title'])
        if not g: bad.append('missing ' + n['id']); continue
        d = {k: v for k, v in g['data'].items() if k != 'lv_id'}
        if sorted(d) != sorted(n['data']): bad.append('keys %s %s' % (n['id'], sorted(d)))
        if d.get('title') != n['data']['title']: bad.append('title ' + n['id'])
        if g['x'] != n['x']: bad.append('x ' + n['id'])
        for k in ('rows', 'items'):
            if k in n['data'] and not d.get(k): bad.append('empty %s %s' % (k, n['id']))
    print('canvas_id: %s added: %d node_count: %d expected: %d mismatches: %d' % (cid, added, len(got), len(nodes), len(bad)))
    for b in bad: print('mismatch:', b)
    sys.exit(1 if bad else 0)
def main():
    a = sys.argv; store = a[a.index('--store')+1] if '--store' in a else 'file'
    if store == 'live':
        if os.environ.get('LV_LIVE_BOARD_OK') != '1': print('live board held; set LV_LIVE_BOARD_OK=1 (root INSTALL ruling 2026-11-10 23:16 allows the local board)'); sys.exit(3)
        live(); return
    out = a[a.index('--out')+1] if '--out' in a else os.path.expanduser('~/.rig/runs/linkedin-viral/canvas')
    p = seed_file(out); cid, have, want, bad = readback(p)
    print('canvas_id: %s store: %s node_count: %d expected: %d mismatches: %d' % (cid, p, have, want, len(bad)))
    for b in bad: print('mismatch:', b)
    sys.exit(1 if bad else 0)
if __name__ == '__main__': main()
