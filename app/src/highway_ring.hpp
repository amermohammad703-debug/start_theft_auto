#pragma once
// The red-line highway as a closed centre line. Cars take it one way or the other, each on its own right.
namespace HighwayRing {
inline const RidgeRing::Path& path(){
    static const RidgeRing::Path ring=[]{
        static constexpr float k[][2]{
#include "highway_ring.inc"
        };
        RidgeRing::Path out;for(const auto& q:k)out.p.push_back({q[0],q[1]});
        for(size_t i=0;i<out.p.size();++i){const auto a=out.p[i],b=out.p[(i+1)%out.p.size()];out.at.push_back(out.length);out.length+=std::hypot(b[0]-a[0],b[1]-a[1]);}
        return out;
    }();
    return ring;
}
// lane: metres from the median. back: the other carriageway. right: traffic keeps right.
inline TrafficPose sample(const RidgeRing::Path& r,float along,float lane,bool back,bool right){
    const size_t n=r.p.size();
    float u=std::fmod(back?r.length-along:along,r.length);if(u<0)u+=r.length;
    const size_t i=size_t(std::upper_bound(r.at.begin(),r.at.end(),u)-r.at.begin())-1;
    const float end=i+1<n?r.at[i+1]:r.length,t=(u-r.at[i])/std::max(.001f,end-r.at[i]);
    const auto tangent=[&](size_t j){const auto a=r.p[(j+n-1)%n],b=r.p[(j+1)%n];const float x=b[0]-a[0],z=b[1]-a[1],l=std::hypot(x,z);return std::array<float,2>{x/l,z/l};};
    const auto a=tangent(i),b=tangent((i+1)%n);
    float dx=a[0]+(b[0]-a[0])*t,dz=a[1]+(b[1]-a[1])*t;const float l=std::hypot(dx,dz)*(back?-1.f:1.f);dx/=l;dz/=l;
    const float o=right?lane:-lane;const auto p=r.p[i],q=r.p[(i+1)%n];
    return {{p[0]+(q[0]-p[0])*t-dz*o,0.f,p[1]+(q[1]-p[1])*t+dx*o},{dx,0.f,dz},std::atan2(dx,dz)};
}
}
// The 2+2 roads and side streets, each driven out and back.
namespace RoadLoops {
#include "road_loops.inc"
inline const std::vector<RidgeRing::Path>& paths(bool small){
    static const auto build=[](const std::vector<std::vector<std::array<float,2>>>& in){
        std::vector<RidgeRing::Path> out;
        for(const auto& l:in){RidgeRing::Path r;r.p=l;
            for(size_t i=0;i<r.p.size();++i){const auto a=r.p[i],b=r.p[(i+1)%r.p.size()];r.at.push_back(r.length);r.length+=std::hypot(b[0]-a[0],b[1]-a[1]);}
            out.push_back(std::move(r));}
        return out;
    };
    static const auto wide=build(two),narrow=build(side);
    return small?narrow:wide;
}
}
