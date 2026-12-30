#pragma once
// Surface marks for the four already-baked South Loading guard posts.
namespace BollardWear {
inline constexpr std::array<float,4> posts{23.75f,27.24f,32.85f,35.98f};
inline constexpr float row=-89.54f, foot=.01f, relief=.0012f, range=24.f;
inline constexpr size_t extraVertices=posts.size()*5*5*3;
inline bool near(rw::V3d eye){
    const float dx=eye.x-std::clamp(eye.x,posts.front(),posts.back()),dz=eye.z-row;
    return dx*dx+dz*dz<range*range;
}
template<class Vertex> void append(std::vector<Vertex>& data){
    for(size_t i=0;i<posts.size();++i){
        const float house=posts[i];
        const auto match=[&](float y,float r,float g,auto test){
            return std::any_of(data.begin(),data.end(),[&](const auto& v){
                return v.kind==10.f&&std::abs(v.x-house)<.141f&&std::abs(v.z-row)<.141f&&
                    std::abs(v.y-y)<.0002f&&std::abs(v.r-r)<.0002f&&std::abs(v.g-g)<.0002f&&test(v);
            });
        };
        if(!match(.93f,.72f,.535f,[](const auto& v){return std::abs(v.nz)>.99f;})||
           !match(.98f,.69f,.51f,[](const auto& v){return v.ny>.99f;}))throw std::runtime_error("South Loading bollard surfaces no longer match");
        const float drift=(float(i)-1.5f)*.011f;
        const rw::V3d primer{.385f,.324f,.205f}, steel{.335f,.302f,.218f};
        const auto mark=[&](auto point,rw::V3d normal,float u,float v,float width,float height,float rake,rw::V3d rgb,bool flip){
            constexpr std::array<rw::V2d,5> rim{{{-.50f,-.22f},{-.22f,-.39f},{.37f,-.25f},{.50f,.19f},{-.06f,.43f}}};
            for(size_t j=0;j<rim.size();++j){
                const auto a=rim[j],b=rim[(j+1)%rim.size()];
                const auto p=point(u+a.x*width,v+a.y*height+a.x*rake),q=point(u+b.x*width,v+b.y*height+b.x*rake),center=point(u+.04f*width,v-.06f*height);
                for(auto w:{center,flip?q:p,flip?p:q})data.push_back({w.x,w.y,w.z,0,0,rgb.x,rgb.y,rgb.z,normal.x,normal.y,normal.z,10.f});
            }
        };
        const auto front=[&](float u,float v){return rw::V3d{house+u,foot+v,row+.14f+relief};};
        const auto back=[&](float u,float v){return rw::V3d{house+u,foot+v,row-.14f-relief};};
        const auto top=[&](float u,float v){return rw::V3d{house+u,.98f+relief,row+v};};
        mark(front,{0,0,1},-.043f+drift,.625f+.017f*i,.105f,.025f,.016f,steel,false);
        mark(front,{0,0,1},.056f-drift,.31f+.037f*i,.028f,.062f,-.011f,primer,false);
        mark(front,{0,0,1},-.003f+drift,.593f+.017f*i,.048f,.013f,.014f,primer,false);
        mark(back,{0,0,-1},.033f+drift,.60f-.015f*i,.106f,.025f,-.013f,steel,true);
        mark(top,{0,1,0},-.046f+drift,.069f,.075f,.031f,.007f,steel,true);
    }
}
}
