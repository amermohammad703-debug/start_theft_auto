#pragma once

namespace StreetSteam {
struct Vent {float x,z,seat,strength;bool grate,across;};
inline constexpr std::array<Vent,7> sites{{
    {14.20f,-5.00f,.0245f,.51f,false,false},
    {20.84f,-41.50f,.0230f,.60f,false,false},
    {18.60f,-58.10f,.0245f,.72f,false,false},
    {12.50f,-86.90f,.0090f,1.00f,true,false},
    {22.90f,-87.40f,.0090f,.95f,true,true},
    {27.40f,-74.96f,.1010f,.90f,true,true},
    {39.85f,-75.22f,.0080f,.83f,true,false},
}};
inline constexpr int maxSources=4, slots=16;
inline constexpr float range=28.f, grateRange=40.f, wrap=256.f;
struct Sample {rw::V3d root{};float strength=0.f,depth=0.f,dist=0.f;};
inline rw::V3d base(const Vent& vent){return {vent.x,vent.seat+.013f,vent.z};}
template<class Vertex> inline std::vector<Vertex> grates(bool rimDetail=false){
    std::vector<Vertex> out;out.reserve(4*(60+(rimDetail?72:0)));
    for(const auto& s:sites)if(s.grate){
        const auto quad=[&](float x,float z,float X,float Z,float y,rw::V3d color){
            // Rotate the side openings with the curb, preserving face winding.
            const auto at=[&](float u,float v){return rw::V3d{s.x+(s.across?v:u),s.seat+y,s.z+(s.across?-u:v)};};
            const auto a=at(x,z),b=at(x,Z),c=at(X,z),d=at(X,Z);
            for(auto q:{a,b,c,c,b,d})out.push_back({q.x,q.y,q.z,0,0,color.x,color.y,color.z,0,1,0,11.f});
        };
        quad(-.24f,-.325f,.24f,.325f,.004f,{.31f,.28f,.22f});
        quad(-.204f,-.290f,.204f,.29f,.008f,{.115f,.127f,.134f});
        for(int i=0;i<7;i++){
            const float z=(i-3)*.080f;
            quad(-.183f,z-.011f,.183f,z+.019f,.010f,{.27f,.28f,.27f});
        }
        quad(-.020f,-.29f,.020f,.29f,.011f,{.25f,.265f,.26f});
    }
    if(rimDetail)for(const auto& s:sites)if(s.grate){
        // Four low cast-metal retainers on the solid end rims, clear of the slots.
        const auto at=[&](float u,float v){return rw::V3d{s.x+(s.across?v:u),s.seat+.0085f,s.z+(s.across?-u:v)};};
        for(float u:{-.170f,.170f})for(float v:{-.308f,.308f}){
            constexpr float r=.0135f,tau=6.28318530718f;
            const auto edge=[&](int i){const auto angle=i*tau/6;return at(u+r*std::cos(angle),v-r*std::sin(angle));};
            for(int i=0;i<6;++i)for(const auto q:{at(u,v),edge(i),edge(i+1)})
                out.push_back({q.x,q.y,q.z,0,0,.44f,.415f,.359f,0,1,0,11.f});
        }
    }
    return out;
}
inline int discover(const rw::Matrix& eye,rw::V2d vw,std::array<Sample,maxSources>& selected,bool& showGrates){
    std::array<Sample,sites.size()> options{};int n=0;showGrates=false;
    for(const auto& v:sites){
        const auto p=base(v),rel=rw::sub(p,eye.pos);
        const float depth=rw::dot(rel,eye.at),right=rw::dot(rel,eye.right);
        const float dist=std::hypot(rel.x,rel.z);
        if(v.grate&&depth>-.75f&&dist<grateRange&&std::abs(right)<std::max(0.f,depth)*vw.x+.6f)showGrates=true;
        if(depth<-.38f||dist>=range||std::abs(right)>std::max(0.f,depth)*vw.x+2.1f)continue;
        const float up=rw::dot(rel,eye.up);
        if(up>std::max(0.f,depth)*vw.y+.45f||up< -std::max(0.f,depth)*vw.y-2.8f)continue;
        options[n++]={p,v.strength,depth,dist};
    }
    std::sort(options.begin(),options.begin()+n,[](const Sample& a,const Sample& b){return a.dist<b.dist;});
    n=std::min(n,maxSources);
    std::sort(options.begin(),options.begin()+n,[](const Sample& a,const Sample& b){return a.depth>b.depth;});
    std::copy_n(options.begin(),n,selected.begin());return n;
}
}
