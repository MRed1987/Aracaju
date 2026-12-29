#define main legacy_interiors_main
#include "../v2.4/interiors.cpp"
#undef main
#include <iomanip>

// Conservative exterior-only improvement of actual saved buildings.
// All edits are full-block replacements: never enlarge a building, cut a
// door, put objects on a roadway, or change any saved building's height.
bool shell(const std::string&s){
 return (has(s,"_concrete")&&!has(s,"_powder"))||has(s,"_terracotta")||s=="minecraft:terracotta";
}
bool glazing(const std::string&s){return has(s,"glass")&&!has(s,"_pane");}
bool plainRoof(const std::string&s){
 return shell(s)||wool(s)||s=="minecraft:smooth_stone"||s=="minecraft:stone_bricks"||s=="minecraft:smooth_sandstone"||s=="minecraft:bricks"||s=="minecraft:deepslate_tiles"||has(s,"_slab")||has(s,"_stairs");
}
std::string trim(const std::string&s){
 if(has(s,"white_")||has(s,"light_gray_"))return "smooth_quartz";
 if(has(s,"gray_")||has(s,"black_"))return "polished_andesite";
 if(has(s,"red_")||has(s,"orange_")||has(s,"brown_")||s=="minecraft:terracotta")return "bricks";
 if(has(s,"yellow_"))return "cut_sandstone";
 if(has(s,"cyan_")||has(s,"blue_")||has(s,"green_")||has(s,"lime_"))return "smooth_stone";
 return "smooth_sandstone";
}
std::string stableRoof(const std::string&s){
 if(!wool(s))return "";
 if(s=="minecraft:red_wool"||s=="minecraft:orange_wool"||s=="minecraft:brown_wool")return s.substr(10,s.size()-15)+"_terracotta";
 return s.substr(10,s.size()-15)+"_concrete";
}
struct Result{
 uint64_t chunks=0,protectedChunks=0,candidateChunks=0,roofColumns=0,exteriorColumns=0,window=0,sill=0,cornice=0,roof=0,changed=0,regions=0,unknown=0;
 Result& operator+=(const Result&r){
 #define ADD(x) x+=r.x
 ADD(chunks);ADD(protectedChunks);ADD(candidateChunks);ADD(roofColumns);ADD(exteriorColumns);ADD(window);ADD(sill);ADD(cornice);ADD(roof);ADD(changed);ADD(regions);ADD(unknown);
 #undef ADD
 return *this;
 }
};
struct Mark{int x,y,z,d;std::string old,now,kind;};
struct Facade:Work{
 std::vector<int> heights;Result q;std::vector<Mark> marks;std::set<std::string> seen;
 Facade(int x,int z,Bytes b):Work(x,z,std::move(b)),heights(A,-99999){}
 int surface(int x,int z){
  if(!inside(x,z))return -9999;int &v=heights[z*N+x];if(v!=-99999)return v;
  auto c=load(x/16+32*(z/16));if(!c)return v=-9999;
  auto it=c->hm.find("WORLD_SURFACE");if(it==c->hm.end()||it->second.second!=52)return v=-9999;
  int i=z%16*16+x%16;return v=int((be64(c->raw,it->second.first+8*(i/5))>>(i%5*12))&4095)+c->minY-1;
 }
 bool outsideClear(int x,int y,int z){return inside(x,z)&&surface(x,z)<y && clear(get(x,y,z));}
 bool floorBehind(int x,int y,int z){
  return floorMat(get(x,y-2,z))&&clear(get(x,y-1,z))&&clear(get(x,y,z));
 }
 bool roofedInterior(int x,int y,int z){
  if(surface(x,z)<y+1||!clear(get(x,y,z)))return false;
  for(int j=1;j<=6;j++){auto b=get(x,y+j,z);if(!clear(b))return roof(b);}
  return false;
 }
 void add(int x,int y,int z,int d,const std::string& n,const std::string& kind){
  auto old=get(x,y,z); if(old=="minecraft:"+n||protectedAt(x,z))return;
  if(!put(x,y,z,n))return;
  if(kind=="window")q.window++;else if(kind=="sill")q.sill++;else if(kind=="cornice")q.cornice++;else if(kind=="roof")q.roof++;
  // Several geographic samples per kind, useful for previews.
  if(marks.size()<40 && (seen.insert(kind).second || (hash(rx*N+x,rz*N+z,y)%607==0))){
   marks.push_back({rx*N+x,y,rz*N+z,d,old.substr(10),n,kind});
  }
 }
 void column(int x,int z){
  if(x<=2||z<=2||x>=N-3||z>=N-3||protectedAt(x,z))return;
  int top=surface(x,z);if(top < -1610||top > -1200)return;
  auto t=get(x,top,z);if(!plainRoof(t))return;
  // Do not mistake ordinary ground cover or terrace paving for a building:
  // a genuinely raised wall with an adjacent covered side is mandatory.
  int direction=-1,gnd=-9999;
  for(int d=0;d<4;d++){
   int ox=x+DX[d],oz=z+DZ[d],ix=x-DX[d],iz=z-DZ[d];
   int out=surface(ox,oz),in=surface(ix,iz);
   if(out < -1620||out>top-4||in<top-2||in>top+5)continue;
   if(!plainRoof(get(ix,in,iz)))continue;
   // Same exterior edge along a run of at least three wall columns.
   int e=(d+1)%4;bool ok=true;
   for(int a:{-1,1}){
    int u=x+a*DX[e],v=z+a*DZ[e];
    if(surface(u,v)<top-2||surface(u,v)>top+2||surface(u+DX[d],v+DZ[d])>top-3||protectedAt(u,v))ok=false;
   }
   if(ok&&(direction<0||out<gnd)){direction=d;gnd=out;}
  }
  q.roofColumns++;
  if(direction<0)return;
  int d=direction,ix=x-DX[d],iz=z-DZ[d],ox=x+DX[d],oz=z+DZ[d],e=(d+1)%4,ex=DX[e],ez=DZ[e];
  if(protectedAt(ix,iz)||protectedAt(ox,oz))return;
  // Require indoor headroom below this roof somewhere in the first 10m.
  bool indoor=false;
  for(int y=top-2;y>=std::max(top-9,gnd+1);y--){
   if(floorBehind(ix,y,iz)&&roofedInterior(ix,y,iz)){indoor=true;break;}
  }
  // Existing roofs of high-rises sometimes enclose a stair-head, so look
  // lower as well. Ground retaining walls and bridges do not qualify.
  if(!indoor)return;
  q.exteriorColumns++;
  int bot=std::max(gnd+2,top-180);
  for(int y=top-1;y>=bot;y--){
   auto mat=get(x,y,z);if(!shell(mat))continue;
   if(!outsideClear(ox,y,oz))continue;
   // Existing windows gain masonry sills. This is a material change to
   // the original wall, never an externally protruding or falling block.
   if(glazing(get(x,y+1,z))&&clear(get(ix,y+1,iz))&&roofedInterior(ix,y+1,iz)
       && outsideClear(ox,y+1,oz)&&wall(get(x,y-1,z))){
    add(x,y,z,d,trim(mat),"sill");continue;
   }
   // Add a restrained eaves band only to an uninterrupted actual wall.
   if(y==top-1 && get(x,y-1,z)==mat && get(x+ex,y,z)==mat && get(x-ex,y,z)==mat && clear(get(ix,y,iz)) && roofedInterior(ix,y,iz)){
    add(x,y,z,d,trim(mat),"cornice");continue;
   }
   // Inferred one-block glazing in wholly solid, closed and occupied floor
   // plates. Existing window/door patterns take priority. Align each vertical
   // stack of new windows to a single world-coordinate rhythm.
   if(y>top-2||get(x,y-1,z)!=mat||(get(x,y+1,z)!=mat&&get(x,y+1,z)!="minecraft:"+trim(mat))||!floorBehind(ix,y,iz)||!roofedInterior(ix,y,iz))continue;
   int along=(d%2==0?rz*N+z:rx*N+x);
   if(((along%4)+4)%4!=1)continue;
   bool ok=true;
   for(int a=-2;a<=2;a++){
    int u=x+a*ex,v=z+a*ez,ui=u-DX[d],vi=v-DZ[d],uo=u+DX[d],vo=v+DZ[d];
    if(!inside(ui,vi)||!inside(uo,vo)||protectedAt(u,v)||get(u,y,v)!=mat||get(u,y-1,v)!=mat||(get(u,y+1,v)!=mat&&get(u,y+1,v)!="minecraft:"+trim(mat))||!outsideClear(uo,y,vo)||!floorBehind(ui,y,vi)){ok=false;break;}
   }
   if(!ok)continue;
   add(x,y,z,d,"light_gray_stained_glass","window");
  }
  // Convert exposed textile roofing to durable same-dye architectural
  // material only where it was a confirmed raised, indoor building roof.
  auto replacement=stableRoof(t);
  if(!replacement.empty()){
   int same=0;for(int a=0;a<4;a++)if(std::abs(surface(x+DX[a],z+DZ[a])-top)<=1&&wool(get(x+DX[a],surface(x+DX[a],z+DZ[a]),z+DZ[a])))same++;
   if(same>=2)add(x,top,z,d,replacement,"roof");
  }
 }
 void run(){
  for(int k=0;k<1024;k++){
   auto loc=be32(r,k*4);if(!loc)continue;q.chunks++;
   if(lock.count({rx*32+k%32,rz*32+k/32})){q.protectedChunks++;continue;}
   size_t off=size_t(loc>>8)*4096;uint32_t n=be32(r,off);
   if((uint8_t)r.at(off+4)!=2)throw std::runtime_error("compression");
   auto raw=decompress(r,off+5,n-1);
   if(raw.find("_concrete")==Bytes::npos&&raw.find("_terracotta")==Bytes::npos&&raw.find("minecraft:terracotta")==Bytes::npos)continue;
   if(!ch[k]){auto c=std::make_unique<Chunk>(std::move(raw));c->parse();if(c->cx!=rx*32+k%32||c->cz!=rz*32+k/32)throw std::runtime_error("coords");ch[k]=std::move(c);}
   q.candidateChunks++;
   for(int z=k/32*16;z<(k/32+1)*16;z++)for(int x=k%32*16;x<(k%32+1)*16;x++)column(x,z);
  }
 }
};
Result runRegion(const fs::path&p,const fs::path& out){
 int rx,rz;if(sscanf(p.filename().string().c_str(),"r.%d.%d.mca",&rx,&rz)!=2)throw std::runtime_error("region name");
 Facade w(rx,rz,read(p));w.run();
 if(w.q.window+w.q.sill+w.q.cornice+w.q.roof){
  auto data=w.finish();w.q.changed=w.st.modifiedChunks;if(!w.q.changed)throw std::runtime_error("no changes");
  write(out/p.filename(),data);w.q.regions=1;
 }
 std::lock_guard<std::mutex> g(io);
 std::ofstream a(out/"regional_audit.tsv",std::ios::app);
 a<<rx<<'\t'<<rz<<'\t'<<w.q.chunks<<'\t'<<w.q.protectedChunks<<'\t'<<w.q.candidateChunks<<'\t'<<w.q.roofColumns<<'\t'<<w.q.exteriorColumns<<'\t'<<w.q.window<<'\t'<<w.q.sill<<'\t'<<w.q.cornice<<'\t'<<w.q.roof<<'\t'<<w.q.changed<<'\n';
 std::ofstream m(out/"samples.tsv",std::ios::app);
 for(auto&s:w.marks)m<<s.x<<'\t'<<s.y<<'\t'<<s.z<<'\t'<<s.d<<'\t'<<s.old<<'\t'<<s.now<<'\t'<<s.kind<<'\n';
 return w.q;
}
#ifndef ARCH_LIB
int main(int argc,char**argv){
 if(argc<4)return 1;fs::path src=argv[1],out=argv[2];fs::create_directories(out);
 std::ifstream prot(argv[3]);if(!prot)return 1;int x,z;while(prot>>x>>z)lock.insert({x,z});
 std::vector<fs::path> paths;for(auto&e:fs::directory_iterator(src))if(e.path().extension()==".mca")paths.push_back(e.path());std::sort(paths.begin(),paths.end());
 std::atomic<size_t> next{0},done{0};std::atomic<int> errors{0};Result total;int ct=argc>4?std::stoi(argv[4]):4;
 std::vector<std::thread> vs;
 for(int k=0;k<ct;k++)vs.emplace_back([&]{for(;;){auto i=next.fetch_add(1);if(i>=paths.size())break;
  try{auto r=runRegion(paths[i],out);std::lock_guard<std::mutex> g(io);total+=r;auto d=++done;if(d%100==0||d==paths.size())std::cout<<d<<"/"<<paths.size()<<" chunks="<<total.chunks<<" windows="<<total.window<<" sills="<<total.sill<<" cornices="<<total.cornice<<" roofs="<<total.roof<<std::endl;}
  catch(std::exception&e){++errors;++done;std::lock_guard<std::mutex> g(io);std::cerr<<paths[i]<<": "<<e.what()<<std::endl;}
 }});
 for(auto&t:vs)t.join();
 std::cout<<"FINAL errors="<<errors<<" chunks="<<total.chunks<<" protected="<<total.protectedChunks<<" candidate_chunks="<<total.candidateChunks<<" roof_columns="<<total.roofColumns<<" exterior_columns="<<total.exteriorColumns<<" windows="<<total.window<<" sills="<<total.sill<<" cornices="<<total.cornice<<" roofs="<<total.roof<<" changed_chunks="<<total.changed<<" changed_regions="<<total.regions<<std::endl;
 return errors?2:0;
}
#endif
