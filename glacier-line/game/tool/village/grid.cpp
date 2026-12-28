#include "actor.h"
#include "check.h"
using namespace gl;
int main(){
 std::vector<std::string> err; const auto v=read_valley(load_file,err); if(!v) return 1; Session s(v,{"Jonas",true,"c4",""}); Actor a(s); a.wait(1); Play& p=s.play;
 const double X0=-310,Y0=2560,S=.25; const int NX=1560,NY=1320; const std::size_t N=std::size_t(NX)*NY; std::vector<float> z(N,-999),top(N,-999),over(N,0); std::vector<std::uint8_t> kind(N,255),clear(N,0),lane(N,0),tk(N,255);
 const auto id=[&](int i,int j){return std::size_t(j)*NX+i;};
 for(int j=0;j<NY;++j)for(int i=0;i<NX;++i){const Touch t=v->world.down(V3(X0+(i+.5)*S,Y0+(j+.5)*S,120),200); if(t.ok){top[id(i,j)]=float(t.at.z); tk[id(i,j)]=std::uint8_t(t.kind);}}
 for(int r=0;r<2;++r){const Line&l=p.routes.road[r]; for(double x=0;x<l.end();x+=.12){const Pose q=l.pose(x); if(q.at.x<X0||q.at.y<Y0||q.at.x>X0+NX*S||q.at.y>Y0+NY*S)continue; const double R=Routes::side(r,x,1)+1.27+.12,L=Routes::side(r,x,-1)+1.27+.12; for(double y=-L;y<=R;y+=.12){const V3 w=q.at-q.left*y; const int i=int((w.x-X0)/S),j=int((w.y-Y0)/S); if(i>=0&&j>=0&&i<NX&&j<NY) lane[id(i,j)]=std::uint8_t(1+r);}}}
 std::deque<std::pair<int,int>> q; {const V3 w=p.world(p.people[0].s); V3 g(-168.5,2741.5,1.45); p.ground(g,2,g); int i=int((g.x-X0)/S),j=int((g.y-Y0)/S); z[id(i,j)]=float(g.z); q.push_back({i,j}); (void)w;}
 long n=0; while(!q.empty()){const auto [i,j]=q.front(); q.pop_front(); ++n; const double h=z[id(i,j)]; const V3 w(X0+(i+.5)*S,Y0+(j+.5)*S,h);
  std::uint8_t c=0; for(const double r:{.26,.36,.55}){bool ok=true; v->world.touching(w+V3(0,0,.34+r),w+V3(0,0,1.55),r,[&](const V3&,const V3&,const V3&,Ground){ok=false;}); if(!ok)break; ++c;} if(c>0&&!p.roomy(w))c=0; clear[id(i,j)]=c; const Touch t=v->world.down(w+V3(0,0,2.1),2.2); if(t.ok) over[id(i,j)]=float(t.at.z-h); if(c==0&&!(i==0))continue;
  for(const auto& d:{std::pair<int,int>{1,0},{-1,0},{0,1},{0,-1}}){const int x=i+d.first,y=j+d.second; if(x<0||y<0||x>=NX||y>=NY||z[id(x,y)]>-900)continue; const V3 u(X0+(x+.5)*S,Y0+(y+.5)*S,h); const Touch t2=v->world.down(u+V3(0,0,.45),.9); if(!t2.ok||t2.n.z<.72||std::abs(t2.at.z-h)>.30)continue; if(p.water(V3(u.x,u.y,t2.at.z)).surface>t2.at.z+.03&&p.water(V3(u.x,u.y,t2.at.z)).surface<t2.at.z+60)continue; z[id(x,y)]=float(t2.at.z); kind[id(x,y)]=std::uint8_t(t2.kind); q.push_back({x,y});}}
 FILE*f=fopen("grid.bin","wb"); fwrite(z.data(),4,N,f);fwrite(top.data(),4,N,f);fwrite(over.data(),4,N,f);fwrite(kind.data(),1,N,f);fwrite(clear.data(),1,N,f);fwrite(lane.data(),1,N,f);fwrite(tk.data(),1,N,f);fclose(f); std::printf("%ld cells\n",n);
 for(const MovingBox&b:p.boxes) if(b.at.at.x>X0&&b.at.at.x<X0+NX*S&&b.at.at.y>Y0) std::printf("box %d %.1f %.1f %.1f half %.1f %.1f\n",b.id,b.at.at.x,b.at.at.y,b.at.at.z,b.half.x,b.half.y);
}
