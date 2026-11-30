"""Read GET /api/state for a canvas and compare node count and titles with the spec.
Usage: python3 canvas/verify-board.py <canvas_id>"""
import json,sys,urllib.request
import os as _o; _LVROOT=_o.path.dirname(_o.path.dirname(_o.path.abspath(__file__)))
API='http://127.0.0.1:4912'
TIMEOUT=10
def main():
    if len(sys.argv)<2: print('usage: verify-board.py <canvas_id>'); sys.exit(2)
    spec=json.load(open(_o.path.join(_LVROOT,'canvas/board.spec.json')))
    want=[c['title'] for c in spec['fixed_cards']]
    try:
        with urllib.request.urlopen(API+'/api/state?canvas='+sys.argv[1],timeout=TIMEOUT) as r:
            st=json.loads(r.read())
    except Exception as e:
        print('read-back failed:',e); sys.exit(1)
    nodes=st.get('nodes',[])
    # titles live in data.title for note cards;
    # stat and table cards carry no title, so they
    # are counted but not matched by name.
    have=[(n.get('data') or {}).get('title') for n in nodes]
    missing=[t for t in want if t not in have]
    # node_count is what the read-back saw,
    # not what the build script believes it wrote.
    print('node_count: %d expected: %d'%(len(nodes),len(want)))
    for t in missing: print('missing title:',t)
    sys.exit(1 if missing or len(nodes)<len(want) else 0)
if __name__=='__main__': main()
