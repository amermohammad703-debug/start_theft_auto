#pragma once

namespace HydrantImpact {
inline constexpr std::array<size_t,2> propIds{2,6};
inline constexpr float hardHit=4.45f, restTime=.81f, sprayTime=2.75f;
struct State {bool down=false;float age=0.f,travel=.68f;rw::V3d direction{0.f,0.f,1.f};};
inline float seat(const SidewalkProps::Prop& p,float ground){return ground+p.pavingLift-.004f;}
inline rw::V3d root(const SidewalkProps::Prop& p,float floor){return {p.x,seat(p,floor),p.z};}
inline rw::Matrix pose(const SidewalkProps::Prop& p,float floor,const State& state){
    const float t=std::clamp(state.age/restTime,0.f,1.f),progress=t*(2.f-t);
    const float angle=1.53f*progress+.13f*std::sin(3.14159265f*t)*t;
    const float si=std::sin(angle),co=std::cos(angle);
    const auto d=state.direction;
    const auto rotate=[&](rw::V3d v){
        const float along=d.x*v.x+d.z*v.z;
        return rw::V3d{v.x+d.x*(along*(co-1.f)+v.y*si),v.y*co-along*si,v.z+d.z*(along*(co-1.f)+v.y*si)};
    };
    auto end=root(p,floor);
    end.x+=d.x*state.travel*progress;end.z+=d.z*state.travel*progress;
    // Lift by the swept circular flange radius, with one low arc as it breaks free.
    end.y+=.147f*si+std::max(0.f,.23f*std::sin(3.14159265f*t));
    rw::Matrix m;m.setIdentity();m.right=rotate({1,0,0});m.up=rotate({0,1,0});m.at=rotate({0,0,1});
    m.pos=rw::sub(end,rotate(root(p,floor)));m.flags=rw::Matrix::TYPEORTHONORMAL;
    return m;
}
}
