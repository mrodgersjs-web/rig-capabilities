"""Pair predictions with outcomes and print pairs, hits and Brier, or insufficient sample.
Brier here is the mean of (p - hit)^2 where p is the predicted probability of the band and hit is 1 or 0.
Usage: python3 calibrate/run.py <pairs.jsonl>
A pairs file holds rows with draft_id, predicted_band, probability, outcome (already joined per join.spec.json)."""
import json,sys
import os as _o; _LVROOT=_o.path.dirname(_o.path.dirname(_o.path.abspath(__file__)))
def load(path):
    rows=[]
    for line in open(path):
        line=line.strip()
        if line: rows.append(json.loads(line))
    return rows
def is_hit(r):
    """A hit is an outcome that lands in the predicted band."""
    return 1 if r['outcome']==r['predicted_band'] else 0

def main():
    if len(sys.argv)<2: print('usage: run.py <pairs.jsonl>'); sys.exit(2)
    rows=load(sys.argv[1])
    minp=json.load(open(_o.path.join(_LVROOT,'calibrate/min-sample.json')))['min_pairs']
    pairs=[r for r in rows if r.get('outcome') is not None]
    hits=sum(1 for r in pairs if r['outcome']==r['predicted_band'])
    print('source=%s'%sys.argv[1])
    print('pairs=%d'%len(pairs))
    print('hits=%d'%hits)
    if len(pairs)<minp:
        print('insufficient sample (min_pairs=%d from min-sample.json)'%minp); sys.exit(0)
    brier=sum((float(r.get('probability',0.5))-(1 if r['outcome']==r['predicted_band'] else 0))**2 for r in pairs)/len(pairs)
    print('brier=%.4f'%brier)
    print('min_pairs=%d'%minp)
    sys.exit(0)
if __name__=='__main__': main()
