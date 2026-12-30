#pragma once
#include <array>
#include <map>
#include <vector>
// Walking and running built by bending the standing figure at hips, knees, ankles, shoulders and elbows.
// The figure faces -z. Phase 0 is one heel strike, 0.5 the other.
namespace Gait {
struct Weight {float arm=0,fore=0,leg=0,knee=0,foot=0,side=0,upper=0,runArm=0,runLeg=0,finger=0;};
inline float smooth(float x){x=x<0?0:x>1?1:x;return x*x*(3-2*x);}
inline float bump(float phase,float at,float wide){float d=phase-at;d-=std::floor(d+.5f);d/=wide;return std::exp(-d*d);}
inline Weight weigh(float x,float y,float tall,bool skin){
    const float h=y/tall,ax=std::abs(x)/tall;Weight w;
    const float edge=h<.515f?.097f:h<.545f?.097f-(h-.515f)/.030f*.012f:.085f;
    w.arm=h>.33f?smooth((ax-edge)/.008f)*smooth((.825f-h)/.065f):0.f;
    w.fore=smooth((.645f-h)/.055f);
    w.leg=(1.f-w.arm)*smooth((.550f-h)/.090f);
    w.knee=smooth((.310f-h)/.065f);w.foot=smooth((.082f-h)/.035f);
    w.side=h<.40f?(x>0?1.f:0.f):smooth(x/tall/.085f+.5f);
    w.upper=smooth((h-.49f)/.085f);
    // Bare skin this low is a hand, thumbs included; arms always travel with the chest.
    if(skin&&h<.55f){w.arm=1.f;w.fore=1.f;w.leg=0.f;}
    w.upper=std::max(w.upper,w.arm);
    w.finger=skin&&h<.55f?smooth((.440f-h)/.030f):0.f;
    w.runArm=w.arm;w.runLeg=w.leg;
    return w;
}
// Trousers and jacket share a batch: only a piece that reaches the chest may swing with an arm.
template<class V> void keepArmsOffTrousers(const V* v,Weight* w,size_t n,float tall){
    std::map<std::array<int,3>,int> ids;std::vector<int> parent,id(n);
    const auto root=[&](int a){while(parent[a]!=a){parent[a]=parent[parent[a]];a=parent[a];}return a;};
    for(size_t i=0;i<n;++i){
        const std::array<int,3> key{int(std::lround(v[i].x*500)),int(std::lround(v[i].y*500)),int(std::lround(v[i].z*500))};
        const auto at=ids.emplace(key,int(parent.size()));if(at.second)parent.push_back(int(parent.size()));id[i]=at.first->second;
    }
    for(size_t i=0;i+2<n;i+=3)for(int k=1;k<3;++k)parent[root(id[i+k])]=root(id[i]);
    std::vector<float> top(parent.size(),0.f);
    for(size_t i=0;i<n;++i){float&t=top[root(id[i])];t=std::max(t,v[i].y);}
    for(size_t i=0;i<n;++i)if(top[root(id[i])]<.66f*tall&&w[i].arm>0){
        w[i].arm=0;w[i].fore=0;w[i].runArm=0;w[i].leg=w[i].runLeg=smooth((.550f-v[i].y/tall)/.090f);w[i].upper=smooth((v[i].y/tall-.49f)/.085f);
    }
}
// The jacket's sleeves are their own tubes below the armpit. Splitting by distance from the middle also
// caught the jacket's side panel, which the swinging arm then dragged out into a pale flap. Running uses
// the split by surface instead; walking keeps its old weights.
template<class V> void splitSleeves(const V* v,Weight* w,size_t n,float tall){
    std::map<std::array<int,3>,int> ids;std::vector<int> all,low,id(n);
    const auto root=[](std::vector<int>&p,int a){while(p[a]!=a){p[a]=p[p[a]];a=p[a];}return a;};
    for(size_t i=0;i<n;++i){
        const std::array<int,3> key{int(std::lround(v[i].x*500)),int(std::lround(v[i].y*500)),int(std::lround(v[i].z*500))};
        const auto at=ids.emplace(key,int(all.size()));if(at.second){all.push_back(int(all.size()));low.push_back(int(low.size()));}id[i]=at.first->second;
    }
    const float cut=.72f*tall;
    for(size_t i=0;i+2<n;i+=3){const bool under=v[i].y<cut&&v[i+1].y<cut&&v[i+2].y<cut;
        for(int k=1;k<3;++k){all[root(all,id[i+k])]=root(all,id[i]);if(under)low[root(low,id[i+k])]=root(low,id[i]);}}
    struct Span{float left=1e9f,right=-1e9f,top=0;};std::vector<Span> whole(all.size()),part(all.size());
    for(size_t i=0;i<n;++i){
        Span&a=whole[root(all,id[i])];a.left=std::min(a.left,v[i].x);a.right=std::max(a.right,v[i].x);a.top=std::max(a.top,v[i].y);
        Span&b=part[root(low,id[i])];b.left=std::min(b.left,v[i].x);b.right=std::max(b.right,v[i].x);
    }
    for(size_t i=0;i<n;++i){
        const Span&a=whole[root(all,id[i])];if(a.top<.66f*tall)continue;
        const float h=v[i].y/tall;
        if(std::max(a.right,-a.left)<.12f*tall){w[i].runArm=0;w[i].runLeg=smooth((.550f-h)/.090f);continue;} // lapels, collar
        const Span&b=part[root(low,id[i])];const float below=1.f-smooth((h-.66f)/.06f);
        if(below<=0)continue;
        const bool sleeve=b.left>.04f*tall||b.right<-.04f*tall;
        const float arm=sleeve?smooth((.825f-h)/.065f):0.f;
        w[i].runArm=w[i].arm+(arm-w[i].arm)*below;
        w[i].runLeg=w[i].leg+((1.f-arm)*smooth((.550f-h)/.090f)-w[i].leg)*below;
    }
}
struct Limb {float hip=0,knee=0,ankle=0,shoulder=0,elbow=0;};
// A swimming pose has its own limb angles: the arms go right round the shoulder, which the walking
// skinning (a part share of the angle for a part-weighted vertex) smears into a sheet of jacket.
struct Swim {float amount=0,prone=0,hip[2]={0,0},knee[2]={0,0},upper[2][3]={},fore[2][3]={},roll=0,breathe=0;}; // arm directions: out, headward, frontward
// The shortest turn taking direction a to direction b.
struct Arc {
    float kx=0,ky=0,kz=0,c=1;
    Arc()=default;Arc(const float*a,const float*b):kx(a[1]*b[2]-a[2]*b[1]),ky(a[2]*b[0]-a[0]*b[2]),kz(a[0]*b[1]-a[1]*b[0]),c(a[0]*b[0]+a[1]*b[1]+a[2]*b[2]){}
    void turn(float&x,float&y,float&z)const{
        const float d=(kx*x+ky*y+kz*z)/std::max(1.f+c,.02f),X=x*c+ky*z-kz*y+kx*d,Y=y*c+kz*x-kx*z+ky*d,Z=z*c+kx*y-ky*x+kz*d;x=X;y=Y;z=Z;}
};
struct Frame {Limb limb[2];float lean=0,twist=0,sway=0,flight=0,drop=0,flare[2]={0,0},roll=0,run=0,split=0;Swim swim{}; bool idle=false; float headYaw=0,headPitch=0,foreTurn[2]={0,0};}; // limb[1] is the +x side
inline constexpr float deg=3.14159265f/180.f;
// These beats begin and end in the ordinary standing pose. No root motion.
inline Frame idleBeat(int beat,float time){
    Frame f;f.idle=true;f.flare[0]=f.flare[1]=7.f*deg;
    const auto arc=[&](float start,float rise,float hold,float ease){return smooth((time-start)/rise)*(1.f-smooth((time-start-rise-hold)/ease));};
    if(beat==0){
        const float arm=arc(.02f,.55f,.79f,.57f),eye=arc(.20f,.50f,.61f,.45f);
        f.limb[0].shoulder=32.f*deg*arm;f.limb[0].elbow=103.f*deg*arm;
        f.foreTurn[0]=-24.f*deg*arm;f.flare[0]+=12.f*deg*arm;f.split=arm;
        f.headPitch=-28.f*deg*eye;f.headYaw=22.f*deg*eye;f.lean=2.f*deg*eye;
    }else if(beat==1){
        const float scan=arc(.04f,.43f,.27f,.43f)-.78f*arc(.87f,.43f,.28f,.53f);
        f.headYaw=51.f*deg*scan;f.headPitch=4.f*deg*scan;f.twist=10.f*deg*scan;
    }else{
        const float shift=arc(.02f,.57f,.69f,.74f);
        f.sway=.058f*shift;f.roll=6.f*deg*shift;f.twist=-5.f*deg*shift;
        f.limb[0].shoulder=5.f*deg*shift;f.limb[1].elbow=7.f*deg*shift;
    }
    return f;
}
// Running is posed from where the foot has to be, so the hips travel level and the drive goes forward.
inline void runLeg(float p,float hipY,float size,float&hip,float&knee,float&ankle){
    // phase, ankle z (forward is negative), ankle height, sole angle in degrees
    static constexpr float k[][4]={{0,-.30f,.113f,6},{.10f,-.10f,.113f,0},{.20f,.12f,.113f,0},{.30f,.34f,.150f,-18},{.38f,.46f,.250f,-40},
        {.52f,.44f,.520f,-55},{.66f,.08f,.480f,-25},{.80f,-.34f,.350f,0},{.91f,-.42f,.210f,8},{1,-.30f,.113f,6}};
    int i=0;while(i<8&&k[i+1][0]<=p)++i;
    const float t=(p-k[i][0])/(k[i+1][0]-k[i][0]);
    const auto at=[&](int c){
        const float a=k[i][c],b=k[i+1][c];
        if(c==2&&p<.20f)return a+(b-a)*t; // planted
        const float before=k[i>0?i-1:8][c],after=k[i<8?i+2:1][c];
        const float m0=(b-before)*.5f,m1=(after-a)*.5f,t2=t*t,t3=t2*t;
        return (2*t3-3*t2+1)*a+(t3-2*t2+t)*m0+(-2*t3+3*t2)*b+(t3-t2)*m1;
    };
    const float fore=-at(1)*size,down=std::max(.2f,hipY-std::max(.113f,at(2)));
    constexpr float thigh=.430f,shin=.399f;
    const float d=std::min(thigh+shin-.002f,std::max(.25f,std::hypot(fore,down)));
    const auto angle=[](float c){return std::acos(std::max(-1.f,std::min(1.f,c)));};
    knee=3.14159265f-angle((thigh*thigh+shin*shin-d*d)/(2*thigh*shin));
    hip=std::atan2(fore,down)+angle((thigh*thigh+d*d-shin*shin)/(2*thigh*d));
    ankle=at(3)*3.14159265f/180.f-hip+knee;
}
// run 0 = walk, 1 = run. size scales the reach, weight blends in from standing.
inline Frame frame(float phase,float run,float size,float weight){
    Frame f;const float tau=6.2831853f;f.run=run*weight;
    // A few centimetres of rise in the flight, no more.
    f.drop=-.065f+.018f*std::cos(2*tau*(phase-.43f));
    for(int s=0;s<2;++s){
        float p=phase+(s?0.f:.5f);p-=std::floor(p);const float c=std::cos(tau*p);
        const float hipW=26.f*c+1.f,kneeW=5.f+13.f*bump(p,.13f,.09f)+56.f*bump(p,.73f,.135f);
        const float footW=15.f*bump(p,0.f,.07f)-27.f*bump(p,.62f,.085f);
        const float shoulderW=-18.f*c+1.f,elbowW=17.f+15.f*std::max(0.f,-c);
        const float shoulderR=-38.f*c-12.f,elbowR=82.f+12.f*std::max(0.f,-c);
        const auto mix=[&](float a,float b){return (a+(b-a)*run)*deg*weight;};
        Limb& l=f.limb[s];l.hip=hipW*size*deg*weight;l.knee=kneeW*deg*weight;
        // The sole stays flat on the ground in mid-stride whatever the leg above it is doing.
        l.ankle=footW*deg*weight-l.hip+l.knee;
        if(run>0){
            float hip,knee,ankle;runLeg(p,.942f+f.drop,.85f+.15f*size,hip,knee,ankle);
            const float r=run*weight,w=(1-run)*weight;
            l.hip=l.hip*(weight>0?w/weight:0)+hip*r;l.knee=l.knee*(weight>0?w/weight:0)+knee*r;l.ankle=l.ankle*(weight>0?w/weight:0)+ankle*r;
        }
        l.shoulder=mix(shoulderW*size,shoulderR*size);l.elbow=mix(elbowW,elbowR);
        f.flare[s]=(7.f+4.f*c)*deg*run*weight;
    }
    f.roll=3.15f*std::sin(tau*phase)*deg*run*weight;
    f.lean=(3.5f+(16.f-3.5f)*run)*deg*weight;
    f.twist=(5.5f+8.5f*run)*std::cos(tau*phase)*deg*weight;
    f.sway=(.020f+.012f*run)*(1.f-.30f*run)*std::sin(tau*phase)*weight; // running sways 30% less; walking as before
    return f;
}
// Turns a point in the y/z plane about a joint; positive swings what hangs below it forward.
struct Turn {
    float c=1,s=0,py=0,pz=0;
    Turn()=default;Turn(float a,float y,float z):c(std::cos(a)),s(std::sin(a)),py(y),pz(z){}
    void point(float&y,float&z)const{const float dy=y-py,dz=z-pz;y=py+dy*c-dz*s;z=pz+dy*s+dz*c;}
    void dir(float&y,float&z)const{const float dy=y,dz=z;y=dy*c-dz*s;z=dy*s+dz*c;}
};
// The swimming figure: every part turns whole about its joint and the skin blends between positions.
template<class V> void swimPose(const V& r,const Weight& w,V& o,const Swim& p,float tall){
    o=r;const float h=r.y/tall,ax=std::abs(r.x)/tall;
    const float leg=w.runArm>0?0.f:w.runLeg;
    if(leg>0){
        float y[2],z[2],ny[2],nz[2];
        for(int s=0;s<2;++s){y[s]=r.y;z[s]=r.z;ny[s]=r.ny;nz[s]=r.nz;
            const auto go=[&](const Turn&t){t.point(y[s],z[s]);t.dir(ny[s],nz[s]);};
            if(w.knee>0)go(Turn(-p.knee[s]*w.knee,.280f*tall,-.015f*tall));go(Turn(p.hip[s]*leg,.515f*tall,-.015f*tall));}
        const float t=w.side;o.y=y[0]+(y[1]-y[0])*t;o.z=z[0]+(z[1]-z[0])*t;o.ny=ny[0]+(ny[1]-ny[0])*t;o.nz=nz[0]+(nz[1]-nz[0])*t;
    }
    // Only the sleeve and hand move with the arm: the jacket's side stays on the body.
    float arm=w.runArm;
    if(h>.70f){const float cap=smooth((ax-.078f)/.040f)*smooth((.835f-h)/.060f);arm+=(cap-arm)*smooth((h-.70f)/.03f);}
    else arm=smooth((arm-.35f)/.30f);
    if(arm>0){
        const int s=r.x>0?1:0;const float side=s?1.f:-1.f;
        const float rest[3]={side*.167f,-.986f,0},across[3]={side,0,0};
        const auto unit=[&](const float*v,float*u){const float n=std::sqrt(v[0]*v[0]+v[1]*v[1]+v[2]*v[2])+1e-6f;u[0]=side*v[0]/n;u[1]=v[1]/n;u[2]=-v[2]/n;};
        float up[3],low[3];unit(p.upper[s],up);unit(p.fore[s],low);
        const Arc first(rest,across),second(across,up);
        float carried[3]={rest[0],rest[1],rest[2]};first.turn(carried[0],carried[1],carried[2]);second.turn(carried[0],carried[1],carried[2]);
        const Arc bent(carried,low);
        const float sx=side*.100f*tall,sy=.762f*tall,sz=-.020f*tall,ex=side*.125f*tall,ey=.612f*tall,ez=-.012f*tall;
        const float fore=smooth((.645f-h)/.055f);
        float x=r.x-sx,y=r.y-sy,z=r.z-sz,nx=r.nx,ny=r.ny,nz=r.nz;
        first.turn(x,y,z);second.turn(x,y,z);first.turn(nx,ny,nz);second.turn(nx,ny,nz);x+=sx;y+=sy;z+=sz;
        if(fore>0){
            float jx=ex-sx,jy=ey-sy,jz=ez-sz;first.turn(jx,jy,jz);second.turn(jx,jy,jz);
            float fx=r.x-ex,fy=r.y-ey,fz=r.z-ez,mx=r.nx,my=r.ny,mz=r.nz;
            for(const Arc* a:{&first,&second,&bent}){a->turn(fx,fy,fz);a->turn(mx,my,mz);}
            x+=(fx+jx+sx-x)*fore;y+=(fy+jy+sy-y)*fore;z+=(fz+jz+sz-z)*fore;nx+=(mx-nx)*fore;ny+=(my-ny)*fore;nz+=(mz-nz)*fore;
        }
        o.x+=(x-o.x)*arm;o.y+=(y-o.y)*arm;o.z+=(z-o.z)*arm;o.nx+=(nx-o.nx)*arm;o.ny+=(ny-o.ny)*arm;o.nz+=(nz-o.nz)*arm;
    }
    // The body rolls toward the arm coming over; the head stays low and only turns to breathe.
    const float head=smooth((h-.845f)/.035f)*(arm>0?0.f:1.f);
    {const float a=p.roll*(1.f-.8f*head)+p.breathe*head,c=std::cos(a),sn=std::sin(a),dz=o.z+.020f*tall,x=o.x,nx=o.nx;
     o.x=x*c-dz*sn;o.z=x*sn+dz*c-.020f*tall;o.nx=nx*c-o.nz*sn;o.nz=nx*sn+o.nz*c;}
    // Laid out along the water, head held up to look ahead.
    if(head>0){const Turn t(p.prone*.42f*head,.865f*tall,-.020f*tall);t.point(o.y,o.z);t.dir(o.ny,o.nz);}
    const Turn lay(-p.prone,.70f*tall,-.02f*tall);lay.point(o.y,o.z);lay.dir(o.ny,o.nz);
    o.y+=(1.185f-.70f*tall)*std::min(1.f,p.prone/1.40f);
}
// V needs x,y,z,nx,ny,nz. Returns the lowest sole height so the caller can stand the figure on the ground.
template<class V> float bend(const V* rest,const Weight* weights,V* out,size_t n,const Frame& f,float tall){
    // Angles vary with each vertex's weight across a joint, so keep a small table of turns per joint.
    constexpr int steps=16;
    struct Joint {Turn t[steps+1];void set(float a,float y,float z){for(int i=0;i<=steps;++i)t[i]=Turn(a*i/steps,y,z);}const Turn& at(float w)const{return t[int(w*steps+.5f)];}};
    static Joint hip[2],knee[2],ankle[2],shoulder[2],elbow[2],lean,yaw;
    for(int s=0;s<2;++s){const Limb& l=f.limb[s];
        hip[s].set(l.hip,.515f*tall,-.015f*tall);knee[s].set(-l.knee,.280f*tall,-.015f*tall);ankle[s].set(l.ankle,.062f*tall,.0f);
        shoulder[s].set(l.shoulder,.762f*tall,-.020f*tall);elbow[s].set(l.elbow,.612f*tall,-.012f*tall);
    }
    lean.set(-f.lean,.52f*tall,-.02f*tall);yaw.set(f.twist,0,-.02f*tall);
    float low=1e9f;
    for(size_t i=0;i<n;++i){
        Weight w=weights[i];const V& r=rest[i];V& o=out[i];o=r;
        if(const float t=std::max(f.run,f.split);t>0){w.arm+=(w.runArm-w.arm)*t;w.leg+=(w.runLeg-w.leg)*t;w.upper=std::max(w.upper,w.arm);}
        if(w.leg>0){
            const auto side=[&](int s,float&y,float&z,float&ny,float&nz){
                y=r.y;z=r.z;ny=r.ny;nz=r.nz;
                const auto go=[&](const Turn&t){t.point(y,z);t.dir(ny,nz);};
                if(w.foot>0)go(ankle[s].at(w.foot));if(w.knee>0)go(knee[s].at(w.knee));go(hip[s].at(w.leg));
            };
            float y,z,ny,nz;
            if(w.side>=1.f||w.side<=0.f){side(w.side>0?1:0,y,z,ny,nz);}
            else{float y1,z1,n1,m1;side(0,y,z,ny,nz);side(1,y1,z1,n1,m1);const float t=w.side;y+=(y1-y)*t;z+=(z1-z)*t;ny+=(n1-ny)*t;nz+=(m1-nz)*t;}
            o.y=y;o.z=z;o.ny=ny;o.nz=nz;
        }
        if(w.finger>0&&f.run>0){ // running hands close loosely: fingers fold in and draw together
            const float in=r.x>0?-1.f:1.f,a=75.f*deg*w.finger*f.run*in,c=std::cos(a),sn=std::sin(a),px=-in*.115f*tall,py=.440f*tall,dx=o.x-px,dy=o.y-py;
            o.x=px+dx*c-dy*sn;o.y=py+dx*sn+dy*c;const float nx=o.nx;o.nx=nx*c-o.ny*sn;o.ny=nx*sn+o.ny*c;
            o.z+=(-.012f*tall-o.z)*.30f*w.finger*f.run;
        }
        if(w.arm>0){
            const int s=r.x>0?1:0;float y=o.y,z=o.z,ny=o.ny,nz=o.nz;
            const auto go=[&](const Turn&t){t.point(y,z);t.dir(ny,nz);};
            if(w.fore*w.arm>0){
                const float b=w.fore*w.arm;go(elbow[s].at(b));
                if(f.foreTurn[s]!=0){
                    const float a=f.foreTurn[s]*b,c=std::cos(a),sn=std::sin(a),px=(s?1.f:-1.f)*.125f*tall,pz=-.012f*tall;
                    const float dx=o.x-px,dz=z-pz,n=o.nx;o.x=px+dx*c+dz*sn;z=pz-dx*sn+dz*c;o.nx=n*c+nz*sn;nz=-n*sn+nz*c;
                }
            }
            go(shoulder[s].at(w.arm));
            if(f.flare[s]!=0){const float out_=s?1.f:-1.f,a=f.flare[s]*w.arm*w.arm*w.arm*out_,c=std::cos(a),sn=std::sin(a),px=out_*.100f*tall,py=.762f*tall,dx=o.x-px,dy=y-py;
                o.x=px+dx*c-dy*sn;y=py+dx*sn+dy*c;const float nx=o.nx;o.nx=nx*c-ny*sn;ny=nx*sn+ny*c;}
            o.y=y;o.z=z;o.ny=ny;o.nz=nz;
        }
        if((f.headYaw!=0||f.headPitch!=0)&&r.y>.842f*tall){
            const float w_=smooth((r.y/tall-.842f)/.043f),pz=-.025f*tall;
            const Turn nod(f.headPitch*w_,.861f*tall,pz);nod.point(o.y,o.z);nod.dir(o.ny,o.nz);
            const float a=f.headYaw*w_,co=std::cos(a),si=std::sin(a),x=o.x,z=o.z-pz,nx=o.nx;
            o.x=x*co+z*si;o.z=pz-x*si+z*co;o.nx=nx*co+o.nz*si;o.nz=-nx*si+o.nz*co;
        }
        if(w.upper>0){
            const Turn&t=yaw.at(w.upper); // about the upright axis: x and z turn
            const float x=o.x,z=o.z-t.pz,nx=o.nx,nz=o.nz;
            o.x=x*t.c+z*t.s;o.z=t.pz-x*t.s+z*t.c;o.nx=nx*t.c+nz*t.s;o.nz=-nx*t.s+nz*t.c;
            if(f.roll!=0){const float a=-f.roll*w.upper,c=std::cos(a),sn=std::sin(a),rx=o.x,dy=o.y-.52f*tall,n=o.nx;
                o.x=rx*c-dy*sn;o.y=.52f*tall+rx*sn+dy*c;o.nx=n*c-o.ny*sn;o.ny=n*sn+o.ny*c;}
            const Turn&l=lean.at(w.upper);l.point(o.y,o.z);l.dir(o.ny,o.nz);
        }
        o.x+=f.sway*smooth((r.y/tall-(f.idle?.12f:0.f))/(f.idle?.40f:.30f));
        if(f.swim.amount>0){V q;swimPose(r,weights[i],q,f.swim,tall);const float t=f.swim.amount;
            o.x+=(q.x-o.x)*t;o.y+=(q.y-o.y)*t;o.z+=(q.z-o.z)*t;o.nx+=(q.nx-o.nx)*t;o.ny+=(q.ny-o.ny)*t;o.nz+=(q.nz-o.nz)*t;}
        if(w.foot>.9f&&o.y<low)low=o.y;
    }
    return low;
}
}
