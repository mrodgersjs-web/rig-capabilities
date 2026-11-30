"""Turn own-history rows into the weekly scorecard.
Rows with no read_date are refused (counted, not used). Metrics with no rows print no_source.
Usage: python3 measure/build-scorecard.py <own-history.jsonl> <week> [out.json]"""
import os, json,sys,statistics
def load_metric_ids():
    """Metric and rung ids only; telemetry never enters the scorecard."""
    ms=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'metrics.json')))['metrics']
    return [m['id'] for m in ms if m['class']!='telemetry']

def main():
    if len(sys.argv)<3: print('usage: build-scorecard.py <own-history.jsonl> <week> [out]'); sys.exit(2)
    rows=[json.loads(l) for l in open(sys.argv[1]) if l.strip()]
    metrics=load_metric_ids()
    vals={m:[] for m in metrics}; refused=0; sources={m:set() for m in metrics}
    for r in rows:
        for m in r.get('metrics',[]):
            if m.get('name') not in vals: continue
            if not m.get('read_date'): refused+=1; continue
            if m.get('value') is None: continue
            vals[m['name']].append(m['value']); sources[m['name']].add(m.get('read_path','own-history'))
    out={'week':sys.argv[2],'rows':[]}
    for m in metrics:
        v=vals[m]
        out['rows'].append({'metric':m,'value':statistics.median(v) if v else 'no_source','source':','.join(sorted(sources[m])) or 'no_source','window':'7d','read_date':None if not v else 'see own-history rows','n':len(v)})
    out['refused_rows_without_read_date']=refused
    s=json.dumps(out,indent=1)
    if len(sys.argv)>3: open(sys.argv[3],'w').write(s)
    else: print(s)
    print('refused=%d'%refused,file=sys.stderr)
    sys.exit(0)
if __name__=='__main__': main()
