#pragma once

namespace AlleyClutter {
enum class Kind {dumpster,crate,cardboard};
struct Site {Kind kind; float x,z,floor; int turn; V3d color;};
// Y is the top of the baked paving at each site, not the default movement-plane height.
inline constexpr std::array<Site,6> sites{{
    {Kind::dumpster,4.94f,36.29f,.088f,1,{.218f,.315f,.262f}},
    {Kind::cardboard,5.95f,35.60f,.088f,0,{.52f,.397f,.263f}},
    {Kind::dumpster,8.55f,-89.54f,.009f,1,{.244f,.292f,.303f}},
    {Kind::crate,23.44f,-76.64f,.088f,0,{.43f,.323f,.213f}},
    {Kind::cardboard,28.49f,-76.35f,.004f,0,{.48f,.371f,.263f}},
    {Kind::crate,30.23f,-76.35f,.004f,0,{.414f,.307f,.206f}},
}};
struct Size {float x,z,y;};
constexpr Size size(Kind k){
    switch(k){case Kind::dumpster:return {.98f,.54f,1.28f};case Kind::crate:return {.435f,.342f,1.056f};default:return {.426f,.35f,.825f};}
}
constexpr V3d at(const Site& s,V3d p){return s.turn?V3d{s.x+p.z,s.floor-.004f+p.y,s.z-p.x}:V3d{s.x+p.x,s.floor-.004f+p.y,s.z+p.z};}
constexpr Box collision(const Site& s){auto d=size(s.kind);if(s.turn){const float x=d.x;d.x=d.z;d.z=x;}
    return {{s.x-d.x,s.floor-.02f,s.z-d.z},{s.x+d.x,s.floor+d.y,s.z+d.z}};
}
inline SidewalkProps::LOD lod(const Site& p,const rw::Matrix& m,const rw::V2d& view,float far){
    const auto d=size(p.kind);
    const float r=std::sqrt(d.x*d.x+d.z*d.z+d.y*d.y*.25f)+.025f;
    const auto rel=rw::sub(V3d{p.x,p.floor+d.y*.5f,p.z},m.pos);
    const float depth=rw::dot(rel,m.at),x=rw::dot(rel,m.right),y=rw::dot(rel,m.up);
    using L=SidewalkProps::LOD;
    if(depth< -r||depth>far+r||std::abs(x)>depth*view.x+r*std::hypot(1.f,view.x)||std::abs(y)>depth*view.y+r*std::hypot(1.f,view.y))return L::outside;
    const float dx=p.x-m.pos.x,dz=p.z-m.pos.z;
    return dx*dx+dz*dz<SidewalkProps::detailDistance*SidewalkProps::detailDistance?L::detail:L::silhouette;
}
inline std::vector<LitVertex> mesh(const Site& s,bool near,bool refuseStencil=true,bool lidGrips=false,bool crateStraps=false,bool cartonLabels=false,bool casterForks=false,bool braceNails=false){
    std::vector<LitVertex> v;v.reserve(1350);
    auto tri=[&](V3d a,V3d b,V3d c,V3d color,float mat){
        a=at(s,a);b=at(s,b);c=at(s,c);const auto n=rw::normalize(rw::cross(rw::sub(b,a),rw::sub(c,a)));
        for(const auto p:{a,b,c})v.push_back({p.x,p.y,p.z,0,0,color.x,color.y,color.z,n.x,n.y,n.z,mat});
    };
    auto quad=[&](V3d a,V3d b,V3d c,V3d d,V3d col,float mat){tri(a,b,c,col,mat);tri(c,b,d,col,mat);};
    auto hull=[&](V3d lo,V3d hi,float xt,float back,float front,V3d col,float mat=2.f){
        const V3d a{lo.x,lo.y,lo.z},b{hi.x,lo.y,lo.z},c{lo.x,lo.y,hi.z},d{hi.x,lo.y,hi.z};
        const V3d e{lo.x-xt,hi.y,back},f{hi.x+xt,hi.y,back},g{lo.x-xt,hi.y,front},h{hi.x+xt,hi.y,front};
        quad(b,a,f,e,rw::scale(col,.88f),mat);quad(c,d,g,h,col,mat);quad(a,c,e,g,rw::scale(col,.93f),mat);
        quad(d,b,h,f,rw::scale(col,.95f),mat);quad(e,g,f,h,rw::scale(col,1.12f),mat);quad(a,b,c,d,rw::scale(col,.77f),mat);
    };
    auto box=[&](V3d a,V3d b,V3d col,float mat=2.f){hull(a,b,0.f,a.z,b.z,col,mat);};
    auto shade=[&](float k){return rw::scale(s.color,k);};
    const V3d tar{.096f,.106f,.104f},metal{.24f,.27f,.256f},grit{.40f,.284f,.185f};
    if(s.kind==Kind::dumpster){
        hull({-.83f,.145f,-.43f},{.83f,1.03f,.40f},.10f,-.48f,.49f,shade(.91f));
        box({-.96f,.992f,-.51f},{.96f,1.075f,.516f},shade(1.24f));
        for(float x:{-.47f,.47f}){
            const float l=x-.44f,r=x+.44f;const auto lid=rw::scale(tar,1.2f);
            const V3d a{l,1.092f,-.471f},b{r,1.092f,-.471f},c{l,1.075f,.48f},d{r,1.075f,.48f};
            const V3d A{l,1.228f,-.471f},B{r,1.228f,-.471f},C{l,1.115f,.48f},D{r,1.115f,.48f};
            quad(A,C,B,D,lid,2);quad(a,b,A,B,tar,2);quad(c,C,d,D,tar,2);quad(a,A,c,C,tar,2);quad(b,d,B,D,tar,2);
            if(near)for(float rib:{-.28f,-.14f,0.f,.14f,.28f}){
                const float u=x+rib;quad({u,1.232f,-.452f},{u,1.123f,.459f},{u+.032f,1.232f,-.452f},{u+.032f,1.123f,.459f},rw::scale(lid,1.37f),2);
            }
        }
        for(float x:{-.65f,.65f})for(float z:{-.29f,.29f}){
            const int n=near?8:4;
            auto rim=[&](int i,float t){const float a=6.2831853f*i/n;return V3d{x+std::cos(a)*.100f,.1f+std::sin(a)*.100f,z+t};};
            for(int i=0;i<n;i++){
                quad(rim(i,.035f),rim(i+1,.035f),rim(i,-.035f),rim(i+1,-.035f),tar,2);
                if(near){tri(rim(i,.035f),{x,.10f,z+.035f},rim(i+1,.035f),metal,2);tri(rim(i+1,-.035f),{x,.10f,z-.035f},rim(i,-.035f),metal,2);}
            }
        }
        for(float side:{-1.f,1.f}){
            const float t=side*.943f;box({t-.035f,.57f,-.35f},{t+.035f,.708f,.33f},shade(.66f));
        }
        if(near){
            for(float x:{-.74f,-.50f,.48f,.72f})box({x,.751f,.402f},{x+.033f,.986f,.484f},shade(1.15f));
            if(refuseStencil){
                // Sit just above the tapered front, not partway inside it.
                const auto face=[](float y){return .40f+(y-.145f)*(.49f-.40f)/(1.03f-.145f);};
                const auto mark=[&](float l,float r,float b,float t,float gap,V3d color){
                    quad({l,b,face(b)+gap},{r,b,face(b)+gap},{l,t,face(t)+gap},{r,t,face(t)+gap},color,3.f);
                };
                mark(-.34f,.17f,.775f,.941f,.0014f,{.66f,.625f,.466f});
                constexpr std::array<std::array<int,5>,6> glyphs{{
                    {{6,5,6,5,5}},{{7,4,6,4,7}},{{7,4,6,4,4}},
                    {{5,5,5,5,7}},{{7,4,7,1,7}},{{7,4,6,4,7}}
                }};
                for(size_t i=0;i<glyphs.size();++i)for(int row=0;row<5;++row)for(int col=0;col<3;++col){
                    if(!(glyphs[i][row]&(4>>col)))continue;
                    const float x=-.292f+float(i*4+col)*.018f,y=.903f-row*.018f;
                    mark(x,x+.018f,y,y+.018f,.0024f,tar);
                }
                mark(-.292f,.122f,.798f,.805f,.0024f,tar);
            }else{
                quad({-.30f,.81f,.457f},{.13f,.81f,.457f},{-.30f,.939f,.484f},{.13f,.939f,.484f},{.57f,.547f,.392f},3);
                for(float y:{.839f,.871f,.902f})quad({-.267f,y,.460f+(y-.81f)*.21f},{.10f,y,.460f+(y-.81f)*.21f},{-.267f,y+.008f,.4617f+(y-.81f)*.21f},{.10f,y+.008f,.4617f+(y-.81f)*.21f},tar,3);
            }
            for(float x:{-.80f,-.35f,.54f})quad({x,.244f,.414f},{x+.19f,.244f,.414f},{x+.04f,.352f,.426f},{x+.15f,.352f,.426f},grit,3);
        }
        if(near&&lidGrips)for(float x:{-.47f,.47f}){
            // Low folded-steel pulls set into the tapered lid, one per flap.
            const V3d pull{.278f,.287f,.266f};
            for(float end:{-.116f,.116f})box({x+end-.020f,1.117f,.367f},{x+end+.020f,1.162f,.408f},pull);
            box({x-.137f,1.157f,.367f},{x+.137f,1.185f,.408f},pull);
        }
        if(near&&casterForks){
            const V3d galvanized{.355f,.370f,.348f},axle{.490f,.480f,.423f};
            for(float x:{-.65f,.65f})for(float z:{-.29f,.29f}){
                // Fixed saddle at the underside and two narrow cheeks around the existing wheel axle.
                box({x-.084f,.131f,z-.065f},{x+.084f,.157f,z+.065f},galvanized);
                for(float side:{-1.f,1.f}){
                    const float u=z+.045f*side;
                    box({x-.029f,.081f,u-.010f},{x+.029f,.150f,u+.010f},galvanized);
                    const float front=u+side*.0115f;
                    auto edge=[&](int i){const float a=6.2831853f*i/6.f;return V3d{x+.0135f*std::cos(a),.100f+side*.0135f*std::sin(a),front};};
                    for(int i=0;i<6;++i)tri({x,.100f,front},edge(i),edge(i+1),axle,2.f);
                }
            }
        }
    }else{
        const bool wooden=s.kind==Kind::crate;
        auto carton=[&](float x,float y,float z,float w,float h,float d,float tint){
            const auto color=shade(tint);box({x-w,y,z-d},{x+w,y+h,z+d},color,3);
            const float top=y+h,front=z+d;
            quad({x-.032f,top+.002f,z-d},{x-.032f,top+.002f,z+d},{x+.032f,top+.002f,z-d},{x+.032f,top+.002f,z+d},shade(1.26f),3);
            if(!near)return;
            quad({x-w*.65f,y+h*.54f,front+.002f},{x-w*.22f,y+h*.54f,front+.002f},{x-w*.65f,y+h*.78f,front+.002f},{x-w*.22f,y+h*.78f,front+.002f},{.63f,.602f,.484f},3);
            quad({x-.032f,top-.115f,front+.002f},{x+.032f,top-.115f,front+.002f},{x-.032f,top,front+.002f},{x+.032f,top,front+.002f},shade(1.26f),3);
        };
        if(!wooden){
            carton(-.18f,0,-.018f,.231f,.385f,.305f,1.f);carton(.233f,0,.053f,.178f,.276f,.222f,.91f);
            carton(-.139f,.385f,-.043f,.194f,.366f,.208f,1.08f);
            if(near&&cartonLabels){
                // Keep the ink on the existing paper panel, offset only to prevent z-fighting.
                const auto label=[&](float x,float y,float z,float w,float h,float d){
                    const float l=x-w*.65f,b=y+h*.54f,f=z+d+.0034f;
                    const auto mark=[&](float u,float v,float a,float k){
                        const float q=l+w*.43f*u,r=b+h*.24f*v,t=l+w*.43f*(u+a),s=b+h*.24f*(v+k);
                        quad({q,r,f},{t,r,f},{q,s,f},{t,s,f},{.312f,.298f,.257f},3.f);
                    };
                    mark(.12f,.74f,.75f,.085f);mark(.12f,.58f,.49f,.074f);mark(.12f,.43f,.62f,.064f);
                    constexpr std::array<float,7> bars{.04f,.075f,.04f,.05f,.075f,.04f,.067f};
                    float u=.12f;for(float a:bars){mark(u,.16f,a,.147f);u+=a+.043f;}
                };
                label(-.18f,0,-.018f,.231f,.385f,.305f);label(.233f,0,.053f,.178f,.276f,.222f);
                label(-.139f,.385f,-.043f,.194f,.366f,.208f);
            }
        }else{
            auto crate=[&](float x,float y,float z,float w,float h,float d,float tint){
                box({x-w,y,z-d},{x+w,y+h,z+d},shade(tint*.87f),3);
                for(float a:{x-w+.046f,x+w-.046f}){
                    box({a-.034f,y,z-d-.013f},{a+.034f,y+h,z+d+.013f},shade(tint*1.06f),3);
                }
                for(float a:{y+.043f,y+h-.041f})box({x-w-.011f,a-.025f,z-d-.016f},{x+w+.011f,a+.025f,z+d+.016f},shade(tint*1.19f),3);
                if(near){
                    for(int j=1;j<=4;j++){
                        const float t=y+j*h/5.f, f=z+d+.001f;
                        quad({x-w+.08f,t,f},{x+w-.08f,t,f},{x-w+.08f,t+.008f,f},{x+w-.08f,t+.008f,f},shade(tint*.53f),3);
                    }
                    quad({x-w+.07f,y+.069f,z+d+.017f},{x+w-.07f,y+h-.077f,z+d+.017f},{x-w+.10f,y+.043f,z+d+.017f},{x+w-.04f,y+h-.103f,z+d+.017f},shade(tint*1.11f),3);
                }
            };
            crate(0,0,0,.416f,.533f,.313f,1.f);crate(.031f,.533f,-.035f,.308f,.466f,.244f,1.04f);
            if(near&&crateStraps){
                auto binding=[&](float x,float y,float z,float w,float h,float d){
                    for(float side:{-1.f,1.f}){
                        // Dull steel binding follows the top and the face of the timber frame.
                        const float u=x+side*(w-.052f), l=u-.014f, r=u+.014f;
                        const float front=z+d+.019f, top=y+h+.002f;
                        const V3d steel{.234f,.222f,.188f}, edge=rw::scale(steel,1.27f);
                        quad({l,y+.014f,front},{r,y+.014f,front},{l,top,front},{r,top,front},steel,3);
                        quad({l,top,z-d-.013f},{l,top,front},{r,top,z-d-.013f},{r,top,front},edge,3);
                        for(float yy:{y+.045f,y+h-.045f})
                            quad({u-.006f,yy-.005f,front+.002f},{u+.006f,yy-.005f,front+.002f},
                                 {u-.006f,yy+.005f,front+.002f},{u+.006f,yy+.005f,front+.002f},edge,3);
                    }
                };
                binding(0,0,0,.416f,.533f,.313f);binding(.031f,.533f,-.035f,.308f,.466f,.244f);
            }
            if(near&&braceNails){
                const auto fasten=[&](float x,float y,float z,float w,float h,float d){
                    // Four hammered heads sit on the existing diagonal brace, not on the straps.
                    const float f=z+d+.0176f;
                    for(float t:{.074f,.120f,.880f,.926f}){
                        const float u=x-w+.085f+t*(2.f*w-.14f),v0=y+.056f+t*(h-.146f);
                        const auto edge=[&](int i){const float a=.24f+6.2831853f*i/6.f;return V3d{u+.009f*std::cos(a),v0+.0082f*std::sin(a),f};};
                        constexpr std::array<float,6> tone{.92f,1.16f,1.05f,.74f,.58f,.72f};
                        for(int i=0;i<6;++i)tri({u,v0,f+.0015f},edge(i),edge(i+1),rw::scale(V3d{.153f,.146f,.135f},tone[i]),3.f);
                    }
                };
                fasten(0,0,0,.416f,.533f,.313f);fasten(.031f,.533f,-.035f,.308f,.466f,.244f);
            }
        }
    }
    return v;
}
}
