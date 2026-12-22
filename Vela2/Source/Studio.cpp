#include <cmath>
#include <algorithm>
#include <thread>
#include <atomic>
#include <vector>
#include <fstream>
#include <map>
#include <iostream>
#include <sstream>
#include <array>
using namespace std;
struct V{double x=0,y=0,z=0;
double operator[](int i)const{return (&x)[i];}
V operator+(V b)const{return {x+b.x,y+b.y,z+b.z};}
V operator-(V b)const{return {x-b.x,y-b.y,z-b.z};}
V operator*(double a)const{return {x*a,y*a,z*a};}
double dot(V b)const{return x*b.x+y*b.y+z*b.z;}
V cross(V b)const{return {y*b.z-z*b.y,z*b.x-x*b.z,x*b.y-y*b.x};}
V unit()const{return *this*(1/sqrt(dot(*this)+1e-30));}
};
struct Tri{V a,b,c,n,m;int i;};
vector<Tri> tris;
struct Node{V lo={1e6,1e6,1e6},hi={-1e6,-1e6,-1e6};int l,r;Node *a=0,*b=0;
void extend(V p){for(int j=0;j<3;j++){(&lo.x)[j]=min(lo[j],p[j]);(&hi.x)[j]=max(hi[j],p[j]);}}
Node(int x,int y):l(x),r(y){
 for(int j=l;j<r;j++){auto &t=tris[j];extend(t.a);extend(t.a+t.b);extend(t.a+t.c);}
 if(r-l>6){V d=hi-lo;int k=d.x>d.y?0:1;if(d.z>d[k])k=2;int h=(l+r)/2;
 nth_element(tris.begin()+l,tris.begin()+h,tris.begin()+r,[k](auto &a,auto &b){return a.m[k]<b.m[k];});
 a=new Node(l,h);b=new Node(h,r);}}
bool ray(V o,V d,V inv,double &best,int &idx,bool any){
 double mn=0,mx=best;
 for(int j=0;j<3;j++){double u=(lo[j]-o[j])*inv[j],v=(hi[j]-o[j])*inv[j];mn=max(mn,min(u,v));mx=min(mx,max(u,v));if(mn>mx+.00001)return false;}
 if(a){bool h=a->ray(o,d,inv,best,idx,any);if(any&&h)return true;return b->ray(o,d,inv,best,idx,any)||h;}
 bool hit=false;
 for(int j=l;j<r;j++){auto &t=tris[j];V p=d.cross(t.c);double det=t.b.dot(p);if(abs(det)<1e-12)continue;
 V s=o-t.a;double u=s.dot(p)/det;if(u<0||u>1)continue;V q=s.cross(t.b);double v=d.dot(q)/det;if(v<0||u+v>1)continue;double w=t.c.dot(q)/det;if(w>.0001&&w<best){best=w;idx=j;hit=true;if(any)return true;}}
 return hit;}
};
Node *scene;
V inv(V d){return {1/(d.x+1e-18),1/(d.y+1e-18),1/(d.z+1e-18)};}
thread_local unsigned seed=17;
double randf(){seed^=seed<<13;seed^=seed>>17;seed^=seed<<5;return seed/4294967296.;}
V jitter(){double z=2*randf()-1,a=randf()*6.2831853,r=sqrt(1-z*z);return {r*cos(a),r*sin(a),z};}
V white={255,255,255},light=V{-.35,-.55,.9}.unit();
map<string,V> palette={{"ink",{37,51,64}},{"eye",{12,21,31}},{"sea",{15,173,163}},{"pad",{67,92,104}},{"pcb",{28,99,74}},{"red",{237,58,35}},{"ivory",{242,252,226}},{"amber",{253,145,41}},{"lens",{26,62,69}}};
V cols[128];string mat[128];int mode;
V sample(V o,V d,double y,int dep=0){
 int j=-1;double hit=1e5;
 V bg=V{226,234,236}+V{19,14,10}*y;
 if(!scene->ray(o,d,inv(d),hit,j,false)){
   if(dep)return bg;
   double floor=mode==0?-52:mode==1?-27:-79;
   V p=o+d*((floor-o.z)/d.z);
   V l=(V{-.18,-.16,1}+jitter()*.57).unit();
   int k;double dist=220;
   if(scene->ray(p,l,inv(l),dist,k,true))bg=bg*(1-.28*exp(-dist*.024));
   return bg;
 }
 auto &t=tris[j];V n=t.n;if(n.dot(d)>0)n=n*(-1);
 V p=o+d*hit+n*.004;
 V c=cols[t.i];int k;
 V l=(light+jitter()*.42).unit();double dist=120;
 double lam=max(0.,n.dot(l));if(lam>0&&scene->ray(p,l,inv(l),dist,k,true))lam*=.2;
 double ao=1;
 for(int a=0;a<3;a++){V r=(n+jitter()).unit();dist=15;if(scene->ray(p,r,inv(r),dist,k,true))ao-=.21*exp(-dist/7);}
 double spec=pow(max(0.,(light-d).unit().dot(n)),27);
 double edge=pow(1-abs(d.dot(n)),4);
 V out=c*(.66+.47*lam+.17*n.z)+white*(.135*spec+.16*edge+.09*max(0.,n.y));
 if(mat[t.i]=="lens"&&dep==0){
  double q=.72*p.x+p.z;
  double r=.06+.11*exp(-pow((q+14)/11,2))+.09*exp(-pow((q-31)/22,2));
  V through=sample(p+d*(1.03/abs(d.y)),d,y,1);
  out=c*.79+through*.19+white*r+V{5,12,14}*(1+p.z/52.);
 }
 if(mat[t.i]=="eye")out=out+V{12,19,26}*exp(-pow((p.x+.45*p.z)/1.2,2));
 return out*ao;
}
int main(int argc,char**argv){
 mode=atoi(argv[1]);int W=atoi(argv[2]),H=round(W*(mode==2?.665:mode==1?.47:.555)),spp=atoi(argv[3]);
 ifstream f("Arc.mesh",ios::binary),g("../parts.csv");string line;getline(g,line);
 int i,N,M;V eye=mode==2?V{.38,-1,.32}:mode==1?V{-.54,-1,.37}:V{.58,-1,.295};
 V d=eye.unit()*-1,u=d.cross({0,0,1}).unit(),v=u.cross(d);
 double minx=1e5,maxx=-1e5,miny=1e5,maxy=-1e5;
 while(f.read((char*)&i,4)){
 f.read((char*)&N,4);f.read((char*)&M,4);vector<V> pts(N/3);vector<int> idx(M);f.read((char*)pts.data(),8*N);f.read((char*)idx.data(),4*M);
 getline(g,line);stringstream ss(line);string cat,name,c;getline(ss,cat,',');getline(ss,name,',');getline(ss,c,',');
 if(mode<2&&cat.find("Pack")==0)continue;
 if(mode==1&&(cat=="Inserts"||cat=="Rims"))continue;
 cols[i]=palette[c];mat[i]=c;
 for(auto &p:pts){p=p*10;if(mode==1&&name.find("Slide 10")==0)p.x-=10;
 minx=min(minx,p.dot(u));maxx=max(maxx,p.dot(u));miny=min(miny,p.dot(v));maxy=max(maxy,p.dot(v));}
 for(int a=0;a<M;a+=3){V A=pts[idx[a]],B=pts[idx[a+1]],C=pts[idx[a+2]];tris.push_back({A,B-A,C-A,(B-A).cross(C-A).unit(),(A+B+C)*(1./3),i});}}
 scene=new Node(0,tris.size());
 double scale=max((maxx-minx)/W,(maxy-miny)/H)*1.16;
 V center=u*((minx+maxx)/2)+v*((miny+maxy)/2)-d*600;
 vector<unsigned char> pix(W*H*3);atomic<int> row(0);
 auto worker=[&](){while(true){int y=row++;if(y>=H)break;seed=(y+1)*873469;
 for(int x=0;x<W;x++){V color;for(int a=0;a<spp;a++){V o=center+u*((x+randf()-W*.5)*scale)+v*((H*.5-y-randf())*scale);color=color+sample(o,d,1.*y/H);}
 for(int k=0;k<3;k++)pix[(y*W+x)*3+k]=clamp(color[k]/spp+.5,0.,255.);}}};
 vector<thread> threads;for(int k=0;k<7;k++)threads.emplace_back(worker);for(auto &t:threads)t.join();
 cout<<"P6\n"<<W<<" "<<H<<"\n255\n";cout.write((char*)pix.data(),pix.size());
}
