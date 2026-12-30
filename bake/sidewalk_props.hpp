#pragma once

namespace SidewalkProps {
enum class Kind {bench,hydrant,paper};
struct Prop{ Kind kind; float x,z; int face; rw::V3d paint; float pavingLift=0.f; };
// Face 1 looks east, -1 west. Flat bench seats and paper-box doors face the pedestrian side.
inline constexpr std::array<Prop,7> props{{
    {Kind::bench,6.46f,7.98f,1,{.43f,.293f,.178f}},
    {Kind::paper,6.34f,12.97f,1,{.145f,.298f,.365f}},
    {Kind::hydrant,10.61f,15.47f,1,{.54f,.149f,.102f}},
    {Kind::bench,25.77f,24.36f,-1,{.323f,.282f,.21f}},
    {Kind::paper,25.83f,29.19f,-1,{.29f,.243f,.136f}},
    {Kind::bench,8.39f,-87.52f,1,{.345f,.282f,.202f}},
    {Kind::hydrant,8.43f,-81.30f,1,{.47f,.133f,.107f},.079f}
}};
inline constexpr float detailDistance=40.f;
struct Dimensions{float halfWidth,halfDepth,high;};
inline constexpr Dimensions size(Kind k){return k==Kind::bench?Dimensions{.96f,.38f,.84f}:k==Kind::paper?Dimensions{.26f,.24f,.99f}:Dimensions{.23f,.22f,.69f};}
inline rw::V3d local(const Prop& p,rw::V3d v,float y){return {p.x+p.face*v.z,y+v.y,p.z-p.face*v.x};}
inline Box footprint(const Prop& p,float y){const auto d=size(p.kind);return {{p.x-d.halfDepth,y,p.z-d.halfWidth},{p.x+d.halfDepth,y+p.pavingLift+d.high,p.z+d.halfWidth}};}
inline float separation(const Box& b,rw::V3d where){return std::hypot(std::max({b.lo.x-where.x,where.x-b.hi.x,0.f}),std::max({b.lo.z-where.z,where.z-b.hi.z,0.f}));}
enum class LOD {outside,silhouette,detail};
inline LOD lod(const Prop& p,float floor,const rw::Matrix& m,const rw::V2d& view,float far){
    const auto d=size(p.kind);
    const float r=std::sqrt(d.halfWidth*d.halfWidth+d.halfDepth*d.halfDepth+d.high*d.high*.25f)+.025f;
    const auto rel=rw::sub(rw::V3d{p.x,floor+d.high*.5f,p.z},m.pos);
    const float depth=rw::dot(rel,m.at),x=rw::dot(rel,m.right),y=rw::dot(rel,m.up);
    if(depth< -r||depth>far+r||std::abs(x)>depth*view.x+r*std::hypot(1.f,view.x)||std::abs(y)>depth*view.y+r*std::hypot(1.f,view.y))return LOD::outside;
    const float dx=p.x-m.pos.x,dz=p.z-m.pos.z;
    return dx*dx+dz*dz<detailDistance*detailDistance?LOD::detail:LOD::silhouette;
}
inline std::vector<LitVertex> mesh(const Prop& p,float floor,bool detail,bool readable=true,bool fasteners=false,bool hydrantLugs=false,bool paperBezel=false,bool gripCaps=false,bool coinPlate=false){
    using rw::V3d;
    std::vector<LitVertex> out;out.reserve(1200);
    // One harbor hydrant sits on the baked raised paving overlay. Its collision reaches down to the walking plane.
    const float base=floor+p.pavingLift-.004f;
    const auto tri=[&](V3d a,V3d b,V3d c,V3d col,float mat=2.f){
        a=local(p,a,base);b=local(p,b,base);c=local(p,c,base);
        const auto n=rw::normalize(rw::cross(rw::sub(b,a),rw::sub(c,a)));
        for(auto v:{a,b,c})out.push_back({v.x,v.y,v.z,0,0,col.x,col.y,col.z,n.x,n.y,n.z,mat});
    };
    const auto quad=[&](V3d a,V3d b,V3d c,V3d d,V3d col,float mat=2.f){tri(a,b,c,col,mat);tri(c,b,d,col,mat);};
    const auto box=[&](V3d lo,V3d hi,V3d col,float mat=2.f){
        const V3d a{lo.x,lo.y,lo.z},b{hi.x,lo.y,lo.z},c{lo.x,lo.y,hi.z},d{hi.x,lo.y,hi.z};
        const V3d e{lo.x,hi.y,lo.z},f{hi.x,hi.y,lo.z},g{lo.x,hi.y,hi.z},h{hi.x,hi.y,hi.z};
        quad(b,a,f,e,col,mat);quad(c,d,g,h,col,mat);quad(a,c,e,g,col,mat);quad(d,b,h,f,col,mat);quad(e,g,f,h,col,mat);quad(a,b,c,d,col,mat);
    };
    const auto shade=[&](float k){return rw::scale(p.paint,k);};
    if(p.kind==Kind::bench){
        const V3d leg{.153f,.17f,.162f};
        for(float side:{-1.f,1.f}){
            const float x=side*.71f;
            for(float z:{-.215f,.184f}){
                box({x-.046f,0,z-.044f},{x+.046f,.414f,z+.044f},leg);
                if(detail)box({x-.077f,0,z-.072f},{x+.077f,.041f,z+.072f},leg);
            }
            box({x-.045f,.386f,-.32f},{x+.045f,.455f,.31f},leg);
            box({x-.038f,.430f,-.329f},{x+.038f,.815f,-.275f},leg);
            if(detail){box({x-.029f,.463f,.212f},{x+.029f,.62f,.26f},leg);box({x-.041f,.601f,-.29f},{x+.041f,.635f,.274f},leg);}
        }
        const int bars=detail?4:2;
        for(int j=0;j<bars;j++){
            const float step=.568f/bars,z=-.265f+j*step;
            box({-.93f,.418f,z},{.93f,.468f,z+step-(detail?.02f:.014f)},shade(.92f+j*.047f),3.f);
        }
        for(int j=0;j<(detail?3:2);j++){
            const float bottom=.563f+j*(detail?.083f:.123f),top=bottom+(detail?.066f:.092f);
            const auto board=[&](float y,float z){return z-(y-.56f)*.142f;};
            const V3d a{-.93f,bottom,board(bottom,-.277f)}, b{.93f,bottom,a.z},c{-.93f,top,board(top,-.277f)},d{.93f,top,c.z};
            const V3d A{a.x,a.y,a.z-.043f},B{b.x,b.y,b.z-.043f},C{c.x,c.y,c.z-.043f},D{d.x,d.y,d.z-.043f};
            quad(a,b,c,d,shade(1.f),3.f);quad(B,A,D,C,shade(.84f),3.f);quad(A,a,C,c,shade(.9f),3.f);quad(b,B,d,D,shade(.9f),3.f);quad(c,d,C,D,shade(1.12f),3.f);
            // Flush carriage-bolt heads, centered over the two existing metal uprights.
            if(detail&&fasteners)for(float x:{-.71f,.71f}){
                const float y=bottom+.5f*(top-bottom), r=.0155f, z=-.2737f;
                const V3d bolt{.239f,.230f,.197f};
                for(int k=0;k<6;++k){
                    const auto edge=[&](int i){const float a=6.28318530718f*i/6.f,v=y+std::sin(a)*r;return V3d{x+std::cos(a)*r,v,z};};
                    tri({x,y,z},edge(k),edge(k+1),bolt);
                }
            }
        }
        if(detail&&gripCaps)for(float x:{-.71f,.71f}){
            // Shallow hardwood cap above the existing metal armrest.
            const float l=x-.033f,r=x+.033f,y=.633f,h=.656f,b=-.243f,f=.234f;
            const V3d a{l,y,b},c{r,y,b},d{r,y,f},e{l,y,f};
            const V3d A{l+.006f,h,b+.014f},C{r-.006f,h,b+.014f},D{r-.006f,h,f-.014f},E{l+.006f,h,f-.014f};
            quad(A,E,C,D,shade(.89f),3.f);quad(c,a,C,A,shade(.68f),3.f);
            quad(e,d,E,D,shade(.68f),3.f);quad(a,e,A,E,shade(.76f),3.f);quad(d,c,D,C,shade(.76f),3.f);
        }
    }else if(p.kind==Kind::paper){
        const V3d grey{.225f,.25f,.244f},paper{.68f,.64f,.51f},black{.065f,.079f,.08f};
        box({-.215f,0,-.195f},{.215f,.046f,.196f},shade(.71f));
        box({-.244f,.044f,-.22f},{.244f,.911f,.205f},shade(.94f));
        box({-.251f,.878f,-.227f},{.251f,.936f,.222f},shade(1.16f));
        box({-.201f,.458f,.202f},{.201f,.84f,.223f},shade(1.22f));
        box({-.156f,.627f,.223f},{.156f,.793f,.226f},black);
        if(detail){
            box({-.139f,.645f,.226f},{.139f,.778f,.229f},paper,3.f);
            if(readable){
                // A printed HARBOR masthead reads left to right from the pedestrian side.
                constexpr std::array<std::array<int,5>,6> glyphs{{
                    {{5,5,7,5,5}}, {{2,5,7,5,5}}, {{6,5,6,5,5}},
                    {{6,5,6,5,6}}, {{7,5,5,5,7}}, {{6,5,6,5,5}}
                }};
                for(size_t g=0;g<glyphs.size();++g)for(int row=0;row<5;++row)for(int col=0;col<3;++col){
                    if(!(glyphs[g][row]&(4>>col)))continue;
                    const float x=-.1196f+float(g*4+col)*.0104f,y=.765f-row*.0112f;
                    quad({x,y,.2296f},{x+.0104f,y,.2296f},{x,y+.0112f,.2296f},{x+.0104f,y+.0112f,.2296f},black,3.f);
                }
            }else{
                // Small printed masthead, with columns implied by horizontal rules.
                const char* font[5]={"1100110011101110111","1010101010001000100","1100110011001110111","1000101010000010001","1000101011101110111"};
                for(int row=0;row<5;row++)for(int j=0;j<19;j++)if(font[row][j]=='1'){
                    const float x=-.112f+j*.0118f,y=.758f-row*.010f;
                    quad({x,y,.2296f},{x+.010f,y,.2296f},{x,y+.008f,.2296f},{x+.010f,y+.008f,.2296f},black,3.f);
                }
            }
            for(int i=0;i<3;i++){
                const float y=.655f+i*.009f;
                quad({-.103f,y,.2296f},{.097f,y,.2296f},{-.103f,y+.0025f,.2296f},{.097f,y+.0025f,.2296f},grey,3.f);
            }
            box({.10f,.538f,.224f},{.162f,.557f,.238f},grey);
            box({-.156f,.516f,.223f},{-.111f,.567f,.231f},grey);
            if(paperBezel){
                // Raised weather seal around the glass, separate from the printed sheet.
                const V3d rim{.254f,.277f,.269f}, screw{.389f,.402f,.372f};
                box({-.171f,.617f,.222f},{.171f,.628f,.235f},rim);
                box({-.171f,.793f,.222f},{.171f,.806f,.238f},rim);
                for(float sign:{-1.f,1.f}){
                    const float x=sign*.165f;
                    box({x-.006f,.628f,.222f},{x+.006f,.793f,.235f},rim);
                    for(float y:{.623f,.799f})box({x-.0035f,y-.0035f,.233f},{x+.0035f,y+.0035f,.239f},screw);
                }
            }
            if(coinPlate){
                // A punched brass plate frames the original latch and coin hardware.
                const V3d brass{.49f,.377f,.233f},stencil{.102f,.083f,.056f};
                box({-.180f,.493f,.2225f},{.180f,.601f,.226f},brass);
                box({.111f,.546f,.237f},{.152f,.550f,.239f},black);
                box({-.147f,.533f,.230f},{-.120f,.552f,.232f},black);
                constexpr std::array<std::array<int,5>,3> price{{{{7,4,7,1,7}},{{7,5,5,5,7}},{{2,7,6,7,2}}}};
                for(size_t g=0;g<price.size();++g)for(int row=0;row<5;++row)for(int col=0;col<3;++col){
                    if(!(price[g][row]&(4>>col)))continue;
                    const float x=-.052f+float(g*4+col)*.010f,y=.565f-row*.010f,z=.2268f;
                    quad({x,y,z},{x+.010f,y,z},{x,y+.010f,z},{x+.010f,y+.010f,z},stencil);
                }
            }
        }else box({-.139f,.651f,.226f},{.139f,.77f,.229f},paper,3.f);
    }else{
        const int sides=detail?10:6;
        constexpr float tau=6.28318530718f;
        const auto ring=[&](float y,float r,int i){const float a=float(i)*tau/sides;return V3d{r*std::cos(a),y,r*std::sin(a)};};
        const auto sleeve=[&](float y,float t,float r,float R,V3d col){
            for(int j=0;j<sides;j++)quad(ring(y,r,j+1),ring(y,r,j),ring(t,R,j+1),ring(t,R,j),col);
        };
        sleeve(0,.055f,.147f,.147f,shade(.84f));sleeve(.055f,.11f,.147f,.104f,shade(.87f));sleeve(.11f,.514f,.104f,.112f,shade(1));
        sleeve(.484f,.526f,.128f,.128f,shade(.88f));sleeve(.514f,.599f,.123f,.095f,shade(1.10f));sleeve(.599f,.643f,.095f,.029f,shade(1.15f));
        for(int j=0;j<sides;j++)tri(ring(.643f,.029f,j+1),ring(.643f,.029f,j),{0,.652f,0},shade(.77f));
        for(int nozzle=0;nozzle<3;nozzle++){
            const bool lateral=nozzle!=0;const float dir=nozzle==2?-1.f:1.f;
            const int cap=detail?8:5;
            const auto capring=[&](int j,float x,float rad){
                const float a=j*tau/cap;
                const V3d l{std::cos(a)*rad,.374f+std::sin(a)*rad,x};
                return lateral?V3d{dir*l.z,l.y,-dir*l.x}:l;
            };
            for(int j=0;j<cap;j++){
                const auto a=capring(j,.093f,.071f),b=capring(j+1,.093f,.071f),c=capring(j,.194f,.065f),d=capring(j+1,.194f,.065f);
                quad(a,b,c,d,shade(.92f));tri(c,d,capring(0,.205f,0),shade(1.14f));
            }
        }
        if(detail)box({-.024f,.639f,-.024f},{.024f,.672f,.024f},shade(.80f));
        if(detail&&hydrantLugs)for(int nozzle=0;nozzle<3;nozzle++){
            const float side=nozzle==2?-1.f:1.f;
            const auto at=[&](float axial,float u,float v){return nozzle?V3d{side*axial,.374f+v,-side*u}:V3d{u,.374f+v,axial};};
            const auto edge=[&](int i,float axial,float radius){
                const float angle=(i+.5f)*tau/6.f;
                return at(axial,radius*std::cos(angle),radius*std::sin(angle));
            };
            for(int i=0;i<6;++i){
                quad(edge(i,.197f,.033f),edge(i+1,.197f,.033f),edge(i,.218f,.026f),edge(i+1,.218f,.026f),shade(.72f));
                tri(edge(i,.218f,.026f),edge(i+1,.218f,.026f),at(.218f,0,0),{.35f,.22f,.17f});
            }
        }
    }
    return out;
}
}
