#define RENEW_LIBRARY
#include "../v2.8/renew.cpp"
#undef RENEW_LIBRARY
struct Shelf{int x,y,z,d,theme,area;std::string mode;};
struct Rescue:Renewal{
 std::vector<Shelf> shelves;int empty=0,unfit=0,already=0;
 Rescue(int x,int z,Bytes b):Renewal(x,z,std::move(b)){}
 void rescue(){
  for(int id=0;id<(int)rooms.size();id++){
   auto&rm=rooms[id];bool ex=false;
   for(int j:rm.cells){auto a=get(j%N,rm.y+1,j/N);if(priorFurniture(a)&&!cloth(a)){ex=true;break;}}
   if(ex){already++;continue;}empty++;
   bool done=false;std::vector<std::pair<uint32_t,int>> order;
   for(int j:rm.cells)order.push_back({hash(rx*N+j%N,rz*N+j/N,rm.h),j});std::sort(order.begin(),order.end());
   // First choice is an actual solid upper wall supporting a 0.18m-deep shelf.
   // In especially tight rooms, a 0.22m slim floor cabinet is placed against
   // a known solid/glazed wall, never across an opening. Displays have no collision.
   for(int pass=0;pass<2&&!done;pass++)for(auto [h,j]:order){
    int x=j%N,z=j/N,y=rm.y+1;if(x<1||z<1||x>=N-1||z>=N-1||protectedAt(x,z))continue;
    if(!walkBlock(get(x,y,z))||!clear(get(x,y+1,z)))continue;
    for(int d=0;d<4;d++){
     int xx=x+DX[d],zz=z+DZ[d];if(protectedAt(xx,zz)||inRoom(rm,xx,zz,id))continue;
     auto low=get(xx,y,zz),high=get(xx,y+1,zz);
     if(door(low)||door(high))continue;
     if(pass==0&&(!wall(high)||has(high,"glass")))continue;
     if(pass==1&&!wall(low))continue;
     // Keep the entry threshold free: a doorway adjacent perpendicular
     // to this shallow shelf means choose a different wall face.
     bool entry=false;for(int e=0;e<4;e++){
      if(e==d)continue;int a=x+DX[e],b=z+DZ[e];if(!inside(a,b))continue;
      if(door(get(a,y,b))||door(get(a,y+1,b)))entry=true;
     }
     if(entry)continue;
     shelves.push_back({rx*N+x,y,rz*N+z,d,int(rm.h%4),int(rm.cells.size()),pass==0?"wall":"cabinet"});done=true;break;
    }
    if(done)break;
   }
   if(!done)unfit++;
  }
 }
};
int main(int argc,char**argv){
 if(argc<4)return 1;fs::path src=argv[1],out=argv[2];fs::create_directories(out);
 std::ifstream prot(argv[3]);if(!prot)return 1;int x,z;while(prot>>x>>z)lock.insert({x,z});
 std::vector<fs::path> paths;for(auto&e:fs::directory_iterator(src))if(e.path().extension()==".mca")paths.push_back(e.path());
 std::atomic<size_t> next{0},done{0};std::atomic<int> errs{0};uint64_t total=0,placed=0,remaining=0,already=0,scanned=0;std::vector<std::thread> vs;
 for(int k=0;k<4;k++)vs.emplace_back([&]{for(;;){auto i=next.fetch_add(1);if(i>=paths.size())break;
  try{int rx,rz;sscanf(paths[i].filename().string().c_str(),"r.%d.%d.mca",&rx,&rz);Rescue r(rx,rz,read(paths[i]));r.scanAll();if(!r.layers.empty()){r.identifyAll();r.rescue();}
   std::lock_guard<std::mutex> g(io);total+=r.empty;placed+=r.shelves.size();remaining+=r.unfit;already+=r.already;scanned+=r.q.scanned;
   std::ofstream f(out/"shelves.tsv",std::ios::app);for(auto&s:r.shelves)f<<s.x<<'\t'<<s.y<<'\t'<<s.z<<'\t'<<s.d<<'\t'<<s.theme<<'\t'<<s.area<<'\t'<<s.mode<<'\n';
   auto n=++done;if(n%25==0||n==paths.size())std::cout<<n<<"/"<<paths.size()<<" empty="<<total<<" shelves="<<placed<<" unresolved="<<remaining<<std::endl;
  }catch(std::exception&e){std::lock_guard<std::mutex> g(io);++errs;++done;std::cerr<<paths[i]<<": "<<e.what()<<std::endl;}
 }});
 for(auto&t:vs)t.join();
 std::cout<<"FINAL errors="<<errs<<" regions="<<paths.size()<<" chunks="<<scanned<<" existing="<<already<<" empty="<<total<<" shelves="<<placed<<" unresolved="<<remaining<<std::endl;
 return errs?2:0;
}
