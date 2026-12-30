#pragma once

// Presentation-only. Each site owns a short loop in open space above its paving.
struct StreetPigeons {
    using V=rw::V3d;
    static constexpr int perSite=4,budget=8;
    static constexpr float tau=6.28318531f,period=6.35f;
    struct Site{float x,z,floor,away,longitudinal,lateral;};
    static constexpr std::array<Site,4> sites{{
        {9.45f,2.9f,.088f,1.f,2.8f,1.85f},
        {22.45f,-41.55f,.088f,-1.f,3.15f,2.45f},
        {13.75f,-84.25f,.009f,1.f,3.2f,2.65f},
        {35.70f,-72.35f,.009f,-1.f,2.6f,2.32f},
    }};
    struct Flight{float phase=0.f,lift=0.f,sign=1.f;int laps=0;bool away=false;};
    struct Bird{V pos,right,up,front;float size,wing,fold,peck;};
    std::array<Flight,sites.size()> flights{};
    double beat=0.;
    static float unit(float a){return std::clamp(a,0.f,1.f);}
    static float ease(float a){a=unit(a);return a*a*(3.f-2.f*a);}
    static V home(int i,int j){
        const auto& p=sites[i];
        constexpr float x[]{-.39f,.41f,-.29f,.30f},z[]{-.48f,-.20f,.30f,.70f};
        return {p.x+x[j],p.floor+.016f,p.z+z[j]};
    }
    void tick(V actor,bool car,float speed,float dt){
        beat+=dt;
        for(size_t i=0;i<sites.size();++i){
            const auto& p=sites[i];auto& f=flights[i];
            const float dx=actor.x-p.x,dz=actor.z-p.z,dist=dx*dx+dz*dz;
            const float trigger=car?std::min(7.5f,5.0f+.14f*std::abs(speed)):2.65f;
            const bool sameLevel=std::abs(actor.y-p.floor)<2.2f;
            if(!f.away){
                if(!sameLevel||dist>trigger*trigger)continue;
                f={0,0,dz>0.f?-1.f:1.f,0,true};
            }
            f.phase+=dt;
            const float safe=trigger+1.3f;
            const bool clear=!sameLevel||dist>safe*safe;
            const float raised=ease(f.phase/.95f);
            const float dock=ease((period-f.phase)/1.48f);
            const float want=(f.laps?1.f:raised)*(clear?dock:1.f);
            f.lift+=std::clamp(want-f.lift,-dt*1.45f,dt*1.4f);
            if(f.phase>=period){
                if(clear&&f.lift<=.012f)f={};
                else {f.phase-=period;f.laps=1;}
            }
        }
    }
    Bird bird(int i,int j)const{
        const auto& s=sites[i];const auto& f=flights[i];
        V p=home(i,j);
        const double clock=beat+2.31*i+.739*j;
        const float size=.85f+.053f*j;
        const float peckPhase=std::fmod(clock*(.55f+.05f*j),1.f);
        const float dip=ease(peckPhase/.22f)*ease((.56f-peckPhase)/.20f);
        const float idleYaw=.7f*j+1.12f*i+.27f*std::sin(clock*1.34f);
        float yaw=idleYaw,pitch=0.f,bank=0.f,open=0.f,flap=0.f,peck=-1.13f*dip;
        if(f.away){
            const float u=f.phase/period;
            // Each bird leaves in a staggered order, but returns to the same curb patch.
            const float gap=ease(u*9.f)*ease((1.f-u)*7.f);
            const float delta=(j-1.5f)*.093f;
            const float a=tau*(u+delta*gap),sinA=std::sin(a),cosA=std::cos(a);
            const float lat=s.lateral+.16f*j,longitud=s.longitudinal+.23f*j;
            p.x+=s.away*lat*(1.f-cosA);p.z+=f.sign*longitud*sinA;
            const float start=f.laps?1.f:ease((f.phase-.046f*j)/.34f);
            const float altitude=f.lift*start;
            p.y+=altitude*(2.35f+.26f*j+.20f*sinA);
            open=ease(altitude*5.3f);peck*=1.f-open;
            const float flightYaw=std::atan2(s.away*lat*sinA,f.sign*longitud*cosA);
            yaw=idleYaw+std::remainder(flightYaw-idleYaw,tau)*open;
            pitch=.36f*std::max(0.f,1.0f-f.phase)*open*(f.laps?0.f:1.f)-.23f*(1.f-open)*open;
            bank=s.away*f.sign*(.27f+.16f*sinA)*open;
            const float pulse=.68f+.24f*std::sin(clock*3.1f);
            flap=open*(.13f+pulse*std::sin(tau*(5.7f+.37f*j)*clock));
        }
        const V front=rw::normalize(V{std::sin(yaw),pitch,std::cos(yaw)});
        auto right=rw::normalize(rw::cross(V{0,1,0},front));auto up=rw::cross(front,right);
        right=rw::add(rw::scale(right,std::cos(bank)),rw::scale(up,std::sin(bank)));up=rw::cross(front,right);
        return {p,right,up,front,size,flap,1.f-open,peck};
    }
    static std::vector<HarborGulls::Vertex> mesh(){
        std::vector<HarborGulls::Vertex> out;out.reserve(210);
        auto face=[&](V a,V b,V c,V col,float group=0){
            const auto n=rw::normalize(rw::cross(rw::sub(b,a),rw::sub(c,a)));
            for(V p:{a,b,c})out.push_back({p,n,col,group});
        };
        auto form=[&](V p,V r,V col,float group=0){
            const V top=rw::add(p,{0,r.y,0}),bottom=rw::sub(p,{0,r.y,0});
            auto ring=[&](int i){return rw::add(p,{r.x*std::cos(tau*i/6.f),0,r.z*std::sin(tau*i/6.f)});};
            for(int k=0;k<6;k++){
                face(top,ring(k+1),ring(k),rw::scale(col,1.12f),group);
                face(bottom,ring(k),ring(k+1),rw::scale(col,.85f),group);
            }
        };
        form({0,.094f,-.012f},{.074f,.070f,.128f},{.43f,.46f,.49f});
        form({0,.129f,.057f},{.048f,.073f,.059f},{.25f,.35f,.33f});
        form({0,.181f,.101f},{.039f,.040f,.042f},{.33f,.38f,.43f},2.f);
        const V tip{0,.172f,.168f},a{-.015f,.176f,.130f},b{.015f,.176f,.130f},c{0,.194f,.132f};
        face(tip,a,c,{.77f,.74f,.64f},2.f);face(tip,c,b,{.65f,.65f,.62f},2.f);face(tip,b,a,{.45f,.46f,.46f},2.f);
        for(float s:{-1.f,1.f}){
            const auto v=[&](float x,float y,float z){return V{s*x,y,z};};
            const auto patch=[&](V a,V b,V c,V col){if(s<0)std::swap(b,c);face(a,b,c,col,s);face(c,b,a,rw::scale(col,.87f),s);};
            const auto root=v(.051f,.121f,.048f),heel=v(.050f,.115f,-.082f),elbow=v(.151f,.126f,.067f),bar=v(.196f,.118f,-.078f),end=v(.326f,.107f,-.106f),edge=v(.166f,.110f,-.121f);
            patch(root,elbow,heel,{.48f,.51f,.54f});patch(heel,elbow,bar,{.35f,.39f,.43f});patch(elbow,end,bar,{.20f,.23f,.27f});patch(heel,bar,edge,{.23f,.25f,.30f});
            const V t=v(.057f,.092f,-.217f),u=v(.007f,.094f,-.229f),r=v(.041f,.107f,-.098f);
            face(t,u,r,{.26f,.29f,.34f});face(r,u,t,{.24f,.25f,.29f});
            face(v(.037f,.078f,.035f),v(.048f,.001f,.010f),v(.024f,.004f,.055f),{.52f,.29f,.28f});
        }
        return out;
    }
};
