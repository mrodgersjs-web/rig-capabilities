"""Check card payloads before any canvas write: stat keys exactly value,label,unit,note;
move bodies nested as {id,pos:{x,y}}; a stat zero needs a note naming its source.
Usage: python3 tools/check-cards.py <cases.json>"""
import json,sys
cases=json.load(open(sys.argv[1]))['cases']; bad=0
for c in cases:
    k=c['card']; f=[]
    if k['kind']=='stat':
        if sorted(k.get('data',{}))!=['label','note','unit','value']: f.append('wrong_stat_keys')
        elif k['data']['value']==0 and not k['data'].get('note'): f.append('zero_without_source')
    if k['kind']=='move' and ('pos' not in k or 'id' not in k): f.append('flat_move_body')
    print(c['id'],'FAIL' if f else 'ok',','.join(f)); bad+=bool(f)
print('cases=%d failed=%d'%(len(cases),bad)); sys.exit(1 if bad else 0)
