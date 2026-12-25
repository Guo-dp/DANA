#define main legacy_main
#include "query_multi_dsg_benchmark.cc"
#undef main
#include <filesystem>
#include <random>
#include <numeric>
#include <sys/resource.h>

int main(int argc,char** argv) {
    if(argc!=3) throw std::runtime_error("dataset, single attribute ID or -1 for full");
    std::string name=argv[1], root="data/"+name;
    int fixed=std::stoi(argv[2]);
    int n,dim,m;
    std::string base,qp,attr,ordered,index;
    std::ifstream cfg(name+".cfg");
    if(!(cfg>>n>>dim>>m>>base>>qp>>attr>>ordered>>index) || fixed>=256) throw std::runtime_error("config");
    std::string stem="val1/"+name+std::string("_")+(fixed<0?"all":std::to_string(fixed));
    if(std::filesystem::exists(stem+".csv")) throw std::runtime_error("existing results");
    auto begin_load=std::chrono::steady_clock::now();DataWrapper data(10000,10,name,n);
    data.readData(base,qp);
    data.readAttributes(attr,m);
    auto cases=readFilters(root+".csv",m);
    std::vector<std::unique_ptr<DataWrapper>> ranked(m);
    std::vector<std::unique_ptr<hnswlib::L2Space>> spaces(m);
    std::vector<std::unique_ptr<dsg::DynamicSegmentGraph>> graphs(m);
    std::vector<std::vector<unsigned>> maps(m);
    uint64_t bytes=0,other=0;
    for(int a=0;a<m;++a){
        if(!(fixed&(1<<a))) continue;
        auto suffix="/base.attr"+std::to_string(a)+".fbin";
        auto b=ordered+suffix, p=index+"/attr"+std::to_string(a)+".dsg";
        auto r=ordered+"/rank_to_original.attr"+std::to_string(a)+".ibin";
        auto d=std::make_unique<DataWrapper>(10000,10,name,n);
        d->readData(b,qp);
        auto s=std::make_unique<hnswlib::L2Space>(dim);
        auto g=std::make_unique<dsg::DynamicSegmentGraph>(s.get(),d.get());
        g->load(p);
        g->setQueryTopK(10);
        maps[a]=readRankMapping(r);
        if(int(maps[a].size())!=n || int(d->data_dim)!=dim) throw std::runtime_error("shape");
        for(int i=0;i<n;++i){
            auto id=maps[a][i];
            if(id!=data.rankToOriginal(a,i)) throw std::runtime_error("rank");
            for(int k=0;k<dim;++k)
                if(d->nodes[i][k]!=data.nodes[id][k]) throw std::runtime_error("vector");
        }
        bytes+=std::filesystem::file_size(p);
        other+=std::filesystem::file_size(b)+std::filesystem::file_size(r);
        ranked[a]=std::move(d); spaces[a]=std::move(s); graphs[a]=std::move(g);
    }
    std::cerr<<"LOAD "<<std::chrono::duration<double>(std::chrono::steady_clock::now()-begin_load).count()<<std::endl;std::ofstream out(stem+".csv");out<<"i,ef,rep,ns,trigger,ids\n";
    if(fixed==7){std::ofstream ck("val1/bounds.csv");for(auto &t:cases){for(int j=0;j<m;j++){auto z=data.valueRangeToRankRange(j,t.filter.bounds[j].low,t.filter.bounds[j].high);ck<<z.first<<','<<z.second<<',';}ck<<t.query_idx<<'\n';}}
    for(int ef:{1024,2048,4096,8192}){
      for(auto& g:graphs)if(g)g->setSearchEf(ef);
      for(int rep=0;rep<2;rep++)for(int i=300;i<cases.size();i++){
        auto& t=cases[i];auto begin=std::chrono::steady_clock::now();
        int fixed=-1,best=1000001;for(int j=0;j<m;j++)if(graphs[j]){
        int width=rankRangeWidth(data,t.filter,j);if(width<best){best=width;fixed=j;}}
        auto& g=*graphs[fixed];auto b=data.valueRangeToRankRange(fixed,t.filter.bounds[fixed].low,t.filter.bounds[fixed].high);
        g.rangeSearchMultiDsg(data.querys.at(t.query_idx),{int(b.first),int(b.second)},t.filter,&data,maps[fixed]);
        auto ids=g.returned_nns;bool dist=rep&&ids.size()<10;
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
}
        auto ns=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-begin).count();
        out<<i<<','<<ef<<','<<rep<<','<<ns<<','<<dist<<',';for(auto id:ids)out<<id<<' ';out<<'\n';
      }
    }
    rusage ru{};getrusage(RUSAGE_SELF,&ru);std::cerr<<bytes+other<<" "<<ru.ru_maxrss<<std::endl;
}
