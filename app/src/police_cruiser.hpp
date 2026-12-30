#pragma once

namespace PoliceCruiser {
// One render identity on the existing grid sedan. The light state never drives AI.
constexpr int halfCycle=32,cycle=2*halfCycle;
inline std::array<float,2> beats(int tick){
    const int phase=tick%cycle,n=phase%halfCycle;
    const float level=n<12?1.f:(n>=16&&n<25?.91f:0.f);
    return phase<halfCycle?std::array<float,2>{level,0.f}:std::array<float,2>{0.f,level};
}
inline bool barInView(const rw::Matrix& car,const rw::Matrix& eye,const rw::V2d& vw){
    const auto p=rw::sub(rw::add(car.pos,rw::V3d{0,1.55f,0}),eye.pos);
    const float depth=rw::dot(p,eye.at);
    return depth>-.45f&&rw::dot(p,p)<69.f*69.f&&std::abs(rw::dot(p,eye.right))<depth*vw.x+1.12f&&std::abs(rw::dot(p,eye.up))<depth*vw.y+.68f;
}
inline std::array<unsigned char,7> glyph(char c){
    switch(c){
        case 'P':return {30,17,17,30,16,16,16};
        case 'O':return {14,17,17,17,17,17,14};
        case 'L':return {16,16,16,16,16,16,31};
        case 'I':return {31,4,4,4,4,4,31};
        case 'C':return {14,17,16,16,16,17,14};
        case 'E':return {31,16,16,30,16,16,31};
        default:return {};
    }
}
inline void triangle(std::vector<LitVertex>& out,V3d a,V3d b,V3d c,V3d color,float kind){
    const auto n=rw::normalize(rw::cross(rw::sub(b,a),rw::sub(c,a)));
    for(const auto p:{a,b,c})out.push_back({p.x,p.y,p.z,0,0,color.x,color.y,color.z,n.x,n.y,n.z,kind});
}
inline void quad(std::vector<LitVertex>& out,V3d a,V3d b,V3d c,V3d d,V3d col,float kind){
    triangle(out,a,b,c,col,kind);triangle(out,c,b,d,col,kind);
}
inline void prism(std::vector<LitVertex>& out,float a,float b,float y0,float y1,float z0,float z1,float chamfer,V3d col,float kind){
    const float r=chamfer;
    const std::array<rw::V2d,8> path={{{a+r,z0},{b-r,z0},{b,z0+r},{b,z1-r},{b-r,z1},{a+r,z1},{a,z1-r},{a,z0+r}}};
    const V3d top{(a+b)*.5f,y1,(z0+z1)*.5f};
    for(size_t i=0;i<path.size();++i){
        const auto A=path[i],B=path[(i+1)%path.size()];
        const V3d e{A.x,y1,A.y},f{B.x,y1,B.y};
        quad(out,{A.x,y0,A.y},e,{B.x,y0,B.y},f,col,kind);
        triangle(out,top,f,e,col,kind);
    }
}
inline std::vector<LitVertex> fleetBody(const std::vector<LitVertex>& source,int panel){
    std::vector<LitVertex> out=source;
    const V3d cream{.88f,.901f,.891f},navy{.149f,.197f,.248f},ink{.078f,.125f,.20f};
    for(auto& v:out)if(v.kind==4.f){
        const V3d c=panel==0?navy:cream;
        const float base=std::clamp(v.g/.55f,.32f,1.12f);
        v.r=c.x*base;v.g=c.y*base;v.b=c.z*base;
    }
    if(panel==0){
        const V3d base{.129f,.145f,.153f},bright{.455f,.474f,.477f};
        for(const float x:{-.43f,.43f})prism(out,x-.073f,x+.073f,1.434f,1.491f,-.297f,-.106f,.025f,base,7.f);
        prism(out,-.653f,.653f,1.480f,1.518f,-.354f,-.045f,.055f,base,7.f);
        prism(out,-.642f,-.028f,1.516f,1.630f,-.335f,-.066f,.050f,{.54f,.083f,.107f},28.f);
        prism(out,.028f,.642f,1.516f,1.630f,-.335f,-.066f,.050f,{.075f,.248f,.60f},29.f);
        prism(out,-.030f,.030f,1.514f,1.629f,-.334f,-.067f,.019f,base,7.f);
        prism(out,-.642f,.642f,1.628f,1.643f,-.335f,-.068f,.050f,bright,7.f);
    }else{
        const float side=panel==1?-1.f:1.f;
        const auto skin=[&](float z,float y){
            float x=0.f;
            for(size_t j=0;j+2<source.size();j+=3){
                const auto& a=source[j];const auto& b=source[j+1];const auto& c=source[j+2];
                if(a.kind!=4.f||a.nx*side<.61f)continue;
                const float den=(b.y-c.y)*(a.z-c.z)+(c.z-b.z)*(a.y-c.y);
                if(std::abs(den)<.0000001f)continue;
                const float u=((b.y-c.y)*(z-c.z)+(c.z-b.z)*(y-c.y))/den;
                const float v=((c.y-a.y)*(z-c.z)+(a.z-c.z)*(y-c.y))/den;
                if(u>=-.0001f&&v>=-.0001f&&u+v<=1.0001f)x=std::max(x,side*(u*a.x+v*b.x+(1.f-u-v)*c.x));
            }
            return V3d{side*(x+.0048f),y,z};
        };
        auto patch=[&](float z0,float z1,float y0,float y1,V3d color){
            const auto a=skin(z0,y0),b=skin(z1,y0),c=skin(z0,y1),d=skin(z1,y1);
            if(std::min({std::abs(a.x),std::abs(b.x),std::abs(c.x),std::abs(d.x)})<.90f)return;
            quad(out,b,a,d,c,color,8.f);
        };
        constexpr char mark[]="POLICE";
        constexpr float cell=.0201f;
        for(int i=0;i<6;++i){const auto rows=glyph(mark[i]);
            for(int row=0;row<7;++row)for(int col=0;col<5;++col)if(rows[row]&(1<<(4-col))){
                const float a=.27f-side*((i*6+col)*cell-.350f),y=.807f-row*cell;
                patch(a+side*cell,a,y-cell,y,ink);
            }
        }
        const V3d blue{.193f,.345f,.516f};
        for(int n=0;n<8;++n){const float x=-.077f+float(n)*.086f;patch(side>0?x:x+.086f,side>0?x+.086f:x,.601f,.616f,blue);}
    }
    return out;
}
}
