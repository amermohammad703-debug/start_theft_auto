#pragma once

// Fixed simulation ticks, separate from rendering. The outlet is the existing steel
// tailpiece at local (.59,.326,-2.40). Past puffs stay in the world when the car turns.
struct SedanExhaust {
    static constexpr int limit=10;
    struct Puff {rw::V3d p{},v{};float age=0,life=0,load=0,seed=0;};
    std::array<Puff,limit> particles{};
    unsigned sequence=0;
    float phase=0.f,load=0.f;
    int count()const{
        return int(std::count_if(particles.begin(),particles.end(),[](const Puff& p){return p.life>0.f;}));
    }
    void step(const rw::Matrix& pose,bool occupied,float signedSpeed,float positiveAcceleration,float dt){
        for(auto& p:particles)if(p.life>0.f){
            p.age+=dt;
            if(p.age>=p.life){p={};continue;}
            p.p=rw::add(p.p,rw::scale(p.v,dt));
            p.v.x*=1.f-2.8f*dt;p.v.z*=1.f-2.8f*dt;p.v.y+=.43f*dt;
        }
        if(!occupied){phase=load=0.f;return;}
        const float goal=std::clamp(positiveAcceleration/4.6f,0.f,1.f);
        load+=(goal-load)*std::min(1.f,dt*(goal>load?13.f:7.f));
        phase+=dt*(2.65f+4.80f*load);
        if(phase<1.f)return;
        phase-=1.f;
        auto it=std::find_if(particles.begin(),particles.end(),[](const Puff& p){return p.life<=0.f;});
        if(it==particles.end())return;
        const unsigned seq=++sequence;
        const float u=float((seq*137u)%251u)/250.f,v=float((seq*67u)%191u)/190.f;
        const auto p=rw::add(pose.pos,rw::add(rw::scale(pose.right,.59f),rw::add(rw::scale(pose.up,.326f),rw::scale(pose.at,-2.416f))));
        auto push=rw::add(rw::scale(pose.at,std::clamp(signedSpeed*.46f,-2.4f,4.2f)-(.86f+.77f*load+.23f*u)),rw::scale(pose.right,(v-.5f)*.34f));
        push.y=.13f+v*.11f;
        *it={p,push,0.f,.58f+.15f*u+.07f*load,load,u};
    }
};
