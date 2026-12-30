#pragma once

// Cosmetic feedback for existing parked obstacles. Time is fixed-step, never draw-step.
struct ParkedAlarm {
    static constexpr int period=52, lit=23, pulses=4, rearm=period*pulses+48;
    static constexpr float minimumNormalSpeed=4.6f;
    int age=rearm;
    void advance(){if(age<rearm)++age;}
    bool trip(){if(age<rearm)return false;age=0;return true;}
    bool flash()const{return age<period*pulses&&age%period<lit;}
    static float strike(const Box& box,rw::V3d was,rw::V3d next,float radius,rw::V3d travel,float speed,rw::V3d* normal=nullptr){
        const float x0=box.lo.x-radius,x1=box.hi.x+radius,z0=box.lo.z-radius,z1=box.hi.z+radius;
        if(!(next.x>x0&&next.x<x1&&next.z>z0&&next.z<z1))return 0.f;
        // A footprint sample must enter the very same expanded box used by clearStatic.
        // At a corner the last crossed boundary sets the normal of the impact.
        float sum=0.f,t=-1.f;
        auto enter=[&](float a,float b,float edge,float toward,rw::V3d n){
            if(b==a)return;
            const float u=(edge-a)/(b-a);
            if(u>t||(u==t&&toward>sum)){t=u;sum=toward;if(normal)*normal=n;}
        };
        if(was.x<=x0)enter(was.x,next.x,x0,travel.x,{1,0,0});
        if(was.x>=x1)enter(was.x,next.x,x1,-travel.x,{-1,0,0});
        if(was.z<=z0)enter(was.z,next.z,z0,travel.z,{0,0,1});
        if(was.z>=z1)enter(was.z,next.z,z1,-travel.z,{0,0,-1});
        return std::max(0.f,sum)*speed;
    }
};
