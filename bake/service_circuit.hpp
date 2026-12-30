#pragma once

// One slow service car on a closed, author-defined rounded rectangle.
// The marked yield line is a reservation before entering the shared stretch, not a traffic system.
struct TrafficSpec {Region route,yield;float radius=0,speed=0,gate=0;};
struct TrafficPose {V3d at{},dir{};float yaw=0;};
struct CarRect {V3d at,front;float halfWidth,halfLength;};
static float dot2(V3d a,V3d b){return a.x*b.x+a.z*b.z;}
static V3d right2(V3d d){return {d.z,0,-d.x};}
static bool carsOverlap(CarRect a,CarRect b){
    const auto ar=right2(a.front),br=right2(b.front),d=rw::sub(a.at,b.at);
    for(auto n:{a.front,ar,b.front,br}){
        const float both=a.halfWidth*std::abs(dot2(n,ar))+a.halfLength*std::abs(dot2(n,a.front))
                        +b.halfWidth*std::abs(dot2(n,br))+b.halfLength*std::abs(dot2(n,b.front));
        if(std::abs(dot2(n,d))>=both)return false;
    }
    return true;
}
struct ServiceCircuit {
    RoadWheels wheels;
    float s=0,velocity=0;
    bool yielded=false;
    static float length(const TrafficSpec& spec){const auto r=spec.route;return 2*((r.x1-r.x0)+(r.z1-r.z0)-4*spec.radius)+2*pi*spec.radius;}
    static TrafficPose sample(const TrafficSpec& spec,float along){
        const auto a=spec.route;
        const float r=spec.radius,w=a.x1-a.x0-2*r,h=a.z1-a.z0-2*r,arc=r*pi*.5f;
        float u=std::fmod(along,length(spec));if(u<0)u+=length(spec);
        auto line=[&](float x,float z,float dx,float dz){return TrafficPose{{x+u*dx,0,z+u*dz},{dx,0,dz},std::atan2(dx,dz)};};
        auto round=[&](float x,float z,float start){const float v=start+u/r,c=std::cos(v),s=std::sin(v);return TrafficPose{{x+r*c,0,z+r*s},{-s,0,c},std::atan2(-s,c)};};
        if(u<w)return line(a.x1-r,a.z1,-1,0);u-=w;
        if(u<arc)return round(a.x0+r,a.z1-r,pi*.5f);u-=arc;
        if(u<h)return line(a.x0,a.z1-r,0,-1);u-=h;
        if(u<arc)return round(a.x0+r,a.z0+r,pi);u-=arc;
        if(u<w)return line(a.x0+r,a.z0,1,0);u-=w;
        if(u<arc)return round(a.x1-r,a.z0+r,1.5f*pi);u-=arc;
        if(u<h)return line(a.x1,a.z0+r,0,1);u-=h;
        return round(a.x1-r,a.z1-r,0);
    }
};
