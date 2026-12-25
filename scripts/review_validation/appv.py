from pathlib import Path
import subprocess as sp
from concurrent.futures import ThreadPoolExecutor
R=Path('inputs').resolve()
s=Path('f03/driver.cc').read_text().replace('f03/','val1/').replace('128,512,1024','1024,2048,4096,8192').replace('rep<1','rep<2').replace('i=0;i<cases','i=300;i<cases').replace('ns,dist,ids','ns,trigger,ids')
s=s.replace('auto dist=g.last_distance_eval_count();',r'''bool dist=rep&&ids.size()<10;
if(dist){
 int j=0;for(int k=1;k<m;++k)if(rankRangeWidth(data,t.filter,k)<rankRangeWidth(data,t.filter,j))j=k;
 auto span=data.valueRangeToRankRange(j,t.filter.bounds[j].low,t.filter.bounds[j].high);
 std::priority_queue<std::pair<double,unsigned>> h;
 for(int r=int(span.first);r<=int(span.second)&&r<n;r++){
  unsigned id=data.rankToOriginal(j,r);if(!data.passFilter(id,t.filter))continue;
  double l=0;for(int z=0;z<dim;z++){double u=double(data.nodes[id][z])-data.querys[t.query_idx][z];l+=u*u;}
  if(h.size()<10||l<h.top().first){h.emplace(l,id);if(h.size()>10)h.pop();}
 }
 ids.clear();while(!h.empty()){ids.push_back(h.top().second);h.pop();}
}''').replace('    for(int ef:',r'''    if(fixed==7){std::ofstream ck("val1/bounds.csv");for(auto &t:cases){for(int j=0;j<m;j++){auto z=data.valueRangeToRankRange(j,t.filter.bounds[j].low,t.filter.bounds[j].high);ck<<z.first<<','<<z.second<<',';}ck<<t.query_idx<<'\n';}}
    for(int ef:''')
Path('val1/app.cc').write_text(s)
sp.run(('g++ -O3 -march=native -fopenmp -std=c++17 -I@/apps/static -I@/include -I@/src -I@/include/utils val1/app.cc @/build/libdsg_core.a @/build/src/utils/libUTIL.a -o val1/app').replace('@',str(R)).split(),check=True)
def one(mask):
 with open(f'val1/app{mask}.log','w') as f:sp.run(['taskset','-c',str(14+mask),'val1/app','app03',str(mask)],stdout=f,stderr=f,check=True)
 print(mask)
with ThreadPoolExecutor(5) as p:list(p.map(one,[1,2,4,3,7]))
