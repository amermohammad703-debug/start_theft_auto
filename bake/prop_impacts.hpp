#pragma once

namespace PropImpacts {
using AlleyClutter::Kind;
constexpr size_t count=AlleyClutter::sites.size();
constexpr int piecesPerBreak=6;
inline constexpr std::array<Region,2> serviceAprons{{{5.38f,31.85f,11.64f,43.08f},{8.0f,-90.53f,14.15f,-86.64f}}};
// Player-only pull-ins on existing paving. AI roads and walker circuits stay as authored.
inline bool inApron(float x,float z){
    for(const auto& a:serviceAprons)if(a.has(x,z))return true;
    return false;
}
struct Piece{V3d pos{},vel{},size{};float angle=0,spin=0,age=0;};
struct Body{float x=0,z=0,vx=0,vz=0;bool broken=false;std::array<Piece,piecesPerBreak> parts{};};
constexpr bool overlaps(Box a,Box b,float gap){
    return a.lo.x<b.hi.x+gap&&b.lo.x<a.hi.x+gap&&a.lo.z<b.hi.z+gap&&b.lo.z<a.hi.z+gap;
}
constexpr Box footprint(Region a){return {{a.x0,0,a.z0},{a.x1,0,a.z1}};}
constexpr Box removed{{1.e4f,0,1.e4f},{1.e4f,0,1.e4f}};
inline AlleyClutter::Site where(size_t i,const Body& b){auto p=AlleyClutter::sites[i];p.x+=b.x;p.z+=b.z;return p;}
inline void fracture(Body& b,Kind kind,float speed,V3d along){
    b.broken=true;
    const bool wood=kind==Kind::crate;const V3d side=right2(along);
    for(int i=0;i<piecesPerBreak;i++){
        auto& p=b.parts[i];const float s=(i%3-1)*(.23f-.023f*(i/3));
        p.pos=rw::add(rw::scale(side,s),rw::scale(along,i<3?-.11f:.12f));p.pos.y=.26f+.111f*i;
        const float forward=std::min(wood?4.4f:5.8f,speed*(wood?.45f:.59f))*(.55f+.087f*i);
        p.vel=rw::add(rw::scale(side,(i%3-1)*(1.05f+.27f*i)),rw::scale(along,forward));p.vel.y=1.02f+.315f*i;
        p.size=wood?V3d{.17f+.058f*(i%3),.026f,.076f+.022f*(i%2)}:V3d{.14f+.029f*(i%3),.025f,.123f+.017f*(i%2)};
        p.angle=.48f*i;p.spin=(i%2?1.f:-1.f)*(4.3f+.95f*i)*(wood?1.f:1.28f);p.age=0;
    }
}
inline constexpr float lifetime=3.7f;
// Shared fixed-step gravity and impact response, also used by the loose hubcaps.
inline V3d ballistic(V3d p,V3d& v){v.y-=9.81f*dt;return rw::add(p,rw::scale(v,dt));}
inline float rebound(float v,float loss=.27f,float settle=.95f){return v< -settle?-v*loss:0.f;}

// Small textured-looking silhouettes in the same matte palettes, no textures or separate effects draws.
inline void append(std::vector<LitVertex>& v,const Piece& p,const AlleyClutter::Site& s,int i,float floor){
    const float yaw=.648f*i, cy=std::cos(yaw),sy=std::sin(yaw),cc=std::cos(p.angle),ss=std::sin(p.angle);
    const bool wood=s.kind==Kind::crate;
    auto rotate=[&](V3d u){const float z=u.z*cc+u.y*ss;return V3d{u.x*cy+z*sy,u.y*cc-u.z*ss,z*cy-u.x*sy};};
    const float sh=std::max(.125f,std::min(1.f,(lifetime-p.age)*2.25f));
    const float rise=std::abs(cc)*p.size.y*sh+std::abs(ss)*p.size.z*sh;
    auto point=[&](float x,float y,float z){return rw::add({s.x+p.pos.x,std::max(floor+rise,s.floor+p.pos.y),s.z+p.pos.z},rotate(rw::scale(V3d{x,y,z},sh)));};
    const auto a=point(-p.size.x,-p.size.y,-p.size.z),b=point(p.size.x,-p.size.y,-p.size.z*.69f),
        c=point(-p.size.x,-p.size.y,p.size.z*.81f),d=point(p.size.x*.80f,-p.size.y,p.size.z),
        e=point(-p.size.x,p.size.y,-p.size.z),f=point(p.size.x,p.size.y,-p.size.z*.69f),
        g=point(-p.size.x,p.size.y,p.size.z*.81f),h=point(p.size.x*.80f,p.size.y,p.size.z);
    const auto color=rw::scale(s.color,(wood?1.20f:1.27f)+.10f*(i%3));
    const auto quad=[&](V3d p,V3d q,V3d r,V3d t,float k){
        auto norm=rw::normalize(rw::cross(rw::sub(q,p),rw::sub(r,p)));const auto rgb=rw::scale(color,k);
        for(auto x:{p,q,r,r,q,t})v.push_back({x.x,x.y,x.z,0,0,rgb.x,rgb.y,rgb.z,norm.x,norm.y,norm.z,3});
    };
    quad(a,b,c,d,.83f);quad(e,g,f,h,1.10f);quad(b,a,f,e,.84f);quad(c,d,g,h,.91f);quad(a,c,e,g,.95f);quad(d,b,h,f,1.f);
}
}
