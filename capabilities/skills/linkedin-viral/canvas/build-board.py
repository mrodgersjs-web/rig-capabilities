"""Create the lane board on the local Work Canvas: one request per card, each with a timeout.
A dropped or non-2xx response stops the run; nothing is retried in a loop.
Usage: python3 canvas/build-board.py [--dry-run]"""
import json,sys,urllib.request
import os as _o; _LVROOT=_o.path.dirname(_o.path.dirname(_o.path.abspath(__file__)))
API='http://127.0.0.1:4912'
TIMEOUT=10
def post(path,body):
    req=urllib.request.Request(API+path,data=json.dumps(body).encode(),headers={'Content-Type':'application/json'},method='POST')
    with urllib.request.urlopen(req,timeout=TIMEOUT) as r:
        if r.status//100!=2: raise RuntimeError('status %d on %s'%(r.status,path))
        return json.loads(r.read() or b'{}')
import importlib.util,os
_sp=importlib.util.spec_from_file_location('cs',os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','tools','canvas-sync.py'))
cs=importlib.util.module_from_spec(_sp);_sp.loader.exec_module(cs)
def main():
    title,nodes=cs.expected()
    kinds=json.load(open(_o.path.join(_LVROOT,'canvas/card-templates.json')))['templates']
    if '--dry-run' in sys.argv:
        print('dry-run nodes=%d'%len(nodes)); sys.exit(0)
    if os.environ.get('LV_LIVE_BOARD_OK')!='1': print('live board held for Mike'); sys.exit(3)
    try:
        cid=post('/api/canvases',{'title':title}).get('id')
    except Exception as e:
        print('canvas create failed:',e); sys.exit(1)
    if not cid: print('no canvas id returned'); sys.exit(1)
    made=0
    for c in nodes:
        try:
            post('/api/nodes/add',{'canvas':cid,'id':c['id'],'kind':kinds.get(c['kind'],{'kind':c['kind']})['kind'],'x':c['x'],'y':c['y'],'w':c['w'],'data':c['data']})
            made+=1
        except Exception as e:
            print('card failed, stopping:',c['id'],e); sys.exit(1)
    print('canvas_id: %s cards=%d'%(cid,made))
    sys.exit(0)
if __name__=='__main__': main()
