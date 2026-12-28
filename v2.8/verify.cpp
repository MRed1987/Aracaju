#define RENEW_LIBRARY
#include "renew.cpp"
#undef main
struct VS{
 uint64_t chunks=0, protectedChunks=0, changed=0, furniture=0, accents=0, lights=0, windows=0, roofs=0, regions=0;
 VS& operator+=(const VS&s){chunks+=s.chunks;protectedChunks+=s.protectedChunks;changed+=s.changed;furniture+=s.furniture;accents+=s.accents;lights+=s.lights;windows+=s.windows;roofs+=s.roofs;regions+=s.regions;return *this;}
};
Bytes unchangedMetadata(Chunk& c){
 Bytes a=c.raw;if(c.light)a[c.light]=0;
 std::vector<std::pair<size_t,size_t>> parts;
 for(auto&kv:c.sec)parts.push_back({kv.second.a,kv.second.b});
 std::sort(parts.rbegin(),parts.rend());for(auto [l,r]:parts)a.erase(l,r-l);
 return a;
}
VS checkRegion(const fs::path&p,const fs::path&q){
 Bytes a=read(p),b=fs::exists(q)?read(q):a;VS v;v.regions=1;
 int rx,rz;if(sscanf(p.filename().string().c_str(),"r.%d.%d.mca",&rx,&rz)!=2)throw std::runtime_error("region name");
 for(int i=0;i<1024;i++){
  auto al=be32(a,i*4),bl=be32(b,i*4);if(bool(al)!=bool(bl))throw std::runtime_error("changed chunk membership");if(!al)continue;v.chunks++;
  bool prot=lock.count({rx*32+i%32,rz*32+i/32});if(prot)v.protectedChunks++;
  size_t ao=size_t(al>>8)*4096,bo=size_t(bl>>8)*4096;uint32_t an=be32(a,ao),bn=be32(b,bo);
  if(an==bn&&a.compare(ao,an+4,b,bo,bn+4)==0)continue;
  if(prot)throw std::runtime_error("protected chunk changed");v.changed++;
  Chunk c(decompress(a,ao+5,an-1)),d(decompress(b,bo+5,bn-1));c.parse();d.parse();
  if(c.cx!=d.cx||c.cz!=d.cz||c.sec.size()!=d.sec.size()||unchangedMetadata(c)!=unchangedMetadata(d))throw std::runtime_error("non-block metadata changed");
  auto hm=c.hm.at("WORLD_SURFACE");
  for(auto&kv:c.sec){
   auto&s=kv.second;auto&t=d.sec.at(kv.first);if(c.raw.compare(s.a,s.b-s.a,d.raw,t.a,t.b-t.a)==0)continue;
   s.decode(c.raw);t.decode(d.raw);
   for(int j=0;j<4096;j++){
    if(s.entries.at(s.v[j])==t.entries.at(t.v[j]))continue;
    int x=j%16,z=j/16%16,y=kv.first*16+j/256,hidx=z*16+x;
    int top=int((be64(c.raw,hm.first+8*(hidx/5))>>(hidx%5*12))&4095)+c.minY-1;
    auto old=s.names.at(s.v[j]),now=t.names.at(t.v[j]);
    if(wool(old)&&y==top&&now==old.substr(0,old.size()-5)+"_concrete"){v.roofs++;continue;}
    if(generatedWall(old)&&now=="minecraft:light_gray_stained_glass"&&y<top&&c.get(x,y-1,z)==old&&wall(c.get(x,y+1,z))){v.windows++;continue;}
    if(!(old==AIR||old=="minecraft:cave_air"||old=="minecraft:void_air")||y>=top)throw std::runtime_error("unexpected material change "+old+" => "+now+" y="+std::to_string(y)+" top="+std::to_string(top));
    if(now=="minecraft:light"){v.lights++;continue;}
    if(now=="minecraft:potted_fern"){v.accents++;continue;}
    if(now=="minecraft:dark_oak_stairs"||now=="minecraft:spruce_stairs"||now=="minecraft:oak_stairs"||now=="minecraft:dark_oak_slab"||now=="minecraft:smooth_quartz"||now=="minecraft:cauldron"||now=="minecraft:white_wool"||now=="minecraft:cyan_wool"||now=="minecraft:smooth_stone"||now=="minecraft:bookshelf"){v.furniture++;continue;}
    throw std::runtime_error("unexpected block "+now);
   }
  }
 }
 return v;
}
int main(int argc,char**argv){
 if(argc<4)return 1;fs::path src=argv[1],out=argv[2];std::ifstream prot(argv[3]);if(!prot)return 1;int x,z;while(prot>>x>>z)lock.insert({x,z});
 std::vector<fs::path> paths;for(auto&e:fs::directory_iterator(src))if(e.path().extension()==".mca")paths.push_back(e.path());
 std::atomic<size_t> next{0},done{0};std::atomic<int> errors{0};VS total;int ct=argc>4?std::stoi(argv[4]):4;
 std::vector<std::thread> vs;
 for(int k=0;k<ct;k++)vs.emplace_back([&]{for(;;){auto i=next.fetch_add(1);if(i>=paths.size())break;try{
  auto v=checkRegion(paths[i],out/paths[i].filename());std::lock_guard<std::mutex> g(io);total+=v;auto d=++done;if(d%100==0||d==paths.size())std::cout<<d<<"/"<<paths.size()<<" chunks="<<total.chunks<<" changes="<<total.changed<<std::endl;
 }catch(std::exception&e){++errors;++done;std::lock_guard<std::mutex> g(io);std::cerr<<paths[i]<<": "<<e.what()<<std::endl;}}});
 for(auto&t:vs)t.join();
 std::cout<<"FINAL errors="<<errors<<" chunks="<<total.chunks<<" protected="<<total.protectedChunks<<" changed_chunks="<<total.changed<<" furniture="<<total.furniture<<" accents="<<total.accents<<" lights="<<total.lights<<" windows="<<total.windows<<" roofs="<<total.roofs<<" regions="<<total.regions<<std::endl;
 return errors?2:0;
}
