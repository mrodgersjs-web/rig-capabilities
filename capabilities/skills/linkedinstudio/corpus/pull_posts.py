import sys,json,os,time
sys.path.insert(0,os.path.expanduser('~/.aside/u/0/skills/user/socialfetch/scripts'))
import sf_comments as S
sf=S.SF(S.resolve_key(),max_calls=int(os.environ.get('MAXC','150')))
print('balance',sf.balance())
Q=["AI agents","leadership lessons","hiring","career advice","founder story","sales","B2B marketing","product management","personal branding","layoffs","job search","startup","remote work","productivity","customer success","SaaS growth","AI in HR","data engineering","engineering management","storytelling","negotiation","fundraising","consulting","operations","CEO","burnout","mentorship","LinkedIn growth","content marketing","AI automation"]
seen={}
for q in Q:
  cur=None
  for pg in range(5):
    if len(seen)>=1500 or sf.calls>=sf.max_calls: break
    prm={"query":q,"datePosted":"last-month"}
    if cur: prm["cursor"]=cur
    try: b=sf.get("/v1/linkedin/posts/search",prm)
    except Exception as e: print('ERR',q,str(e)[:100]); break
    d=b.get('data') or {}
    for it in d.get('posts') or []:
      it['_q']=q; seen.setdefault(it.get('id') or it.get('url'),it)
    pgi=d.get('page') or {}; cur=pgi.get('nextCursor')
    if not pgi.get('hasMore'): break
  print(q,len(seen),flush=True); json.dump(list(seen.values()),open('corpus/posts_raw.json','w'))
json.dump(list(seen.values()),open('corpus/posts_raw.json','w'))
print('total',len(seen),'calls',sf.calls,'credits',sf.credits)
