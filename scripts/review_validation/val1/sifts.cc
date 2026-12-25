#include<bits/stdc++.h>
#include<sys/resource.h>
#include "nest.h"
using namespace std;using namespace hnswlib;
using Clock=chrono::steady_clock;
long ns(Clock::time_point t){return chrono::duration_cast<chrono::nanoseconds>(Clock::now()-t).count();}
int main(int ac,char**av){
int w=1;int level=atoi(av[1]);int budget=atoi(av[2]);int ext=atoi(av[3]);
vector<float>b(128000000),q(1280000);
ifstream("inputs/data/sift1m_multiattr/vector/base.1M.fbin").seekg(8).read((char*)b.data(),4*b.size());
ifstream("inputs/data/sift1m_multiattr/vector/query.10K.fbin").seekg(8).read((char*)q.data(),4*q.size());
ifstream f("inputs/data/sift1m_multiattr/attr/attrs_independent_m4_1M.csv");string line;
vector<array<int,4>>a(1000000);vector<vector<int>>rank(4,vector<int>(1000000));
for(int i=0;i<1000000;i++){getline(f,line);replace(line.begin(),line.end(),',',' ');istringstream in(line);int id;in>>id;for(int j=0;j<4;j++){in>>a[i][j];rank[j][a[i][j]]=i;}}
ifstream g("f03/sift"+to_string(level)+".csv");map<array<int,8>,int>keys;vector<array<int,8>>bounds;vector<int>ids,ix;
for(int i=0;i<3100;i++){getline(g,line);if(i<(w-1)*1800)continue;replace(line.begin(),line.end(),',',' ');istringstream in(line);int id,k;string x;in>>id>>x>>k;array<int,8>r;for(auto&v:r)in>>v;int h=keys.emplace(r,keys.size()).first->second;if(h==bounds.size())bounds.push_back(r);ids.push_back(id);ix.push_back(h);}
boxes=bounds;enabled=ext;DatasetFilters df;df.n_points=1000000;df.transposed=true;df.n_filters=keys.size();df.filter_bvs.resize(keys.size());df.base_bv=new roaring::Roaring();df.base_bv->addRange(0,1000000);
auto match=[&](int h){auto r=bounds[h];auto p=new roaring::Roaring();int j=0;for(int k=2;k<8;k+=2)if(r[k+1]-r[k]<r[j+1]-r[j])j=k;
for(int l=r[j];l<=r[j+1];l++){int i=rank[j/2][l];bool ok=true;for(int k=0;k<4;k++)if(a[i][k]<r[2*k]||a[i][k]>r[2*k+1]){ok=false;break;}if(ok)p->add(i);}return p;};
auto start=Clock::now();vector<QueryFilter> hist;
for(int i=0;i<500;i++){int h=ix[i];if(!df.filter_bvs[h])df.filter_bvs[h]=match(h);hist.emplace_back(unordered_set<int>{h},true);}
PartitionedIndexParams p;p.dataset_size=1000000;p.dim=128;p.index_vector_budget=budget;p.num_threads=1;p.ef_construction=atoi(av[4]);
L2Space sp(128);PartitionedHNSW<float,float> s(b.data(),&sp,&df,p,hist);
long build=ns(start),bytes=s._root->_hnsw->indexFileSize();for(auto u:s._nodes)if(u!=s._root)bytes+=u->_hnsw->indexFileSize();

int ef,left,right,rep;string prefix=av[5];
ofstream out(prefix+".csv");out<<"i,ef,rep,ns,path,ids\n";
ofstream(prefix+".ready")<<"ready";
ifstream pipe(prefix+".pipe");
while(pipe>>ef>>left>>right>>rep){
s.setEf(ef);for(int i=left;i<right;i++){
 int h=ix[i];auto& c=s._index_counters;auto bf=c.bruteforce_searches;auto rt=c.root_searches;
 auto t=Clock::now();bool fresh=!df.filter_bvs[h];if(fresh)df.filter_bvs[h]=match(h);
 Predicate pred(&df,QueryFilter(unordered_set<int>{h},true));auto res=s.searchKnn(&q[128*ids[i]],10,pred);
 if(fresh){delete df.filter_bvs[h];df.filter_bvs[h]=nullptr;}
 long elapsed=ns(t);out<<i<<','<<ef<<','<<rep<<','<<elapsed<<','<<(c.bruteforce_searches>bf?0:c.root_searches>rt?1:2)<<',';
 while(res.size()){out<<res.top().second<<' ';res.pop();}out<<'\n';
 }
out.flush();rusage ru{};getrusage(RUSAGE_SELF,&ru);ofstream(prefix+"."+to_string(rep))<<ru.ru_maxrss<<endl;
}}
