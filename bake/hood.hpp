#pragma once
// The front hood is its own piece over an engine bay. A front hit springs it open; a hard hit, or speed with it open, tears it off.
namespace Hood {
constexpr float openSpeed=5.8f,flySpeed=13.2f; // metres a second: about 21 and 48 km/h
constexpr float middleY=.95f,middleZ=1.65f;
struct State {
    int stage=0; // 0 shut, 1 sprung open, 2 torn off
    V3d pos{},vel{};float yaw=0,spin=0,angular=0,age=0;bool settled=false;
    void tear(V3d car,V3d forward_,V3d side,float yaw_,float velocity){
        *this={};stage=2;yaw=yaw_;pos=rw::add(car,rw::scale(forward_,middleZ));pos.y=car.y+middleY+.2f;
        vel=rw::add(rw::scale(forward_,velocity*.40f),rw::scale(side,.9f));vel.y=4.8f;angular=-8.f; // the wind flips it back over the roof
    }
    template<class Pavement,class Floor> void step(Pavement fits,Floor surface){
        if(stage==0)return;age+=dt;
        if(stage!=2||settled)return;
        V3d next=rw::add(pos,rw::scale(vel,dt));vel.y-=9.8f*dt;
        if(!fits(next,pos)){vel.x*=-.35f;vel.z*=-.35f;next.x=pos.x;next.z=pos.z;}
        pos=next;spin+=angular*dt;
        const float floor=surface(pos.x,pos.z)+.04f+.55f*std::abs(std::sin(spin));
        if(pos.y<floor){
            pos.y=floor;vel.y=vel.y<-1.5f?-vel.y*.30f:0.f;vel.x*=.92f;vel.z*=.92f;angular*=.75f;
            const float flat_=std::round(spin/pi)*pi;spin=toward(spin,flat_,dt*5.f);
            if(vel.y==0.f&&std::hypot(vel.x,vel.z)<.15f&&std::abs(spin-flat_)<.02f){settled=true;vel={};}
        }
    }
};
// u=6 marks the inner layer: it never dents.
inline void box(std::vector<LitVertex>& out,V3d lo,V3d hi,V3d c){
    const V3d p[8]={{lo.x,lo.y,lo.z},{hi.x,lo.y,lo.z},{hi.x,hi.y,lo.z},{lo.x,hi.y,lo.z},{lo.x,lo.y,hi.z},{hi.x,lo.y,hi.z},{hi.x,hi.y,hi.z},{lo.x,hi.y,hi.z}};
    const int f[6][4]={{4,5,6,7},{1,0,3,2},{5,1,2,6},{0,4,7,3},{7,6,2,3},{0,1,5,4}};
    const V3d n[6]={{0,0,1},{0,0,-1},{1,0,0},{-1,0,0},{0,1,0},{0,-1,0}};
    for(int i=0;i<6;++i)for(int k:{0,1,2,0,2,3}){const V3d q=p[f[i][k]];out.push_back({q.x,q.y,q.z,6.f,0.f,c.x,c.y,c.z,n[i].x,n[i].y,n[i].z,7.f});}
}
struct Span {float hx=0,z0=0,z1=0,y0=0,y1=0;V3d hinge()const{return{0,y0,z0};}};
// Engine bay under the hood. Heights follow the hood's slope so nothing pokes through where it was.
inline void bay(std::vector<LitVertex>& out,const Span& s){
    const float w=s.hx,a=s.z0,b=s.z1,len=b-a,low=.36f;
    const auto top=[&](float z){return s.y0+(s.y1-s.y0)*std::clamp((z-a)/len,0.f,1.f)-.045f;};
    const V3d tub{.035f,.035f,.04f},frame{.10f,.10f,.11f},alloy{.42f,.43f,.44f},bright{.62f,.63f,.65f},black{.025f,.025f,.028f},red{.55f,.05f,.03f},white{.70f,.72f,.66f},blue{.05f,.20f,.55f},yellow{.85f,.65f,.05f};
    box(out,{-w,low-.05f,a},{w,low,b},tub);                                         // splash pan
    box(out,{-w,low,a-.03f},{w,top(a)-.01f,a+.015f},frame);                        // firewall
    box(out,{-w,low,b-.035f},{w,top(b)-.02f,b},frame);                             // radiator support
    box(out,{-.46f,low+.02f,b-.075f},{.46f,top(b-.06f)-.05f,b-.035f},black);       // radiator
    for(int k=-8;k<=8;++k)box(out,{k*.052f-.006f,low+.04f,b-.082f},{k*.052f+.006f,top(b-.06f)-.07f,b-.074f},alloy);
    for(float sg:{-1.f,1.f}){
        for(int k=0;k<6;++k){const float z0=a+len*k/6.f,z1=a+len*(k+1)/6.f;       // inner wings
            box(out,{sg*w-.025f,low,z0},{sg*w+.025f,top(z1)-.005f,z1},frame);}
        const float z=a+len*.30f;box(out,{sg*(w-.11f)-.085f,low,z-.085f},{sg*(w-.11f)+.085f,top(z)-.07f,z+.085f},tub);   // strut towers
        box(out,{sg*(w-.11f)-.04f,top(z)-.07f,z-.04f},{sg*(w-.11f)+.04f,top(z)-.045f,z+.04f},bright);
    }
    const float e0=a+len*.22f,e1=a+len*.72f,h=top(e1);
    box(out,{-.27f,low,e0},{.20f,h-.11f,e1},alloy);                                 // block and head
    box(out,{-.21f,h-.11f,e0+.04f},{.11f,h-.035f,e1-.04f},frame);                   // cam cover
    for(int k=0;k<4;++k){const float z=e0+.07f+(e1-e0-.14f)*k/3.f;
        box(out,{-.12f,h-.035f,z-.03f},{.02f,h-.008f,z+.03f},black);                // coil packs
        box(out,{-.20f,h-.035f,z-.008f},{-.12f,h-.022f,z+.008f},yellow);
        box(out,{.11f,h-.14f,z-.028f},{.36f,h-.085f,z+.028f},bright);               // intake runners
        box(out,{-.40f,h-.24f,z-.025f},{-.27f,h-.19f,z+.025f},{.30f,.20f,.13f});    // exhaust headers
    }
    box(out,{.34f,h-.16f,e0},{.44f,h-.06f,e1},bright);                              // plenum
    box(out,{-.02f,h-.035f,e0+.12f},{.06f,h-.012f,e0+.20f},red);                    // oil cap
    const float f=a+len*.80f;
    box(out,{.30f,top(f)-.24f,f-.15f},{w-.08f,top(f)-.07f,f+.07f},black);           // air box
    box(out,{.06f,top(f)-.15f,f-.07f},{.30f,top(f)-.09f,f+.01f},black);             // intake pipe
    const float g=a+len*.16f;
    box(out,{-w+.07f,top(g)-.24f,g},{-w+.30f,top(g)-.07f,g+.24f},black);            // battery
    box(out,{-w+.09f,top(g)-.07f,g+.02f},{-w+.14f,top(g)-.045f,g+.07f},red);
    box(out,{-w+.23f,top(g)-.07f,g+.02f},{-w+.28f,top(g)-.045f,g+.07f},bright);
    box(out,{-w+.08f,top(f)-.20f,f-.02f},{-w+.24f,top(f)-.08f,f+.12f},white);       // coolant bottle
    box(out,{-w+.13f,top(f)-.08f,f+.02f},{-w+.19f,top(f)-.055f,f+.08f},blue);
    for(float x:{-.16f,.10f})box(out,{x-.07f,low+.03f,e1},{x+.07f,h-.17f,e1+.035f},black);   // pulleys and belt
    box(out,{-.19f,h-.17f,e1+.005f},{.13f,h-.15f,e1+.03f},black);
    box(out,{-.10f,top(b-.14f)-.10f,e1},{-.04f,top(b-.14f)-.05f,b-.07f},black);     // top hose
}
// Splits a body into what stays and the hood. Lofted bodies mark their hood v=8; the sedan's is picked out by place.
inline Span split(const std::vector<LitVertex>& body,bool sedan,std::vector<LitVertex>& rest,std::vector<LitVertex>& piece){
    for(size_t j=0;j+2<body.size();j+=3){
        const auto* t=&body[j];
        const bool hood=sedan?std::min({t[0].z,t[1].z,t[2].z})>=.98f&&std::min({t[0].y,t[1].y,t[2].y})>=.78f&&
                std::max({std::abs(t[0].x),std::abs(t[1].x),std::abs(t[2].x)})<=.905f&&t[0].ny+t[1].ny+t[2].ny>1.05f&&t[0].kind!=5.f
            :t[0].v==8.f;
        auto& to=hood?piece:rest;to.insert(to.end(),t,t+3);
    }
    Span s;s.z0=1e9f;s.z1=-1e9f;
    for(const auto& v:piece)if(v.kind==4.f){s.z0=std::min(s.z0,v.z);s.z1=std::max(s.z1,v.z);s.hx=std::max(s.hx,std::abs(v.x));}
    if(piece.empty())return s;
    s.y0=s.y1=1e9f;float zn=0;
    for(const auto& v:piece)if(v.kind==4.f&&std::abs(v.x)>s.hx-.12f){if(v.z<s.z0+.09f)s.y0=std::min(s.y0,v.y);if(v.z>s.z1-.09f)s.y1=std::min(s.y1,v.y),zn=v.z;}
    if(s.y0>1e8f)s.y0=1.f;if(s.y1>1e8f)s.y1=s.y0-.12f;(void)zn;
    bay(rest,s);
    // The hood needs an underside, or it vanishes when seen from below.
    const size_t n=piece.size();
    for(size_t j=0;j+2<n;j+=3){LitVertex t[3]={piece[j],piece[j+2],piece[j+1]};
        for(auto& v:t){v.y-=.014f;v.r=.09f;v.g=.09f;v.b=.10f;v.kind=7.f;v.nx=-v.nx;v.ny=-v.ny;v.nz=-v.nz;}
        piece.insert(piece.end(),t,t+3);}
    return s;
}
}
