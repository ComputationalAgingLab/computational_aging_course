"""Reconstruct the masked paired-title test and decode saved AI judgments."""
import csv, sys, re, json, hashlib
from pathlib import Path
from collections import Counter
def key(string):
    return hashlib.sha256(('title-v1:'+string).encode()).hexdigest()
def save(name,rows):
    with open(name,'w',encoding='utf-8',newline='') as f:
        out=csv.DictWriter(f, fieldnames=list(rows[0]))
        out.writeheader()
        out.writerows(rows)
def norm(s):
    return re.sub(r'\s+', ' ', re.sub('<[^>]+>', '', s)).strip()
source=Path(sys.argv[1]) if len(sys.argv)>1 else Path('.')
rows=list(csv.DictReader((source/'checked.csv').open(encoding='utf-8')))
jobs=json.loads((source/'jobs.json').read_text(encoding='utf-8'))
topics={batch:prompt.split('relevant to ')[1].split('. Include')[0].replace('\u200b','') for batch,prompt in jobs.items()}
assert len(set(topics.values()))==50 and Counter(r['batch'] for r in rows)==Counter({b:20 for b in topics})
def token(r): return r['batch']+':'+str(int(r['n']))
assert len({token(r) for r in rows})==1000
pairs=[]
for b in topics:
    pool=[r for r in rows if r['batch']==b]
    picks=sorted(pool,key=lambda r:key('sample:'+token(r)))[:2]
    firstA=int(key('side:'+b),16)%2
    for i,r in enumerate(picks):
        decoy=min((c for c in topics if c!=b),key=lambda c:key('decoy:'+token(r)+':'+c))
        assert r['registered']
        a,b2=(b,decoy) if i==firstA else (decoy,b)
        pairs.append(dict(batch=b,n=r['n'],doi=r['doi'],title=norm(r['registered']),A=topics[a],B=topics[b2],target='A' if a==b else 'B'))
pairs.sort(key=lambda r:key('order:'+token(r)))
masked=[dict(id=i, title=r['title'], A=r['A'], B=r['B']) for i,r in enumerate(pairs,1)]
save('masked.csv',masked)
if not Path('ratings.txt').exists(): sys.exit()
ratings=Path('ratings.txt').read_text().split()
assert len(ratings)==100 and set(ratings)<=set('ABXN')
for i,(r,rating) in enumerate(zip(pairs,ratings),1):
    r.update(id=i,rating=rating,target_hit=int(rating in (r['target'],'X')),decoy_hit=int(rating in ('X',('A' if r['target']=='B' else 'B'))))
save('title_audit.csv',pairs)
print(Counter((r['target_hit'],r['decoy_hit']) for r in pairs))
