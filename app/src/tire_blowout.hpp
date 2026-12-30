#pragma once

// Player-only. Adds steering disturbance, never an impulse, brake or throttle change.
struct TireBlowout {
    static constexpr int limit=8;
    std::array<SedanExhaust::Puff,limit> particles{};
    unsigned mask=0;
    int last=-1;
    float weavePhase=0.f,weaveGain=0.f;
    float steer(float input,float speed,float dt){
        if(!mask||speed<.25f)return input;
        const int left=int(flat(0))+int(flat(2)),right=int(flat(1))+int(flat(3));
        const float demand=std::clamp((speed-.25f)/5.15f,0.f,1.f);
        const float amount=(.095f+.069f*(left+right))*demand;
        weaveGain=std::min(amount,weaveGain+dt*.78f);
        weavePhase=std::remainder(weavePhase+dt*(3.1f+.095f*speed),6.2831853f);
        const float tireSteer=weaveGain*std::cos(weavePhase)+float(right-left)*demand*.021f;
        return input+tireSteer*std::max(0.f,1.f-std::abs(input));
    }
    enum class Source{none,strip,gunfire};
    Source lastSource=Source::none;
    bool flat(int i) const{return (mask&(1u<<i))!=0;}
    void restore(){*this={};}
    void pop(int i,Source source,rw::V3d at,rw::V3d out,rw::V3d forward,float speed){
        if(i<0||i>=4||source==Source::none||flat(i))return;
        mask|=1u<<i;last=i;lastSource=source;
        for(int j=0;j<2;++j){
            auto v=rw::add(rw::scale(out,.72f+j*.63f),rw::scale(forward,std::clamp(speed*.09f,-.74f,1.04f)+(j==0?-.58f:.16f)));
            v.y=.41f+j*.55f;
            auto p=rw::add(at,rw::add(rw::scale(out,.065f+.035f*j),rw::scale(forward,j==0?-.13f:.06f)));p.y+=.018f*j;
            particles[2*i+j]={p,v,0.f,.31f+j*.14f,float(j),float((i*5+j*3+1)%11)*.10f};
        }
    }
    void advance(float dt){
        if(!mask)return;
        for(auto& p:particles)if(p.life>0.f){
            p.age+=dt;
            if(p.age>=p.life){p={};continue;}
            p.p=rw::add(p.p,rw::scale(p.v,dt));p.v=rw::scale(p.v,1.f-2.0f*dt);
        }
    }
    template<class Vertex> static std::vector<Vertex> archLiner(){
        std::vector<Vertex> verts;verts.reserve(72);
        const auto arc=[](float t){return rw::V3d{0.f,.435f*std::sin(t),.45f*std::cos(t)};};
        for(int n=0;n<12;++n){
            const auto a=arc(float(n)*3.14159265f/12.f),b=arc(float(n+1)*3.14159265f/12.f);
            for(const auto q:{rw::V3d{0.f,-.06f,0.f},a,b})verts.push_back({q.x,q.y,q.z,0.f,0.f,.099f,.091f,.078f,1.f,0.f,0.f,6.f});
        }
        return verts;
    }
    int count()const{return int(std::count_if(particles.begin(),particles.end(),[](const auto& p){return p.life>0.f;}));}
};
