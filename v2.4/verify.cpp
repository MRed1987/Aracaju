#define main build_main
#include "interiors.cpp"
#undef main
struct VStats{uint64_t total=0, changed=0, edits=0, protectedChunks=0,regions=0, nonair=0;VStats& operator+=(const VStats& s){total+=s.total;changed+=s.changed;edits+=s.edits;protectedChunks+=s.protectedChunks;regions+=s.regions;nonair+=s.nonair;return *this;}};
VStats verifyRegion(const fs::path& a,const fs::path& b){
 Bytes A=read(a),B=read(b);int rx,rz;sscanf(a.filename().string().c_str(),"r.%d.%d.mca",&rx,&rz);VStats v;v.regions=1;
 for(int i=0;i<1024;i++){
  auto al=be32(A,i*4),bl=be32(B,i*4);if(bool(al)!=bool(bl))throw std::runtime_error("chunk presence");if(!al)continue;v.total++;
  size_t ao=size_t(al>>8)*4096,bo=size_t(bl>>8)*4096;uint32_t an=be32(A,ao),bn=be32(B,bo);
  bool changed=an!=bn||A.compare(ao,an+4,B,bo,bn+4)!=0;
  bool prot=lock.count({rx*32+i%32,rz*32+i/32});if(prot){v.protectedChunks++;if(changed)throw std::runtime_error("protected chunk changed");}
  if(!changed)continue;v.changed++;
  Chunk c(decompress(A,ao+5,an-1)),d(decompress(B,bo+5,bn-1));c.parse();d.parse();
  if(c.cx!=d.cx||c.cz!=d.cz||c.sec.size()!=d.sec.size()||c.hm.size()!=d.hm.size())throw std::runtime_error("chunk structural metadata");
  for(auto&kv:c.hm){auto x=kv.second,y=d.hm.at(kv.first);if(x.second!=y.second||c.raw.compare(x.first,x.second*8,d.raw,y.first,y.second*8)!=0)throw std::runtime_error("heightmap changed");}
  auto hm=c.hm.at("WORLD_SURFACE");
  for(auto&kv:c.sec){auto& s=kv.second;auto& t=d.sec.at(kv.first);
   if(c.raw.compare(s.a,s.b-s.a,d.raw,t.a,t.b-t.a)==0)continue;
   s.decode(c.raw);t.decode(d.raw);
   for(int j=0;j<4096;j++){
    if(s.entries.at(s.v[j])==t.entries.at(t.v[j]))continue;
    int x=j%16,z=j/16%16,y=kv.first*16+j/256;int hidx=z*16+x;
    int top=((be64(c.raw,hm.first+8*(hidx/5))>>(hidx%5*12))&4095)+c.minY-1;
    auto old=s.names.at(s.v[j]),now=t.names.at(t.v[j]);
    if(y>=top)throw std::runtime_error("changed top surface");
    if(!clear(old)){
     if(now!="minecraft:ladder"||!floorMat(old))throw std::runtime_error("unexpected replacement: "+old+" => "+now);
     v.nonair++;
    }
    bool allowed=now=="minecraft:ladder"||now=="minecraft:light"||has(now,"_carpet")||has(now,"_stairs")||has(now,"_slab")||has(now,"stripped_")||now=="minecraft:bookshelf"||now=="minecraft:smooth_quartz"||now=="minecraft:cartography_table"||now=="minecraft:polished_andesite"||now=="minecraft:crafting_table"||now=="minecraft:smooth_stone"||now=="minecraft:flower_pot";
    if(!allowed)throw std::runtime_error("unexpected new block "+now);
    v.edits++;
   }
  }
 }
 return v;
}
int main(int argc,char**argv){
 fs::path orig=argv[1],built=argv[2];std::ifstream prot(argv[3]);int x,z;while(prot>>x>>z)lock.insert({x,z});
 std::vector<fs::path> paths;for(auto&e:fs::directory_iterator(orig))if(e.path().extension()==".mca")paths.push_back(e.path());
 // manual changes already on disk: compare generic output against original copy of the
 // affected regions, extracted from the base ZIP to original_manual.
 fs::path manual=argv[4];std::atomic<size_t> next{0},done{0};std::atomic<int> err{0};std::vector<std::thread> vs;VStats total;
 for(int k=0;k<7;k++)vs.emplace_back([&]{for(;;){auto i=next.fetch_add(1);if(i>=paths.size())break;
  try{auto p=paths[i],q=built/p.filename();if(fs::exists(manual/p.filename()))p=manual/p.filename();VStats v;
    if(fs::exists(q))v=verifyRegion(p,q);else{Bytes b=read(p);int rx,rz;sscanf(p.filename().string().c_str(),"r.%d.%d.mca",&rx,&rz);v.regions=1;for(int j=0;j<1024;j++)if(be32(b,j*4)){v.total++;if(lock.count({rx*32+j%32,rz*32+j/32}))v.protectedChunks++;}}
    std::lock_guard<std::mutex> g(io);total+=v;auto n=++done;if(n%100==0||n==paths.size())std::cout<<n<<"/"<<paths.size()<<" chunks="<<total.total<<" changed="<<total.changed<<" edits="<<total.edits<<" protected="<<total.protectedChunks<<std::endl;
  }catch(std::exception&e){++err;++done;std::lock_guard<std::mutex> g(io);std::cerr<<paths[i]<<": "<<e.what()<<std::endl;}
 }});
 for(auto&t:vs)t.join();
 std::cout<<"FINAL errors="<<err<<" regions="<<total.regions<<" chunks="<<total.total<<" changed="<<total.changed<<" edits="<<total.edits<<" protected="<<total.protectedChunks<<" ladder_floor_replacements="<<total.nonair<<std::endl;
 return err?2:0;
}
