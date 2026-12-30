#pragma once

// Player-only paint and sheet metal. None of this geometry participates in collision.
namespace VehicleDamage {
constexpr float threshold=5.8f;
struct Mark {
    int level=0;
    float u=0.f,y=0.f;
    bool operator==(const Mark& b)const{return level==b.level&&u==b.u&&y==b.y;}
};
struct State {
    std::array<Mark,8> marks{};
    int last=-1;
    bool any()const{return last>=0;}
    void restore(){*this={};}
    void strike(V3d normal,V3d contact,float force,bool curb){
        if(force<threshold)return;
        const int level=force>=13.2f?3:force>=8.7f?2:1;
        const bool side=curb||std::abs(normal.x)>std::abs(normal.z)*1.20f;
        const bool pos=side?(std::abs(normal.x)>.22f?normal.x>0.f:contact.x>0.f):normal.z>0.f;
        const float point=side?contact.z:contact.x;
        const int index=(side?4:0)+(pos?2:0)+(point>=0.f?1:0);
        // Keep the old scrape after a weaker repeat, but allow a much harder hit to deepen it.
        auto& mark=marks[size_t(index)];
        if(mark.level>=level)return;
        mark={level,side?std::clamp(point,-1.86f,1.86f):std::clamp(point,-.71f,.71f),side?(curb?.705f:.667f):.468f};
        last=index;
    }
};
inline V3d axis(int i){const float s=i%4>=2?1.f:-1.f;return i>=4?V3d{s,0,0}:V3d{0,0,s};}
inline float u(const LitVertex& v,int i){return i>=4?v.z:v.x;}
inline float face(const LitVertex& v,int i){return i>=4?v.x*axis(i).x:v.z*axis(i).z;}
inline float range(int i,int n){return (i>=4?.37f:.34f)+.07f*n;}
inline float height(int i,int n){return (i>=4?.16f:.086f)+.018f*n;}
inline float shell(const LitVertex& v,int i){return clamp((face(v,i)-(i>=4?.69f:1.87f))/(i>=4?.15f:.27f),0.f,1.f);}
inline float bowl(float dx,float dy){const float t=std::max(0.f,1.f-dx*dx-dy*dy);return t*t;}
inline float cut(const LitVertex& v,int i,const Mark& m,float du=0.f,float dy=0.f){
    return bowl((u(v,i)+du-m.u)/range(i,m.level),(v.y+dy-m.y)/height(i,m.level));
}
// Shore bodies fold along uneven creases, and their nose and tail take a taller hit.
inline float crease(const LitVertex& v,int i,const Mark& m,float du=0.f,float dy=0.f){
    const float a=u(v,i)+du-m.u,b=v.y+dy-m.y,tall=i>=4?1.15f:1.9f;
    // Two broad creases run across the hollow; anything finer read as speckle from the chase camera.
    const float fold=std::abs(std::sin(a*7.5f+b*11.f+.6f)),kink=std::sin(a*5.f-b*13.f);
    const float f=bowl(a/(range(i,m.level)*(1.f+.18f*kink)),b/(height(i,m.level)*tall));
    return f*(.70f+.34f*fold+.08f*kink);
}
// A nose or tail hit on a shore car folds the whole end: the struck corner drives in and sags, and the
// sheet just behind it rises in a ridge. A pure function of position, so shared corners stay joined.
inline void buckle(LitVertex& v,const LitVertex& source,int i,const Mark& m){
    const float s=axis(i).z,z=s*source.z,t=clamp((z-1.84f)/.36f,0.f,1.f);
    const float side=m.u<0.f?-1.f:1.f,corner=clamp(.55f+source.x*side/1.1f,0.f,1.f),power=m.level/3.f;
    v.z-=s*.36f*power*t*t*(.25f+.75f*corner);
    v.y-=.11f*power*t*corner*corner*clamp((1.15f-source.y)/.55f,0.f,1.f);
    const float ridge=std::max(0.f,1.f-std::abs(z-2.02f)/.22f)*clamp((source.y-.55f)/.30f,0.f,1.f)*clamp((1.30f-source.y)/.20f,0.f,1.f);
    if(ridge>0.f){
        v.y+=.065f*power*ridge*corner;
        const float shade=1.f-.30f*power*ridge*corner*(source.z*s>2.02f?1.f:.35f);
        v.r*=shade;v.g*=shade;v.b*=shade;
        v.nz+=(z>2.02f?s:-s)*.45f*power*corner*std::max(0.f,source.ny);
    }
}
inline LitVertex dent(LitVertex v,const std::array<Mark,8>& marks,bool crumple=false){
    const auto source=v;
    if(source.u==6.f)return v; // inner layer: stays exactly as built
    if(source.kind>=14.f){ // Lamps ride the folded end of a shore car, keeping their own colour and aim.
        if(crumple)for(int i=0;i<4;++i)if(marks[i].level){LitVertex moved=v;buckle(moved,source,i,marks[i]);v.y=moved.y;v.z=moved.z;}
        return v;
    }
    for(int i=0;i<8;++i){const auto& m=marks[i];if(!m.level)continue;const auto a=axis(i);
        const float guard=i>=4?1.f:clamp(((crumple?.70f:.575f)-source.y)/.052f,0.f,1.f);
        const auto shape=crumple?crease:cut;
        const float mask=shell(source,i)*guard,f=shape(source,i,m,0.f,0.f);if(mask<=0.f||f<=0.f)continue;
        const float depth=(m.level==1?.043f:m.level==2?.098f:.166f)*mask;
        v.x-=a.x*depth*f;v.z-=a.z*depth*f;
        const float tilt=crumple?.55f*depth:depth;
        const float du=tilt*(shape(source,i,m,.002f,0.f)-shape(source,i,m,-.002f,0.f))/.004f;
        const float dy=tilt*(shape(source,i,m,0,.002f)-shape(source,i,m,0,-.002f))/.004f;
        const float facing=std::max(0.f,source.nx*a.x+source.nz*a.z);
        if(i>=4)v.nz+=du*facing;else v.nx+=du*facing;
        v.ny+=dy*facing;
        const float bruise=1.f-(.12f+.07f*m.level)*std::min(1.f,f*(crumple?1.5f:1.f))*facing;
        v.r*=bruise;v.g*=bruise;v.b*=bruise;
    }
    if(crumple)for(int i=0;i<4;++i)if(marks[i].level)buckle(v,source,i,marks[i]);
    return v;
}
struct P {float u,y;};
inline LitVertex mix(const LitVertex& a,const LitVertex& b,float t){
    auto m=[&](float x,float y){return x+(y-x)*t;};
    return {m(a.x,b.x),m(a.y,b.y),m(a.z,b.z),m(a.u,b.u),m(a.v,b.v),m(a.r,b.r),m(a.g,b.g),m(a.b,b.b),m(a.nx,b.nx),m(a.ny,b.ny),m(a.nz,b.nz),a.kind};
}
inline void ribbon(const LitVertex* tri,int i,P a,P b,float half,float pigment,std::vector<LitVertex>& out){
    const float dx=b.u-a.u,dy=b.y-a.y,len=std::hypot(dx,dy);if(len<.001f)return;
    const float nx=-dy*half/len,ny=dx*half/len;
    const std::array<P,4> box{{{a.u-nx,a.y-ny},{b.u-nx,b.y-ny},{b.u+nx,b.y+ny},{a.u+nx,a.y+ny}}};
    const float lo=std::min({u(tri[0],i),u(tri[1],i),u(tri[2],i)}),hi=std::max({u(tri[0],i),u(tri[1],i),u(tri[2],i)});
    if(hi<std::min(a.u,b.u)-half||lo>std::max(a.u,b.u)+half||std::max({tri[0].y,tri[1].y,tri[2].y})<std::min(a.y,b.y)-half||std::min({tri[0].y,tri[1].y,tri[2].y})>std::max(a.y,b.y)+half)return;
    // Clip each scuff to the actual dented triangle. No floating decals or extra pass.
    std::array<LitVertex,8> p{},q{};std::copy(tri,tri+3,p.begin());size_t count=3;
    for(int k=0;k<4&&count>=3;++k){const auto A=box[k],B=box[(k+1)%4];size_t n=0;
        auto inside=[&](const LitVertex& v){return (B.u-A.u)*(v.y-A.y)-(B.y-A.y)*(u(v,i)-A.u);};
        for(size_t j=0;j<count;++j){const auto x=p[j],y=p[(j+1)%count];const float s=inside(x),t=inside(y);
            if(s>=0.f)q[n++]=x;
            if((s>=0.f)!=(t>=0.f))q[n++]=mix(x,y,s/(s-t));
        }
        p=q;count=n;
    }
    const auto normal=axis(i);
    for(size_t k=0;k<count;++k){auto& v=p[k];v.x+=normal.x*.0015f;v.z+=normal.z*.0015f;
        v.r=pigment*1.04f;v.g=pigment*.99f;v.b=pigment*.88f;
    }
    for(size_t j=1;j+1<count;++j)out.insert(out.end(),{p[0],p[j],p[j+1]});
}
inline std::vector<LitVertex> mesh(const std::vector<LitVertex>& source,const std::array<Mark,8>& marks,bool crumple=false){
    std::vector<LitVertex> out;out.reserve(source.size()+2048);
    auto clipScratch=[&](const std::array<LitVertex,3>& tri,const LitVertex& v){
        for(int i=0;i<8;++i){const auto& m=marks[i];if(!m.level||shell(v,i)<.85f)continue;
            const auto a=axis(i);if(v.nx*a.x+v.nz*a.z<.51f)continue;
            const float d=i>=4?1.f:(i%2?-1.f:1.f),span=.19f+.049f*m.level;
            ribbon(tri.data(),i,{m.u-d*span,m.y+.003f},{m.u+d*span*.90f,m.y-.035f},.012f+.002f*m.level,.11f,out);
            ribbon(tri.data(),i,{m.u-d*span*.71f,m.y+.016f},{m.u+d*span*.66f,m.y-.014f},.0048f,.67f,out);
            if(m.level>=2){
                ribbon(tri.data(),i,{m.u-d*span*.77f,m.y-.035f},{m.u+d*span*.36f,m.y-.060f},.007f,.205f,out);
                ribbon(tri.data(),i,{m.u+d*span*.24f,m.y+.041f},{m.u+d*span*.99f,m.y+.027f},.005f,.54f,out);
            }
            if(m.level==3)ribbon(tri.data(),i,{m.u-d*span*.92f,m.y+.057f},{m.u+d*span*.35f,m.y+.070f},.008f,.21f,out);
        }
    };
    auto emit=[&](LitVertex a,LitVertex b,LitVertex c,const LitVertex& face){
        const std::array<LitVertex,3> tri{dent(a,marks,crumple),dent(b,marks,crumple),dent(c,marks,crumple)};
        out.insert(out.end(),tri.begin(),tri.end());
        if(face.kind==4.f)clipScratch(tri,face);
    };
    for(size_t j=0;j<source.size();j+=3){
        const auto& a=source[j];const auto& b=source[j+1];const auto& c=source[j+2];
        bool subdivide=false;
        if(a.kind==4.f||a.kind==7.f)for(int i=0;i<8&&!subdivide;++i){const auto& m=marks[i];if(!m.level)continue;
            const auto ru=range(i,m.level)*(crumple?1.22f:1.f)+.008f,ry=height(i,m.level)*(crumple?1.9f:1.f)+.008f;
            subdivide=std::min({u(a,i),u(b,i),u(c,i)})<m.u+ru&&std::max({u(a,i),u(b,i),u(c,i)})>m.u-ru&&
                std::min({a.y,b.y,c.y})<m.y+ry&&std::max({a.y,b.y,c.y})>m.y-ry&&std::max({shell(a,i),shell(b,i),shell(c,i)})>0.f;
        }
        if(!subdivide){emit(a,b,c,a);continue;}
        const auto halves=[&](LitVertex x,LitVertex y,LitVertex z){
            const auto m=mix(x,y,.5f),n=mix(y,z,.5f),o=mix(z,x,.5f);
            emit(x,m,o,a);emit(m,y,n,a);emit(o,n,z,a);emit(m,n,o,a);
        };
        const auto ab=mix(a,b,.5f),bc=mix(b,c,.5f),ca=mix(c,a,.5f);
        halves(a,ab,ca);halves(ab,b,bc);halves(ca,bc,c);halves(ab,bc,ca);
    }
    return out;
}
struct Cache {
    LitModel replacement{std::vector<LitVertex>{}};
    std::array<Mark,8> seen{};const void* from=nullptr;
    bool valid=false,crumple=false;
    const LitBatch* get(const std::vector<LitVertex>& originals,const State& s,size_t part){
        auto local=s.marks;
        if(part){ // End caps and the opposite side cannot affect this door.
            for(int i=0;i<8;++i)if(i<4||(part==1)!=(i<6)||std::abs(local[i].u)>.82f+range(i,local[i].level))local[i]={};
        }
        if(std::none_of(local.begin(),local.end(),[](const auto& m){return m.level!=0;}))return nullptr;
        if(!valid||!(seen==local)||from!=&originals){
            from=&originals;
            seen=local;valid=true;
            auto vertices=mesh(originals,seen,crumple);
            // A new upload every time: the cull boxes and shadow copy belong to one exact set of triangles.
            // Reusing them for a longer mesh left its tail, often the whole nose, undrawn.
            for(auto& b:replacement.batches){glDeleteBuffers(1,&b.vbo);glDeleteVertexArrays(1,&b.vao);
                if(b.proxyVao){glDeleteBuffers(1,&b.proxyVbo);glDeleteVertexArrays(1,&b.proxyVao);}}
            replacement.batches.assign(1,LitModel::upload(0,vertices));
        }
        return &replacement.batches.front();
    }
};
}
