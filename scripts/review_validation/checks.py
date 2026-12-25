from pathlib import Path
import numpy as np,pandas as pd
V=Path('val1')
a=np.loadtxt('attrs.csv',delimiter=',',dtype='i8')[:,1:4]
b=np.loadtxt('data/app03.csv',delimiter=',',usecols=range(3,9),dtype='i8')
r=np.loadtxt(V/'bounds.csv',delimiter=',',dtype='i8')
for tp in ['i8','f4']:
 for j in range(3):
  x=np.sort(a[:,j].astype(tp));u,c=np.unique(x,return_counts=True)
  z=np.stack([np.searchsorted(x,b[:,2*j].astype(tp)),np.searchsorted(x,b[:,2*j+1].astype(tp),'right')-1],1)
  print(tp,j,len(u),max(c),(z!=r[:,j*2:j*2+2]).sum())
for ds in ['deep','sift']:
 y=pd.read_csv(V/f'{ds}_order.csv')
 print(ds,len(y.drop_duplicates('seq')))
 s=y[y.family=='SIEVE'].drop_duplicates('seq').copy()
 for n,g in s.groupby('name'):
  t=pd.read_csv(V/(n+'.csv'));s.loc[g.index,'path']=g.seq.map(t.groupby('rep').path.mean())
 print(s.groupby(['sel','w']).path.mean())
 w=pd.read_csv(V/'routes.csv',header=None).values[:,3:].astype(int)
 j=(w[:,1::2]-w[:,::2]).argmin(1)
 t=pd.read_csv(V/f'rv{ds}_15.csv')
 for i in range(4):
  y=pd.read_csv(V/f'rv{ds}_{1<<i}.csv');q=j[t.i]==i
  print(ds,i,(y.dist[q]!=t.dist[q]).sum(),(y.ids[q].fillna('')!=t.ids[q].fillna('')).sum())
d=pd.read_csv('routing.csv')
for k,g in d.groupby('workload'):
 p=g.pivot(index=['ds','sel','target'],columns='method',values='dist').where(g.pivot(index=['ds','sel','target'],columns='method',values='ok'))
 for v in ['Adaptive','BestFixed','Span2']:
  x=(p[v]/p.MinSpan).dropna();print(k,v,len(x),sum(x>1),x.median())
z=pd.read_csv('paired.csv').query("vs=='SIEVE'");print(z.groupby('sel').old_sieve.median());print(z.groupby(['sel','w']).ratio.median())
x=pd.read_csv('stability.csv');u=x[x.family=='DANA'].merge(x[x.family=='SIEVE'],on=['ds','sel','w','cap','target']).merge(z);u=u.drop_duplicates(['ds','sel','w','config_x','config_y','ef_x','ef_y']);print(u.groupby('sel').ratio.agg(['size','min','median']))
print(pd.read_csv('app.csv').query("graph=='time'").round(4).to_string(index=False))
