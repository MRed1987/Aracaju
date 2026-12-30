// Java 1.21.4 Anvil: traverse NBT and count actual palette indices per column.
#include <bits/stdc++.h>
#include <zlib.h>
using namespace std;
using S=string_view;
void check(bool b){if(!b)throw runtime_error("invalid region, NBT or palette");}
struct Reader {
 S buf;
 S take(size_t n){check(n<=buf.size());auto t=buf.substr(0,n);buf.remove_prefix(n);return t;}
 unsigned num(int n){unsigned v=0;for(unsigned char c:take(n))v=(v<<8)|c;return v;}
 S str(){return take(num(2));}
 int x,z,sy=999,sections=0;
 vector<int> pal; S data;
 unsigned short col[256]={};
 static int flag(S s){
  if(s.ends_with("_door"))return 1;
  if(s.ends_with("_bed"))return 2;
  if(s.ends_with("glass")||s.ends_with("glass_pane"))return 4;
  if(s.ends_with(":ladder"))return 8;
  if(s.ends_with(":barrel")||s.ends_with(":furnace")||s.ends_with(":bookshelf")||s.ends_with(":chest")||s.ends_with(":crafting_table"))return 16;
  if(s.ends_with("_leaves")||s.ends_with("_sapling")||s.ends_with(":mangrove_roots"))return 32;
  if(s.ends_with(":light")||s.ends_with(":lantern")||s.ends_with(":sea_lantern"))return 64;
  if(s.ends_with("_carpet"))return 128;
  return 0;
 }
 void decode(){
  check(!pal.empty()&&pal.size()<=4096);sections++;
  if(data.empty()){check(pal.size()==1);if(pal[0])for(auto &v:col)v|=pal[0];return;}
  int bits=max(4,int(bit_width(unsigned(pal.size()-1)))),per=64/bits;
  check(data.size()==8*((4096+per-1)/per));
  int i=0;
  while(!data.empty()){
   uint64_t word;memcpy(&word,data.data(),8);word=be64toh(word);data.remove_prefix(8);
   for(int j=0;j<per&&i<4096;j++,i++,word>>=bits){
    unsigned k=word&((1u<<bits)-1);check(k<pal.size());col[i%256]|=pal[k];
   }
  }
 }
 void read(int t,int depth,int mode=0){
  check(depth<128&&t>=1&&t<=12);
  if(t<=6){take(1<<min(3,t==5?2:t-1));return;}
  if(t==8){str();return;}
  if(t==9){int k=num(1);unsigned n=num(4);check(n<=buf.size());while(n--)read(k,depth+1,mode);return;}
  if(t!=10){take(size_t(num(4))*(t==7?1:t==11?4:8));return;}
  for(int k;(k=num(1));){
   S key=str();
   if(mode==0&&key=="xPos"){check(k==3&&int(num(4))==x);}
   else if(mode==0&&key=="zPos"){check(k==3&&int(num(4))==z);}
   else if(mode==0&&key=="sections"){check(k==9);read(k,depth+1,1);}
   else if(mode==1&&key=="block_states"){pal.clear();data={};read(k,depth+1,2);decode();}
   else if(mode==2&&key=="palette")read(k,depth+1,3);
   else if(mode==2&&key=="data"){check(k==12);data=take(size_t(num(4))*8);}
   else if(mode==3&&key=="Name"){check(k==8);pal.push_back(flag(str()));}
   else read(k,depth+1,4);
  }
 }
};
int main(int argc,char**argv){
 vector<char> dst(16<<20);
 for(int a=1;a<argc;a++){
  string name=filesystem::path(argv[a]).filename();int rx,rz;
  check(sscanf(name.c_str(),"r.%d.%d.mca",&rx,&rz)==2);
  ifstream f(argv[a],ios::binary);string raw((istreambuf_iterator<char>(f)),{});Reader h{raw};
  for(int i=0;i<1024;i++){
   unsigned loc=h.num(4);if(!loc)continue;
   Reader p{S(raw).substr(size_t(loc>>8)*4096)};unsigned len=p.num(4);
   check(len>1&&len+4<=(loc&255)*4096&&p.num(1)==2);
   uLongf n=dst.size();check(uncompress((Bytef*)dst.data(),&n,(Bytef*)p.take(len-1).data(),len-1)==Z_OK);
   int x=rx*32+i%32,z=rz*32+i/32;Reader r{S(dst.data(),n),x,z};
   check(r.num(1)==10);r.str();r.read(10,0);check(r.buf.empty()&&r.sections);
   cout<<x<<' '<<z<<' '<<r.sections;
   for(int j=0;j<256;j++)if(r.col[j])cout<<' '<<(j*256+r.col[j]);
   cout<<'\n';
  }
 }
}
