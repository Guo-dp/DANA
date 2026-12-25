from pathlib import Path
import os,time,csv,random,json,subprocess as sp
from concurrent.futures import ThreadPoolExecutor
def main(ds):
 cpu=10+(ds=='deep')
 rng=random.Random(3984+cpu)
 names=[f'{ds}{l}_{b}' for l in (1,5,10) for b in (0,1050000,2000000,4000000)]+['re'+ds+k for k in ['std3','std15','lite1','irABC','irABCD']]
 path=lambda n:Path('val1/'+n)
 while not all(path(n+'.ready').exists() for n in names):
  print(ds,'waiting',[n for n in names if not path(n+'.ready').exists()]);time.sleep(15)
 pipes={};seq=0
 for name in names:
  pid=[int(p.split()[0]) for p in sp.check_output(['ps','-eo','pid,args'],text=True).splitlines() if p.endswith(' val1/'+name) and p.split()[1].startswith('val1/')]
  assert len(pid)==1,(name,pid)
  os.sched_setaffinity(pid[0],{cpu});pipes[name]=open(path(name+'.pipe'),'w')
 logs={n:open(path(n+'.csv')) for n in names}
 for n in names:logs[n].readline() if path(n+'.csv').stat().st_size else None
 def run(name,ef,lo,num):
  nonlocal seq
  seq+=1;done=path(name+'.'+str(seq))
  print(ef,lo,lo+num,seq,file=pipes[name],flush=True)
  start=time.time()
  while not done.exists() or not done.stat().st_size:
   if time.time()-start>400:raise RuntimeError((name,ef,lo))
   time.sleep(.005)
  z=[]
  while len(z)<num:
   line=logs[name].readline()
   if line.startswith('i,'):continue
   u=line.strip().split(',');assert int(u[2])==seq and int(u[0])==lo+len(z),(name,line)
   z.append((int(u[3]),set(map(int,u[-1].split()))))
  return seq,int(done.read_text())/2**20,z
 out=open(path(ds+'_order.csv'),'w');print('sel,w,target,cap,family,name,ef,rep,seq,gib,recall,qps,cpu',file=out)
 for l in [1,5,10]:
  gt=[(set(map(int,a.split())),set(map(int,b.split()))) for n,a,b in csv.reader(open('f03/'+ds+str(l)+'gt.csv'))]
  for w,off in [('N3',500),('N5',1800)]:
   def job(n,e,delta,size):
    start=(3100*[1,5,10].index(l) if n.startswith('re') else 0)+off+delta
    seq,gib,z=run(n,e,start,size)
    hits=0
    for i,(ns,u) in enumerate(z):
     a,b=gt[off+delta+i];hits+=len(a&u)+min(10-len(a),len(b&u))
    return seq,gib,hits/size/10,1e9*size/sum(t for t,u in z)
   choices={}
   for row in csv.DictReader(open('val1/frozen.csv')):
    if row['ds']!=ds or int(row['sel'])!=l or row['workload']!=w or int(row['cap'])<8 or row['family']=='Exact':continue
    fam=row['family'];cfg=row['config'];name='re'+cfg.replace('_','') if fam=='DANA' else ds+str(l)+'_'+('0' if fam=='HNSW' else cfg.split('_')[1])
    choices[float(row['target']),int(row['cap']),fam]=(name,int(float(row['ef'])))
   cand={}
   for mask in ['ABC','ABCD']:
    n='re'+ds+'ir'+mask
    for ef in [80,200,400]:cand[n,ef]=job(n,ef,0,300)
   print(ds,l,w,cand)
   for y in [.95,.99]:
    for cap in [8,16]:
     opts=[k for k in cand if cand[k][1]<=cap]
     if opts:choices[y,cap,'IR']=max(opts,key=lambda k:(cand[k][2]>=y,cand[k][3] if cand[k][2]>=y else cand[k][2]))
   tasks=sorted(set(choices.values()))
   for n,e in tasks:job(n,e,270,10)
   for rep in range(5):
    rng.shuffle(tasks)
    for n,e in tasks:
     res=job(n,e,300,200)
     for (y,cap,fam),pair in choices.items():
      if pair==(n,e):print(l,w,y,cap,fam,n,e,rep,*res,cpu,sep=',',file=out,flush=True)
    print(ds,l,w,rep,flush=True)
 for pipe in pipes.values():pipe.close()
with ThreadPoolExecutor(2) as p:list(p.map(main,['sift','deep']))
