#pragma once
#include <algorithm>
#include <array>
#include <cmath>

namespace ChimneySmoke {
struct Stack{rw::V3d base;float height,radius;};
// Bottoms sit 1 cm below the actual baked roof-top triangles at these points.
inline constexpr std::array<Stack,2> stacks{{{{148.19f,7.625f,31.35f},2.46f,.34f},{{138.10f,3.613f,38.10f},2.46f,.31f}}};
inline constexpr int slots=8,limit=stacks.size()*slots;
inline constexpr float pi=3.14159265f;
inline rw::V3d mouth(int k){const auto& s=stacks[k];return {s.base.x,s.base.y+s.height,s.base.z};}
struct Puff{rw::V3d center;float radius,alpha,spin,seed;};
inline float smooth(float x){x=std::clamp(x,0.f,1.f);return x*x*(3.f-2.f*x);}
inline Puff at(int k,int which,double seconds){
    const float lifetime=k==0?6.64f:6.16f;
    const double clock=seconds+.51+k*.47+which*double(lifetime)/slots;
    const auto cycle=std::floor(clock/lifetime);
    const float age=float(clock-cycle*lifetime),u=age/lifetime;
    const float seed=.5f+.5f*std::sin(float(std::fmod(cycle,619.))*2.419f+which*2.125f+k*1.73f);
    const auto base=mouth(k);
    const float sway=std::sin(age*1.18f+k*.56f+seed*2.1f)*(.07f+.22f*u)*u;
    const float loft=.97f*age-.030f*age*age;
    const auto p=rw::add(base,{age*(.23f+.52f*u)+sway,.12f+loft,age*(.20f+.29f*u)-sway*.68f});
    const float radius=.465f+(.81f+.18f*seed)*u+.42f*u*u;
    const float alpha=(.41f-.10f*seed)*smooth(age/.24f)*(1.f-smooth((u-.16f)/.84f));
    return {p,radius,alpha,(seed-.5f)*2.7f+age*.24f,seed};
}
}
