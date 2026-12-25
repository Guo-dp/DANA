from pathlib import Path
import pandas as pd,numpy as np,itertools,ast
V=Path('val1')
d=pd.concat([pd.read_csv(V/f'{ds}_order.csv').assign(ds=ds) for ds in ['sift','deep']],ignore_index=True)
assert len(d)==960
f=pd.read_csv(V/'frozen.csv').rename(columns={'workload':'w'})
ir={}
for line in open('controlv.log'):
 if "{(" in line:
  ds,l,w,c=line.split(maxsplit=3)
  for (name,e),(seq,mem,rec,qps) in ast.literal_eval(c).items():ir[ds,int(l),w,name,e]=rec
assert len(ir)==72
keys=['ds','sel','w','cap','target']
d=d.merge(f[keys+['family','val','status']],on=keys+['family'],how='left',validate='m:1')
for i,r in d.query("family=='IR'").iterrows():d.loc[i,'val']=ir[r.ds,r.sel,r.w,r['name'],r.ef]
assert not d.val.isna().any()
for (ds,name),g in d.groupby(['ds','name']):
 t=pd.read_csv(V/(name+'.csv'))
 for seq,z in g.groupby('seq'):
  u=t[t.rep==seq];assert len(u)==200 and u.i.nunique()==200 and np.allclose(z.qps,1e9/u.ns.mean()) and z.rep.nunique()==1
d['ok']=(d.val>=d.target-1e-9)&(d.recall>=d.target-1e-9)&(d.gib<=d.cap)
z=d.groupby(keys+['family']).agg(n=('rep','nunique'),config=('name','first'),ef=('ef','first'),gib=('gib','max'),val=('val','min'),rmin=('recall','min'),rmax=('recall','max'),qps=('qps','median'),low=('qps','min'),high=('qps','max'),ok=('ok','all')).reset_index()
assert z.n.eq(5).all() and len(z)==192
z.to_csv('stability.csv',index=False)
print(z.groupby('family').ok.sum())
ix=np.array(list(itertools.product(range(5),repeat=5)))
a=[]
for k,g in d.groupby(keys):
 p=g.pivot(index='rep',columns='family',values='qps')
 for method in ['SIEVE','HNSW','IR']:
  r=(p.DANA/p[method]).values;lo,hi=np.quantile(np.median(r[ix],axis=1),[.025,.975])
  a.append([*k,method,g[g.family.isin(['DANA',method])].ok.all(),np.median(r),min(r),max(r),lo,hi])
a=pd.DataFrame(a,columns=keys+['vs','both','ratio','min','max','ci_low','ci_high'])
old=pd.read_csv('../dana_final03_20261218/pairs.csv').rename(columns={'workload':'w','ratio':'old_sieve'})
a=a.merge(old[keys+['old_sieve']],on=keys,validate='m:1')
a.loc[a.vs!='SIEVE','old_sieve']=np.nan
a.to_csv('paired.csv',index=False)
b=a[a.both]
print(b.groupby(['vs','sel']).ratio.agg(['size','min','median','max']).round(3))
print(b.groupby(['vs','ds','sel']).agg(n=('ratio','size'),med=('ratio','median'),old=('old_sieve','median'),wins=('ratio',lambda x:(x>1).sum())).round(3))
print(b.groupby('vs').agg(n=('ratio','size'),med=('ratio','median'),wins=('ratio',lambda x:(x>1).sum()),lower=('ci_low',lambda x:(x>1).sum())))
print(z[~z.ok].groupby(['family','sel']).size())
