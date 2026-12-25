from pathlib import Path
import subprocess as sp
o=Path('val1')
s=r'''
#include<bits/stdc++.h>
#include "hnswlib/hnswlib.h"
#include "DataMaker.hpp"
#include "TreeHNSW.hpp"
using namespace std;
int main(){
 int n,d,m;string b,q,a,r,p;ifstream("pilot.cfg")>>n>>d>>m>>b>>q>>a>>r>>p;
 vector<float>base(n*d),query(10000*d);ifstream(r+"/base.attr0.fbin").seekg(8).read((char*)base.data(),base.size()*4);ifstream(q).seekg(8).read((char*)query.data(),query.size()*4);
 vector<int>key(n),value(n),orig(n);iota(key.begin(),key.end(),0);value=key;
 vector<array<int,8>> x(n);ifstream f(a);string line;for(int j=0;j<n;j++){getline(f,line);replace(line.begin(),line.end(),',',' ');istringstream in(line);int id;in>>id;for(auto&v:x[id])in>>v;orig[x[id][0]]=id;}
 RangeHNSW g(d,n,n,base.data(),key.data(),value.data(),12,64);
 ofstream out("val1/digra.csv");out<<"i,ef,ns,ids\n";
 for(int e:{64,256,1024}){ifstream ff("data/cy1.csv");int i=0;
 while(getline(ff,line)){replace(line.begin(),line.end(),',',' ');istringstream in(line);int qi,u,l[8],h[8];string tag;in>>qi>>tag>>u;for(int j=0;j<8;j++)in>>l[j]>>h[j];
 auto t=chrono::steady_clock::now();auto top=g.queryRange(query.data()+d*qi,l[0],h[0],e,e);
 vector<int>v;while(!top.empty()){int y=orig.at(top.top().second);top.pop();bool ok=true;for(int j=0;j<8;j++)if(x[y][j]<l[j]||x[y][j]>h[j])ok=false;if(ok)v.push_back(y);}
 reverse(v.begin(),v.end());if(v.size()>10)v.resize(10);
 out<<i++<<','<<e<<','<<chrono::duration_cast<chrono::nanoseconds>(chrono::steady_clock::now()-t).count()<<',';for(int y:v)out<<y<<' ';out<<'\n';
 }}}
'''
(o/'dig.cc').write_text(s)
sp.run('g++ -O3 -march=native -std=c++17 -fopenmp -DDIGRA_DYNAMIC_MODE=0 -Ival1/DIGRA val1/dig.cc -o val1/dig'.split(),check=True)
sp.run(['taskset','-c','7','val1/dig'],check=True)
print('done')
