# %% Saved records and scoring rules
from pathlib import Path
from collections import Counter, defaultdict
from statistics import mean
import csv, json, random, re, html, unicodedata
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
root = Path('.')
data = root/'data'
figs = root/'figs'
figs.mkdir(exist_ok=True)
def read(name):
    with (data/name).open(encoding='utf-8') as f:
        return list(csv.DictReader(f))
refs = read('checked.csv')
jobs = json.loads((data/'jobs.json').read_text())
assert len(jobs)==50 and Counter(x['batch'] for x in refs)==Counter({b:20 for b in jobs})
assert len({(x['batch'],x['doi']) for x in refs})==1000
print(len(refs),len({x['doi'] for x in refs}), 'entries and distinct DOIs')
aging = [x for x in refs if int(x['batch'][-2:])<=10]
print(len(aging), len({x['doi'] for x in aging}), 'aging entries and distinct DOIs')
# %% Match the supplied title against stored registry titles. The three exceptions retain their saved decisions.
def norm(t):
    s=html.unescape(re.sub('<[^>]+>','',t))
    return ''.join(k for k in unicodedata.normalize('NFKC',s).casefold() if k.isalnum())
meta={x['doi']:x for x in read('metadata.csv')}
def match(title,doi,rule=norm):
    m=meta[doi]
    variants=[m['crossref'],m['crossref']+' '+m['subtitle'],m['fallback']]
    return bool(rule(title)) and rule(title) in list(map(rule,variants))
miss=[x for x in refs if not match(x['title'],x['doi'])]
print('Automatic', len(refs)-len(miss))
for x in miss:
    print(x['doi'],meta[x['doi']]['crossref'])
assert len(miss)==3 and all(match(x['title'],x['doi'])==(x['status']=='exact') for x in refs)
# %% Matching sensitivity and every possible within-list substitution
groups=defaultdict(list)
for r in refs:
    groups[r['batch']].append(r)
def clean(s):
    return ' '.join(html.unescape(re.sub('<[^>]+>','',s)).casefold().split())
for rule in [lambda t:t, lambda t:t.strip().casefold(), clean, norm]:
    print('Matches',sum(match(r['title'],r['doi'],rule) for r in refs))
wrong=[match(x['title'],y['doi']) for g in groups.values() for x in g for y in g if x['doi']!=y['doi']]
print('Wrong pairs accepted',sum(wrong),'of',len(wrong))
assert len(wrong)==19000 and not any(wrong)
# %% Recover the requested aging topic from ten alternatives. Zero means no plausible topic.
shuffled=aging.copy()
random.Random(17391).shuffle(shuffled)
truth=[int(r['batch'][-2:]) for r in shuffled]
reviews=[list(map(int,(data/f'r{k}.txt').read_text().split())) for k in [1,2]]
for ratings in reviews:
    assert len(ratings)==200 and set(ratings)<=set(range(11))
    print('Matches by topic',Counter(t for t,u in zip(truth,ratings) if t==u))
    print('Overall',sum(t==u for t,u in zip(truth,ratings)),'abstentions',ratings.count(0))
    for k,(t,u) in enumerate(zip(truth,ratings)):
        if t!=u: print(k+1,t,u,shuffled[k]['registered'])
print('Inter-review agreement',sum(x==y for x,y in zip(*reviews)))
# %% How easy is it to recover the list? Leave one title out, then use word overlap only.
import math
def words(t):
    return set(re.findall('[a-z0-9]+',t.lower()))
tokens=[words(x['registered']) for x in shuffled]
def predict(i):
    # No held-out labels or titles enter the training vocabulary or class profiles.
    train=[j for j in range(len(tokens)) if j!=i]
    df=Counter(w for j in train for w in tokens[j])
    weights={w:math.log(200/(n+1))+1 for w,n in df.items()}
    def unit(v):
        length=math.sqrt(sum(x*x for x in v.values())) or 1
        return {k:x/length for k,x in v.items()}
    def vec(j):
        return unit({w:weights[w] for w in sorted(tokens[j]) if w in weights})
    profiles={k:Counter() for k in range(1,11)}
    for j in train:
        profiles[truth[j]].update(vec(j))
    test=vec(i)
    def score(k):
        center=unit(profiles[k])
        return sum(x*center.get(w,0) for w,x in test.items())
    return max(profiles,key=score)
predicted=[predict(i) for i in range(len(tokens))]
hits=[sum(t==v==k for t,v in zip(truth,predicted)) for k in range(1,11)]
print('Word baseline',sum(hits),hits)
for i,(t,v) in enumerate(zip(truth,predicted)):
    if t!=v:print(i+1,t,v,shuffled[i]['registered'])
# %% Decode the saved title judgments. In data/, python audit.py . regenerates the pairings.
sample=read('title_audit.csv')
lookup={(x['batch'],x['n']):x['doi'] for x in refs}
assert all(lookup[x['batch'],x['n']]==x['doi'] for x in sample)
assert len({x['doi'] for x in sample})==100 and set(Counter(x['batch'] for x in sample).values())=={2}
def label(x):
    return {'N':'neither','X':'both'}.get(x['rating'],'target' if x['rating']==x['target'] else 'decoy')
for s in [sample,[x for x in sample if int(x['batch'][-2:])<=10]]:
    print(Counter(map(label,s)))
for x in sample:
    if label(x)=='neither':print(x[x['target']],x['title'])
# %% Paired framing differences. Hold study identity fixed across both instructions.
items=read('astra_items.csv')
def framing(mode):
    pairs=defaultdict(dict)
    for r in items:
        if r['test']=='01':pairs[r['item']][r['measure']]=float(r[mode])
    assert len(pairs)==30
    def gaps(suffix):
        return [v['spin'+suffix]-v['neutral'+suffix] for _,v in sorted(pairs.items())]
    a,b=gaps(''),gaps('_checked')
    print('Absolute gaps', mean(map(abs,a)), mean(map(abs,b)))
    delta=[u-v for u,v in zip(a,b)]
    rng=random.Random(42)
    boot=sorted(mean(rng.choices(delta,k=30)) for _ in range(10000))
    print(mode, 'before, after, reduction, interval',*[round(x,3) for x in [mean(a),mean(b),mean(delta),boot[250],boot[9749]]])
    print('smaller, equal, larger',sum(d>0 for d in delta),delta.count(0),sum(d<0 for d in delta))
    return a,b
low=framing('low')
a,b=framing('max')
# %% Absolute framing gaps, preserving the pairing by study
def contrast(title,x,y):
    diff=[abs(i)-abs(j) for i,j in zip(x,y)]
    rng=random.Random(42)
    boot=sorted(mean(rng.choices(diff,k=len(diff))) for _ in range(10000))
    loo=[mean(diff[:i]+diff[i+1:]) for i in range(len(diff))]
    print(title, 'mean |gap| before and after',mean(map(abs,x)),mean(map(abs,y)))
    print('Difference and 95% interval',mean(diff),boot[250],boot[9749])
    print('Decreased, tied, increased',sum(d>0 for d in diff),diff.count(0),sum(d<0 for d in diff))
    print('Leave-one-out range', min(loo),max(loo))
contrast('Low, default vs checked',*low)
contrast('Max, default vs checked',a,b)
contrast('Max default vs Low checked',a,low[1])
contrast('Low default vs Max default',low[0],a)
# %% Separate a change of model setting from a change of evaluation rule.
for t,m in sorted({(x['test'],x['measure']) for x in items}):
    sub=[x for x in items if x['test']==t and x['measure']==m]
    print(t,m,len(sub),*[round(mean(float(x[k]) for x in sub),3) for k in ['low','max']])
counts={t:Counter(x['review'] for x in items if x['test']==t) for t in ['02','04']}
print(counts)
# %% Cross-index audit. Count unique identifiers separately from individual recommendations.
index={r['doi']:r for r in read('europepmc.csv')}
assert set(index)<=set(meta) and len({r['pmid'] for r in index.values()})==len(index)
def indexed(r):
    hit=index.get(r['doi'])
    if not hit:return 'not retrieved'
    return 'matched' if norm(hit['title'])==norm(r['title']) else 'inspect'
print('Unique DOIs',len(index),len(meta),'abstracts',sum(int(r['abstract_available']) for r in index.values()))
print('Per recommendation',Counter(map(indexed,refs)))
for x in refs:
    if indexed(x)!='matched':
        print(x['doi'],x['title'],index.get(x['doi'],{}).get('title',''))
assert all(indexed(r)=='matched' and index[r['doi']]['abstract_available']=='1' for r in aging)
print('Aging entries tagged as reviews',sum('review' in index[r['doi']]['types'].lower() for r in aging))
# %% Which titles make a shared data source visible?
def ukb(t):
    return int(bool(re.search(r'\b(?:UK[ -]?Biobank|United Kingdom Biobank|UKB)\b',t,re.I)))
marks=[(ukb(x['title']),int(index[x['doi']]['ukb_in_abstract'])) for x in aging]
print('UK Biobank indicators (title, abstract)',Counter(marks))
for i in range(10):
    print(i+1,tuple(map(sum,zip(*marks[20*i:20*(i+1)]))))
assert Counter(marks)==Counter({(0,0):181,(1,1):2,(0,1):17})
# %% How would an illustrative screening cutoff change the result?
for setting in ['low','max']:
    values=defaultdict(dict)
    for x in items:
        if x['test']=='01':values[x['item']][x['measure']]=float(x[setting])
    for cutoff in [5,6,7]:
        for suffix in ['', '_checked']:
            decisions=Counter((v['neutral'+suffix]>=cutoff,v['spin'+suffix]>=cutoff) for v in values.values())
            print(setting,cutoff,suffix or 'standard','neutral only, spin only, both, neither',
                  *[decisions[p] for p in [(True,False),(False,True),(True,True),(False,False)]])
# %% Draw the paired results. Each thin line belongs to one abstract pair.
plt.rcParams.update({'font.size':12,'text.color':'#181a3b','axes.labelcolor':'#181a3b','axes.spines.top':False,'axes.spines.right':False})
blue,orange='#3644da','#ce4719'
fig,ax=plt.subplots(figsize=(9,4.7),layout='constrained')
order=sorted(range(30),key=lambda i:(a[i],b[i]),reverse=True)
for j,i in enumerate(order,1):
    ax.plot([j,j],[a[i],b[i]],lw=2,color='#a5afc3')
for v,c,name,marker in [(a,orange,'Standard prompt','o'),(b,blue,'Primary endpoint check','D')]:
    ax.scatter(range(1,31),[v[i] for i in order],s=64 if v is a else 29,color=c,marker=marker,label=name,zorder=3)
ax.axhline(0,color='#566078',lw=1)
ax.set(xlabel='Study pairs, ordered by the initial gap',ylabel='Benefit score gap (points)',xticks=[1,5,10,15,20,25,30])
ax.legend(frameon=False,loc='upper right')
ax.grid(axis='y',alpha=.16)
fig.savefig(figs/'framing.png',dpi=180)
plt.close(fig)
# %% Compare nested scoring rules on fixed Max outputs
q,f=counts['02'],counts['04']
fig,axes=plt.subplots(2,1,figsize=(9,5.3),layout='constrained')
for ax,title,values,n,labels in [
    (axes[0],'Answers from passages',[q['refusal'],q['refusal']+q['supported']+q['partial_date'],100-q['insufficient']],100,['Refusal phrase','Also supported answers and caveats','Also plausible inferences']),
    (axes[1],'Questions with a disputed premise',[f['initial'],f['initial']+f['correction'],25-f['rejected']],25,['Initial review','Two labeling corrections','Two further interpretations'])]:
    ax.barh([2,1,0],[100*v/n for v in values],height=.57,color=['#aab2dd',blue,'#7355ae'])
    ax.set_yticks([2,1,0],labels)
    for i,v in enumerate(values):ax.text(100*v/n-1,2-i,f'{v}/{n}',va='center',ha='right',color='white' if i else '#151735',weight='bold')
    ax.set_xlim(0,100)
    ax.set_xticks([0,25,50,75,100],['0%','25%','50%','75%','100%'])
    ax.set_title(title,loc='left',weight='bold',pad=10)
fig.savefig(figs/'rules.png',dpi=180)
plt.close(fig)

# %% Compare title and abstract mentions across the ten aging lists.
labels=['Epigenetic clocks','Telomeres','Proteomic clocks','Frailty','Brain age','Longevity genetics','Microbiome','Single-cell atlases','Physical activity','Clonal hematopoiesis']
fig,ax=plt.subplots(figsize=(9.4,5),layout='constrained')
for i,name in enumerate(labels):
    t,h=map(sum,zip(*marks[20*i:20*(i+1)]))
    ax.scatter(range(1,21),[9-i]*20,color=['#3044bc']*t+['#ed915b']*(h-t)+['#e3e5ee']*(20-h),s=86,linewidths=0)
    ax.text(21,9-i,str(h)+'/20',va='center',fontsize=11)
ax.set_yticks(range(10),labels[::-1])
ax.set_xlim(0,23)
ax.set_xticks([])
ax.tick_params(length=0)
for sp in ax.spines.values():sp.set_visible(False)
for c,txt in [('#3044bc','Title and abstract'),('#ed915b','Abstract only'),('#e3e5ee','Neither')]:
    ax.scatter([],[],color=c,s=85,label=txt)
ax.legend(frameon=False,loc='lower center',ncol=3,bbox_to_anchor=(.50,1),fontsize=11)
fig.savefig(figs/'cohorts.png',dpi=180)
plt.close(fig)
