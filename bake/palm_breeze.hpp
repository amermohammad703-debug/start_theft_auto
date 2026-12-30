#pragma once
#include <array>
#include <cmath>
#include <vector>

// Each trunk grows inside the footprint of an existing North Market planter.
namespace PalmBreeze {
struct Tree {rw::V3d root;float scale,rotation;};
inline constexpr std::array<Tree,2> trees{{{{10.20f,.62f,63.57f},1.f,.16f},{{21.88f,.62f,63.66f},1.09f,.93f}}};
struct Vertex {rw::V3d pos,normal,color;float tree,flex;rw::V3d leaf;};
inline rw::V3d wind(int i,double t){
    const double phase=i*.61;
    return {float(.138*std::sin(t*1.43-phase)+.035*std::sin(t*.61+phase)),
            float(.13*std::sin(t*2.05-phase*1.22)),
            float(.083*std::sin(t*1.43-.37-phase)+.033*std::sin(t*.91+phase))};
}
inline rw::V3d motion(const Vertex&v,rw::V3d w){
    const float bias=v.leaf.x*w.x+v.leaf.z*w.z;
    return {v.flex*w.x,v.flex*(w.y*.56f-bias*.41f),v.flex*w.z};
}
inline std::vector<Vertex> mesh(){
    using V=rw::V3d;
    constexpr float tau=6.2831853f;
    std::vector<Vertex> out;out.reserve(5900);
    for(size_t i=0;i<trees.size();i++){
        const auto [base,scale,rotation]=trees[i];
        const float lean=i?.13f:-.10f;
        const auto center=[&](float y){return V{lean*y*y*.12f,y,.034f*y*y*.12f};};
        const auto tri=[&](V a,V b,V c,V color,float fa=0.f,float fb=0.f,float fc=0.f,V leaf={}){
            const auto n=rw::normalize(rw::cross(rw::sub(b,a),rw::sub(c,a)));
            if(rw::dot(n,n)<.90f)return;
            const auto add=[&](V p,float f){out.push_back({rw::add(base,rw::scale(p,scale)),n,color,float(i),f,leaf});};
            add(a,fa);add(b,fb);add(c,fc);
        };
        const auto ring=[&](int j,float y,float r){float a=rotation+j*tau/7;return rw::add(center(y),V{r*std::cos(a),0,r*std::sin(a)});};
        for(int k=0;k<12;k++){
            const float y=k*.25733f,top=(k+1)*.25733f,r=.117f+.044f*std::exp(-y*2.5f);
            for(int j=0;j<7;j++){
                const float val=.37f+.021f*(j%3)+.021f*(k%3);
                const V bark{val,val*.83f,val*.63f},scar{val*.81f,val*.682f,val*.48f};
                const auto a=ring(j,y,r*.91f),b=ring(j+1,y,r*.91f),c=ring(j,top-.023f,r),d=ring(j+1,top-.023f,r),e=ring(j,top,r*.91f),f=ring(j+1,top,r*.91f);
                tri(b,a,c,bark);tri(b,c,d,bark);tri(d,c,e,scar);tri(d,e,f,scar);
            }
        }
        const auto hub=center(3.02f);
        for(int j=0;j<7;j++)tri(ring(j+1,2.94f,.145f),ring(j,2.94f,.145f),rw::add(hub,{0,.31f,0}),{.30f,.34f,.14f});
        for(int j=0;j<13;j++){
            const bool high=j>=9;
            const float a=rotation+j*2.3999632f,R=(high?1.15f:1.50f)+.123f*(j%4);
            const V dir{std::cos(a),0,std::sin(a)}, side{-dir.z,0,dir.x};
            const auto spine=[&](float t){return rw::add(rw::add(hub,rw::scale(dir,R*t)),V{0,(high?.90f:.41f)*std::sin(t*2.54f)-(high?.04f:.72f)*t*t,0});};
            const auto pt=[&](float t,float sideways,float down){return rw::add(rw::add(spine(t),rw::scale(side,sideways)),V{0,-down,0});};
            const auto flex=[](float t){return t*t*(.94f+.06f*t);};
            const V green{.192f+.011f*(j%5),.367f+.013f*(j%5),.128f+.006f*(j%3)},rib{.28f,.398f,.15f};
            for(int k=0;k<6;k++){
                const float t=k/6.f,u=(k+1)/6.f,w=.018f*(1-.78f*t),ww=.018f*(1-.78f*u);
                const auto b=pt(t,-w,0),c=pt(t,w,0),d=pt(u,ww,0),e=pt(u,-ww,0);
                tri(b,c,d,rib,flex(t),flex(t),flex(u),dir);tri(b,d,e,rib,flex(t),flex(u),flex(u),dir);
            }
            for(float sign:{-1.f,1.f})for(int k=0;k<9;k++){
                const float t=.16f+.084f*k+(sign>0?.034f:0.f);
                const float w=(high?.234f:.289f)*std::pow(std::sin(t*3.14159265f),.83f);
                const float end=std::min(1.f,t+.105f);
                const auto b=pt(t,sign*.006f,0),c=pt(t+.074f,sign*.012f,0),
                  d=pt(t+.076f,sign*w*.67f,w*.15f),e=pt(end,sign*w,w*.29f);
                tri(b,d,e,green,flex(t),flex(t+.076f),flex(end),dir);
                tri(b,e,c,rw::scale(green,.87f),flex(t),flex(end),flex(t+.074f),dir);
            }
        }
    }
    return out;
}
inline std::vector<Vertex> lushMesh(){
    constexpr bool lush=true;
    using V=rw::V3d;
    constexpr float tau=6.2831853f;
    std::vector<Vertex> out;out.reserve(5900);
    for(size_t i=0;i<trees.size();i++){
        const auto [base,scale,rotation]=trees[i];
        const float lean=i?.13f:-.10f;
        const auto center=[&](float y){return V{lean*y*y*.12f,y,.034f*y*y*.12f};};
        const auto tri=[&](V a,V b,V c,V color,float fa=0.f,float fb=0.f,float fc=0.f,V leaf={}){
            const auto n=rw::normalize(rw::cross(rw::sub(b,a),rw::sub(c,a)));
            if(rw::dot(n,n)<.90f)return;
            const auto add=[&](V p,float f){out.push_back({rw::add(base,rw::scale(p,scale)),n,color,float(i),f,leaf});};
            add(a,fa);add(b,fb);add(c,fc);
        };
        const auto ring=[&](int j,float y,float r){float a=rotation+j*tau/7;return rw::add(center(y),V{r*std::cos(a),0,r*std::sin(a)});};
        for(int k=0;k<12;k++){
            const float y=k*.25733f,top=(k+1)*.25733f,r=.117f+.044f*std::exp(-y*2.5f);
            for(int j=0;j<7;j++){
                const float val=.37f+.021f*(j%3)+.021f*(k%3);
                const V bark{val,val*.83f,val*.63f},scar{val*.81f,val*.682f,val*.48f};
                const auto a=ring(j,y,r*.91f),b=ring(j+1,y,r*.91f),c=ring(j,top-.023f,r),d=ring(j+1,top-.023f,r),e=ring(j,top,r*.91f),f=ring(j+1,top,r*.91f);
                tri(b,a,c,bark);tri(b,c,d,bark);tri(d,c,e,scar);tri(d,e,f,scar);
            }
        }
        const auto hub=center(3.02f);
        for(int j=0;j<7;j++)tri(ring(j+1,2.94f,.145f),ring(j,2.94f,.145f),rw::add(hub,{0,.31f,0}),{.30f,.34f,.14f});
        for(int j=0;j<(lush?24:13);j++){
            const bool high=lush?j>=16:j>=9,dry=lush&&j<3;
            const float a=rotation+j*2.3999632f,R=dry?1.05f:(high?1.15f:1.50f)+.123f*(j%4);
            const V dir{std::cos(a),0,std::sin(a)}, side{-dir.z,0,dir.x};
            const auto spine=[&](float t){return rw::add(rw::add(hub,rw::scale(dir,R*t)),V{0,dry?.10f*std::sin(t*2.54f)-1.35f*t*t:(high?.90f:.41f)*std::sin(t*2.54f)-(high?.04f:.72f)*t*t,0});};
            const auto pt=[&](float t,float sideways,float down){return rw::add(rw::add(spine(t),rw::scale(side,sideways)),V{0,-down,0});};
            const auto flex=[](float t){return t*t*(.94f+.06f*t);};
            const V green=dry?V{.46f,.36f,.18f}:lush?V{.13f+.028f*(j%5),.33f+.036f*(j%5),.085f+.008f*(j%3)}:V{.192f+.011f*(j%5),.367f+.013f*(j%5),.128f+.006f*(j%3)},rib=dry?V{.52f,.40f,.22f}:V{.28f,.398f,.15f};
            for(int k=0;k<6;k++){
                const float t=k/6.f,u=(k+1)/6.f,w=.018f*(1-.78f*t),ww=.018f*(1-.78f*u);
                const auto b=pt(t,-w,0),c=pt(t,w,0),d=pt(u,ww,0),e=pt(u,-ww,0);
                tri(b,c,d,rib,flex(t),flex(t),flex(u),dir);tri(b,d,e,rib,flex(t),flex(u),flex(u),dir);
            }
            const int leaflets=lush?17:9;
            for(float sign:{-1.f,1.f})for(int k=0;k<leaflets;k++){
                const float t=lush?.10f+.050f*k+(sign>0?.022f:0.f):.16f+.084f*k+(sign>0?.034f:0.f);
                const float w=(high?.234f:.289f)*std::pow(std::sin(t*3.14159265f),.83f);
                const float end=std::min(1.f,t+(lush?.155f:.105f));
                const float root=lush?.040f:.074f,mid=lush?.085f:.076f,hang=lush?1.9f:1.f;
                const auto b=pt(t,sign*.006f,0),c=pt(t+root,sign*.012f,0),
                  d=pt(std::min(1.f,t+mid),sign*w*.67f,w*.15f*hang),e=pt(end,sign*w,w*.29f*hang);
                tri(b,d,e,green,flex(t),flex(std::min(1.f,t+mid)),flex(end),dir);
                tri(b,e,c,rw::scale(green,.80f),flex(t),flex(end),flex(t+root),dir);
            }
        }
    }
    return out;
}
}
