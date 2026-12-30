#pragma once
#include <array>
#include <cstdint>
// Water thrown up by the swimmer and the wader: drops that fall back, and foam left behind on the surface.
namespace Splash {
struct Bit {rw::V3d at{},vel{};float age=9.f,life=0.f,size=0.f;bool foam=false;};
struct State {
    std::array<Bit,360> bits{};int next=0,tick=0,stroke[2]={-1,-1};float depth=0,swim=0;uint32_t noise=0x51f3a2c7;
    float any(){noise^=noise<<13;noise^=noise>>17;noise^=noise<<5;return (noise&65535)/32767.5f-1.f;}
    void drop(rw::V3d at,rw::V3d push,float up,float spread,float size){
        Bit& b=bits[size_t(next++)%bits.size()];
        b={{at.x+any()*.10f,at.y,at.z+any()*.10f},{push.x+any()*spread,up*(.65f+.35f*std::abs(any())),push.z+any()*spread},0.f,1.2f,size*(1.f+.4f*any()),false};
    }
    void foam(rw::V3d at,float size,float life,float jitter){
        Bit& b=bits[size_t(next++)%bits.size()];
        b={{at.x+any()*jitter,at.y+.012f+.006f*std::abs(any()),at.z+any()*jitter},{any()*.12f,0.f,any()*.12f},0.f,life,size*(1.f+.3f*any()),true};
    }
    void age(float dt,float level){
        for(auto& b:bits)if(b.age<b.life){
            b.age+=dt;b.at.x+=b.vel.x*dt;b.at.z+=b.vel.z*dt;
            if(!b.foam){b.vel.y-=7.5f*dt;b.at.y+=b.vel.y*dt;if(b.at.y<level&&b.vel.y<0)b.age=b.life;}
        }
    }
};
}
