from static import *
p=json.load(open(o/'original.json'))
tr=gt('e');assert len(tr)==3600
a=pd.read_csv(o/'queries.csv',header=None);assert a[0].nunique()==3600
def worker(name):
 return list(map(float,re.search('COST ([0-9.]+) ([0-9]+)',(o/(name+'.log')).read_text()).groups()))
plans=[]
prep=json.load(open(o/'prep.json'));assert prep['original']==p['original']
for k in (2,4,8):
 c=json.load(open(o/f'cold{k}.json'))
 for method,order in [('Frequency',c['freq']),('Span',c['span']),('Original',p['original']),('All',list(range(8)))]:
  if method=='All' and k!=8:continue
  mask=sum(1<<j for j in order[:k]);key=('cold'+str(k) if method=='Span' else 'eight')+'_'+str(mask)
  key='serial_'+str(mask)
  d,mem,_=data(key)
  load=float(re.search('LOAD ([0-9.]+)',(o/(key+'.log')).read_text())[1])
  costs=[worker((f'cold{k}' if method=='Span' else 'prep')+'build'+str(j)) for j in (range(8) if method=='Original' else order[:k])]
  plans.append([k,method,key,''.join(chr(65+j) for j in sorted(order[:k])),c['stat'] if method=='Span' else prep['stat'],dict(Span=c['span_s'],Frequency=prep['frequency_s'],Original=prep['decision_s'],All=0)[method],prep['prof03_s'] if method=='Original' else 0,sum(v[0] for v in costs),max(v[1] for v in costs)/2**20,load,c['ready_s'] if method=='Span' else prep[('orig' if method=='Original' else 'freq')+str(k)],mem,sum(p['bytes'][j] for j in order[:k])/2**30])
  for i in range(6):
   off=i*600+160
   score('sift8',[1,5][i%2],['uniform','tail','mixed'][i//2],key,method,segment(d,off,440),tr[off:off+440],140,mem,None)
pd.DataFrame(plans,columns='k method config attrs stats_s decision_s profile_s worker_s max_worker_gib load_s ready_s peak_gib index_gib'.split()).to_csv('preparation.csv',index=False)
d=table();d['k']=d.config.str.split('_').str[-1].map(lambda v:bin(int(v)).count('1'));d.to_csv('deployment_grid.csv',index=False)
z=choose(d,['k','sel','workload','family'],[99]);z.to_csv('deployment.csv',index=False)
print(z.groupby(['k','family']).agg({'qps':'median','recall':'mean','status':lambda x:sum(x=='ok')}))
print(z[(z.workload=='tail')&(z.k==2)][['family','sel','target','recall','qps','status']])
print(pd.read_csv('preparation.csv').round(3).to_string(index=False))
