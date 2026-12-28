#include <algorithm>
#include <array>
#include <unordered_set>
#include <memory>
#include <queue>
#include <tuple>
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
 void setState(const Bytes& raw,int x,int y,int z,const std::string& name,const std::map<std::string,std::string>& props){
  decode(raw);auto i=ix(x,y,z);
  Bytes ent;ent+=char(8);stringtag(ent,"Name");stringtag(ent,name);
  if(!props.empty()){ent+=char(10);stringtag(ent,"Properties");for(auto&kv:props){ent+=char(8);stringtag(ent,kv.first);stringtag(ent,kv.second);}ent+=char(0);}
  ent+=char(0);auto it=std::find(entries.begin(),entries.end(),ent);int k;
  if(it==entries.end()){k=names.size();names.push_back(name);entries.push_back(ent);}else k=it-entries.begin();
  if(v[i]==k)return;v[i]=k;changed=true;
 }
 Bytes encode(){
  Bytes o;o+=char(9);stringtag(o,"palette");o+=char(10);put32(o,entries.size());for(auto&s:entries)o+=s;
  if(entries.size()>1){
   o+=char(12);stringtag(o,"data");int n=bits(entries.size()),per=64/n;put32(o,(4096+per-1)/per);
   for(int i=0;i<4096;i+=per){u64 l=0;for(int j=0;j<per&&i+j<4096;j++)l|=u64(v[i+j])<<(j*n);put64(o,l);}
  }o+=char(0);return o;
 }
};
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
struct Stats {
 uint64_t scanned=0, protectedChunks=0, analyzed=0, modifiedChunks=0, rooms=0, furnishings=0, rugs=0, lights=0, ladders=0, ladderBlocks=0, candidates=0, rejected=0, regions=0;
 Stats& operator+=(const Stats&s){scanned+=s.scanned;protectedChunks+=s.protectedChunks;analyzed+=s.analyzed;modifiedChunks+=s.modifiedChunks;rooms+=s.rooms;furnishings+=s.furnishings;rugs+=s.rugs;lights+=s.lights;ladders+=s.ladders;ladderBlocks+=s.ladderBlocks;candidates+=s.candidates;rejected+=s.rejected;regions+=s.regions;return *this;}
};
std::mutex io;
std::set<std::pair<int,int>> lock;
const int N=512, A=N*N;
const int DX[4]={1,0,-1,0}, DZ[4]={0,1,0,-1};
const char* FAC[4]={"west","north","east","south"};
const char* BACK[4]={"east","south","west","north"}; // opposite of supporting wall
bool inside(int x,int z){return x>=0&&z>=0&&x<N&&z<N;}
bool has(const std::string& s,const char* q){return s.find(q)!=std::string::npos;}
bool floorMat(const std::string&s){
 return has(s,"_concrete")&&!has(s,"_powder") || has(s,"_terracotta")||s=="minecraft:terracotta"||has(s,"stone_bricks")||has(s,"_planks")||has(s,"polished_")&&!has(s,"_slab")&&!has(s,"_stairs")||s=="minecraft:smooth_stone"||s=="minecraft:quartz_block"||s=="minecraft:smooth_quartz"||s=="minecraft:bricks"||s=="minecraft:mud_bricks"||s=="minecraft:smooth_sandstone"||s=="minecraft:sandstone"||s=="minecraft:andesite"||s=="minecraft:diorite"||s=="minecraft:granite"||s=="minecraft:deepslate_tiles";
}
bool roof(const std::string&s){
 return floorMat(s)||has(s,"_slab")||has(s,"_stairs")||has(s,"_glass")||has(s,"_wool")||s=="minecraft:glass"||s=="minecraft:iron_block";
}
bool wall(const std::string&s){return floorMat(s)||has(s,"glass")||has(s,"_wool")||s=="minecraft:iron_block"||s=="minecraft:calcite"||s=="minecraft:stone"||s=="minecraft:cobblestone";}
bool door(const std::string&s){return has(s,"_door")||has(s,"_gate")||has(s,"ladder");}
bool clear(const std::string&s){return s==AIR||s=="minecraft:cave_air"||s=="minecraft:void_air"||s=="minecraft:light";}
struct Room{int y;std::vector<int> cells;int minx=512,minz=512,maxx=0,maxz=0;uint32_t h=0;};
struct Work {
 int rx,rz;std::array<std::unique_ptr<Chunk>,1024> ch;
 // Keep only chunks with at least one candidate indoor floor; all neighbors for
 // enclosure checks are loaded lazily from the same region.
 Bytes r;Stats st;
 std::map<int,std::vector<uint8_t>> layers;
 std::map<int,std::vector<int>> roomIDs;
 std::vector<Room> rooms;
 std::vector<std::tuple<int,int,int,int,int>> samples;
 std::unordered_set<uint64_t> occupied;
 Work(int x,int z,Bytes b):rx(x),rz(z),r(std::move(b)){}
 Chunk* load(int k){
  if(ch[k])return ch[k].get();
  auto loc=be32(r,k*4);if(!loc)return nullptr;
  auto off=size_t(loc>>8)*4096;uint32_t n=be32(r,off);
  if((uint8_t)r.at(off+4)!=2)return nullptr;
  auto c=std::make_unique<Chunk>(decompress(r,off+5,n-1));c->parse();
  if(c->cx!=rx*32+k%32||c->cz!=rz*32+k/32)throw std::runtime_error("coords");
  ch[k]=std::move(c);return ch[k].get();
 }
 bool protectedAt(int x,int z){return !inside(x,z)||lock.count({rx*32+x/16,rz*32+z/16});}
 const std::string& get(int x,int y,int z){
  if(!inside(x,z))return AIR;auto c=load(x/16+32*(z/16));return c?c->get(x%16,y,z%16):AIR;
 }
 bool put(int x,int y,int z,const std::string& name,const std::map<std::string,std::string>& props={}){
  if(protectedAt(x,z))return false;
  auto c=load(x/16+32*(z/16));if(!c)return false;
  auto it=c->sec.find(floor16(y));if(it==c->sec.end())return false;
  it->second.setState(c->raw,x%16,y,z%16,"minecraft:"+name,props);if(it->second.changed&&c->light)c->raw[c->light]=0;
  return true;
 }
 // Only blocks wholly beneath a constructed roof, with existing floor and
 // at least two blocks of unobstructed headroom, are considered.
 void scan(){
  for(int k=0;k<1024;k++){
   auto loc=be32(r,k*4);if(!loc)continue;st.scanned++;
   if(lock.count({rx*32+k%32,rz*32+k/32})){st.protectedChunks++;continue;}
   size_t off=size_t(loc>>8)*4096;auto n=be32(r,off);if((uint8_t)r.at(off+4)!=2)continue;
   Bytes raw=decompress(r,off+5,n-1);
   // Nearly all ocean/rural chunks can be rejected without a full NBT parse.
   if(raw.find("minecraft:stone_bricks")==Bytes::npos&&raw.find("_concrete")==Bytes::npos&&raw.find("terracotta")==Bytes::npos&&raw.find("_planks")==Bytes::npos)continue;
   auto c=std::make_unique<Chunk>(std::move(raw));c->parse();
   auto hm=c->hm.find("WORLD_SURFACE");if(hm==c->hm.end()||hm->second.second!=52)continue;
   st.analyzed++;bool any=false;
   for(int i=0;i<256;i++){
    int x=i%16,z=i/16;int top=((be64(c->raw,hm->second.first+8*(i/5))>>(i%5*12))&4095)+c->minY-1;
    if(top < -1602||top > -1300||!roof(c->get(x,top,z)))continue;
    int bot=std::max(-1607,top-180);
    // Floors of the generated shells are constructed above the stone terrain.
    for(int y=top-3;y>=bot;y--){
     const auto& f=c->get(x,y,z);
     if(f=="minecraft:stone"&&c->get(x,y-1,z)=="minecraft:stone")break;
     if(!floorMat(f)||!clear(c->get(x,y+1,z))||!clear(c->get(x,y+2,z)))continue;
     int ceil=0;
     for(int d=3;d<=8&&y+d<=top;d++){
      const auto& t=c->get(x,y+d,z);
      if(!clear(t)){if(roof(t))ceil=d;break;}
     }
     if(!ceil)continue;
     auto& a=layers[y];if(a.empty())a.resize(A);
     int idx=(k/32*16+z)*N+k%32*16+x;a[idx]=1;any=true;st.candidates++;
    }
   }
   if(any)ch[k]=std::move(c);
  }
 }
 void identify(){
  for(auto&kv:layers){
   int y=kv.first;auto& a=kv.second;
   auto& ids=roomIDs[y];ids.assign(A,-1);
   for(int i=0;i<A;i++){
    if(a[i]!=1)continue;
    Room rm;rm.y=y;rm.cells.push_back(i);a[i]=2;
    int per=0,bounded=0,doors=0,edge=0;
    for(size_t p=0;p<rm.cells.size();p++){
     auto j=rm.cells[p];int x=j%N,z=j/N;
     rm.minx=std::min(x,rm.minx);rm.maxx=std::max(x,rm.maxx);rm.minz=std::min(z,rm.minz);rm.maxz=std::max(z,rm.maxz);
     for(int d=0;d<4;d++){
      int xx=x+DX[d],zz=z+DZ[d];
      if(!inside(xx,zz)){edge++;per++;continue;}
      int n=zz*N+xx;
      if(a[n]){if(a[n]==1){a[n]=2;rm.cells.push_back(n);}continue;}
      per++;
      if(protectedAt(xx,zz)){edge++;continue;}
      auto b1=get(xx,y+1,zz),b2=get(xx,y+2,zz);
      if(wall(b1)||wall(b2))bounded++;
      else if(door(b1)||door(b2)){bounded++;doors++;}
     }
    }
    // Reject narrow ledges, open arcades, terrain, region-edge slices and rooms
    // with an unverified enclosure. Smaller existing rooms are left untouched.
    auto sz=rm.cells.size();
    if(sz<12||rm.maxx-rm.minx<2||rm.maxz-rm.minz<2||sz>10000||edge||bounded*100<per*65){st.rejected++;continue;}
    rm.h=hash(rx*N+rm.minx,rz*N+rm.minz,0x24+y);
    auto id=rooms.size();for(int j:rm.cells)ids[j]=id;rooms.push_back(std::move(rm));
   }
  }
 }
 bool inRoom(const Room& rm,int x,int z,int id){return inside(x,z)&&roomIDs.at(rm.y)[z*N+x]==id;}
 bool plain(int x,int y,int z){auto b=get(x,y,z);return b==AIR||b=="minecraft:cave_air"||b=="minecraft:void_air";}
 int wallDir(const Room& rm,int x,int z,int id){
  for(int d=0;d<4;d++){int xx=x+DX[d],zz=z+DZ[d];if(protectedAt(xx,zz)||inRoom(rm,xx,zz,id))continue;
   // furniture is placed against a true opaque/solid wall, never glass or door.
   auto a=get(xx,rm.y+1,zz);auto b=get(xx,rm.y+2,zz);
   if(wall(a)&&wall(b)&&!has(a,"glass")&&!has(b,"glass"))return d;
  }return -1;
 }
 bool nearDoor(const Room& rm,int x,int z){
  for(int dz=-2;dz<=2;dz++)for(int dx=-2;dx<=2;dx++)if(abs(dx)+abs(dz)<=2&&inside(x+dx,z+dz)&&door(get(x+dx,rm.y+1,z+dz)))return true;return false;
 }
 uint64_t key(int x,int y,int z){return (uint64_t(y+2048)<<18)|uint64_t(z*N+x);}
 bool reserve(int x,int y,int z){return occupied.insert(key(x,y,z)).second;}
 bool freeSite(int x,int y,int z){return !occupied.count(key(x,y,z))&&plain(x,y+1,z)&&plain(x,y+2,z);}
 void ladders(){
  // With aligned upper and lower rooms, create a compact vertical connector.
  // An existing opaque wall must support every rung, and adjacent floor cells
  // on both levels remain traversable. No exterior/roof blocks are touched.
  for(int id=0;id<(int)rooms.size();id++){
   auto& lo=rooms[id];if(lo.cells.size()<24)continue;
   for(int gap=3;gap<=6;gap++){
    auto it=roomIDs.find(lo.y+gap);if(it==roomIDs.end())continue;
    std::unordered_map<int,int> overlap;
    for(int j:lo.cells)if(it->second[j]>=0)overlap[it->second[j]]++;
    int hi=-1,n=0;for(auto a:overlap)if(a.second>n){hi=a.first;n=a.second;}
    if(hi<0||n<16)continue;
    auto& up=rooms[hi];bool done=false;
    for(int j:lo.cells){
     if(it->second[j]!=hi)continue;int x=j%N,z=j/N;
     if(!freeSite(x,lo.y,z)||!freeSite(x,up.y,z)||nearDoor(lo,x,z))continue;
     int d=wallDir(lo,x,z,id);if(d<0||wallDir(up,x,z,hi)!=d)continue;
     int bx=x+DX[d],bz=z+DZ[d],ax=x-DX[d],az=z-DZ[d];
     if(!inRoom(lo,ax,az,id)||!inRoom(up,ax,az,hi)||!freeSite(ax,lo.y,az)||!freeSite(ax,up.y,az))continue;
     bool ok=true;
     for(int y=lo.y+1;y<=up.y+2;y++){
      auto b=get(bx,y,bz);if(!wall(b)||has(b,"glass")||(!plain(x,y,z)&&y!=up.y)){ok=false;break;}
     }
     if(!ok||!floorMat(get(x,up.y,z)))continue;
     for(int y=lo.y+1;y<=up.y+2;y++)if(put(x,y,z,"ladder",{{"facing",FAC[d]},{"waterlogged","false"}}))st.ladderBlocks++;
     reserve(x,lo.y,z);reserve(x,up.y,z);reserve(ax,lo.y,az);reserve(ax,up.y,az);
     st.ladders++;done=true;break;
    }
    if(done)break;
   }
  }
 }
 void furnish(){
  ladders();
  const std::string rug[6]={"cyan_carpet","light_gray_carpet","orange_carpet","green_carpet","brown_carpet","blue_carpet"};
  const std::string seat[4]={"oak_stairs","spruce_stairs","birch_stairs","dark_oak_stairs"};
  for(int id=0;id<(int)rooms.size();id++){
   auto& rm=rooms[id];int y=rm.y,sz=rm.cells.size(),theme=rm.h%5;
   int count=0,target=std::min(80,std::max(2,sz/7));int lamps=0;
   // Deterministic, room-aware groups of furniture. Perimeter furniture
   // leaves an uninterrupted central aisle and existing openings.
   std::vector<std::pair<uint32_t,int>> order;
   for(int j:rm.cells)order.push_back({hash(rx*N+j%N,rz*N+j/N,rm.h),j});
   std::sort(order.begin(),order.end());
   // An aligned seating-and-table group, only where a full 5x5 clear area
   // remains available. The outer ring is circulation, not furniture.
   if(sz>=42){
    int groups=0,maxGroups=std::min(5,sz/100+1);
    for(auto [h,j]:order){
     if(groups>=maxGroups||count+4>target)break;
     int x=j%N,z=j/N;
     bool ok=true;
     for(int dz=-2;dz<=2;dz++)for(int dx=-2;dx<=2;dx++)
      if(!inRoom(rm,x+dx,z+dz,id)||!freeSite(x+dx,y,z+dz)||nearDoor(rm,x+dx,z+dz))ok=false;
     if(!ok)continue;
     int axis=(rm.h>>3)%2;int dx=axis?1:0,dz=axis?0:1;
     const char* wood=seat[(rm.h>>5)%4].c_str();
     std::map<std::string,std::string> slabProps={{"type","top"},{"waterlogged","false"}};
     // The tabletop is a pair of solid slabs, with two matching chairs.
     // Use full-height polished plinths with a top slab on the adjacent tile.
     std::string table=theme==0||theme==4?"oak_slab":"smooth_stone_slab";
     put(x,y+1,z,table,slabProps);reserve(x,y,z);
     const char* f1=axis?"west":"north";const char* f2=axis?"east":"south";
     put(x-dx,y+1,z-dz,wood,{{"facing",f1},{"half","bottom"},{"shape","straight"},{"waterlogged","false"}});reserve(x-dx,y,z-dz);
     put(x+dx,y+1,z+dz,wood,{{"facing",f2},{"half","bottom"},{"shape","straight"},{"waterlogged","false"}});reserve(x+dx,y,z+dz);
     // Reserve the inner ring to preserve both chair access and table circulation.
     for(int ddz=-1;ddz<=1;ddz++)for(int ddx=-1;ddx<=1;ddx++)reserve(x+ddx,y,z+ddz);
     count+=3;st.furnishings+=3;groups++;
    }
   }
   for(auto [h,j]:order){
    if(count>=target)break;
    int x=j%N,z=j/N,d=wallDir(rm,x,z,id);
    if(d<0||!freeSite(x,y,z)||nearDoor(rm,x,z))continue;
    int ix=x-DX[d],iz=z-DZ[d];if(!inRoom(rm,ix,iz,id)||!freeSite(ix,y,iz))continue;
    // Keep an alternate unobstructed path beside the inward neighbor.
    if(!inRoom(rm,ix+DX[(d+1)%4],iz+DZ[(d+1)%4],id)&&!inRoom(rm,ix+DX[(d+3)%4],iz+DZ[(d+3)%4],id))continue;
    // Avoid adjacent clusters completely blocking narrow rooms.
    if(sz<25&&(count>=3))break;
    int type=(h>>8)%5;
    std::string block;
    std::map<std::string,std::string> props;
    if(theme==0||theme==4){ // home-like lounge; upholstered seating and side tables
     if(type<3){block=seat[(rm.h>>5)%4];props={{"facing",BACK[d]},{"half","bottom"},{"shape","straight"},{"waterlogged","false"}};}else block=type==3?"bookshelf":"stripped_oak_wood";
    }else if(theme==1){ // office-like workrooms
     if(type<2)block="bookshelf";else if(type<4)block="smooth_quartz";else block="cartography_table";
    }else if(theme==2){ // counters and shelving
     if(type<2)block="bookshelf";else if(type<4)block="polished_andesite";else block="crafting_table";
    }else{ // cafe-like gathering rooms
     if(type<3){block=seat[(rm.h>>5)%4];props={{"facing",BACK[d]},{"half","bottom"},{"shape","straight"},{"waterlogged","false"}};}else block=type==3?"smooth_stone":"stripped_birch_wood";
    }
    if(put(x,y+1,z,block,props)){count++;st.furnishings++;reserve(x,y,z);}
    // Keep a neighboring aisle cell furniture-free, shared with the next seat.
    if(count<target&&type==1&&sz>=35&&block=="bookshelf"&&plain(x,y+2,z)&&put(x,y+2,z,"bookshelf")){count++;st.furnishings++;}
    if(count<target&&type==3&&sz>=28&&plain(x,y+2,z)&&put(x,y+2,z,"flower_pot")){count++;st.furnishings++;}
   }
   // Add a small, deliberately aligned area rug to open parts of larger rooms.
   if(sz>=22){
    int carpets=0,maxRug=std::min(36,sz/9);
    for(auto [h,j]:order){int x=j%N,z=j/N;if(carpets>=maxRug)break;
     if(h%7||!freeSite(x,y,z)||nearDoor(rm,x,z)||!inRoom(rm,x+1,z,id)||!inRoom(rm,x,z+1,id)||!inRoom(rm,x+1,z+1,id))continue;
     bool ok=true;for(int dz=0;dz<2;dz++)for(int dx=0;dx<2;dx++)if(!freeSite(x+dx,y,z+dz))ok=false;
     if(!ok)continue;for(int dz=0;dz<2;dz++)for(int dx=0;dx<2;dx++)if(put(x+dx,y+1,z+dz,rug[(rm.h>>12)%6])){carpets++;st.rugs++;reserve(x+dx,y,z+dz);}
    }
   }
   // A diffuse invisible light near each room/zone is inexpensive in-game.
   // Preserve existing lighting; no ceiling/roof changes.
   int maxL=std::min(16,std::max(1,sz/50+1));std::vector<int> lit;
   for(auto [h,j]:order){int x=j%N,z=j/N;if(lamps>=maxL)break;
    if(!plain(x,y+2,z)||occupied.count(key(x,y,z)))continue;
    bool ok=true;for(int l:lit)if(abs(l%N-x)+abs(l/N-z)<7){ok=false;break;}if(!ok)continue;
    // Skip of occupied/existing light; existing ceiling fixtures kept.
    if(put(x,y+2,z,"light",{{"level","13"},{"waterlogged","false"}})){lamps++;st.lights++;lit.push_back(j);}
   }
   if(count||lamps){st.rooms++;
    if(count>=5&&sz>=30&&sz<=200&&samples.size()<12){for(int j:rm.cells){int x=j%N,z=j/N;if(freeSite(x,y,z)){samples.emplace_back(rx*N+x,y+1,rz*N+z,sz,count);break;}}}
   }
  }
 }
 Bytes finish(){
  Bytes newr=r.substr(0,8192);
  for(int i=0;i<1024;i++){
   auto loc=be32(r,i*4);if(!loc)continue;
   size_t off=size_t(loc>>8)*4096;auto n=be32(r,off);Bytes stream;
   if(ch[i]){
    bool changed=false;for(auto& kv:ch[i]->sec)if(kv.second.changed)changed=true;
    if(changed){
     if(lock.count({rx*32+i%32,rz*32+i/32}))throw std::runtime_error("changed protected chunk");
     auto data=ch[i]->finish();Chunk verify(data);verify.parse();if(verify.cx!=rx*32+i%32||verify.cz!=rz*32+i/32)throw std::runtime_error("changed coords");
     stream=compress(data);st.modifiedChunks++;
    }
   }
   if(stream.empty())stream=r.substr(off,n+4);
   auto sectors=(stream.size()+4095)/4096;if(sectors>255)throw std::runtime_error("too many sectors");set32(newr,i*4,(uint32_t(newr.size()/4096)<<8)|sectors);newr+=stream;newr.resize(newr.size()+sectors*4096-stream.size(),0);
  }
  return newr;
 }
};
Stats region(const fs::path&p,const fs::path& out){
 int rx,rz;if(sscanf(p.filename().string().c_str(),"r.%d.%d.mca",&rx,&rz)!=2)throw std::runtime_error("region name");
 Work w(rx,rz,read(p));w.scan();if(!w.layers.empty()){w.identify();w.furnish();if(w.st.rooms){auto bytes=w.finish();if(w.st.modifiedChunks){write(out/p.filename(),bytes);w.st.regions++;std::lock_guard<std::mutex> g(io);std::ofstream f(out/"samples.tsv",std::ios::app);for(auto [x,y,z,area,furn]:w.samples)f<<x<<"\t"<<y<<"\t"<<z<<"\t"<<area<<"\t"<<furn<<"\n";}}}return w.st;
}
int main(int argc,char**argv){
 if(argc<4){std::cerr<<"Usage: interiors source_region output_region protected_chunks.txt [threads] [optional one region]\n";return 1;}
 std::ifstream protect(argv[3]);if(!protect)return 1;int x,z;while(protect>>x>>z)lock.insert({x,z});
 fs::path in=argv[1],out=argv[2];fs::create_directories(out);
 std::vector<fs::path> paths;for(auto&e:fs::directory_iterator(in))if(e.path().extension()==".mca"&&(argc<6||e.path().filename()==argv[5]))paths.push_back(e.path());
 std::sort(paths.begin(),paths.end());
 std::atomic<size_t> next{0},done{0};std::atomic<int> errors{0};Stats total;
 int threads=argc>4?std::stoi(argv[4]):7;std::vector<std::thread> vs;
 for(int k=0;k<threads;k++)vs.emplace_back([&]{for(;;){auto i=next.fetch_add(1);if(i>=paths.size())break;
  try{Stats s=region(paths[i],out);std::lock_guard<std::mutex> g(io);total+=s;auto d=++done;if(d%25==0||d==paths.size())std::cout<<d<<"/"<<paths.size()<<" scanned "<<total.scanned<<" regions "<<total.regions<<" rooms "<<total.rooms<<" furniture "<<total.furnishings<<" lights "<<total.lights<<" ladders "<<total.ladders<<std::endl;}
  catch(std::exception&e){std::lock_guard<std::mutex> g(io);++errors;++done;std::cerr<<paths[i]<<": "<<e.what()<<std::endl;}
 }});
 for(auto&t:vs)t.join();
 std::cout<<"FINAL errors="<<errors<<" scanned="<<total.scanned<<" analyzed="<<total.analyzed<<" protected="<<total.protectedChunks<<" regions="<<total.regions<<" changes="<<total.modifiedChunks<<" rooms="<<total.rooms<<" furniture="<<total.furnishings<<" carpets="<<total.rugs<<" lights="<<total.lights<<" ladder_links="<<total.ladders<<" ladder_blocks="<<total.ladderBlocks<<" candidates="<<total.candidates<<" rejected="<<total.rejected<<std::endl;
 return errors?2:0;
}
