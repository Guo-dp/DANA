from pathlib import Path
import numpy as np,time,subprocess as sp,os,json
from concurrent.futures import ThreadPoolExecutor
R=Path('inputs').resolve();D=R/'tmp/dana_deploy01_20261216/s8';P=R/'data/sift1m_multiattr'
x=np.loadtxt('inputs/data/sift1m_multiattr/attr/attrs_independent_m4_1M.csv',delimiter=',',dtype=int)
b=np.memmap('inputs/data/sift1m_multiattr/vector/base.1M.fbin','f4','r',offset=8).reshape(-1,128)
import sys
batch,reads,mask,h=map(int,sys.argv[1:])
if True:
 out=Path(f'val1/m{batch}_{reads}_{mask}_{h}');out.mkdir()
 t=time.perf_counter()
 for i in range(0,h*batch):x[i,1:]=x[i+500000,1:]
 np.savetxt(out/'attrs.csv',x,fmt='%d',delimiter=',')
 def one(j):
  start=time.perf_counter();ix=x[:,j+1].argsort(kind='stable')
  with open(out/f'base.attr{j}.fbin','wb') as f:np.array(b.shape,'i4').tofile(f);b[ix].tofile(f)
  with open(out/f'rank_to_original.attr{j}.ibin','wb') as f:np.array([len(ix)],'i4').tofile(f);ix.astype('i4').tofile(f)
  with open(out/f'{j}.log','w') as f:
   sp.run(['taskset','-c',str(24+j),R/'build/apps/build_static_index','-dataset','s8','-N','1000000','-dataset_path',out/f'base.attr{j}.fbin','-query_path',P/'vector/query.10K.fbin','-query_num','10','-index_path',out/f'attr{j}.dsg','-k','12','-ef_construction','64','-ef_max','160','-seed','2025'],env=dict(os.environ,OMP_NUM_THREADS='1'),stdout=f,stderr=f,check=True)
  return time.perf_counter()-start
 with ThreadPoolExecutor(4) as pool:cost=list(pool.map(one,[j for j in range(4) if mask&(1<<j)]))
 print(h,cost,time.perf_counter()-t,flush=True)
 Path(f'val1/m{batch}_{reads}_{mask}_{h}.cfg').write_text(' '.join(Path('bigsift.cfg').read_text().split()[:5]+[str(out/'attrs.csv'),str(out),str(out)]))
