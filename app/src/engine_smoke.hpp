#pragma once

// Only the player's front-impact feedback feeds this fixed-step visual emitter.
// Exhaust and hood use one sorted billboard batch, not a second transparent pass.
struct EngineSmoke {
    static constexpr int limit=12;
    static constexpr float heavySpeed=8.0f, distinct=.76f;
    std::array<SedanExhaust::Puff,limit> particles{};
    int hits=0,wear=0;
    unsigned sequence=0;
    float phase=0.f,quiet=1.f,side=0.f;
    int stage()const{return hits<2?0:wear<3?1:wear<5?2:3;}
    int count()const{return int(std::count_if(particles.begin(),particles.end(),[](const auto& p){return p.life>0.f;}));}
    void restore(){*this={};}
    void strike(rw::V3d normal,rw::V3d contact,float force,bool curb){
        if(curb||normal.z<=0.f||normal.z*1.20f<std::abs(normal.x)||contact.z<1.53f||force<heavySpeed||quiet<distinct)return;
        quiet=0.f;hits=std::min(6,hits+1);wear=std::min(6,wear+(force>=13.2f?2:1));
        side=.53f*side+.47f*std::clamp(contact.x*.34f,-.29f,.29f);
    }
    void advanceGate(float dt){if(quiet<1.f)quiet=std::min(1.f,quiet+dt);}
    void step(const rw::Matrix& pose,float speed,float dt){
        if(hits<2)return;
        for(auto& p:particles)if(p.life>0.f){
            p.age+=dt;
            if(p.age>=p.life){p={};continue;}
            p.p=rw::add(p.p,rw::scale(p.v,dt));
            const float gust=std::sin(p.seed*6.283185f+p.age*4.6f);
            p.v.x+=(.37f+gust*.26f-p.v.x)*dt*1.32f;
            p.v.z+=(.18f+(p.seed-.5f)*.53f-p.v.z)*dt*1.32f;
            p.v.y+=dt*.17f;
        }
        const int grade=stage();const float load=(grade-1)*.50f;
        phase+=dt*(3.15f+load*5.75f);
        if(phase<1.f)return;
        phase-=1.f;
        auto it=std::find_if(particles.begin(),particles.end(),[](const auto& p){return p.life<=0.f;});
        if(it==particles.end())return;
        const unsigned seq=++sequence;
        const float a=float((seq*139u)%257u)/256.f,b=float((seq*83u)%223u)/222.f;
        const auto at=rw::add(pose.pos,rw::add(rw::scale(pose.at,1.96f+(b-.5f)*.13f),rw::add(rw::scale(pose.right,side+(a-.5f)*(.32f+.22f*load)),rw::scale(pose.up,.963f))));
        auto push=rw::add(rw::scale(pose.at,std::clamp(speed*.27f,-1.55f,2.25f)-.15f),rw::scale(pose.right,(a-.40f)*.60f));
        push.y=.70f+.30f*b+.09f*load;
        *it={at,push,0.f,1.05f+.21f*a+.32f*load,load,a};
    }
};
