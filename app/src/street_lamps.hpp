#pragma once
// The stock geometry stays in its original opaque batches until a specific pole is hit.
#include <string_view>
namespace StreetLamps {
struct Site {std::string_view mesh; rw::V3d root,lens;float height,width;int arm;bool legacy;};
inline constexpr std::array<Site,42> sites{{
#include "street_lamp_sites.inc"
}};
// Market facade head and the two-sign Foundry/Dock wayfinding support stay fixed.
constexpr bool movable(size_t i){return i!=0&&i!=20;}
constexpr float hardHit=5.25f,fallTime=.88f,settleTime=1.17f;
struct State {rw::V3d direction{};float age=0.f,rest=1.575f,lift=0.f;};
inline uint64_t bit(size_t i){return uint64_t(1)<<i;}
inline float angle(const State& s){
    if(s.age<fallTime){const float u=std::clamp(s.age/fallTime,0.f,1.f);return s.rest*(.023f+.977f*(.26f*u+.74f*u*u));}
    const float u=std::clamp((s.age-fallTime)/(settleTime-fallTime),0.f,1.f);
    return s.rest-std::min(.066f,s.rest*.08f)*std::sin(3.14159265f*u)*(1.f-u);
}
inline rw::V3d rotate(rw::V3d v,rw::V3d dir,float si,float co,float twist=0.f){
    const float c=std::cos(twist),s=std::sin(twist);
    v={v.x*c+v.z*s,v.y,v.z*c-v.x*s};
    const float h=v.x*dir.x+v.z*dir.z;
    const float change=h*(co-1.f)+v.y*si;
    return {v.x+change*dir.x,v.y*co-h*si,v.z+change*dir.z};
}
inline float rollYaw(rw::V3d dir,float a){
    // The loosened footing turns towards the nearest side so the arm lands sideways,
    // rather than leaving a shaft propped a metre up on the end of the arm.
    const float yz=std::atan2(dir.x,dir.z);
    const float u=std::clamp(a/1.40f,0.f,1.f);
    return std::remainder(yz,3.14159265f)*u*u;
}
inline rw::Matrix pose(const Site& site,const State& s){
    const float a=angle(s),si=std::sin(a),co=std::cos(a),twist=rollYaw(s.direction,a);
    rw::Matrix m;m.setIdentity();m.pos=rw::add(site.root,rw::V3d{0,s.lift,0});
    m.right=rotate({1,0,0},s.direction,si,co,twist);m.up=rotate({0,1,0},s.direction,si,co,twist);m.at=rotate({0,0,1},s.direction,si,co,twist);
    return m;
}
// Use exact fixture palette + its own envelope, then verify face counts when loading.
// No street texture, curb triangles, or mounted direction signs are split.
template<class Vertex> bool owns(const Site& p,const Vertex* v){
    for(int j=0;j<3;j++){
        const auto& a=v[j];
        if(a.y<p.root.y-.003f||a.y>p.root.y+p.height+.003f||std::abs(a.z-p.root.z)>.195f||
           a.x<p.root.x+(p.arm<0?-1.344f:-.199f)||a.x>p.root.x+(p.arm>0?1.344f:.199f))return false;
        const auto rgb=[&](float r,float g,float b){return std::abs(a.r-r)<.001f&&std::abs(a.g-g)<.001f&&std::abs(a.b-b)<.001f;};
        if(p.legacy){if((a.kind!=2.f&&a.kind!=12.f)||!rgb(.329f,.341f,.314f))return false;}
        else if(!((a.kind==7.f&&(rgb(.33f,.36f,.33f)||rgb(.35f,.38f,.34f)||rgb(.32f,.35f,.32f)))||
                  (a.kind==2.f&&rgb(.36f,.34f,.29f))||(a.kind==13.f&&rgb(.83f,.73f,.51f))))return false;
    }
    return true;
}
}
