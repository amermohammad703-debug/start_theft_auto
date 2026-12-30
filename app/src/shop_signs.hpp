#pragma once
#include <algorithm>
#include <array>
#include <vector>
#include <cmath>

namespace ShopSigns {
constexpr std::array<float,3> starts{.50f,.41f,.57f};
constexpr std::array<const char*,3> names{"Harbour Market","Vinyl & Sound","Anvil Cafe"};
inline std::array<float,3> glow(float dusk){
    std::array<float,3> out{};
    for(size_t i=0;i<out.size();++i){const float x=std::clamp((dusk-starts[i])/.20f,0.f,1.f);out[i]=x*x*(3.f-2.f*x);}
    return out;
}
// The atlas is shared by several storefronts. Opt in only the six baked
// triangles carrying these three actual sign panels; leave the repeats alone.
template<class V> int face(unsigned texture,const V* v){
    const int s=texture==2?0:texture==4?1:texture==70?2:-1;if(s<0)return -1;
    float minV=1.f,maxV=0.f;
    for(int i=0;i<3;i++){
        const auto&p=v[i];if(p.kind!=3.f)return -1;
        if(s==2){if(p.nz<.98f||p.z<49.22f||p.z>49.24f||p.x<130.19f||p.x>143.01f)return -1;}
        else if(p.nx<.98f||p.x<5.54f||p.x>5.56f||p.z<(s==0?3.99f:-9.31f)||p.z>(s==0?16.81f:3.51f))return -1;
        minV=std::min(minV,p.v);maxV=std::max(maxV,p.v);
    }
    return minV<.46f&&maxV>.56f?s:-1;
}
// Mount the face just in front of three pilasters that used to cut through
// the painted lettering. Use the original atlas, keep the wall underneath,
// and close the 7 cm-deep trim at both ends and along the top and bottom.
template<class V> void mount(const V* source,int sign,std::vector<V>& out){
    constexpr float depth=.071f;
    constexpr float u0=17.f/512.f,u1=495.f/512.f,v0=156.f/341.f,v1=192.f/341.f;
    std::array<V,4> corner{source[0],source[1],source[2],source[5]};
    auto get=[&](float u,float v,bool protrude){
        V p=corner[0];const auto& a=corner[0];const auto& b=corner[1];const auto& c=corner[3];
        const float y=(v-a.v)/(c.v-a.v),d=protrude?depth:0.f;
        p.x=a.x+(b.x-a.x)*u+(c.x-a.x)*y+a.nx*d;
        p.y=a.y+(b.y-a.y)*u+(c.y-a.y)*y;
        p.z=a.z+(b.z-a.z)*u+(c.z-a.z)*y+a.nz*d;
        p.u=u;p.v=v;p.kind=protrude?float(25+sign):3.f;return p;
    };
    const std::array<V,4> front{get(u0,v0,true),get(u1,v0,true),get(u1,v1,true),get(u0,v1,true)};
    const std::array<V,4> back{get(u0,v0,false),get(u1,v0,false),get(u1,v1,false),get(u0,v1,false)};
    out.insert(out.end(),{front[0],front[1],front[2],front[0],front[2],front[3]});
    for(int i=0;i<4;i++){
        const int j=(i+1)%4;std::array<V,4> sides{back[i],back[j],front[j],front[i]};
        const auto& a=sides[0];const auto& b=sides[1];
        const float x=b.x-a.x,y=b.y-a.y,z=b.z-a.z;
        const float len=std::max(.001f,std::sqrt(x*x+y*y+z*z));
        for(auto& p:sides){
            p.nx=-y*corner[0].nz/len;p.ny=(x*corner[0].nz-z*corner[0].nx)/len;p.nz=y*corner[0].nx/len;
            p.kind=3.f;p.r*=.53f;p.g*=.53f;p.b*=.53f;
        }
        out.insert(out.end(),{sides[0],sides[1],sides[2],sides[0],sides[2],sides[3]});
    }
}

}
