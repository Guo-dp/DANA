import time,json,csv,subprocess as sp,numpy as np,os
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
src=Path('eight03.py').read_text()
exec(src[:src.index('g=np.random')])
rows=Path('data/eight.csv').read_text().splitlines()
span=np.array([[int(z) for z in v.split(',')[3:]] for v in rows]);spans=span[:,1::2]-span[:,::2]+1
name='prep';folder=o/name;folder.mkdir()
Path(name+'.cfg').write_text(' '.join([n,d,m,b,q,a,str(folder),str(folder)]))
Path('data/prep.csv').write_text('\n'.join(rows[:20])+'\n')
Path('prof03.cfg').write_text(Path('prep.cfg').read_text())
Path('data/prof03.csv').write_text(Path('data/profile.csv').read_text())
exec(src[src.index('def plan()'):src.index('def cold(')])
k=8;sel=list(range(8));t=time.perf_counter();res=plan()
s=src[src.index(' v=np.memmap'):src.index(' with ThreadPoolExecutor(k)')]
exec('\n'.join(u[1:] for u in s.splitlines()).replace("108+{2:0,4:2,8:6}[k]+sel.index(j)","32+j"))
def ready(mask,who,c):
 with open(o/f'{who}_{mask}.log','w') as f:
  p=sp.Popen(['taskset','-c',str(c),'f03/driver','prep',str(mask)],stdout=f,stderr=f)
  while p.poll() is None:
   if 'LOAD ' in (o/f'{who}_{mask}.log').read_text():break
   time.sleep(.005)
  took=time.perf_counter()-t
  assert p.wait()==0
  return took
def profile(j):
 with open(o/f'prof03_{1<<j}.log','w') as f:sp.run(['taskset','-c',str(32+j),'f03/driver','prof03',str(1<<j)],stdout=f,stderr=f,check=True)
def freq(k):
 for f in fs[:k]:f.result()
 res['freq'+str(k)]=ready((1<<k)-1,'freq',40+k)
with ThreadPoolExecutor(14) as pool:
 fs=[pool.submit(one,i) for i in range(8)]
 jobs=[pool.submit(freq,k) for k in [2,4,8]]
 for f in fs:f.result()
 start=time.perf_counter();res['built_s']=start-t
 list(pool.map(profile,range(8)))
 te=time.perf_counter()
 exec(Path('original03.py').read_text().split('te=time.perf_counter()')[1].split("(o/'original.json')")[0].replace('profile_','prof03_').replace('(o/v)','(folder/v)'))
 res.update(result)
 def orig(k):res['orig'+str(k)]=ready(sum(1<<j for j in order[:k]),'orig',52+k)
 list(pool.map(orig,[2,4,8]))
 for f in jobs:f.result()
(o/'prep.json').write_text(json.dumps(res));print(res)
