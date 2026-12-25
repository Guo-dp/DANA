// One process = one physical deployment. Only the query API is timed.
#include <bits/stdc++.h>
#include <sys/resource.h>
#include <unistd.h>
#ifdef IR
#include "iRG_search_multi.h"
using Graph=iRangeGraph_multi::iRangeGraph_Search_Multi<float>;
using Store=iRangeGraph_multi::DataLoader;
#else
#define main oldmain
#include "query_multi_dsg_benchmark.cc"
#undef main
struct Filter: hnswlib::BaseFilterFunctor{
    const DataWrapper& d; const MultiRangeQuery& q;
    Filter(const DataWrapper& data,const MultiRangeQuery& f):d(data),q(f){}
    bool operator()(hnswlib::labeltype id)override{return d.passFilter(id,q);}
};
static hnswlib::DISTFUNC<float> original;
static size_t calls=0;
static float counted(const void* a,const void* b,const void* c){ ++calls;return original(a,b,c); }
#endif
using namespace std;
struct Test{int q,w;vector<pair<int,int>> b;};
struct Run{int i,ef1,ef2,rep,seed;string tag;};
long rss(){
    long n,k; ifstream in("/proc/self/statm");in>>n>>k;return k*sysconf(_SC_PAGESIZE)/1024;
}
long peak(){rusage u{};getrusage(RUSAGE_SELF,&u);return u.ru_maxrss;}
int main(int argc,char**argv){
    if(argc!=4)throw runtime_error("backend mask stem");
    string kind=argv[1],mask=argv[2],stem=argv[3];
    if(filesystem::exists(stem+".csv"))throw runtime_error("exists");

    string base,qp,path;ifstream cfg(kind+".cfg");cfg>>base>>qp>>path;string ir=path+"/";
    ifstream inp("data/"+kind+".csv");
    string line;
    vector<Test> tests;
    while(getline(inp,line)){
        replace(line.begin(),line.end(),',',' ');
        istringstream ss(line);
        Test t;int temp;string tag;ss>>t.q>>tag>>temp;t.b.resize(4);
        for(auto& p:t.b)ss>>p.first>>p.second;
        if(!ss)throw runtime_error("filters");
        tests.push_back(t);
    }
uint64_t bytes=0;
    vector<unique_ptr<Store>> stores(4);
    vector<unique_ptr<Graph>> graphs(4);
    for(char c:mask){
        int j=c-'A';
        stores[j]=make_unique<Store>();auto& d=*stores[j];
        d.query_K=10;d.LoadQuery(qp);d.LoadData(base);
        for(int a=0;a<4;++a)d.LoadAttribute(ir+"a"+to_string(a)+".bin");
        d.Sort_by_Attr(j);
        auto path=ir+"attr"+to_string(j)+".irg";
        graphs[j]=make_unique<Graph>(path,&d,12);graphs[j]->setprob();
        bytes+=filesystem::file_size(path);
    }

int ef,left,right,rep;std::string prefix=argv[3];
std::ofstream out(prefix+".csv");out<<"i,ef,rep,ns,path,ids\n";
std::ofstream(prefix+".ready")<<"ready";
std::ifstream pipe(prefix+".pipe");
while(pipe>>ef>>left>>right>>rep){

 for(int i=left;i<right;i++){
 auto&t=tests.at(i);auto start=chrono::steady_clock::now();int a=0;
 for(char c:mask){int j=c-65;if(t.b[j].second-t.b[j].first<t.b[a].second-t.b[a].first)a=j;}
 auto&g=*graphs[a];g.purepost=true;compare_seed=compare_rng=i+261218;
 auto [lo,hi]=t.b[a];auto nodes=g.tree->range_filter(g.tree->root,lo,hi);
 auto res=g.TopDown_search(stores[a]->query_points.at(t.q).data(),ef,10,lo,hi,12,t.b,nodes);
 auto elapsed=chrono::duration_cast<chrono::nanoseconds>(chrono::steady_clock::now()-start).count();
 out<<i<<','<<ef<<','<<rep<<','<<elapsed<<",5,";while(res.size()){out<<res.top().second<<' ';res.pop();}out<<'\n';
 }

out.flush();rusage ru{};getrusage(RUSAGE_SELF,&ru);std::ofstream(prefix+"."+std::to_string(rep))<<ru.ru_maxrss<<std::endl;
}}
