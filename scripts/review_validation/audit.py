import numpy as np,pandas as pd
from pathlib import Path
v=Path('val1')
table=[]
def check(name,df,gt,step,deleted):
 groups={k:g.values[:,1:] for k,g in pd.read_csv(gt,header=None,dtype='i4').groupby(0)}
 for stage,g in df.groupby('stage'):
  invalid=old=baddelete=short=0;hits=[]
  for i,ids in zip(g.i,g.ids):
   h=groups[i];z=list(map(int,ids.split()));short+=len(z)<10
   valid=(h[:,2]<=step)&(h[:,3]>=step)
   if stage==3:valid&=~np.isin(h[:,1],list(deleted))
   true=h[valid][:10,0]
   rows=h[np.isin(h[:,1],z)]
   old+=int((rows[:,3]<step).sum());baddelete+=len(set(z)&deleted) if stage==3 else 0
   ds=rows[(rows[:,2]<=step)&(rows[:,3]>=step),0];invalid+=len(z)-len(ds)
   hits.append(((ds<true[-1]).sum()+min((ds==true[-1]).sum(),(true==true[-1]).sum()))/10)
  table.append([name,stage,len(g),np.mean(hits),short,invalid,old,baddelete,1e9/g.ns.mean(),np.percentile(g.ns/1e6,95)])
s=pd.read_csv(v/'snapshot.csv',names=['stage','i','ns','ids']).fillna({'ids':''})
assert len(s)==4000 and all(np.array_equal(z.i,np.arange(1000)) for _,z in s.groupby('stage'))
print('reload exact lists',sum(s.ids[1000:2000].values==s.ids[2000:3000].values))
check('SIFT1M',s,'../dana_final03_20261218/f03/mgt.csv',50000,set(map(int,open(v/'removed.txt'))))
for name in ['digra','pq','more','dsg100']:
 if (v/(name+'.csv')).exists():check(name,pd.read_csv(v/(name+'.csv')).rename(columns={'ef':'stage'}).fillna({'ids':''}),'../dana_final02_20261217/m02/gt.csv',0,set())
z=pd.DataFrame(table,columns='method stage queries recall short invalid old deleted qps p95'.split());print(z.round(5).to_string(index=False));z.to_csv('audit.csv',index=False)
