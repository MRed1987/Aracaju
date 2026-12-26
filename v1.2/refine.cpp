#include <algorithm>
#include <array>
#include <atomic>
#include <chrono>
#include <cstdint>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <map>
#include <mutex>
#include <set>
#include <sstream>
#include <stdexcept>
#include <string>
#include <thread>
#include <unordered_map>
#include <vector>
#include <zlib.h>
namespace fs=std::filesystem;
using Bytes=std::string; using u64=uint64_t;
struct Cursor {
 const Bytes &b; size_t p=0;
 uint8_t u8(){if(p>=b.size())throw std::runtime_error("short NBT");return (uint8_t)b[p++];}
 uint32_t u16(){uint32_t a=u8();return (a<<8)|u8();}
 uint32_t u32(){uint32_t a=0;for(int i=0;i<4;i++)a=(a<<8)|u8();return a;}
 std::string str(){auto n=u16(); if(p+n>b.size())throw std::runtime_error("short string"); auto s=b.substr(p,n);p+=n;return s;}
 void jump(size_t n){if(n>b.size()-p)throw std::runtime_error("bad NBT size");p+=n;}
 void skip(int t){switch(t){case 1:jump(1);return;case 2:jump(2);return;case 3:case 5:jump(4);return;case 4:case 6:jump(8);return;case 7:jump(u32());return;case 8:jump(u16());return;case 9:{int k=u8();auto n=u32();for(unsigned i=0;i<n;++i)skip(k);return;}case 10:{while(int k=u8()){jump(u16());skip(k);}return;}case 11:jump(size_t(u32())*4);return;case 12:jump(size_t(u32())*8);return;default:throw std::runtime_error("unknown tag");}}
};
uint32_t be32(const Bytes& b,size_t p){uint32_t n=0;for(int i=0;i<4;i++)n=(n<<8)|(uint8_t)b.at(p+i);return n;}
u64 be64(const Bytes& b,size_t p){u64 n=0;for(int i=0;i<8;i++)n=(n<<8)|(uint8_t)b.at(p+i);return n;}
void put32(Bytes&b,uint32_t v){for(int i=3;i>=0;i--)b+=char(v>>(8*i));}
void put64(Bytes&b,u64 v){for(int i=7;i>=0;i--)b+=char(v>>(8*i));}
void set32(Bytes&b,size_t p,uint32_t v){for(int i=3;i>=0;i--)b.at(p++)=char(v>>(8*i));}
void set64(Bytes&b,size_t p,u64 v){for(int i=7;i>=0;i--)b.at(p++)=char(v>>(8*i));}
void stringtag(Bytes& b,const std::string&s){b+=char(s.size()>>8); b+=char(s.size());b+=s;}
int floor16(int y){return y>=0?y/16:(y-15)/16;}
int mod16(int y){return y&15;}
int bits(int n){int b=4;while((1<<b)<n)++b;return b;}
uint32_t hash(int x,int z,int salt=0){uint32_t h=uint32_t(x)*73856093u ^ uint32_t(z)*19349663u ^ uint32_t(salt)*83492791u;h^=h>>16;h*=0x7feb352du;h^=h>>15;h*=0x846ca68bu;return h^(h>>16);}
struct Replacement {size_t a,b;Bytes s;};
struct Section {
 int y=0; size_t a=0,b=0; bool decoded=false,changed=false;
 std::vector<std::string> names; std::vector<Bytes> entries;
 size_t data=0; unsigned longs=0;
 std::array<uint16_t,4096> v{};
 void parse(Cursor& c){
  a=c.p;
  while(int t=c.u8()){
   auto key=c.str();
   if(key=="palette"){
    if(t!=9||c.u8()!=10)throw std::runtime_error("bad palette");
    auto n=c.u32(); if(n>4096)throw std::runtime_error("palette too large");
    for(unsigned i=0;i<n;i++){
     size_t start=c.p;std::string name;
     while(int q=c.u8()){auto k=c.str(); if(k=="Name"&&q==8)name=c.str(); else c.skip(q);}
     names.push_back(name);entries.push_back(c.b.substr(start,c.p-start));
    }
   }else if(key=="data"&&t==12){longs=c.u32();data=c.p;c.jump(size_t(longs)*8);}
   else c.skip(t);
  }
  b=c.p;
 }
 void decode(const Bytes& raw){
  if(decoded)return;decoded=true;
  if(names.size()<=1){v.fill(0);return;}
  auto n=bits(names.size());int per=64/n;int needed=(4096+per-1)/per;
  if((int)longs!=needed)throw std::runtime_error("unexpected block bit storage");
  for(int i=0;i<4096;i+=per){auto l=be64(raw,data+8*(i/per));for(int j=0;j<per&&i+j<4096;j++){
   auto idx=(l>>(j*n))&((1u<<n)-1);if(idx>=names.size())throw std::runtime_error("palette index");v[i+j]=idx;
  }}
 }
 int ix(int x,int y,int z){return mod16(y)*256+z*16+x;}
 const std::string& get(const Bytes& raw,int x,int y,int z){decode(raw);return names.at(v[ix(x,y,z)]);}
 void set(const Bytes& raw,int x,int y,int z,std::string name){
  decode(raw);auto i=ix(x,y,z);
  if(names[v[i]]==name)return;
  auto it=std::find(names.begin(),names.end(),name);int k;
  if(it==names.end()){
   k=names.size();names.push_back(name);Bytes ent;ent+=char(8);stringtag(ent,"Name");stringtag(ent,name);ent+=char(0);entries.push_back(ent);
  }else k=it-names.begin();
  v[i]=k;changed=true;
 }
 Bytes encode(){
  Bytes o;o+=char(9);stringtag(o,"palette");o+=char(10);put32(o,entries.size());for(auto&s:entries)o+=s;
  if(entries.size()>1){
   o+=char(12);stringtag(o,"data");int n=bits(entries.size()),per=64/n;put32(o,(4096+per-1)/per);
   for(int i=0;i<4096;i+=per){u64 l=0;for(int j=0;j<per&&i+j<4096;j++)l|=u64(v[i+j])<<(j*n);put64(o,l);}
  }o+=char(0);return o;
 }
};
struct Stats{uint64_t scanned=0,changed=0,roads=0,sidewalk=0,roof=0,vents=0,protectedChunks=0; Stats& operator+=(const Stats&s){scanned+=s.scanned;changed+=s.changed;roads+=s.roads;sidewalk+=s.sidewalk;roof+=s.roof;vents+=s.vents;protectedChunks+=s.protectedChunks;return *this;}};
const std::string AIR="minecraft:air";
bool road(const std::string&s){return s=="minecraft:gray_concrete_powder"||s=="minecraft:cyan_terracotta";}
bool sidewalk(const std::string&s){return s=="minecraft:stone_bricks"||s=="minecraft:cracked_stone_bricks"||s=="minecraft:cobblestone";}
bool air(const std::string&s){return s==AIR||s=="minecraft:light"||s=="minecraft:cave_air"||s=="minecraft:void_air";}
bool wool(const std::string&s){return s.size()>5&&s.substr(s.size()-5)=="_wool";}
bool roofMat(const std::string&s){return wool(s)||s=="minecraft:smooth_stone"||s=="minecraft:gray_concrete"||s=="minecraft:light_gray_concrete"||s=="minecraft:white_concrete"||s=="minecraft:polished_andesite"||s=="minecraft:stone_bricks"||s=="minecraft:light_gray_terracotta"||s=="minecraft:gray_terracotta"||s=="minecraft:terracotta";}
std::string roofReplace(std::string s){
 if(s=="minecraft:white_wool"||s=="minecraft:light_gray_wool")return "minecraft:smooth_stone";
 if(s=="minecraft:gray_wool")return "minecraft:gray_terracotta";
 if(s=="minecraft:black_wool")return "minecraft:deepslate_tiles";
 if(s=="minecraft:red_wool"||s=="minecraft:orange_wool"||s=="minecraft:brown_wool")return "minecraft:terracotta";
 return s; // Preserve colored textiles unless they look like building roofing.
}
struct Chunk{
 Bytes raw;std::map<int,Section> sec;int minY=0,cx=0,cz=0;std::map<std::string,std::pair<size_t,unsigned>> hm;size_t light=0;
 std::array<int,256> top{};std::array<std::string,256> names;
 Chunk(Bytes s):raw(std::move(s)){}
 void parse(){
  Cursor c{raw};if(c.u8()!=10)throw std::runtime_error("root");c.str();
  while(int t=c.u8()){
   auto k=c.str();
   if(k=="xPos"&&t==3)cx=int32_t(c.u32());
   else if(k=="zPos"&&t==3)cz=int32_t(c.u32());
   else if(k=="yPos"&&t==3)minY=int32_t(c.u32())*16;
   else if(k=="isLightOn"&&t==1){light=c.p;c.u8();}
   else if(k=="sections"&&t==9){
    if(c.u8()!=10)throw std::runtime_error("bad sections");auto n=c.u32();
    for(unsigned i=0;i<n;i++){
     Section s;
     while(int q=c.u8()){auto child=c.str();if(child=="Y"&&q==1)s.y=int8_t(c.u8());else if(child=="block_states"&&q==10)s.parse(c);else c.skip(q);}
     if(s.b)sec.emplace(s.y,std::move(s));
    }
   }else if(k=="Heightmaps"&&t==10){
     while(int q=c.u8()){auto key=c.str();if(q==12){auto n=c.u32();hm[key]={c.p,n};c.jump(size_t(n)*8);}else c.skip(q);}
   }else c.skip(t);
  }
  if(c.p!=raw.size())throw std::runtime_error("unexpected NBT trailing bytes");
 }
 const std::string& get(int x,int y,int z){auto it=sec.find(floor16(y));if(it==sec.end())return AIR;return it->second.get(raw,x,y,z);}
 bool set(int x,int y,int z,const std::string& s){auto it=sec.find(floor16(y));if(it==sec.end())return false;it->second.set(raw,x,y,z,s);return true;}
 bool solidRoad(int x,int z,int y){return get(x,y-1,z)=="minecraft:stone"&&get(x,y-2,z)=="minecraft:stone";}
 bool refine(Stats& stat){
  auto h=hm.find("WORLD_SURFACE");if(h==hm.end()||h->second.second!=52)return false;
  for(int i=0;i<256;i++){int y=(be64(raw,h->second.first+8*(i/5))>>(i%5*12))&4095;top[i]=y+minY-1;names[i]=get(i%16,top[i],i/16);}
  bool changed=false;std::array<uint8_t,256> isRoad{};
  for(int z=0;z<16;z++)for(int x=0;x<16;x++){int i=z*16+x,y=top[i];if(road(names[i])&&solidRoad(x,z,y))isRoad[i]=1;}
  // Continuous, neutral asphalt replaces the arbitrary turquoise/powder texture only
  // where the original terrain encodes a road on its two-stone ground foundation.
  for(int z=0;z<16;z++)for(int x=0;x<16;x++){
   int i=z*16+x,y=top[i];uint32_t rnd=hash(cx*16+x,cz*16+z);
   if(isRoad[i]){
    int adj=0;for(int dz=-1;dz<=1;dz++)for(int dx=-1;dx<=1;dx++)if(x+dx>=0&&x+dx<16&&z+dz>=0&&z+dz<16&&isRoad[(z+dz)*16+x+dx])adj++;
    if(adj>=3){
     // A sparse lighter aggregate texture, with no loose concrete powder near water.
     std::string s=(rnd%19==0)?"minecraft:gray_terracotta":"minecraft:gray_concrete";
     if(set(x,y,z,s)){stat.roads++;changed=true;}
    }
   }else if(sidewalk(names[i])&&solidRoad(x,z,y)){
    int d=99;
    for(int dz=-3;dz<=3;dz++)for(int dx=-3;dx<=3;dx++)if(x+dx>=0&&x+dx<16&&z+dz>=0&&z+dz<16&&isRoad[(z+dz)*16+x+dx]&&abs(top[(z+dz)*16+x+dx]-y)<=1)d=std::min(d,abs(dx)+abs(dz));
    if(d<=3){std::string s=d==1?"minecraft:polished_andesite":(rnd%13==0?"minecraft:polished_andesite":"minecraft:smooth_stone");
     if(set(x,y,z,s)){stat.sidewalk++;changed=true;}
    }
   }
   // Residential roof finish, not a blind global palette substitution.
   if(wool(names[i])&&roofReplace(names[i])!=names[i]&&air(get(x,y-1,z))&&air(get(x,y-2,z))){
    int adj=0;for(int dz=-1;dz<=1;dz++)for(int dx=-1;dx<=1;dx++)if(x+dx>=0&&x+dx<16&&z+dz>=0&&z+dz<16&&roofMat(names[(z+dz)*16+x+dx])&&top[(z+dz)*16+x+dx]==y)adj++;
    if(adj>=4&&set(x,y,z,roofReplace(names[i]))){stat.roof++;changed=true;}
   }
  }
  // Add small, occasional rooftop service units only to clearly elevated,
  // broad flat roof surfaces above two air layers. Never obstruct street/ground,
  // pool or existing rooftop furniture; never generate new vertical sections.
  if(hash(cx,cz,19)%5==0){
   int bestx=-1,bestz=-1,besty=-9999;
   for(int z=3;z<=12;z++)for(int x=3;x<=11;x++){
    int y=top[z*16+x];if(!roofMat(names[z*16+x])||floor16(y+1)!=floor16(y)||!air(get(x,y-1,z))||!air(get(x,y-2,z)))continue;
    int lower=0;for(int i=0;i<256;i++)if(top[i]<y-4)lower++;
    if(lower<12)continue;bool ok=true;
    for(int dz=-2;dz<=2;dz++)for(int dx=-2;dx<=3;dx++){int i=(z+dz)*16+x+dx;if(top[i]!=y||!roofMat(names[i])||!air(get(x+dx,y+1,z+dz)))ok=false;}
    if(ok&&y>besty){bestx=x;bestz=z;besty=y;}
   }
   if(bestx>=0){
    for(int x=bestx;x<=bestx+1;x++){
     int i=bestz*16+x;set(x,besty+1,bestz,x==bestx?"minecraft:iron_block":"minecraft:polished_andesite");
     for(auto&kv:hm){auto [p,n]=kv.second;if(n!=52)continue;size_t off=p+8*(i/5);u64 v=be64(raw,off);v=(v&~(u64(4095)<<(12*(i%5))))|(u64(besty+2-minY)<<(12*(i%5)));set64(raw,off,v);}
    }stat.vents++;changed=true;
   }
  }
  if(changed&&light)raw[light]=0;
  return changed;
 }
 Bytes finish(){
  std::vector<Replacement> r;for(auto& kv:sec)if(kv.second.changed)r.push_back({kv.second.a,kv.second.b,kv.second.encode()});
  std::sort(r.begin(),r.end(),[](auto&a,auto&b){return a.a>b.a;});for(auto&a:r)raw.replace(a.a,a.b-a.a,a.s);return raw;
 }
};
Bytes read(const fs::path&p){std::ifstream f(p,std::ios::binary);if(!f)throw std::runtime_error("open");return Bytes(std::istreambuf_iterator<char>(f),{});}
void write(const fs::path&p,const Bytes&b){std::ofstream f(p,std::ios::binary);if(!f)throw std::runtime_error("write");f.write(b.data(),b.size());if(!f)throw std::runtime_error("write failed");}
Bytes decompress(const Bytes& in,size_t p,size_t len){
 z_stream z{};z.next_in=(Bytef*)in.data()+p;z.avail_in=len; if(inflateInit(&z)!=Z_OK)throw std::runtime_error("inflateInit");
 Bytes out(65536,'\0');int ret;for(;;){z.next_out=(Bytef*)out.data()+z.total_out;z.avail_out=out.size()-z.total_out;ret=inflate(&z,Z_NO_FLUSH);if(ret==Z_STREAM_END)break;if(ret!=Z_OK){inflateEnd(&z);throw std::runtime_error("inflate");}if(z.avail_out==0)out.resize(out.size()*2);}
 size_t n=z.total_out;inflateEnd(&z);out.resize(n);return out;
}
Bytes compress(const Bytes&raw){uLongf n=compressBound(raw.size());Bytes c(n,'\0');int ret=compress2((Bytef*)c.data(),&n,(Bytef*)raw.data(),raw.size(),3);if(ret!=Z_OK)throw std::runtime_error("compress");c.resize(n);Bytes out;put32(out,c.size()+1);out+=char(2);out+=c;return out;}
std::set<std::pair<int,int>> lock;
std::mutex io;
Stats region(const fs::path&p,const fs::path& out){
 int rx,rz;if(sscanf(p.filename().string().c_str(),"r.%d.%d.mca",&rx,&rz)!=2)throw std::runtime_error("region name");
 Bytes r=read(p),newr=r.substr(0,8192);Stats stats;
 if(r.size()<8192)throw std::runtime_error("region header");
 for(int i=0;i<1024;i++){
  auto loc=be32(r,i*4);if(!loc)continue;stats.scanned++;
  size_t off=size_t(loc>>8)*4096;uint32_t n=be32(r,off);if(n<1||off+4+n>r.size())throw std::runtime_error("chunk stream");
  int cx=rx*32+i%32,cz=rz*32+i/32;Bytes stream;
  if(lock.count({cx,cz}))stats.protectedChunks++;
  else if((uint8_t)r[off+4]==2){
   Bytes raw=decompress(r,off+5,n-1);
   // Fast rejection of natural water/forest/field chunks with no candidate hardscape.
   if(raw.find("minecraft:gray_concrete_powder")!=Bytes::npos||raw.find("minecraft:cyan_terracotta")!=Bytes::npos||raw.find("_wool")!=Bytes::npos||raw.find("minecraft:light_gray_concrete")!=Bytes::npos||raw.find("minecraft:smooth_stone")!=Bytes::npos){
    Chunk c(std::move(raw));c.parse();if(c.cx!=cx||c.cz!=cz)throw std::runtime_error("coordinates");
    if(c.refine(stats)){auto final=c.finish();Chunk verify(final);verify.parse();if(verify.cx!=cx||verify.cz!=cz)throw std::runtime_error("final coordinate");stream=compress(final);stats.changed++;}
   }
  }
  if(stream.empty())stream=r.substr(off,n+4);
  auto sectors=(stream.size()+4095)/4096;if(sectors>255)throw std::runtime_error("too many sectors");set32(newr,i*4,(uint32_t(newr.size()/4096)<<8)|sectors);newr+=stream;newr.resize(newr.size()+sectors*4096-stream.size(),0);
 }
 // Store only changed regions; the input save is never modified.
 if(stats.changed){write(out/p.filename(),newr);}
 return stats;
}
int main(int argc,char**argv){
 if(argc<4){std::cerr<<"Usage: refine source_region output_region protected_chunks.txt [threads]\n";return 1;}
 std::ifstream protect(argv[3]);if(!protect){std::cerr<<"Missing protection list\n";return 1;}int x,z;while(protect>>x>>z)lock.insert({x,z});
 fs::path in=argv[1],out=argv[2];fs::create_directories(out);
 std::vector<fs::path> paths;for(auto&e:fs::directory_iterator(in))if(e.path().extension()==".mca")paths.push_back(e.path());
 std::sort(paths.begin(),paths.end());
 std::atomic<size_t> next{0},done{0};std::atomic<int> errors{0};Stats total;
 int threads=argc>4?std::stoi(argv[4]):std::max(1u,std::thread::hardware_concurrency());std::vector<std::thread> vs;
 for(int k=0;k<threads;k++)vs.emplace_back([&]{
  for(;;){auto i=next.fetch_add(1);if(i>=paths.size())break;
   try{Stats s=region(paths[i],out);std::lock_guard<std::mutex> g(io);total+=s;auto d=++done;if(d%25==0||d==paths.size())std::cout<<d<<"/"<<paths.size()<<" scanned "<<total.scanned<<" changed "<<total.changed<<" road blocks "<<total.roads<<" sidewalk "<<total.sidewalk<<" roof "<<total.roof<<" units "<<total.vents<<" protected "<<total.protectedChunks<<std::endl;}
   catch(std::exception&e){std::lock_guard<std::mutex> g(io);++errors;++done;std::cerr<<paths[i]<<": "<<e.what()<<std::endl;}
  }
 });
 for(auto&t:vs)t.join();
 std::cout<<"FINAL errors="<<errors<<" scanned="<<total.scanned<<" changed="<<total.changed<<" roads="<<total.roads<<" sidewalk="<<total.sidewalk<<" roof="<<total.roof<<" units="<<total.vents<<" protected="<<total.protectedChunks<<std::endl;
 return errors?2:0;
}
