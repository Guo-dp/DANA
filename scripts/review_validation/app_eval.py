import json,pandas as pd,numpy as np
from pathlib import Path
P=Path('../dana_final03_20261218/f03');V=Path('val1')
T=json.load(open(P/'app.json'));a=np.loadtxt('f03/appattr.csv',delimiter=',',dtype=int)[:,1:4]
ref=np.loadtxt(P/'app1.csv',delimiter=',',usecols=range(3,9),dtype=int)
bounds=np.loadtxt(V/'bounds.csv',delimiter=',',dtype=int)
assert np.array_equal(bounds[:,:6],ref) and np.array_equal(bounds[:,6],[q['q'] for q in T])
rows=[]
for name,file in [('length',V/'app03_1.csv'),('time',V/'app03_2.csv'),('rating',V/'app03_4.csv'),('span',V/'app03_3.csv'),('all',V/'app03_7.csv'),('exact',P/'app1Z.csv'),('sieve',P/'apps1_350000_1.csv')]:
 d=pd.read_csv(file).fillna({'ids':''})
 for (ef,rep),g in d.groupby(['ef','rep']):
  g=g[g.i>=468]
  assert list(g.i)==list(range(468,768))
  hits=[];short=[];missing=[];idsbad=0
  for i,ids in zip(g.i,g.ids):
   q=T[i];lt=set(q['lt']);eq=set(q['eq']);u=list(map(int,ids.split()));k=min(10,q['count']);z=set(u)
   b=ref[i].reshape(3,2);v=a[u];idsbad+=len(u)-len(z)+int(((v<b[:,0])|(v>b[:,1])).any(1).sum())
   h=len(lt&z)+min(len(eq&z),k-len(lt));hits.append(h/k if k else int(not u));short.append(len(u)<k);missing.append(k-h)
  s=np.array(short);err=np.array(missing)
  rows.append([name,ef,rep,np.mean(hits),s.sum(),((~s)&(err>0)).sum(),err[s].sum(),err[~s].sum(),idsbad,g.trigger.sum() if 'trigger' in g else 0,1e9/g.ns.mean(),np.percentile(g.ns/1e6,95)])
p=pd.DataFrame(rows,columns='graph ef fallback recall short_queries full_miss_queries missed_short missed_full illegal triggers qps p95_ms'.split())
p.to_csv('app.csv',index=False);print(p.query("fallback==0 or graph=='time'").round(4).to_string(index=False))
