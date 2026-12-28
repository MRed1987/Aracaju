#define main original_interiors_main
#include "../v2.4/interiors.cpp"
#undef main
#include <iomanip>

// The existing Arnis-generated geography is retained. Detect actual closed
// floor plates, including previously furnished cells; do not invent footprints.
struct RS {
 uint64_t scanned=0, protectedChunks=0, parsed=0, roofColumns=0, candidateCells=0, areas=0,
  rejected=0, edgeAreas=0, small=0, existingAreas=0, emptyAreas=0, furnishedAreas=0,
  newAreas=0, remainingEmpty=0, furnishings=0, accents=0, lights=0, windows=0,
  roofs=0, modified=0, regions=0;
 uint64_t themes[6]{};
 RS& operator+=(const RS&o){
 #define ADD(x) x+=o.x
 ADD(scanned);ADD(protectedChunks);ADD(parsed);ADD(roofColumns);ADD(candidateCells);ADD(areas);ADD(rejected);ADD(edgeAreas);ADD(small);
 ADD(existingAreas);ADD(emptyAreas);ADD(furnishedAreas);ADD(newAreas);ADD(remainingEmpty);ADD(furnishings);ADD(accents);ADD(lights);ADD(windows);ADD(roofs);ADD(modified);ADD(regions);
 #undef ADD
 for(int i=0;i<6;i++)themes[i]+=o.themes[i];return *this;
 }
};
const char* THEMES[]={"living","kitchen","bedroom","office","shop","washroom"};
bool cloth(const std::string&s){return has(s,"_carpet");}
bool priorFurniture(const std::string&s){
 return cloth(s)||has(s,"_stairs")||has(s,"_slab")||has(s,"stripped_")||
 has(s,"bookshelf")||has(s,"_table")||has(s,"flower_pot")||has(s,"potted_")||
 s=="minecraft:smooth_quartz"||s=="minecraft:smooth_stone"||s=="minecraft:polished_andesite"||
 s=="minecraft:cauldron"||has(s,"_bed")||has(s,"_wool")||s=="minecraft:lantern";
}
bool walkBlock(const std::string&s){return clear(s)||cloth(s);}
bool generatedWall(const std::string&s){
 return (has(s,"_concrete")&&!has(s,"_powder"))||has(s,"_terracotta")||s=="minecraft:terracotta";
}
struct ChangeSample{int x,y,z;std::string block,kind;};
struct Renewal:Work{
 RS q;
 std::vector<ChangeSample> marks;
 std::vector<std::tuple<int,int,int,int,int,std::string>> visits;
 std::set<std::string> sampled;
 std::array<int,256> emptyTop{};
 Renewal(int rx,int rz,Bytes b):Work(rx,rz,std::move(b)){}
 int surface(int x,int z){
  if(!inside(x,z))return -9999;auto c=load(x/16+32*(z/16));if(!c)return -9999;
  auto it=c->hm.find("WORLD_SURFACE");if(it==c->hm.end()||it->second.second!=52)return -9999;
  int i=(z%16)*16+x%16;return int((be64(c->raw,it->second.first+8*(i/5))>>(i%5*12))&4095)+c->minY-1;
 }
 void scanAll(){
  for(int k=0;k<1024;k++){
   auto loc=be32(r,k*4);if(!loc)continue;q.scanned++;
   if(lock.count({rx*32+k%32,rz*32+k/32})){q.protectedChunks++;continue;}
   size_t off=size_t(loc>>8)*4096;auto n=be32(r,off);
   if((uint8_t)r.at(off+4)!=2)throw std::runtime_error("unsupported terrain compression");
   Bytes raw=decompress(r,off+5,n-1);
   if(raw.find("minecraft:stone_bricks")==Bytes::npos&&raw.find("_concrete")==Bytes::npos&&raw.find("terracotta")==Bytes::npos&&raw.find("_planks")==Bytes::npos&&raw.find("sandstone")==Bytes::npos&&raw.find("smooth_stone")==Bytes::npos&&raw.find("quartz")==Bytes::npos)continue;
   auto c=std::make_unique<Chunk>(std::move(raw));c->parse();
   auto hm=c->hm.find("WORLD_SURFACE");if(hm==c->hm.end()||hm->second.second!=52)throw std::runtime_error("unexpected heightmap");
   q.parsed++;bool any=false;
   for(int i=0;i<256;i++){
    int x=i%16,z=i/16;int top=int((be64(c->raw,hm->second.first+8*(i/5))>>(i%5*12))&4095)+c->minY-1;
    if(top < -1610||top > -1200||!roof(c->get(x,top,z)))continue;
    q.roofColumns++;
    int bot=std::max(-1620,top-240);
    for(int y=top-3;y>=bot;y--){
     const auto f=c->get(x,y,z);
     if(f=="minecraft:stone"&&c->get(x,y-1,z)=="minecraft:stone")break;
     if(!floorMat(f))continue;
     auto b1=c->get(x,y+1,z),b2=c->get(x,y+2,z);
     bool walking=walkBlock(b1)&&clear(b2);
     bool furnished=priorFurniture(b1)&&(clear(b2)||priorFurniture(b2)&&(!wall(b2)||has(b1,"bookshelf")&&has(b2,"bookshelf")));
     if(!walking&&!furnished)continue;
     // A roof of a closed floor must cover each cell. Search from above
     // existing headroom, not from the top of a counter or a shelf.
     int ceiling=0;
     for(int d=3;d<=10&&y+d<=top;d++){
      auto t=c->get(x,y+d,z);
      if(!clear(t)){if(roof(t))ceiling=d;break;}
     }
     if(!ceiling)continue;
     auto&a=layers[y];if(a.empty())a.resize(A);
     int idx=(k/32*16+z)*N+k%32*16+x;a[idx]=1;any=true;q.candidateCells++;
    }
   }
   if(any)ch[k]=std::move(c);
  }
 }
 void identifyAll(){
  for(auto&kv:layers){
   int y=kv.first;auto&a=kv.second;
   auto&ids=roomIDs[y];ids.assign(A,-1);
   for(int i=0;i<A;i++){
    if(a[i]!=1)continue;Room rm;rm.y=y;rm.cells.push_back(i);a[i]=2;
    int per=0,bounded=0,edge=0,walkable=0,existing=0,solid=0;
    for(size_t p=0;p<rm.cells.size();p++){
     auto j=rm.cells[p];int x=j%N,z=j/N;
     rm.minx=std::min(x,rm.minx);rm.maxx=std::max(x,rm.maxx);rm.minz=std::min(z,rm.minz);rm.maxz=std::max(z,rm.maxz);
     auto b=get(x,y+1,z),t=get(x,y+2,z);walkable+=walkBlock(b)&&clear(t);existing+=priorFurniture(b)&&!cloth(b);solid+=clear(b)&&clear(t);
     for(int d=0;d<4;d++){
      int xx=x+DX[d],zz=z+DZ[d];
      if(!inside(xx,zz)){edge++;per++;continue;}
      int n=zz*N+xx;if(a[n]){if(a[n]==1){a[n]=2;rm.cells.push_back(n);}continue;}
      per++;if(protectedAt(xx,zz)){edge++;continue;}
      auto b1=get(xx,y+1,zz),b2=get(xx,y+2,zz);
      if(wall(b1)||wall(b2)||door(b1)||door(b2))bounded++;
     }
    }
    int sz=rm.cells.size();
    // Reject open spaces, corridor-sized fragments without safe circulation,
    // exceptionally large uncertain spaces and protected/region boundaries.
    if(edge)q.edgeAreas++;
    if(sz<6||rm.maxx-rm.minx<1||rm.maxz-rm.minz<1||sz>16000||
       bounded*100<(per-edge)*72||edge*5>per||walkable<std::max(3,sz/3)) {q.rejected++;continue;}
    if(sz<12)q.small++;
    rm.h=hash(rx*N+rm.minx,rz*N+rm.minz,0x28+y);
    auto id=rooms.size();for(int j:rm.cells)ids[j]=id;rooms.push_back(std::move(rm));
   }
  }
 }
 bool access(const Room&rm,int x,int z,int id){
  return inRoom(rm,x,z,id)&&walkBlock(get(x,rm.y+1,z))&&clear(get(x,rm.y+2,z));
 }
 bool safeClear(const Room&rm,int x,int z,int id){
  return inside(x,z)&&x>=2&&z>=2&&x<N-2&&z<N-2&&!protectedAt(x,z)&&inRoom(rm,x,z,id)&&
    plain(x,rm.y+1,z)&&plain(x,rm.y+2,z)&&!nearDoor(rm,x,z);
 }
 // Test that deleting the candidate footprint does not sever any route between
 // adjacent currently walkable cells. The local flood is intentionally strict:
 // if connectivity cannot be proved in a seven-block halo, skip the furniture.
 bool safeGroup(const Room&rm,int id,const std::vector<int>& block){
  if(block.empty())return false;
  std::set<int> blocked(block.begin(),block.end()),neighbors;
  int l=N,h=-1,t=N,b=-1;
  for(int j:block){
   int x=j%N,z=j/N;if(!safeClear(rm,x,z,id))return false;
   l=std::min(l,x);h=std::max(h,x);t=std::min(t,z);b=std::max(b,z);
   for(int d=0;d<4;d++){int xx=x+DX[d],zz=z+DZ[d],k=zz*N+xx;if(access(rm,xx,zz,id)&&!blocked.count(k))neighbors.insert(k);}
  }
  if(neighbors.size()<2)return false;
  l=std::max(0,l-4);h=std::min(N-1,h+4);t=std::max(0,t-4);b=std::min(N-1,b+4);
  std::set<int> seen;std::vector<int> todo{*neighbors.begin()};seen.insert(todo[0]);
  for(size_t i=0;i<todo.size();i++){
   int x=todo[i]%N,z=todo[i]/N;
   for(int d=0;d<4;d++){
    int xx=x+DX[d],zz=z+DZ[d],k=zz*N+xx;
    if(xx<l||xx>h||zz<t||zz>b||seen.count(k)||blocked.count(k)||!access(rm,xx,zz,id))continue;
    seen.insert(k);todo.push_back(k);
   }
  }
  for(int k:neighbors)if(!seen.count(k))return false;
  return true;
 }
 bool change(int x,int y,int z,const std::string& n,const std::string& kind,const std::map<std::string,std::string>& props={}){
  if(!inside(x,z)||protectedAt(x,z)||get(x,y,z)=="minecraft:"+n)return false;
  if(!put(x,y,z,n,props))return false;
  if(!sampled.count(kind)){
   sampled.insert(kind);marks.push_back({rx*N+x,y,rz*N+z,n,kind});
  }
  return true;
 }
 bool furnishing(int x,int y,int z,const std::string& n,const std::map<std::string,std::string>& props={}){
  if(!plain(x,y,z))return false;
  if(change(x,y,z,n,"furniture",props)){q.furnishings++;return true;}return false;
 }
 bool accent(int x,int y,int z,const std::string& n){
  if(!plain(x,y,z))return false;
  if(change(x,y,z,n,"accent")){q.accents++;return true;}return false;
 }
 bool lightAt(int x,int y,int z){
  if(!plain(x,y,z))return false;
  if(change(x,y,z,"light","light",{{"level","13"},{"waterlogged","false"}})){q.lights++;return true;}return false;
 }
 bool placeGroup(const Room&rm,int id,int j,int d,int theme){
  int x=j%N,z=j/N,y=rm.y+1;
  int e=(d+1)%4;int xx=x+DX[e],zz=z+DZ[e];if(!inside(xx,zz))return false;
  // A pair of adjacent, genuinely supported perimeter cells; leave the central
  // room and both entrances unobstructed. Themes are inferred, not surveyed.
  if(wallDir(rm,xx,zz,id)!=d)return false;
  std::vector<int> cells{j,zz*N+xx};if(!safeGroup(rm,id,cells))return false;
  auto seat=[&](int a,int b,const std::string&name){return furnishing(a,y,b,name,{{"facing",BACK[d]},{"half","bottom"},{"shape","straight"},{"waterlogged","false"}});};
  auto top=[&](int a,int b,const std::string&n){return furnishing(a,y,b,n,{{"type","top"},{"waterlogged","false"}});};
  bool p=false;
  switch(theme){
   case 0: // continuous timber sofa / two seats, not loose scattered blocks
    p=seat(x,z,"dark_oak_stairs");p=seat(xx,zz,"dark_oak_stairs")||p;break;
   case 1: // two-piece kitchen: counter and basin
    p=furnishing(x,y,z,"smooth_quartz");p=furnishing(xx,y,zz,"cauldron")||p;break;
   case 2: // decorative low bed with pillow; no pretend functional bed
    p=furnishing(x,y,z,"white_wool");p=furnishing(xx,y,zz,"cyan_wool")||p;break;
   case 3: // workstation with desk and seat
    p=top(x,z,"dark_oak_slab");p=seat(xx,zz,"spruce_stairs")||p;break;
   case 4: // shop/service counter and product shelving
    p=furnishing(x,y,z,"smooth_stone");p=furnishing(xx,y,zz,"bookshelf")||p;break;
   case 5: // small washroom with countertop and basin
    p=furnishing(x,y,z,"smooth_quartz");p=furnishing(xx,y,zz,"cauldron")||p;break;
  }
  if(p&&(theme==1||theme==4||theme==5)){
   if(plain(x,y+1,z)&&rm.y+3<surface(x,z))accent(x,y+1,z,"potted_fern");
  }
  return p;
 }
 bool placeSingle(const Room&rm,int id,int j,int d,int theme){
  int x=j%N,z=j/N,y=rm.y+1;if(!safeGroup(rm,id,{j}))return false;
  if(theme==1||theme==5)return furnishing(x,y,z,"cauldron");
  if(theme==3||theme==4)return furnishing(x,y,z,"bookshelf");
  return furnishing(x,y,z,"oak_stairs",{{"facing",BACK[d]},{"half","bottom"},{"shape","straight"},{"waterlogged","false"}});
 }
 void finishFacade(const Room&rm,int id,int theme){
  // Respect any existing glazing: only infer modest windows on entirely
  // unglazed generic wall runs. No new footprint, facade projection or height.
  bool hasGlass=false;std::vector<std::tuple<int,int,int>> runs;
  int y=rm.y;
  for(int j:rm.cells){
   int x=j%N,z=j/N;
   for(int d=0;d<4;d++){
    int wx=x+DX[d],wz=z+DZ[d],ox=wx+DX[d],oz=wz+DZ[d];
    if(!inside(ox,oz)||protectedAt(wx,wz)||inRoom(rm,wx,wz,id))continue;
    if(has(get(wx,y+1,wz),"glass")||has(get(wx,y+2,wz),"glass"))hasGlass=true;
    if(!plain(ox,y+1,oz)||!plain(ox,y+2,oz)||surface(ox,oz)>=y+2)continue;
    auto mat=get(wx,y+2,wz);
    if(!generatedWall(mat)||get(wx,y+1,wz)!=mat||!wall(get(wx,y+3,wz))||surface(wx,wz)<=y+2)continue;
    int e=(d+1)%4,ex=DX[e],ez=DZ[e];bool ok=true;
    for(int a=-1;a<=1;a++){
     int u=wx+a*ex,v=wz+a*ez,px=ox+a*ex,pz=oz+a*ez;
     if(!inside(px,pz)||protectedAt(u,v)||get(u,y+2,v)!=mat||get(u,y+1,v)!=mat||!plain(px,y+2,pz)||surface(px,pz)>=y+2||!inRoom(rm,x+a*ex,z+a*ez,id))ok=false;
    }
    if(!ok||nearDoor(rm,x,z)||theme==5)continue;
    int along=(d%2==0?rz*N+wz:rx*N+wx);
    if(((along%4)+4)%4!=int(rm.h%4))continue;
    runs.emplace_back(wx,y+2,wz);
   }
  }
  if(!hasGlass){
   for(auto [x,y,z]:runs)if(change(x,y,z,"light_gray_stained_glass","window"))q.windows++;
  }
  // Existing wool on a flat contiguous rooftop is replaced with the same
  // dye colour of robust construction material; existing tiles and trims stay.
  for(int j:rm.cells){
   int x=j%N,z=j/N,top=surface(x,z);
   if(top<rm.y+3||top>rm.y+10||x<2||z<2||x>=N-2||z>=N-2)continue;
   auto mat=get(x,top,z);if(!wool(mat))continue;
   std::string n=mat.substr(10,mat.size()-10-5)+"_concrete";
   bool flat=true;for(int d=0;d<4;d++){auto adj=get(x+DX[d],top,z+DZ[d]);if(protectedAt(x+DX[d],z+DZ[d])||surface(x+DX[d],z+DZ[d])!=top||(adj!=mat&&adj!="minecraft:"+n))flat=false;}
   if(!flat)continue;
   if(change(x,top,z,n,"roof"))q.roofs++;
  }
 }
 void furnishAll(){
  for(int id=0;id<(int)rooms.size();id++){
   auto&rm=rooms[id];q.areas++;int theme=rm.cells.size()<12?5:rm.h%5;q.themes[theme]++;
   int existing=0,existingLight=0,clearCount=0;
   for(int j:rm.cells){int x=j%N,z=j/N;auto a=get(x,rm.y+1,z),b=get(x,rm.y+2,z);existing+=priorFurniture(a)&&!cloth(a);existingLight+=a=="minecraft:light"||b=="minecraft:light"||a=="minecraft:lantern"||b=="minecraft:lantern";clearCount+=access(rm,x,z,id);}
   if(existing)q.existingAreas++;else q.emptyAreas++;
   uint64_t before=q.furnishings;
   // Prioritize wall-aligned groups for every accepted floor. Decorate already
   // occupied floors sparingly; a formerly empty floor gets multiple groups.
   std::vector<std::pair<uint32_t,int>> order;
   for(int j:rm.cells)order.push_back({hash(rx*N+j%N,rz*N+j/N,rm.h),j});std::sort(order.begin(),order.end());
   int goal=existing?std::min(2,clearCount/14):std::max(1,std::min(6,clearCount/14+1));
   int groups=0;
   if(goal>0)for(auto [h,j]:order){
    if(groups>=goal)break;int x=j%N,z=j/N;
    if(!safeClear(rm,x,z,id))continue;int d=wallDir(rm,x,z,id);if(d<0)continue;
    if(placeGroup(rm,id,j,d,theme))groups++;
   }
   if(!existing&&q.furnishings==before)for(auto [h,j]:order){
    int x=j%N,z=j/N,d=wallDir(rm,x,z,id);if(d>=0&&placeSingle(rm,id,j,d,theme))break;
   }
   int added=q.furnishings-before;if(added)q.newAreas++;
   if(existing||added)q.furnishedAreas++;else q.remainingEmpty++;
   if(!existingLight&&rm.cells.size()>=6)for(auto [h,j]:order){
    int x=j%N,z=j/N;
    if(!protectedAt(x,z)&&access(rm,x,z,id)&&plain(x,rm.y+2,z)&&!nearDoor(rm,x,z)&&lightAt(x,rm.y+2,z))break;
   }
   finishFacade(rm,id,theme);
   if(added && visits.size()<10){
    for(auto [h,j]:order){int x=j%N,z=j/N;
     if(access(rm,x,z,id)&&plain(x,rm.y+1,z)&&clear(get(x,rm.y+2,z))&&x>10&&z>10&&x<N-10&&z<N-10){
      visits.emplace_back(rx*N+x,rm.y+1,rz*N+z,(int)rm.cells.size(),added,THEMES[theme]);break;
     }}
   }
  }
 }
};
RS process(const fs::path&p,const fs::path& out){
 int rx,rz;if(sscanf(p.filename().string().c_str(),"r.%d.%d.mca",&rx,&rz)!=2)throw std::runtime_error("region filename");
 Renewal w(rx,rz,read(p));w.scanAll();if(!w.layers.empty()){w.identifyAll();w.furnishAll();}
 if(w.q.furnishings+w.q.accents+w.q.lights+w.q.windows+w.q.roofs){
  auto data=w.finish();w.q.modified=w.st.modifiedChunks;if(!w.q.modified)throw std::runtime_error("missing modified chunks");
  write(out/p.filename(),data);w.q.regions++;
 }
 std::lock_guard<std::mutex> g(io);
 std::ofstream a(out/"regional_audit.tsv",std::ios::app);
 a<<rx<<'\t'<<rz<<'\t'<<w.q.scanned<<'\t'<<w.q.protectedChunks<<'\t'<<w.q.areas<<'\t'<<w.q.existingAreas<<'\t'<<w.q.emptyAreas<<'\t'<<w.q.newAreas<<'\t'<<w.q.remainingEmpty<<'\t'<<w.q.furnishings<<'\t'<<w.q.windows<<'\t'<<w.q.roofs<<'\n';
 std::ofstream m(out/"samples.tsv",std::ios::app);for(auto&s:w.marks)m<<s.x<<'\t'<<s.y<<'\t'<<s.z<<'\t'<<s.block<<'\t'<<s.kind<<'\n';
 std::ofstream v(out/"visits.tsv",std::ios::app);for(auto&[x,y,z,area,furn,t]:w.visits)v<<x<<'\t'<<y<<'\t'<<z<<'\t'<<area<<'\t'<<furn<<'\t'<<t<<'\n';
 return w.q;
}

#ifndef RENEW_LIBRARY
int main(int argc,char**argv){
 if(argc<4){std::cerr<<"renew source_region output_region protected_chunks [threads] [one region]\n";return 1;}
 std::ifstream prot(argv[3]);if(!prot)return 1;int x,z;while(prot>>x>>z)lock.insert({x,z});
 fs::path in=argv[1],out=argv[2];fs::create_directories(out);
 std::vector<fs::path> paths;for(auto&e:fs::directory_iterator(in))if(e.path().extension()==".mca"&&(argc<6||e.path().filename()==argv[5]))paths.push_back(e.path());
 std::sort(paths.begin(),paths.end());
 std::atomic<size_t> next{0},done{0};std::atomic<int> errors{0};RS total;int ct=argc>4?std::stoi(argv[4]):4;
 std::vector<std::thread> vs;
 for(int k=0;k<ct;k++)vs.emplace_back([&]{for(;;){auto i=next.fetch_add(1);if(i>=paths.size())break;
  try{RS s=process(paths[i],out);std::lock_guard<std::mutex> g(io);total+=s;auto d=++done;if(d%25==0||d==paths.size())std::cout<<d<<"/"<<paths.size()<<" chunks="<<total.scanned<<" floors="<<total.areas<<" furniture="<<total.furnishings<<" empty_remaining="<<total.remainingEmpty<<" windows="<<total.windows<<std::endl;}
  catch(std::exception&e){std::lock_guard<std::mutex> g(io);++errors;++done;std::cerr<<paths[i]<<": "<<e.what()<<std::endl;}
 }});
 for(auto&t:vs)t.join();
 std::cout<<"FINAL errors="<<errors<<" scanned="<<total.scanned<<" protected="<<total.protectedChunks<<" parsed="<<total.parsed<<" roof_columns="<<total.roofColumns<<" candidates="<<total.candidateCells<<" areas="<<total.areas<<" rejected="<<total.rejected<<" edge_areas="<<total.edgeAreas<<" small="<<total.small<<" existing="<<total.existingAreas<<" empty_before="<<total.emptyAreas<<" furnished_after="<<total.furnishedAreas<<" newly_enhanced="<<total.newAreas<<" empty_after="<<total.remainingEmpty<<" furniture="<<total.furnishings<<" accents="<<total.accents<<" lights="<<total.lights<<" windows="<<total.windows<<" roofs="<<total.roofs<<" changed_chunks="<<total.modified<<" changed_regions="<<total.regions;
 for(int i=0;i<6;i++)std::cout<<" theme_"<<THEMES[i]<<"="<<total.themes[i];std::cout<<std::endl;
 return errors?2:0;
}

#endif
