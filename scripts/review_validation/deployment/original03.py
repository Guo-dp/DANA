from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import subprocess as sp,json,numpy as np,time,csv
o=Path('f03')
def run(name,mask,c):
 with open(o/f'{name}_{mask}.log','w') as f:sp.run(['taskset','-c',str(c),'f03/driver',name,str(mask)],stdout=f,stderr=f,check=True)
 print(name,mask)
while not all('COST' in (o/f'build{j}.log').read_text() for j in range(8)):time.sleep(10)
start=time.perf_counter()
with ThreadPoolExecutor(8) as pool:list(pool.map(lambda j:run('profile',1<<j,32+j),range(8)))
te=time.perf_counter()
D=np.array([[int(r['dist']) for r in csv.DictReader(open(o/f'profile_{1<<j}.csv')) if r['ef']=='512'] for j in range(8)]).T
X=np.loadtxt('data/profile.csv',delimiter=',',usecols=range(3,19),dtype=int);X=X[:,1::2]-X[:,::2]+1
cost=np.array([sum((o/v).stat().st_size for v in [f'attr{j}.dsg',f'base.attr{j}.fbin',f'rank_to_original.attr{j}.ibin']) for j in range(8)])
def dist(js):
 j=np.where(np.isin(np.arange(8),js),X,1e9).argmin(1)
 return D[np.arange(len(X)),j].mean()
order=[];best=1000000
for _ in range(8):
 j=max(set(range(8))-set(order),key=lambda j:(best-dist(order+[j]))/cost[j]);order.append(j);best=dist(order)
result=dict(original=order,profile_s=te-start,decision_s=time.perf_counter()-te,bytes=cost.tolist())
(o/'original.json').write_text(json.dumps(result));print(result)
masks=sorted(set(sum(1<<j for j in order[:b]) for b in (2,4,8))|{3,15})
with ThreadPoolExecutor(3) as pool:list(pool.map(lambda z:run('eight',z[1],32+z[0]),enumerate(masks)))
