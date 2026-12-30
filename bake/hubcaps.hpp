#pragma once

namespace Hubcaps {
constexpr float radius=.287f,thickness=.025f,hardSpeed=5.6f;
struct Cap {
    V3d pos{},vel{};
    float yaw=0.f,tilt=0.f,spin=0.f,angular=0.f,age=0.f;
    bool loose=false,settled=false;
    int bounces=0;
    float extent()const{return std::abs(std::cos(tilt))*radius+std::abs(std::sin(tilt))*thickness;}
    rw::Matrix pose(const rw::Matrix& heading)const{
        auto tipped=attach(heading,{},tilt,{0,0,1});
        return attach(tipped,{},spin,{1,0,0});
    }
};
enum class Contact { none, curb, solid, parked, traffic };
struct State {
    std::array<Cap,4> caps{};
    float since=1.f;
    int last=-1,obstacle=-1;
    Contact source=Contact::none;
    void restore(){*this={};}
    void release(int index,V3d point,V3d out,V3d travel,V3d towardWall,float speed,float phase,Contact kind,int hitBox){
        auto& c=caps[index];if(c.loose||since<.62f)return;
        c.loose=true;c.pos=point;c.spin=phase;
        c.vel=rw::add(rw::scale(out,1.18f),rw::add(rw::scale(travel,std::min(5.1f,speed*.57f)),rw::scale(towardWall,-1.18f)));
        c.vel.y=2.25f+(speed>9.f?.32f:0.f);c.yaw=std::atan2(-out.z,out.x);
        c.tilt=(index%2?1.f:-1.f)*.13f;c.angular=std::min(28.f,speed/radius);since=0.f;last=index;source=kind;obstacle=hitBox;
    }
    template<class Pavement,class Floor> void step(Pavement fits,Floor surface){
        since=std::min(1.f,since+dt);
        for(auto& c:caps){
            if(!c.loose||c.settled)continue;
            c.age+=dt;
            auto next=PropImpacts::ballistic(c.pos,c.vel);
            const float speed=std::hypot(c.vel.x,c.vel.z);
            if(fits(next,c.pos)){
                c.pos.x=next.x;c.pos.z=next.z;
            }else{
                auto slide=c.pos;slide.y=next.y;slide.x=next.x;
                if(fits(slide,c.pos))c.pos.x=next.x;else c.vel.x*= -.40f;
                slide=c.pos;slide.y=next.y;slide.z=next.z;
                if(fits(slide,c.pos))c.pos.z=next.z;else c.vel.z*= -.40f;
            }
            c.pos.y=next.y;
            const bool laying=speed<1.05f||c.age>2.25f;
            if(c.bounces&&speed>.28f){
                const float rollYaw=std::atan2(c.vel.x,c.vel.z);
                auto delta=std::remainder(rollYaw-c.yaw,pi);
                c.yaw+=clamp(delta,-dt*3.1f,dt*3.1f);
            }
            if(laying)c.tilt=toward(c.tilt,pi*.5f,dt*3.8f);
            else if(c.bounces)c.tilt=toward(c.tilt,c.tilt<0.f?-.22f:.22f,dt*1.4f);
            const float floor=surface(c.pos.x,c.pos.z)+c.extent();
            if(c.pos.y<floor){
                c.pos.y=floor;
                if(c.vel.y<-.65f)++c.bounces;
                c.vel.y=PropImpacts::rebound(c.vel.y,.40f,.65f);
                const float keep=laying?.887f:.975f;
                c.vel.x*=keep;c.vel.z*=keep;
            }
            const float rollDir=c.vel.x*std::sin(c.yaw)+c.vel.z*std::cos(c.yaw);
            c.angular=toward(c.angular,rollDir/radius,dt*(laying?49.f:25.f));
            c.spin=std::remainder(c.spin+c.angular*dt,2*pi);
            if(std::hypot(c.vel.x,c.vel.z)<.11f&&c.vel.y==0.f&&std::abs(c.tilt)>1.56f){
                c.tilt=std::copysign(pi*.5f,c.tilt);c.pos.y=surface(c.pos.x,c.pos.z)+thickness;c.vel={};c.settled=true;
            }
        }
    }
};
}
