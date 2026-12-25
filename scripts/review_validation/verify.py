from stability import *
import csv
for ds in ['sift','deep']:
 truth={l:[(set(map(int,a.split())),set(map(int,b.split()))) for _,a,b in csv.reader(open(f'f03/{ds}{l}gt.csv'))] for l in [1,5,10]}
 for name,g in d[d.ds==ds].groupby('name'):
  t=pd.read_csv(V/(name+'.csv')).fillna({'ids':''})
  for seq,r in g.drop_duplicates('seq').set_index('seq').iterrows():
   u=t[t.rep==seq];lo=800 if r.w=='N3' else 2100
   assert np.array_equal(u.i,np.arange(lo,lo+200)+(3100*[1,5,10].index(r.sel) if name.startswith('re') else 0))
   hits=0
   for (lt,eq),ids in zip(truth[r.sel][lo:lo+200],u.ids):
    s=set(map(int,ids.split()));assert len(s)==len(ids.split())
    hits+=len(lt&s)+min(10-len(lt),len(eq&s))
   assert abs(hits/2000-r.recall)<1e-9
print('verified 625 batches')
out=[]
for l,g in d.groupby('sel'):
 p=g.pivot(index=keys+['rep'],columns='family',values='qps')
 x=(p.DANA/p.SIEVE).unstack().values
 boot=np.median(np.median(x[:,ix],axis=2),axis=0)
 out.append([l,np.median(np.median(x,axis=1)),*np.quantile(boot,[.025,.975]),*np.median(x,axis=0)])
print(out)
pd.DataFrame(out,columns='sel median ci_lo ci_hi r1 r2 r3 r4 r5'.split()).to_csv('sieve_ci.csv',index=False)
