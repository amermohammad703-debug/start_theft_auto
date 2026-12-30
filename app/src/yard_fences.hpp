#pragma once
// Only freestanding yard dividers. Keep the Harbor Walkway rail and outer barriers fixed.
namespace YardFences {
struct Site {std::string_view mesh;rw::V3d root;float length,depth,height;int bays;bool xAxis;};
inline constexpr std::array<Site,6> sites{{
    {"south_loading.rwg",{13.22f,.01f,-90.79f},11.44f,.28f,2.15f,3,true},
    {"south_loading.rwg",{21.10f,.01f,-90.79f},4.33f,.28f,2.15f,1,true},
    {"south_loading.rwg",{39.55f,.015f,-83.04f},5.11f,.28f,1.96f,1,true},
    {"south_loading.rwg",{36.88f,.01f,-87.29f},7.06f,.28f,2.15f,2,false},
    {"dock_link.rwg",{36.86f,.009f,-64.91f},9.89f,.28f,1.52f,3,true},
    {"dock_link.rwg",{28.02f,.009f,-77.58f},7.00f,.28f,1.77f,2,true},
}};
constexpr int maxBays=3;
constexpr float hitSpeed=4.70f,settle=1.10f;
constexpr size_t maxVertices=36000;
inline uint64_t tag(size_t site){return uint64_t(1)<<(42+site);}
inline float run(const Site& s,rw::V3d p){return s.xAxis?p.x-s.root.x:p.z-s.root.z;}
inline float offset(const Site& s,rw::V3d p){return s.xAxis?p.z-s.root.z:p.x-s.root.x;}
inline rw::V3d at(const Site& s,float u,float v,float h=0.f){return s.xAxis?rw::V3d{s.root.x+u,s.root.y+h,s.root.z+v}:rw::V3d{s.root.x+v,s.root.y+h,s.root.z+u};}
inline float joint(const Site& s,int k){return s.length*(float(k)/s.bays-.5f);}
struct Bay {float age=0.f,side=0.f,at=0.f,stop=1.f;};
struct State {std::array<Bay,maxBays> bays{};};
inline float drop(const Bay& b){
    const float t=std::clamp(b.age/.84f,0.f,1.f);
    const float rebound=std::clamp((b.age-.84f)/.26f,0.f,1.f);
    return b.stop*(.014f+.986f*(.33f*t+.67f*t*t)-.028f*std::sin(3.14159265f*rebound));
}
// Keep the stock panels untouched in idle frames. On impact replace only the parent span,
// clipping its original triangle runs into independently deformable bays.
template<class Vertex> bool owns(const Site& s,const Vertex* v){
    for(int j=0;j<3;j++){
        const auto& a=v[j];if(a.kind!=7.f||a.y<s.root.y-.002f||a.y>s.root.y+s.height+.002f)return false;
        const rw::V3d p{a.x,a.y,a.z};
        if(std::abs(run(s,p))>s.length*.5f+.004f||std::abs(offset(s,p))>.067f)return false;
        const auto rgb=[&](float r,float g,float b){return std::abs(a.r-r)<.0003f&&std::abs(a.g-g)<.0003f&&std::abs(a.b-b)<.0003f;};
        if(!rgb(.35f,.38f,.35f)&&!rgb(.32f,.36f,.32f)&&!rgb(.27f,.32f,.28f))return false;
    }
    return true;
}
template<class Vertex> bool attachedSign(size_t i,const Vertex* v){
    // The SOUTH LOADING plaque screws into the west bay, not into an independent post.
    if(i!=5)return false;
    for(int n=0;n<3;n++){
        const auto& a=v[n];
        if(a.x<25.191f||a.x>27.849f||a.y<1.302f||a.y>1.817f||a.z< -77.392f||a.z> -77.305f)return false;
        const bool frame=a.kind==7.f&&std::abs(a.r-.095f)<.0003f&&std::abs(a.g-.175f)<.0003f;
        const bool print=a.kind==2.f&&std::abs(a.r-.86f)<.0003f&&std::abs(a.g-.79f)<.0003f;
        if(!frame&&!print)return false;
    }
    return true;
}
template<class Vertex> float axis(const Site& s,const Vertex& v){return run(s,{v.x,v.y,v.z});}
template<class Vertex> Vertex lerp(Vertex a,const Vertex& b,float t){a.x+=(b.x-a.x)*t;a.y+=(b.y-a.y)*t;a.z+=(b.z-a.z)*t;return a;}
template<class Vertex> auto clip(const Site& s,const std::array<Vertex,6>& input,int n,float cut,bool above){
    std::array<Vertex,6> out{};int m=0;
    const auto keep=[&](float p){return above?p>=cut:p<=cut;};
    for(int j=0;j<n;j++){
        const auto a=input[(j+n-1)%n],b=input[j];const float x=axis(s,a),y=axis(s,b);
        if(keep(x)!=keep(y))out[m++]=lerp(a,b,(cut-x)/(y-x));
        if(keep(y))out[m++]=b;
    }
    return std::make_pair(out,m);
}
template<class Vertex> void split(const Site& s,const Vertex* tri,std::array<std::vector<Vertex>,maxBays>& bays){
    const float u0=axis(s,tri[0]),u1=axis(s,tri[1]),u2=axis(s,tri[2]);
    const float lo=std::min({u0,u1,u2}),hi=std::max({u0,u1,u2});
    for(int k=0;k<s.bays;++k){
        const float left=joint(s,k),right=joint(s,k+1);
        if(lo>right||hi<left||(lo==hi&&lo==right&&k<s.bays-1))continue;
        std::array<Vertex,6> part{tri[0],tri[1],tri[2]};int n=3;
        if(lo<left){auto r=clip(s,part,n,left,true);part=r.first;n=r.second;}
        if(hi>right){auto r=clip(s,part,n,right,false);part=r.first;n=r.second;}
        for(int i=1;i+1<n;i++)bays[k].insert(bays[k].end(),{part[0],part[i],part[i+1]});
    }
}
template<class Vertex> void wire(const Site& s,int k,std::vector<Vertex>& out){
    const float left=joint(s,k),right=joint(s,k+1);
    const int count=int(std::ceil((right-left)/.26f));
    for(int j=-5;j<=count+4;++j)for(float slope:{-.83f,.83f}){
        const float start=left+.26f*j;
        const float h0=.19f*s.height,h1=.86f*s.height;
        const float lo=std::max(h0,h0+std::min((left+.028f-start)/slope,(right-.028f-start)/slope));
        const float hi=std::min(h1,h0+std::max((left+.028f-start)/slope,(right-.028f-start)/slope));
        if(hi-lo<.028f)continue;
        const int rows=std::max(1,int(std::ceil((hi-lo)/.38f)));
        for(int row=0;row<rows;++row){
            const float y=lo+(hi-lo)*float(row)/rows,z=lo+(hi-lo)*float(row+1)/rows;
            const float a=start+slope*(y-h0),b=start+slope*(z-h0),depth=slope>0.f?.012f:-.012f;
            const auto p=at(s,a-.0048f,depth,y),q=at(s,a+.0048f,depth,y),r=at(s,b+.0048f,depth,z),t=at(s,b-.0048f,depth,z);
            const auto n=s.xAxis?rw::V3d{0,0,1}:rw::V3d{-1,0,0};
            for(auto v:{p,q,r,p,r,t})out.push_back({v.x,v.y,v.z,0,0,.30f,.34f,.32f,n.x,n.y,n.z,7.f});
        }
    }
}
template<class Ground> rw::V3d bend(const Site& s,int k,const Bay& b,float u,float v,float h,Ground surface){
    if(!b.side)return at(s,u,v,h);
    const float begin=joint(s,k),end=joint(s,k+1),pivot=(begin+end)*.5f;
    const float t=drop(b),r=std::clamp((u-begin)/(end-begin),0.f,1.f),local=std::clamp((b.at-begin)/(end-begin),.18f,.82f);
    const float crease=std::max(0.f,1.f-std::abs(r-local)*2.55f);
    const float y=std::max(0.f,h),ang=t*(1.44f+.26f*crease+.08f*r);
    const float x=pivot+(u-pivot)*(1.f-.095f*t)+t*y*.14f*(r-.43f);
    const float z=v*std::cos(ang)+b.side*(y*std::sin(ang)+t*(.12f+.28f*crease));
    auto p=at(s,x,z);const float floor=surface(p.x,p.z);
    const float progress=t/std::max(.001f,b.stop);
    const float compression=1.f-progress*std::clamp((.98f-b.stop)*1.55f,0.f,.86f);
    const float vertical=y*std::cos(ang)*compression-b.side*v*std::sin(ang);
    p.y=std::max(floor+.027f*t,p.y+vertical+.072f*t+.040f*t*(1.f-crease));
    return p;
}
}
