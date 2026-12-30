#pragma once

// Render-only rooftop tanks. Footings sit 1 cm inside verified baked roof surfaces.
namespace RoofTanks {
struct Tank { rw::V3d base; float radius, stand, body; rw::V3d shell, lid; bool east; };
inline constexpr std::array<Tank,3> tanks{{
    {{28.00f,7.625f,27.40f},1.10f,1.37f,1.66f,{.37f,.26f,.18f},{.235f,.237f,.22f},false},
    {{32.00f,23.345f,-109.00f},1.28f,1.72f,1.63f,{.29f,.365f,.35f},{.23f,.27f,.254f},false},
    {{148.00f,11.413f,84.00f},1.42f,1.46f,1.84f,{.355f,.375f,.381f},{.26f,.285f,.295f},true}
}};
inline constexpr float detailDistance=40.f;
inline constexpr float footing=.61f;
enum class LOD { outside, silhouette, detail };
inline LOD lod(const Tank& t,const rw::Matrix& m,const rw::V2d& view,float far,bool eastRendered){
    if(t.east&&!eastRendered)return LOD::outside;
    const float h=t.stand+t.body+.54f;
    const auto rel=rw::sub(rw::add(t.base,{0,h*.5f,0}),m.pos);
    const float depth=rw::dot(rel,m.at),x=rw::dot(rel,m.right),y=rw::dot(rel,m.up);
    // Expand all frustum planes to cover the complete tank, including its brackets.
    const float r=std::hypot(t.radius*1.26f,h*.5f)+.08f;
    if(depth< -r||depth>far+r||std::abs(x)>depth*view.x+r*std::hypot(1.f,view.x)||
       std::abs(y)>depth*view.y+r*std::hypot(1.f,view.y))return LOD::outside;
    const float dx=t.base.x-m.pos.x,dz=t.base.z-m.pos.z;
    return dx*dx+dz*dz<detailDistance*detailDistance?LOD::detail:LOD::silhouette;
}
inline std::vector<LitVertex> mesh(const Tank& t,bool detail,bool plumbing=true,bool ladderMounts=false,bool shellSeams=false){
    using rw::V3d;
    const float r=t.radius,base=t.stand,top=base+t.body;
    const V3d metal{.185f,.19f,.174f},foot{.25f,.25f,.223f};
    std::vector<LitVertex> v;v.reserve(1000);
    const auto tri=[&](V3d a,V3d b,V3d c,V3d col){
        const auto n=rw::normalize(rw::cross(rw::sub(b,a),rw::sub(c,a)));
        for(auto p:{a,b,c}){p=rw::add(p,t.base);v.push_back({p.x,p.y,p.z,0,0,col.x,col.y,col.z,n.x,n.y,n.z,2.f});}
    };
    const auto quad=[&](V3d a,V3d b,V3d c,V3d d,V3d col){tri(a,b,c,col);tri(c,b,d,col);};
    const auto box=[&](V3d lo,V3d hi,V3d col){
        const V3d a{lo.x,lo.y,lo.z},b{hi.x,lo.y,lo.z},c{lo.x,lo.y,hi.z},d{hi.x,lo.y,hi.z};
        const V3d e{lo.x,hi.y,lo.z},f{hi.x,hi.y,lo.z},g{lo.x,hi.y,hi.z},h{hi.x,hi.y,hi.z};
        quad(b,a,f,e,col);quad(c,d,g,h,col);quad(a,c,e,g,col);quad(d,b,h,f,col);quad(e,g,f,h,col);quad(a,b,c,d,col);
    };
    constexpr int sides=12;
    const auto circle=[](float y,float radius,int i){const float a=i*6.28318530718f/sides;return V3d{radius*std::cos(a),y,radius*std::sin(a)};};
    // Identical outline in both LODs. Distance removes only small inside-footprint fittings.
    for(int i=0;i<sides;i++){
        const auto ring=[&](float y,float yy,float a,float b,V3d shade){quad(circle(y,a,i+1),circle(y,a,i),circle(yy,b,i+1),circle(yy,b,i),shade);};
        const float shade=.88f+.125f*float((i*7+3)%11)/10.f;
        const auto col=rw::scale(t.shell,shade);
        ring(base,top,r,r,col);
        ring(base-.084f,base,r*1.033f,r*1.033f,t.lid);
        ring(top-.055f,top+.05f,r*1.055f,r*1.055f,t.lid);
        tri(circle(top+.05f,r*1.055f,i+1),circle(top+.05f,r*1.055f,i),{0,top+.48f,0},rw::scale(t.lid,1.07f));
        tri(circle(base-.084f,r*1.033f,i),circle(base-.084f,r*1.033f,i+1),{0,base-.084f,0},metal);
        if(detail)for(float y:{base+.23f,top-.27f})ring(y,y+.045f,r*1.002f,r*1.002f,rw::scale(col,.65f));
    }
    for(float sx:{-1.f,1.f})for(float sz:{-1.f,1.f}){
        const float x=sx*r*footing,z=sz*r*footing;
        box({x-.068f,0,z-.068f},{x+.068f,base,z+.068f},metal);
        if(detail)box({x-.14f,0,z-.14f},{x+.14f,.102f,z+.14f},foot);
    }
    // Paired diagonal gussets survive distance as part of the outline under the drum.
    for(float side:{-1.f,1.f}){
        const float x=side*r*footing,z=x;
        quad({x-.038f,.10f,-z},{x+.038f,.10f,-z},{-x-.038f,base-.1f,-z},{-x+.038f,base-.1f,-z},metal);
        quad({x+.038f,.10f,-z},{x-.038f,.10f,-z},{-x+.038f,base-.1f,-z},{-x-.038f,base-.1f,-z},metal);
    }
    if(detail){
        // Service ladder on the street-facing side of the drum, with evenly spaced rungs.
        const float side=t.base.z>0.f?-1.f:1.f, z=side*r*1.025f;
        for(float x:{-.18f,.18f})box({x-.018f,.32f,z-.024f},{x+.018f,top+.045f,z+.024f},metal);
        for(float y=.43f;y<top;y+=.27f)box({-.18f,y,z-.014f},{.18f,y+.026f,z+.014f},foot);
        box({-.092f,top+.33f,-.095f},{.092f,top+.53f,.095f},t.lid);
        if(plumbing){
            // One continuous stepped feed pipe. Both ends join existing solids.
            const float x=r*.40f,entry=side*r*.86f,inlet=side*r*.58f;
            const std::array<V3d,4> pts{{{x,0.f,entry},{x,.37f,entry},{x,.37f,inlet},{x,base-.073f,inlet}}};
            constexpr float pipeRadius=.060f;
            const auto section=[&](int idx,int j){
                const auto tangent=rw::normalize(rw::sub(pts[std::min(idx+1,3)],pts[std::max(idx-1,0)]));
                const float a=6.28318530718f*float(j%6)/6.f;
                return rw::add(pts[idx],{pipeRadius*std::cos(a),pipeRadius*std::sin(a)*tangent.z,-pipeRadius*std::sin(a)*tangent.y});
            };
            for(int k=0;k<3;++k)for(int i=0;i<6;++i)
                quad(section(k,i),section(k,i+1),section(k+1,i),section(k+1,i+1),{.325f,.33f,.303f});
            box({x-.093f,0.f,entry-.088f},{x+.093f,.070f,entry+.088f},foot);
            box({x-.076f,base-.14f,inlet-.076f},{x+.076f,base-.067f,inlet+.076f},metal);
        }
        if(ladderMounts){
            // Two pairs of short brackets reach through the body skin and into the ladder rails.
            const V3d mountColor=rw::scale(t.lid,1.13f), plateColor=rw::scale(t.lid,1.34f);
            for(float x:{-.18f,.18f})for(float y:{base+.31f,top-.37f}){
                const float bodyZ=side*r*.915f, plateZ=side*r*.993f;
                box({x-.057f,y-.057f,std::min(bodyZ,plateZ)},{x+.057f,y+.057f,std::max(bodyZ,plateZ)},plateColor);
                box({x-.026f,y-.031f,std::min(bodyZ,z)},{x+.026f,y+.031f,std::max(bodyZ,z)},mountColor);
            }
        }
    }
    if(detail&&shellSeams){
        // Two short lap joints sit on the original facets, under the existing rings.
        const float side=t.base.z>0.f?-1.f:1.f;
        const float facet=r*std::cos(pi/12.f);
        for(float x:{-1.f,1.f}){
            const V3d n{x*.70710678f,0.f,side*.70710678f};
            const V3d tangent{n.z,0.f,-n.x};
            const auto p=[&](float u,float y,float depth){return rw::add(rw::scale(n,facet+depth),rw::add(rw::scale(tangent,u),{0,y,0}));};
            const V3d dark=rw::scale(t.shell,.60f),edge=rw::scale(t.shell,.94f),rivet=rw::scale(t.lid,1.44f);
            const float lo=base+.281f,hi=top-.276f;
            quad(p(-.055f,lo,.005f),p(.055f,lo,.005f),p(-.055f,hi,.005f),p(.055f,hi,.005f),dark);
            quad(p(-.036f,lo,.009f),p(.023f,lo,.009f),p(-.036f,hi,.009f),p(.023f,hi,.009f),edge);
            for(float frac:{.10f,.30f,.50f,.70f,.90f}){
                const float y=lo+(hi-lo)*frac;
                const auto a=p(-.022f,y,.011f),b=p(-.005f,y-.016f,.011f),c=p(.012f,y,.011f),d=p(-.005f,y+.016f,.011f), tip=p(-.005f,y,.020f);
                tri(a,b,tip,rivet);tri(b,c,tip,rivet);tri(c,d,tip,rivet);tri(d,a,tip,rivet);
            }
        }
    }
    return v;
}
}
