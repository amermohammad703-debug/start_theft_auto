#pragma once

// Four separate but neighboring loops over South Loading Yard and its harbor walk.
struct HarborGulls {
    static constexpr int count=4;
    static constexpr double period=13.7;
    struct Bird {rw::V3d pos,right,up,front;float size,wing;};
    static Bird at(int i,double seconds){
        constexpr float phase[]{0.f,.27f,.60f,.91f},scale[]{1.f,.91f,1.05f,.87f};
        constexpr float height[]{6.65f,7.28f,6.34f,7.88f};
        constexpr float tau=6.28318531f;
        const float angle=float(std::fmod(seconds,period)/period)*tau+phase[i];
        const float s=std::sin(angle),c=std::cos(angle),w=tau/float(period);
        const float rx=12.10f+.35f*i,rz=7.35f+.13f*i;
        const float sway=.56f*std::sin(angle*2.f+.43f*i);
        const rw::V3d pos{21.6f+rx*c,height[i]+sway,-86.15f+rz*s};
        const auto front=rw::normalize(rw::V3d{-rx*s*w,1.12f*w*std::cos(angle*2.f+.43f*i),rz*c*w});
        auto right=rw::normalize(rw::cross(rw::V3d{0,1,0},front));auto up=rw::cross(front,right);
        const float bank=-.21f+.08f*std::sin(2.f*angle+.7f*i);
        const auto banked=rw::add(rw::scale(right,std::cos(bank)),rw::scale(up,std::sin(bank)));
        up=rw::cross(front,banked);
        // Most of the loop is a glide. Each gull fits a short independently timed wingbeat burst in between.
        const float burst=float(std::fmod(seconds+.413*i,4.15+.19*i));
        const float f=std::clamp(burst*5.5f,0.f,1.f)*std::clamp((1.08f-burst)*5.f,0.f,1.f);
        const float wing=.095f+.41f*f*std::sin(tau*3.25f*burst)+.024f*std::sin(3.f*angle+i);
        return {pos,banked,up,front,scale[i],wing};
    }
    struct Vertex {rw::V3d pos,normal,tint;float wing;};
    static std::vector<Vertex> mesh(){
        using V=rw::V3d;
        std::vector<Vertex> out;
        auto face=[&](V a,V b,V c,V color,float side=0.f){
            const auto n=rw::normalize(rw::cross(rw::sub(b,a),rw::sub(c,a)));
            for(auto p:{a,b,c})out.push_back({p,n,color,side});
        };
        auto quad=[&](V a,V b,V c,V d,V col,float side=0.f){face(a,b,c,col,side);face(a,c,d,col,side);};
        constexpr float tau=6.28318531f;
        auto body=[&](V center,V rad,V color){
            auto ring=[&](int i,int j){
                const float a=tau*i/8.f,b=tau*(j-2)/10.f;
                return rw::add(center,{rad.x*std::cos(a)*std::cos(b),rad.y*std::sin(b),rad.z*std::sin(a)*std::cos(b)});
            };
            const auto bottom=rw::sub(center,{0,rad.y,0}),top=rw::add(center,{0,rad.y,0});
            for(int i=0;i<8;i++){
                face(bottom,ring(i,0),ring(i+1,0),color);
                for(int j=0;j<4;j++)quad(ring(i,j),ring(i,j+1),ring(i+1,j+1),ring(i+1,j),color);
                face(top,ring(i+1,4),ring(i,4),color);
            }
        };
        body({0,-.008f,-.025f},{.081f,.089f,.212f},{.79f,.80f,.77f});
        body({0,.038f,.158f},{.057f,.058f,.070f},{.87f,.85f,.81f});
        const V tip{0,.030f,.302f},baseL{-.026f,.033f,.210f},baseR{.026f,.033f,.210f},baseUp{0,.054f,.211f},baseDown{0,.017f,.213f};
        face(baseL,tip,baseUp,{.66f,.52f,.26f});face(baseUp,tip,baseR,{.72f,.58f,.33f});
        face(baseR,tip,baseDown,{.56f,.44f,.24f});face(baseDown,tip,baseL,{.56f,.44f,.24f});
        quad({-.045f,.021f,-.142f},{.045f,.021f,-.142f},{.085f,.016f,-.311f},{-.085f,.016f,-.311f},{.68f,.68f,.64f});
        quad({.045f,.020f,-.142f},{-.045f,.020f,-.142f},{-.085f,.015f,-.311f},{.085f,.015f,-.311f},{.74f,.74f,.70f});
        for(float side:{-1.f,1.f}){
            const auto p=[&](float x,float y,float z){return V{x*side,y,z};};
            auto band=[&](V a,V b,V c,V d,V above,V under){
                if(side>0){quad(a,b,c,d,above,side);quad(d,c,b,a,under,side);}
                else{quad(d,c,b,a,above,side);quad(a,b,c,d,under,side);}
            };
            const auto r0=p(.061f,.009f,.110f),r1=p(.062f,.012f,-.143f);
            const auto e0=p(.298f,.054f,.143f),e1=p(.315f,.042f,-.096f);
            const auto w0=p(.492f,.063f,.010f),w1=p(.519f,.051f,-.147f);
            const auto t0=p(.657f,.040f,-.103f),t1=p(.603f,.036f,-.172f);
            band(r0,e0,e1,r1,{.71f,.73f,.73f},{.79f,.80f,.77f});
            band(e0,w0,w1,e1,{.56f,.59f,.61f},{.68f,.71f,.71f});
            band(w0,t0,t1,w1,{.22f,.25f,.28f},{.24f,.27f,.29f});
        }
        return out;
    }
};
