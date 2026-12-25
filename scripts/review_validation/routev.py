from pathlib import Path
import numpy as np,time,subprocess as sp
from concurrent.futures import ThreadPoolExecutor
R=Path('inputs').resolve()
o=Path('val1')
s=Path('f03/driver.cc').read_text().replace('f03/','val1/').replace('128,512,1024','64,128,256,512,1024,2048')
(o/'route.cc').write_text(s)
sp.run(('g++ -O3 -march=native -fopenmp -std=c++17 -I@/apps/static -I@/include -I@/src -I@/include/utils val1/route.cc @/build/libdsg_core.a @/build/src/utils/libUTIL.a -o val1/route').replace('@',str(R)).split(),check=True)
rng=np.random.default_rng(18437);qs=iter(rng.permutation(10000));lines=[]
for w in range(7):
 for sel in [.01,.05]:
  for i in range(500):
   j=i%4 if w in (0,1,3) else rng.choice(4,p=[.45,.3,.15,.1]) if w in (2,4) else (w-5 if i%10 else (w-4)%4)
   x=np.full(4,.8)
   if w==0:x[:]=sel**.25
   elif w==3 or (w==4 and i%2):x[j]=(sel/.64/1.1)**.5;x[j^1]=x[j]*1.1
   else:x[j]=sel/.512
   width=np.rint(1e6*x).astype(int);lo=rng.integers(0,1000001-width)
   lines.append(','.join(map(str,[next(qs),'x',0,*np.stack([lo,lo+width-1],1).ravel()])))
(o/'routes.csv').write_text('\n'.join(lines)+'\n')
def truth(ds):
 name='rv'+ds
 cfg=Path('big'+ds+'.cfg').read_text().split();cfg[-1]='val1/'+ds
 Path(name+'.cfg').write_text(' '.join(cfg))
 Path('data/'+name+'.csv').write_bytes((o/'routes.csv').read_bytes())
 sp.run(['taskset','-c',str(12+(ds=='deep')),'large02/'+ds+'gt',o/'routes.csv',o/(name+'gt.csv')],check=True)
 print(name,'truth')
def test(z):
 i,(ds,m)=z
 while not all('Index saved' in (o/f'{ds}{j}.log').read_text() for j in range(4)):time.sleep(10)
 with open(o/f'rv{ds}_{m}.log','w') as f:sp.run(['taskset','-c',str(80+i),'val1/route','rv'+ds,str(m)],stdout=f,stderr=f,check=True)
 print(ds,m)
with ThreadPoolExecutor(12) as p:
 gt=[p.submit(truth,ds) for ds in ['deep','sift']]
 list(p.map(test,enumerate((ds,m) for ds in ['deep','sift'] for m in [1,2,4,8,15])))
 for f in gt:f.result()
