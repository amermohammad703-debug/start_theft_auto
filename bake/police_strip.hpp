#pragma once

namespace PoliceStrip {
// Single staged prop on the South Loading side road. Game-space art and overlap only.
constexpr float left=12.20f,right=19.05f,z=-85.25f,half=.155f;
constexpr V3d center{(left+right)*.5f,.009f,z};
inline bool intersects(V3d a,V3d b,float width){
    const float x0=left-width,x1=right+width,z0=z-half-.055f,z1=z+half+.055f;
    if(a.x>=x0&&a.x<=x1&&a.z>=z0&&a.z<=z1)return false; // Must enter, not idle on top.
    float lo=0.f,hi=1.f;
    const auto span=[&](float v,float w,float lower,float upper){
        const float d=w-v;if(std::abs(d)<.000001f)return v>=lower&&v<=upper;
        float t=(lower-v)/d,u=(upper-v)/d;if(t>u)std::swap(t,u);
        lo=std::max(lo,t);hi=std::min(hi,u);return hi>=lo;
    };
    return span(a.x,b.x,x0,x1)&&span(a.z,b.z,z0,z1);
}
inline bool visible(const rw::Matrix& eye,const rw::V2d& vw){
    const auto p=rw::sub(center,eye.pos);const float d=rw::dot(p,eye.at);
    return rw::dot(p,p)<46.f*46.f&&d> -3.6f&&std::abs(rw::dot(p,eye.right))<d*vw.x+4.3f&&std::abs(rw::dot(p,eye.up))<d*vw.y+4.3f;
}
template<class Vertex> std::vector<Vertex> mesh(){
    std::vector<Vertex> v;v.reserve(2000);
    const V3d black{.13f,.145f,.170f},blue{.153f,.245f,.385f},yellow{.91f,.69f,.227f},silver{.55f,.58f,.57f},edge{.24f,.263f,.294f};
    const auto p=[](float x,float y,float dz){return V3d{x,center.y+y,z+dz};};
    const auto tri=[&](V3d a,V3d b,V3d c,V3d color){
        const auto n=rw::normalize(rw::cross(rw::sub(b,a),rw::sub(c,a)));
        for(const auto q:{a,b,c})v.push_back({q.x,q.y,q.z,0,0,color.x,color.y,color.z,n.x,n.y,n.z,2.f});
    };
    const auto quad=[&](V3d a,V3d b,V3d c,V3d d,V3d col){tri(a,b,c,col);tri(c,b,d,col);};
    const auto top=[&](float a,float b,float y,float u,float w,V3d col){quad(p(a,y,u),p(a,y,w),p(b,y,u),p(b,y,w),col);};
    const auto block=[&](float a,float b,float y,float depth,V3d col){
        top(a,b,y,-depth,depth,col);
        quad(p(a,.006f,-depth),p(a,y,-depth),p(b,.006f,-depth),p(b,y,-depth),col);
        quad(p(b,.006f,depth),p(b,y,depth),p(a,.006f,depth),p(a,y,depth),col);
        quad(p(a,.006f,depth),p(a,y,depth),p(a,.006f,-depth),p(a,y,-depth),col);
        quad(p(b,.006f,-depth),p(b,y,-depth),p(b,.006f,depth),p(b,y,depth),col);
    };
    block(left,right,.041f,half,black);
    top(left+.04f,right-.04f,.043f,-.135f,-.100f,edge);top(left+.04f,right-.04f,.043f,.100f,.135f,edge);
    for(int i=0;i<20;++i){
        const float x=left+.40f+i*.310f;
        top(x-.15f,x+.14f,.046f,-.092f,.092f,i%2?black:blue);
        const auto a=p(x-.041f,.047f,-.044f),b=p(x+.057f,.047f,-.045f),c=p(x+.036f,.047f,.046f),d=p(x+.003f,.117f,.001f);
        tri(b,a,d,silver);tri(c,b,d,silver);tri(a,c,d,silver);
    }
    for(const float x:{left+.12f,right-.12f}){
        block(x-.106f,x+.106f,.067f,.151f,blue);
        for(int n=0;n<3;++n){const auto a=x-.082f+.057f*n;
            quad(p(a,.068f,-.103f),p(a-.016f,.068f,.103f),p(a+.026f,.068f,-.103f),p(a+.010f,.068f,.103f),yellow);
        }
    }
    return v;
}
}
