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

struct F:BaseFilterFunctor{
 array<int,4>* data;array<int,8> r;
 bool operator()(labeltype i) override {for(int k=0;k<4;k++)if(data[i][k]<r[2*k]||data[i][k]>r[2*k+1])return false;return true;}
}filter;filter.data=a.data();L2Space sp(128);auto fn=sp.get_dist_func();auto param=sp.get_dist_func_param();
auto begin=Clock::now();unique_ptr<HierarchicalNSW<float>> graph;
if(ext){graph=make_unique<HierarchicalNSW<float>>(&sp,b.size()/128,16,96);for(int i=0;i<b.size()/128;i++)graph->addPoint(&b[i*128],i);}
long build=ns(begin);

int ef,left,right,rep;string prefix=av[5];
ofstream out(prefix+".csv");out<<"i,ef,rep,ns,path,ids\n";
ofstream(prefix+".ready")<<"ready";
ifstream pipe(prefix+".pipe");
while(pipe>>ef>>left>>right>>rep){
graph->setEf(ef);for(int i=left;i<right;i++){
 auto t=Clock::now();filter.r=bounds[ix[i]];auto& r=filter.r;auto v=&q[128*ids[i]];priority_queue<pair<float,labeltype>> res;
 if(ext)res=graph->searchKnn(v,10,&filter);
 else{int j=0;for(int k=2;k<8;k+=2)if(r[k+1]-r[k]<r[j+1]-r[j])j=k;
 for(int l=r[j];l<=r[j+1];l++){int y=rank[j/2][l];if(!filter(y))continue;float z=fn(&b[y*128],v,param);if(res.size()<10||z<res.top().first){res.emplace(z,y);if(res.size()>10)res.pop();}}}
 out<<i<<','<<ef<<','<<rep<<','<<ns(t)<<",3"<<',';while(res.size()){out<<res.top().second<<' ';res.pop();}out<<'\n';
}
out.flush();rusage ru{};getrusage(RUSAGE_SELF,&ru);ofstream(prefix+"."+to_string(rep))<<ru.ru_maxrss<<endl;
}}
