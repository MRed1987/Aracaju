#define RENEW_LIBRARY
#include "../v2.8/renew.cpp"
#undef RENEW_LIBRARY

// The source mask contains only high-confidence matched building footprints.
// Existing room plates are detected using actual saved walls, floors and ceilings.
// This pass produces reserved furniture footprints, never edits terrain.
struct Entry{int id=0,kind=0,ground=0,scope=0;};
struct Placement{int x,y,z,d,span,bid,kind,area,vx,vz;std::string model;};
struct Tot{
 uint64_t regions=0,scanned=0,rooms=0,qualified=0,enhanced=0,unfit=0,placements=0,rejected=0;
 uint64_t bytype[15]{};
 Tot& operator+=(const Tot&o){regions+=o.regions;scanned+=o.scanned;rooms+=o.rooms;qualified+=o.qualified;enhanced+=o.enhanced;unfit+=o.unfit;placements+=o.placements;rejected+=o.rejected;for(int j=0;j<15;j++)bytype[j]+=o.bytype[j];return *this;}
};
struct Planner:Renewal{
 std::vector<Entry> mask;
 std::vector<Placement> placed;
 Tot audit;
 Planner(int rx,int rz,Bytes b,const fs::path& m):Renewal(rx,rz,std::move(b)),mask(A){
  std::ifstream f(m);if(!f)throw std::runtime_error("missing source mask");int z,a,b2,id,k,g,s;
  while(f>>z>>a>>b2>>id>>k>>g>>s){
   if(z<0||z>=N||a<0||b2>=N||a>b2||id<1||k<1||k>14)throw std::runtime_error("bad mask");
   for(int x=a;x<=b2;x++){auto &v=mask[z*N+x];if(v.id==0)v={id,k,g,s};else if(v.id!=id)v.id=-1;}
  }
 }
 bool access2(const Room&rm,int x,int z,int id){
  return access(rm,x,z,id)&&!occupied.count(key(x,rm.y,z));
 }
 bool eligible(const Room&rm,int id,int x,int z,int bid,int d){
  if(!inside(x,z)||x<2||z<2||x>=N-2||z>=N-2||protectedAt(x,z)||mask[z*N+x].id!=bid||!inRoom(rm,x,z,id)||occupied.count(key(x,rm.y,z)))return false;
  if(!plain(x,rm.y+1,z)||!plain(x,rm.y+2,z)||!floorMat(get(x,rm.y,z))||nearDoor(rm,x,z))return false;
  int wx=x+DX[d],wz=z+DZ[d];if(protectedAt(wx,wz)||inRoom(rm,wx,wz,id))return false;
  auto lo=get(wx,rm.y+1,wz),hi=get(wx,rm.y+2,wz);
  if(!wall(lo)||!wall(hi)||has(lo,"glass")||has(hi,"glass")||door(lo)||door(hi))return false;
  for(int dx=-2;dx<=2;dx++)for(int dz=-2;dz<=2;dz++)if(abs(dx)+abs(dz)<=2&&inside(x+dx,z+dz)&&door(get(x+dx,rm.y+2,z+dz)))return false;
  return true;
 }
 bool connected(const Room&rm,int id,const std::vector<int>& block){
  std::set<int> blocked(block.begin(),block.end()),neighbors;
  int l=N,h=-1,t=N,b=-1;
  for(int j:block){
   int x=j%N,z=j/N;l=std::min(l,x);h=std::max(h,x);t=std::min(t,z);b=std::max(b,z);
   for(int d=0;d<4;d++){int xx=x+DX[d],zz=z+DZ[d],k=zz*N+xx;if(access2(rm,xx,zz,id)&&!blocked.count(k))neighbors.insert(k);}
  }
  if(neighbors.size()<2)return false;
  l=std::max(0,l-5);h=std::min(N-1,h+5);t=std::max(0,t-5);b=std::min(N-1,b+5);
  std::set<int> seen;std::vector<int> todo{*neighbors.begin()};seen.insert(todo[0]);
  for(size_t i=0;i<todo.size();i++){
   int x=todo[i]%N,z=todo[i]/N;
   for(int d=0;d<4;d++){
    int xx=x+DX[d],zz=z+DZ[d],k=zz*N+xx;
    if(xx<l||xx>h||zz<t||zz>b||seen.count(k)||blocked.count(k)||!access2(rm,xx,zz,id))continue;
    seen.insert(k);todo.push_back(k);
   }
  }
  for(int k:neighbors)if(!seen.count(k))return false;
  return true;
 }
 std::string model(int kind,uint32_t h,int group,int area,int span,int level){
  if(span==1){
   if(kind==1||kind==2)return "compact_home";
   if(kind==3||kind==4||kind==5||kind==6||kind==14)return "compact_shelf";
   if(kind==7||kind==8||kind==11||kind==13)return "compact_desk";
   return "compact_seat";
  }
  switch(kind){
   case 1:{const char*m[]={"home_lounge","home_bed","home_kitchen","home_dining","home_storage"};return m[(h+group*2)%5];}
   case 2:return (level<=2&&area>28&&group==0)?"hotel_reception":(h+group)%2?"hotel_bed":"hotel_desk";
   case 3:return group%2?"restaurant_booth":"restaurant_counter";
   case 4:return group%3?"retail_shelf":"retail_counter";
   case 5:return group%2?"market_produce":"market_pantry";
   case 6:return group%2?"clothes_rack":"retail_counter";
   case 7:return group%2?"office_bookcase":"office_desk";
   case 8:return group%3?"school_desk":"school_board";
   case 9:return area>35&&group==0?"clinic_reception":"clinic_waiting";
   case 10:return "church_pew";
   case 11:return group%2?"gym_equipment":"gym_bench";
   case 12:return "workbench";
   case 13:return group%2?"civic_waiting":"civic_counter";
   case 14:return group%3?"library_shelf":"library_reading";
  }throw std::runtime_error("kind");
 }
 void plan(){
  audit.regions=1;audit.scanned=q.scanned;audit.rooms=rooms.size();audit.rejected=q.rejected;
  for(int id=0;id<(int)rooms.size();id++){
   auto&rm=rooms[id];int size=rm.cells.size();
   std::map<int,int> votes;Entry entry;int best=0,bid=0;
   for(int j:rm.cells){auto v=mask[j];if(v.id>0){auto n=++votes[v.id];if(n>best){best=n;bid=v.id;entry=v;}}}
   // A majority of actual room cells must be inside one specific source outline;
   // mixed-use POIs may only furnish the ground storey.
   if(!bid||best*100<size*72||votes.size()>1||rm.y<entry.ground-1||(entry.scope&&rm.y>entry.ground+3))continue;
   audit.qualified++;
   int clearCount=0;for(int j:rm.cells)clearCount+=access2(rm,j%N,j/N,id);
   // Reserve less than 16% of currently accessible floor, at most four models.
   int budget=clearCount/6,goal=std::min(4,std::max(1,clearCount/22));
   if(clearCount<7||budget<1){audit.unfit++;continue;}
   std::vector<std::pair<uint32_t,int>> order;
   for(int j:rm.cells)order.push_back({hash(rx*N+j%N,rz*N+j/N,rm.h),j});std::sort(order.begin(),order.end());
   int before=placed.size(),used=0;
   for(int group=0;group<goal&&used<budget;group++){
    bool done=false;
    for(int span=std::min(2,budget-used);span>=1&&!done;span--)for(auto [h,j]:order){
     int x=j%N,z=j/N;
     for(int d=0;d<4;d++){
      if(!eligible(rm,id,x,z,bid,d))continue;
      int e=(d+1)%4,xx=x+DX[e],zz=z+DZ[e];std::vector<int> cells{j};
      if(span==2){if(!eligible(rm,id,xx,zz,bid,d))continue;cells.push_back(zz*N+xx);}
      if(!connected(rm,id,cells))continue;
      // Keep at least a full accessible adjacent cell on the room side.
      int ax=x-DX[d],az=z-DZ[d];if(!access2(rm,ax,az,id))continue;
      if(span==2&&!access2(rm,xx-DX[d],zz-DZ[d],id))continue;
      for(int cell:cells)reserve(cell%N,rm.y,cell/N);
      placed.push_back({rx*N+x,rm.y+1,rz*N+z,d,span,bid,entry.kind,size,rx*N+ax,rz*N+az,model(entry.kind,rm.h,group,size,span,rm.y-entry.ground)});
      audit.bytype[entry.kind]++;used+=span;done=true;break;
     }
     if(done)break;
    }
    if(!done)break;
   }
   if((int)placed.size()>before)audit.enhanced++;else audit.unfit++;
  }
  audit.placements=placed.size();
 }
};
int main(int argc,char**argv){
 if(argc<5)return 1;fs::path src=argv[1],masks=argv[2],out=argv[3];fs::create_directories(out);
 std::ifstream prot(argv[4]);if(!prot)return 1;int x,z;while(prot>>x>>z)lock.insert({x,z});
 std::vector<fs::path> paths;for(auto&e:fs::directory_iterator(masks))if(e.path().extension()==".tsv")paths.push_back(e.path());
 std::sort(paths.begin(),paths.end());
 std::atomic<size_t> next{0},done{0};std::atomic<int> errors{0};Tot total;std::vector<std::thread> vs;
 for(int k=0;k<4;k++)vs.emplace_back([&]{for(;;){auto i=next.fetch_add(1);if(i>=paths.size())break;
  try{
   int rx,rz;if(sscanf(paths[i].filename().string().c_str(),"r.%d.%d.tsv",&rx,&rz)!=2)throw std::runtime_error("mask name");
   auto p=src/("r."+std::to_string(rx)+"."+std::to_string(rz)+".mca");
   Planner w(rx,rz,read(p),paths[i]);w.scanAll();if(!w.layers.empty()){w.identifyAll();w.plan();}else{w.audit.regions=1;w.audit.scanned=w.q.scanned;}
   std::lock_guard<std::mutex> g(io);total+=w.audit;
   std::ofstream f(out/"placements.tsv",std::ios::app);
   for(auto&a:w.placed)f<<a.x<<'\t'<<a.y<<'\t'<<a.z<<'\t'<<a.d<<'\t'<<a.span<<'\t'<<a.bid<<'\t'<<a.kind<<'\t'<<a.area<<'\t'<<a.vx<<'\t'<<a.vz<<'\t'<<a.model<<'\n';
   auto n=++done;if(n%20==0||n==paths.size())std::cout<<n<<"/"<<paths.size()<<" rooms="<<total.qualified<<" enhanced="<<total.enhanced<<" placements="<<total.placements<<std::endl;
  }catch(std::exception&e){std::lock_guard<std::mutex> g(io);++errors;++done;std::cerr<<paths[i]<<": "<<e.what()<<std::endl;}
 }});
 for(auto&t:vs)t.join();
 std::cout<<"FINAL errors="<<errors<<" regions="<<total.regions<<" chunks="<<total.scanned<<" inspected_rooms="<<total.rooms<<" source_qualified_rooms="<<total.qualified<<" enhanced_rooms="<<total.enhanced<<" no_fit_rooms="<<total.unfit<<" placements="<<total.placements<<" rejected_enclosures="<<total.rejected;
 for(int k=1;k<15;k++)std::cout<<" type_"<<k<<"="<<total.bytype[k];std::cout<<std::endl;
 return errors?2:0;
}
