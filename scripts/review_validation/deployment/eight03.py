import numpy as np,time,subprocess as sp,os,json
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
R=Path('inputs').resolve()
o=Path('f03');n,d,m,b,q,a,r,p=Path('eight.cfg').read_text().split()
g=np.random.default_rng(2612189);v=g.permutation(10000);rows=[];spans=[]
for w in range(3):
 for sel in [.01,.05]:
  for i in range(600):
   j=i%8 if w==0 else g.choice(8,p=np.array([24,20,16,14,10,8,5,3])/100)
   pair=w==1 or (w==2 and i%2)
   h=np.ones(8)
   if pair:h[j]=np.sqrt(sel/1.1);h[j^1]=1.1*h[j]
   else:h[j]=sel/.6;h[(j+3)%8]=.6
   width=np.rint(1e6*h).astype(int);low=g.integers(0,1000001-width)
   rows.append(','.join(map(str,[v[len(rows)],'x',0,*np.stack([low,low+width-1],1).ravel()])))
   spans.append(width)
for name,ls in [('eight',rows),('profile',[r for i,r in enumerate(rows) if i%600<160])]:
 Path('data/'+name+'.csv').write_text('\n'.join(ls)+'\n')
Path('profile.cfg').write_text(Path('eight.cfg').read_text())
(o/'queries.csv').write_text(Path('data/eight.csv').read_text())
def gt():
 s=Path('large02/siftgt.cc').read_text().replace(Path('bigsift.cfg').read_text().split()[5],a).replace('array<int,4>','array<int,8>').replace('rank(4,','rank(8,').replace('j<4;','j<8;').replace('z<4;','z<8;').replace('r[8]','r[16]').replace('l<8;','l<16;')
 Path('f03/egt.cc').write_text(s)
 sp.run(['g++','-O3','-march=native','-std=c++17','-I'+str(next(Path('.').glob('SIEVE*/hnswtest/hnswlib'))),'f03/egt.cc','-o','f03/egt'],check=True)
 sp.run(['taskset','-c','107','f03/egt','data/eight.csv','f03/egt.csv'],check=True)
def plan():
 st=time.perf_counter();attrs=np.loadtxt(a,dtype=int,delimiter=',')[:,1:]
 stats=np.array([np.sort(u) for u in attrs.T])
 tr=np.array([[int(y) for y in row.split(',')[3:]] for i,row in enumerate(rows) if i%600<160])
 x=np.stack([u.searchsorted(tr[:,2*j+1],side='right')-u.searchsorted(tr[:,2*j]) for j,u in enumerate(stats)],1)
 assert np.array_equal(x,np.array(spans)[np.arange(3600)%600<160])
 ts=time.perf_counter();f=np.argsort(-np.bincount(x.argmin(1),minlength=8),kind='stable').tolist()
 tf=time.perf_counter();span=[];best=np.full(len(x),1000000)
 for i in range(8):
  j=min(set(range(8))-set(span),key=lambda j:np.minimum(best,x[:,j]).sum());span.append(j);best=np.minimum(best,x[:,j])
 te=time.perf_counter()
 return dict(stat=ts-st,freq=f,span=span,frequency_s=tf-ts,span_s=te-tf)
def cold(k):
 t=time.perf_counter();res=plan();sel=res['span'][:k];name='cold'+str(k);folder=o/name;folder.mkdir()
 Path(name+'.cfg').write_text(' '.join([n,d,m,b,q,a,str(folder),str(folder)]))
 Path('data/'+name+'.csv').write_text(Path('data/eight.csv').read_text())
 v=np.memmap(b,'f4','r',offset=8).reshape(-1,128)
 X=np.loadtxt(a,dtype=int,delimiter=',')[:,1:]
 def one(j):
  ix=X[:,j].argsort();path=folder/f'base.attr{j}.fbin'
  with open(path,'wb') as f:np.array(v.shape,'i4').tofile(f);v[ix].tofile(f)
  with open(folder/f'rank_to_original.attr{j}.ibin','wb') as f:np.array([len(ix)],'i4').tofile(f);ix.astype('i4').tofile(f)
  with open(o/f'{name}build{j}.log','w') as f:
   sp.run(['taskset','-c',str(108+{2:0,4:2,8:6}[k]+sel.index(j)),'/usr/bin/time','-f','COST %e %M',R/'build/apps/build_static_index','-dataset','s8','-N',n,'-dataset_path',path,'-query_path',q,'-query_num','10','-index_path',folder/f'attr{j}.dsg','-k','12','-ef_construction','64','-ef_max','160','-seed','2025'],stdout=f,stderr=f,check=True)
 with ThreadPoolExecutor(k) as p:list(p.map(one,sel))
 mask=sum(1<<j for j in sel);res['before_load']=time.perf_counter()-t
 with open(o/f'{name}_{mask}.log','w') as f:
  proc=sp.Popen(['taskset','-c',str(108+{2:0,4:2,8:6}[k]),'f03/driver',name,str(mask)],stdout=f,stderr=f)
  while proc.poll() is None:
   if 'LOAD ' in (o/f'{name}_{mask}.log').read_text():
    res['ready_s']=time.perf_counter()-t;break
   time.sleep(.01)
  (o/(name+'.json')).write_text(json.dumps(res));assert proc.wait()==0
print(plan())
with ThreadPoolExecutor(4) as p:
 fut=p.submit(gt);list(p.map(cold,[2,4,8]));fut.result()
