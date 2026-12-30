#pragma once

namespace FireEscapes {
struct Escape {
    rw::V3d origin;
    float rise, span, depth;
    int levels;
    bool alongX, reverse;
    rw::V3d paint;
};
// Origins are in the structural masonry: x=26.349 and 118.149, z=-105.292.
inline constexpr std::array<Escape,3> escapes{{
    {{26.369f,4.552f,27.10f},1.270f,3.12f,1.24f,2,false,false,{.210f,.223f,.206f}},
    {{9.18f,3.772f,-105.312f},2.930f,4.88f,1.48f,7,true,true,{.232f,.189f,.164f}},
    {{118.169f,4.552f,38.55f},1.270f,3.12f,1.22f,2,false,true,{.185f,.206f,.212f}}
}};
inline constexpr float detailDistance=40.f;
inline constexpr float ladderBottom(const Escape& e){return e.alongX?2.66f:4.24f;}
inline constexpr float bracketInset(const Escape& e){return e.alongX?.24f:.125f;}
inline rw::V3d world(const Escape& e,rw::V3d local){
    return e.alongX?rw::add(e.origin,local):rw::add(e.origin,{-local.z,local.y,local.x});
}
enum class LOD { outside, silhouette, detail };
inline LOD lod(const Escape& e,const rw::Matrix& m,const rw::V2d& view,float far){
    const float h=e.rise*(e.levels-1)+.96f;
    const auto rel=rw::sub(world(e,{0,h*.5f,e.depth*.5f}),m.pos);
    const float front=rw::dot(rel,m.at),x=rw::dot(rel,m.right),y=rw::dot(rel,m.up);
    const float r=.10f+std::sqrt(e.span*e.span*.25f+e.depth*e.depth*.25f+(h*.5f+e.origin.y-ladderBottom(e))*(h*.5f+e.origin.y-ladderBottom(e)));
    if(front< -r||front>far+r||std::abs(x)>front*view.x+r*std::hypot(1.f,view.x)||
       std::abs(y)>front*view.y+r*std::hypot(1.f,view.y))return LOD::outside;
    const float dx=e.origin.x-m.pos.x,dz=e.origin.z-m.pos.z;
    return dx*dx+dz*dz<detailDistance*detailDistance?LOD::detail:LOD::silhouette;
}
inline std::vector<LitVertex> mesh(const Escape& e,bool detail,bool mounts=false,bool ladderHinges=false,bool kickPlates=false){
    using rw::V3d;
    const float half=e.span*.5f,D=e.depth;
    const auto iron=e.paint, edge=rw::scale(iron,1.16f), dark=rw::scale(iron,.77f);
    std::vector<LitVertex> out;out.reserve(e.levels*(detail?1050:440));
    auto tri=[&](V3d a,V3d b,V3d c,V3d col){
        a=world(e,a);b=world(e,b);c=world(e,c);
        const auto n=rw::normalize(rw::cross(rw::sub(b,a),rw::sub(c,a)));
        for(auto p:{a,b,c})out.push_back({p.x,p.y,p.z,0,0,col.x,col.y,col.z,n.x,n.y,n.z,2.f});
    };
    const auto q=[&](V3d a,V3d b,V3d c,V3d d,V3d col){tri(a,b,c,col);tri(c,b,d,col);};
    // Three-sided beams are solid from all street angles and lighter than tube meshes.
    const auto beam=[&](V3d a,V3d b,float w,V3d col,bool cap=false){
        const auto axis=rw::normalize(rw::sub(b,a));
        const auto lengthwise=std::abs(axis.y)>.9f?V3d{0,0,1}:V3d{0,1,0};
        const auto u=rw::scale(rw::normalize(rw::cross(axis,lengthwise)),w);
        const auto v=rw::scale(rw::cross(axis,rw::normalize(u)),w);
        const std::array<V3d,3> offsets{v,rw::sub(u,rw::scale(v,.5f)),rw::scale(rw::add(u,rw::scale(v,.5f)),-1)};
        for(int k=0;k<3;k++){
            const auto s=offsets[k],t=offsets[(k+1)%3];q(rw::add(a,t),rw::add(a,s),rw::add(b,t),rw::add(b,s),col);
        }
        if(cap){tri(rw::add(a,offsets[0]),rw::add(a,offsets[1]),rw::add(a,offsets[2]),col);tri(rw::add(b,offsets[2]),rw::add(b,offsets[1]),rw::add(b,offsets[0]),col);}
    };
    const auto wallMount=[&](float x,float y){
        constexpr float w=.092f,h=.103f,d=.089f;
        const auto face=rw::scale(iron,.92f),lip=rw::scale(iron,1.07f);
        q({x-w,y-h,d},{x+w,y-h,d},{x-w,y+h,d},{x+w,y+h,d},face);
        q({x-w,y-h,0},{x-w,y-h,d},{x-w,y+h,0},{x-w,y+h,d},dark);
        q({x+w,y-h,d},{x+w,y-h,0},{x+w,y+h,d},{x+w,y+h,0},dark);
        q({x-w,y+h,d},{x+w,y+h,d},{x-w,y+h,0},{x+w,y+h,0},lip);
        q({x-w,y-h,0},{x+w,y-h,0},{x-w,y-h,d},{x+w,y-h,d},dark);
    };
    const auto post=[&](float x,float y,float z,float h=.88f){beam({x,y,z},{x,y+h,z},.027f,iron);};
    const auto tread=[&](float x,float y,float z,float wide,float depth){
        const float A=x-wide*.5f,B=x+wide*.5f;
        q({A,y,z},{A,y,z+depth},{B,y,z},{B,y,z+depth},edge);
        q({B,y-.036f,z},{B,y-.036f,z+depth},{A,y-.036f,z},{A,y-.036f,z+depth},dark);
        q({A,y-.036f,z},{A,y,z},{B,y-.036f,z},{B,y,z},iron);
    };
    for(int i=0;i<e.levels;i++){
        const float y=e.rise*i, zFront=D-.043f, separate=D*.51f;
        const bool left=((i%2)!=0)!=e.reverse;
        // Both side platforms connect to an inner walkway. The center remains open for the next flight.
        const float land=e.alongX?.68f:.56f;
        beam({-half,y,.07f},{half,y,.07f},.041f,dark);
        beam({-half,y,separate},{half,y,separate},.041f,dark);
        for(float side:{-1.f,1.f}){
            const float xx=side*(half-.035f),edgeX=side*(half-land);
            beam({xx,y,0},{xx,y,zFront},.044f,iron,true);
            beam({xx,y,zFront},{edgeX,y,zFront},.04f,iron);
            const float bx=side*(half-bracketInset(e));
            beam({bx,y-.038f,0},{bx,y-.038f,zFront},.042f,iron);
            beam({bx,y-.49f,0},{bx,y-.038f,zFront},.041f,dark);
            if(detail&&mounts){wallMount(bx,y-.038f);wallMount(bx,y-.49f);}
            for(float z:{.11f,zFront})post(xx,y,z);
            beam({xx,y+.88f,.09f},{xx,y+.88f,zFront},.031f,edge,true);
            beam({xx,y+.88f,zFront},{edgeX,y+.88f,zFront},.031f,edge,true);
            post(edgeX,y,zFront);
            if(detail){
                post(xx,y,D*.50f,.85f);
                beam({xx,y+.45f,.09f},{xx,y+.45f,zFront},.018f,iron);
                beam({xx,y+.45f,zFront},{edgeX,y+.45f,zFront},.018f,iron);
            }
            const int deckBars=detail?5:1;
            for(int k=0;k<deckBars;k++)tread(side*(half-land*.5f),y-.011f,separate+(D-separate)*(k+.1f)/deckBars,land-.04f,(D-separate)*(detail?.63f:.88f)/deckBars);
        }
        const int deckBars=detail?int(e.span*7.0f):2;
        for(int k=0;k<deckBars;k++)tread(-half+e.span*(k+.5f)/deckBars,y-.012f,.092f,e.span*(detail?.66f:.85f)/deckBars,separate-.091f);
        if(i+1==e.levels)continue;
        const float sign=left?1.f:-1.f,x0=sign*(half-land-.055f),x1=-x0;
        const auto along=[&](float u,float z,float dy=0.f){return V3d{x0+(x1-x0)*u,y+e.rise*u+dy,z};};
        for(float z:{separate+.03f,zFront}){
            beam(along(0,z,-.054f),along(1,z,-.054f),.051f,dark,true);
            beam(along(0,z,.87f),along(1,z,.87f),.029f,edge,true);
            for(float u:{.03f,.50f,.97f}){const auto p=along(u,z);post(p.x,p.y,p.z,.87f);}
            if(detail)beam(along(0,z,.43f),along(1,z,.43f),.018f,iron);
        }
        const int steps=int(e.rise/.17f+.5f);
        for(int k=0;k<steps;k+=detail?1:3){
            const auto p=along((k+.5f)/steps,separate+.025f);
            tread(p.x,p.y,p.z,std::abs(x1-x0)*.91f/steps,zFront-p.z);
        }
    }
    // The short ladders stay folded above the shop lettering. No new player collision.
    const float low=ladderBottom(e)-e.origin.y, x=(e.reverse?-1.f:1.f)*(half-.33f), z=D+.063f;
    for(float a:{-.22f,.22f})beam({x+a,low,z},{x+a,.82f,z},.024f,iron,true);
    const float sep=detail?.27f:.54f;
    for(float y=low+.13f;y<.79f;y+=sep)beam({x-.22f,y,z},{x+.22f,y,z},.019f,edge);
    if(detail&&ladderHinges){
        // The folded ladder pivots off the front of the lowest platform.
        // The lighter axle caps sit on the same axle as the two short steel saddles.
        const float rail=D-.043f;
        const auto body=rw::scale(iron,.94f), cap=rw::scale(iron,1.48f);
        for(float side:{-1.f,1.f}){
            const float px=x+side*.22f;
            beam({px,-.018f,rail-.024f},{px,-.018f,z+.014f},.045f,body,true);
            constexpr int faces=8;
            const auto ring=[&](float a,int i){const float t=i*6.28318530718f/faces;return V3d{a,-.020f+.060f*std::cos(t),z-.007f+.049f*std::sin(t)};};
            const float a=px-.036f,b=px+.036f;
            for(int i=0;i<faces;i++){
                q(ring(a,i),ring(a,i+1),ring(b,i),ring(b,i+1),body);
                tri({a,-.020f,z-.007f},ring(a,i+1),ring(a,i),cap);
                tri({b,-.020f,z-.007f},ring(b,i),ring(b,i+1),cap);
            }
        }
    }
    if(detail&&kickPlates){
        // Low toe guards protect the edges of the two landings without crossing the open flight.
        const float land=e.alongX?.68f:.56f, back=D-.074f, front=D-.041f;
        for(int i=0;i<e.levels;++i)for(float side:{-1.f,1.f}){
            const float a=side*(half-.043f),b=side*(half-land+.014f),x0=std::min(a,b),x1=std::max(a,b);
            const float y0=e.rise*i-.018f,y1=y0+.115f;
            const auto face=rw::scale(iron,.94f), top=rw::scale(iron,1.20f);
            q({x0,y0,front},{x1,y0,front},{x0,y1,front},{x1,y1,front},face);
            q({x1,y0,back},{x0,y0,back},{x1,y1,back},{x0,y1,back},dark);
            q({x0,y1,front},{x1,y1,front},{x0,y1,back},{x1,y1,back},top);
            q({x0,y0,back},{x1,y0,back},{x0,y0,front},{x1,y0,front},dark);
            q({x0,y0,back},{x0,y0,front},{x0,y1,back},{x0,y1,front},dark);
            q({x1,y0,front},{x1,y0,back},{x1,y1,front},{x1,y1,back},face);
        }
    }
    return out;
}
}
