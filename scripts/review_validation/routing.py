import pandas as pd,numpy as np,csv,itertools
from pathlib import Path
V=Path('val1');X=pd.read_csv(V/'routes.csv',header=None);assert X[0].nunique()==7000
x=X.values[:,3:].astype(int);x=x[:,1::2]-x[:,::2]+1
W=['equal','rotate','tail','overlap','mixed','A','B']
G=[64,128,256,512,1024,2048]
R=[];J=[];L=[]
for ds in ['sift','deep']:
 gt=[(int(k),set(map(int,l.split())),set(map(int,h.split()))) for k,l,h in csv.reader(open(V/f'rv{ds}gt.csv'))]
 assert min(g[0] for g in gt)>10
 def load(m):
  d=pd.read_csv(V/f'rv{ds}_{m}.csv').fillna({'ids':''});assert len(d)==42000
  def hit(i,ids):
   _,a,b=gt[i];u=set(map(int,ids.split()));return (len(a&u)+min(10-len(a),len(b&u)))/10
  return np.array([[hit(i,v),z,t] for i,v,z,t in zip(d.i,d.ids,d.dist,d.ns)]).reshape(6,-1,3).transpose(1,0,2)
 a=np.stack([load(m) for m in [1,2,4,8]],axis=1);full=load(15)
 def block(w):return np.arange((W.index(w)*2+lev)*500,(W.index(w)*2+lev+1)*500)
 def route(ix,mask):
  j=np.where(np.isin(range(4),mask),x[ix],1e9).argmin(1);return a[ix,j]
 def choose(options):
  def key(q):
   r,d,t=q[1].mean(0)
   return (r<y-1e-9,d if r>=y-1e-9 else -r,d)
  return min(options,key=key)
 def masks(train):
  top=x[train].argmin(1);freq=np.argsort(-np.bincount(top,minlength=4),kind='stable')[:2].tolist()
  span=[];orig=[]
  for _ in range(2):
   span.append(min(set(range(4))-set(span),key=lambda j:x[train][:,span+[j]].min(1).mean()))
   cost=lambda m:route(train,m)[:,3,1].mean()
   base=cost(orig) if orig else np.mean([gt[i][0] for i in train])
   size=lambda j:int((V/f'rv{ds}_{1<<j}.log').read_text().splitlines()[-1].split()[0])
   orig.append(max(sorted(set(range(4))-set(orig)),key=lambda j:(base-cost(orig+[j]))/size(j)))
  return dict(Frequency=freq,Span=span,Original=orig,All=list(range(4)))
 def names(m):return ''.join('ABCD'[j] for j in sorted(m))
 def emit(dst,label,w,q,ix):
  tag,v,t=q;r,d,ns=t.mean(0);vr=v[:,0].mean()
  dst.append([ds,sel,w,y,label,tag,vr,r,d,1e9/ns,min(vr,r)>=y-1e-9,np.mean([gt[i][0] for i in ix])])
 for lev,sel in enumerate([1,5]):
  for y in [.95,.99]:
   for w in W[:4]:
    ix=block(w);tr=ix[:120];v=ix[120:220];t=ix[220:]
    fixed=[('ABCD'[j]+'-'+str(G[e]),a[v,j,e],a[t,j,e]) for j in range(4) for e in range(6)]
    adapt=[]
    for j in range(4):
     easy=x[:,j]==x.min(1)
     for e,f in itertools.combinations_with_replacement(range(6),2):
      adapt.append(('ABCD'[j]+'-'+str(G[e])+'/'+str(G[f]),a[v,j,np.where(easy[v],e,f)],a[t,j,np.where(easy[t],e,f)]))
    span=masks(tr)['Span']
    def opts(d,m):return [(m+'-'+str(G[e]),d[v,e],d[t,e]) for e in range(6)]
    def oracle(i):
     z=a[i];j=np.lexsort((z[:,:,:,1],-z[:,:,:,0]),axis=1)[:,0,:];return z[np.arange(len(i))[:,None],j,np.arange(6)]
    for label,options in [('Single-A',fixed[:6]),('BestFixed',fixed),('Adaptive',adapt),('MinSpan',opts(full,'ABCD')),('Span2',opts(route(np.arange(len(x)),span),names(span))),('Oracle',[(str(G[e]),oracle(v)[:,e],oracle(t)[:,e]) for e in range(6)])]:
     emit(R,label,w,choose(options),t)
    if y==.95:
     for e,ef in enumerate(G):
      for j,z in enumerate([a[t,k,e] for k in range(4)]+[full[t,e]]):L.append([ds,sel,w,ef,'ABCDM'[j],*z.mean(0)])
   for src,dst in [('rotate','rotate'),('tail','tail'),('tail','rotate'),('overlap','mixed'),('A','B')]:
    u=block(src);tr=u[:120];v=u[120:220];t=block(dst)[220:]
    for label,m in masks(tr).items():
     z=route(np.r_[v,t],m)
     emit(J,label,src+'->'+dst,choose([(names(m)+'-'+str(G[e]),z[:100,e],z[100:,e]) for e in range(6)]),t)
    options=[]
    for m in itertools.combinations(range(4),2):
     z=route(t,m)
     options.extend((names(m)+'-'+str(G[e]),z[:,e],z[:,e]) for e in range(6))
    emit(J,'TestOracle2',src+'->'+dst,choose(options),t)
for rows,name in [(R,'routing'),(J,'shift')]:
 d=pd.DataFrame(rows,columns='ds sel workload target method point val recall dist qps_proxy ok legal'.split())
 d.to_csv(name+'.csv',index=False)
 print(d.groupby('method').ok.sum())
pd.DataFrame(L,columns='ds sel workload ef method recall dist ns'.split()).to_csv('same_ef.csv',index=False)
