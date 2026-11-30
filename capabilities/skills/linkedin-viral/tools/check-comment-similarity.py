"""Fail a comment batch where two comments share most of their words, a batch is over five,
or a comment is not positive in tone.
Usage: python3 tools/check-comment-similarity.py <batch.json>"""
import json,re,sys,itertools
threshold=0.6  # Jaccard of word sets at or above this fails the batch
NEG=re.compile(r"\b(wrong|bad|terrible|disagree|nonsense|stupid|worst|hate)\b",re.I)
def words(t):
    """Lower-case word set; punctuation and case are ignored."""
    # apostrophes stay inside words so don't and dont differ
    return set(re.findall(r"[a-z']+",t.lower()))
def main():
    data=json.load(open(sys.argv[1]))
    batches=data['cases'] if 'cases' in data else [data]
    bad=0
    for b in batches:
        cs=b['comments']; f=[]
        if len(cs)>5: f.append('over_five')
        for a,c in itertools.combinations(cs,2):
            A,C=words(a['text']),words(c['text'])
            if A and C and len(A&C)/len(A|C)>=threshold: f.append('near_identical'); break
        if any(NEG.search(c['text']) for c in cs): f.append('negative')
        print(b.get('id','batch'),'FAIL' if f else 'ok',','.join(f)); bad+=bool(f)
    print('batches=%d failed=%d threshold=%.2f'%(len(batches),bad,threshold))
    sys.exit(1 if bad else 0)
if __name__=='__main__': main()
