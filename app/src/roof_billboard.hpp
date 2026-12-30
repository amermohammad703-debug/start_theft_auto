#pragma once
#include <string_view>

namespace RoofBillboard {
// Single east-facing printed billboard over Harbour Market, just inside the roof trim.
inline constexpr V3d origin{4.60f,7.630f,9.0f};
inline constexpr float halfWidth=4.08f, bottom=.88f, height=3.80f, legs=2.34f, rear=-1.15f;
inline constexpr float pad=.14f;
constexpr V3d world(V3d p){return {origin.x+p.z,origin.y+p.y,origin.z-p.x};}
inline SidewalkProps::LOD lod(const rw::Matrix& m,const rw::V2d& view,float far){
    const auto q=rw::sub(world({0,height*.5f,-.50f}),m.pos);
    const float r=std::sqrt(halfWidth*halfWidth+height*height*.25f+.80f*.80f)+.05f;
    const float d=rw::dot(m.at,q),x=rw::dot(m.right,q),y=rw::dot(m.up,q);
    using L=SidewalkProps::LOD;
    if(d< -r||d>far+r||std::abs(x)>d*view.x+r*std::hypot(1.f,view.x)||std::abs(y)>d*view.y+r*std::hypot(1.f,view.y))return L::outside;
    const float dx=m.pos.x-origin.x,dz=m.pos.z-origin.z;
    return dx*dx+dz*dz<SidewalkProps::detailDistance*SidewalkProps::detailDistance?L::detail:L::silhouette;
}
inline std::array<unsigned char,7> font(char c){
    switch(c){
        case 'Q':return {14,17,17,17,21,18,13}; case 'U':return {17,17,17,17,17,17,14};
        case 'A':return {14,17,17,31,17,17,17}; case 'Y':return {17,17,10,4,4,4,4};
        case 'S':return {15,16,16,14,1,1,30}; case 'I':return {31,4,4,4,4,4,31};
        case 'P':return {30,17,17,30,16,16,16}; case 'O':return {14,17,17,17,17,17,14};
        case 'D':return {30,17,17,17,17,17,30}; default:return {};
    }
}
inline std::vector<LitVertex> mesh(bool detail,bool anchors=false,bool braces=false){
    std::vector<LitVertex> out;out.reserve(1600);
    const V3d shell{.20f,.224f,.226f},steel{.265f,.286f,.286f},cap{.325f,.339f,.321f};
    const V3d teal{.117f,.315f,.352f}, deep{.086f,.247f,.286f}, orange{.88f,.480f,.279f};
    const V3d cream{.97f,.896f,.713f},gold{.866f,.697f,.427f};
    auto tri=[&](V3d a,V3d b,V3d c,V3d col,float mat){
        a=world(a);b=world(b);c=world(c);const auto n=rw::normalize(rw::cross(rw::sub(b,a),rw::sub(c,a)));
        for(auto p:{a,b,c})out.push_back({p.x,p.y,p.z,0,0,col.x,col.y,col.z,n.x,n.y,n.z,mat});
    };
    auto quad=[&](V3d a,V3d b,V3d c,V3d d,V3d col,float mat){tri(a,b,c,col,mat);tri(c,b,d,col,mat);};
    auto box=[&](V3d lo,V3d hi,V3d col){
        const V3d a{lo.x,lo.y,lo.z},b{hi.x,lo.y,lo.z},c{lo.x,lo.y,hi.z},d{hi.x,lo.y,hi.z};
        const V3d e{lo.x,hi.y,lo.z},f{hi.x,hi.y,lo.z},g{lo.x,hi.y,hi.z},h{hi.x,hi.y,hi.z};
        quad(b,a,f,e,col,2);quad(c,d,g,h,col,2);quad(a,c,e,g,col,2);quad(d,b,h,f,col,2);quad(e,g,f,h,col,2);quad(a,b,c,d,col,2);
    };
    auto sheet=[&](float l,float b,float r,float t,float z,V3d col){quad({l,b,z},{r,b,z},{l,t,z},{r,t,z},col,8);};
    auto slat=[&](V3d a,V3d b,V3d cross,V3d color){
        const auto d=rw::sub(b,a),side=rw::scale(rw::normalize(rw::cross(d,cross)),.044f);
        const auto A=rw::sub(a,side),B=rw::add(a,side),C=rw::sub(b,side),D=rw::add(b,side);
        quad(A,B,C,D,color,2);quad(B,A,D,C,color,2);
    };
    for(float u:{-legs,legs}){
        for(float d:{rear,0.f})box({u-.07f,0,d-.07f},{u+.07f,d<-.4f?.29f:height-.19f,d+.07f},steel);
        slat({u,.12f,rear},{u,2.86f,-.064f},{1,0,0},shell);
        if(detail){
            for(float d:{rear,0.f})box({u-pad,0,d-pad},{u+pad,.068f,d+pad},cap);
            slat({u,.39f,-.09f},{u,.20f,rear},{1,0,0},steel);
        }
    }
    slat({-legs,.14f,-.107f},{legs,.96f,-.107f},{0,0,1},shell);
    slat({legs,.14f,-.117f},{-legs,.96f,-.117f},{0,0,1},steel);
    box({-halfWidth,bottom,-.162f},{halfWidth,height,.185f},shell);
    sheet(-3.965f,.990f,3.965f,3.690f,.187f,cream);
    sheet(-3.907f,1.042f,3.907f,3.631f,.194f,teal);
    // The graphic is original flat color on one face. The back shows structural battens.
    sheet(-3.907f,1.042f,3.907f,1.48f,.201f,deep);
    sheet(-1.55f,1.55f,3.63f,1.597f,.202f,gold);
    auto disc=[&](float x,float y,float rx,float ry,int n,float z,V3d col){
        for(int i=0;i<n;i++){
            const float a=6.2831853f*i/n,b=6.2831853f*(i+1)/n;
            tri({x,y,z},{x+rx*std::cos(a),y+ry*std::sin(a),z},{x+rx*std::cos(b),y+ry*std::sin(b),z},col,8);
        }
    };
    disc(-2.78f,2.36f,.955f,.969f,detail?20:12,.212f,orange);
    const auto catalog=[&](float t,float y){return V3d{-2.83f+t+(y-2.33f)*.25f,y,.220f};};
    auto stripe=[&](float y,float t,float w,float W,V3d ink){quad(catalog(-w,y),catalog(w,y),catalog(-W,t),catalog(W,t),ink,8);};
    stripe(1.65f,1.82f,.21f,.31f,cream);stripe(1.82f,2.55f,.31f,.31f,cream);
    stripe(2.55f,2.79f,.31f,.116f,cream);stripe(2.79f,3.01f,.116f,.116f,cream);stripe(3.01f,3.07f,.15f,.15f,teal);
    quad({-3.144f,2.08f,.228f},{-2.528f,2.08f,.228f},{-3.063f,2.39f,.228f},{-2.505f,2.39f,.228f},deep,8);
    if(detail){disc(-2.11f,2.66f,.048f,.048f,8,.224f,cream);disc(-2.20f,2.87f,.065f,.065f,8,.224f,cream);disc(-2.03f,3.03f,.041f,.041f,6,.224f,cream);}
    auto text=[&](std::string_view word,float l,float b,float dx,float dy,V3d col){
        for(const char c:word){const auto f=font(c);for(int row=0;row<7;++row){
            int j=0;while(j<5){if((f[row]&(16>>j))==0){++j;continue;}
                const int k=j;while(j<5&&(f[row]&(16>>j)))++j;
                sheet(l+k*dx,b+(6-row)*dy,l+j*dx,b+(7-row)*dy,.228f,col);
            }
        }l+=dx*6.f;}
    };
    text("QUAYSIP",-1.50f,2.155f,.124f,.140f,cream);
    text("SODA",.29f,1.666f,.075f,.047f,gold);
    if(detail){
        for(float p:{-3.80f,-1.92f,0.f,1.92f,3.80f})box({p-.036f,bottom+.045f,-.216f},{p+.036f,height-.052f,-.156f},steel);
        box({-halfWidth+.18f,1.23f,-.224f},{halfWidth-.18f,1.305f,-.156f},steel);
        box({-halfWidth+.18f,3.34f,-.224f},{halfWidth-.18f,3.418f,-.156f},steel);
        for(float x:{-3.69f,3.69f})for(float y:{1.17f,3.50f})disc(x,y,.029f,.029f,6,.226f,gold);
    }
    if(detail&&anchors){
        // Low galvanized heads on the existing four foot plates.
        const V3d bolt{.365f,.379f,.350f};
        for(float u:{-legs,legs})for(float d:{rear,0.f})
            for(float dx:{-.105f,.105f})for(float dz:{-.093f,.093f})
                box({u+dx-.019f,.067f,d+dz-.019f},{u+dx+.019f,.098f,d+dz+.019f},bolt);
    }
    if(detail&&braces){
        // Cross straps connect the existing rear battens between the two horizontal rails.
        const V3d brace{.31f,.333f,.329f};
        for(float center:{-2.86f,2.86f}){
            slat({center-.92f,1.28f,-.235f},{center+.92f,3.38f,-.235f},{0,0,1},brace);
            slat({center+.92f,1.28f,-.241f},{center-.92f,3.38f,-.241f},{0,0,1},steel);
        }
    }
    return out;
}
}
