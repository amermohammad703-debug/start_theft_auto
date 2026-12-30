#pragma once

struct WindLitter {
    using V=rw::V3d;
    static constexpr int budget=8, perSite=2;
    static constexpr float radius=25.f,tau=6.28318531f, wakeTime=1.38f;
    struct Site{float x,z,base,xdir,zdir,length,phase,period;};
    static constexpr std::array<Site,6> sites{{
        {14.38f,-7.7f,.004f,.09f,-1.f,5.1f,.24f,8.9f},
        {18.95f,-48.3f,.004f,-.08f,-1.f,6.0f,.42f,10.4f},
        {24.05f,-10.3f,.088f,-.07f,-1.f,4.2f,.35f,9.3f},
        {15.55f,-83.75f,.009f,.88f,.48f,3.40f,.47f,7.9f},
        {27.55f,-70.45f,.098f,1.f,.08f,2.8f,.17f,8.6f},
        {157.85f,33.0f,.004f,.08f,1.f,5.1f,.38f,11.1f},
    }};
    struct Wake{float age=wakeTime;float kick=0.f,side=0.f;};
    struct Actor{V pos,front;float speed;};
    struct Sheet{V pos,a,b;float opacity,style,light;};
    std::array<std::array<Wake,perSite>,sites.size()> wakes{};
    double seconds=0.;
    uint64_t pulses=0;
    static float soft(float t){t=std::clamp(t,0.f,1.f);return t*t*(3.f-2.f*t);}
    static float wake(Wake s){const float u=s.age/wakeTime;return s.kick*soft(u*9.f)*(1.f-soft(u));}
    Sheet sheet(int i,int j,float wet)const{
        const auto& s=sites[i];const auto& w=wakes[i][j];
        const float t=float(std::fmod(seconds,s.period)/s.period);
        const float seed=.62f*i+1.97f*j;
        const float u=t+s.phase+.41f*j-std::floor(t+s.phase+.41f*j);
        const float fade=soft(u/.125f)*soft((1.f-u)/.15f), whorls=wake(w);
        const float a=tau*u;
        const float gust=float(std::sin(.57*seconds+.49*i));
        const float axial=(u*2.f-1.f)*s.length+.24f*std::sin(2.f*a+seed)+.21f*whorls;
        const float side=(j?.41f:-.12f)+.37f*std::sin(1.70f*a+seed)+.17f*gust;
        const float eddy=w.side*whorls*.77f*std::sin(3.34f*std::clamp(w.age/wakeTime,0.f,1.f));
        const V dir{s.xdir,0,s.zdir},cross{s.zdir,0,-s.xdir};
        const float yaw=a+.42f*gust+2.1f*whorls+seed;
        const float roll=a*(j?3.f:2.f)+.38f*std::sin(a+seed)+whorls*4.1f;
        const float tilt=.36f*std::sin(2.7f*a+seed)+whorls*.37f;
        const V right{std::cos(yaw),0,std::sin(yaw)}, front{-std::sin(yaw),0,std::cos(yaw)};
        const auto tangent=rw::add(rw::scale(right,std::cos(roll)),V{0,std::sin(roll),0});
        const auto raised=rw::cross(front,tangent);
        const auto along=rw::add(rw::scale(front,std::cos(tilt)),rw::scale(raised,std::sin(tilt)));
        const auto edgeA=rw::scale(tangent,j?.095f:.180f),edgeB=rw::scale(along,j?.122f:.228f);
        const float bump=soft(.65f+.68f*std::sin(2.7f*a+seed));
        const float lift=(.07f+(.29f+.16f*gust)*bump)*(1.f-wet*.46f)+.72f*whorls;
        const V pos=rw::add(V{s.x,s.base+std::abs(edgeA.y)+std::abs(edgeB.y)+.012f+lift,s.z},rw::add(rw::scale(dir,axial),rw::scale(cross,side+eddy)));
        const auto normal=rw::cross(tangent,along);
        const float light=.79f+.21f*std::abs(rw::dot(normal,V{-.39f,.84f,.37f}));
        return {pos,edgeA,edgeB,fade*(1.f-wet*.14f),float(j),light};
    }
    void tick(float dt){seconds+=dt;for(auto& items:wakes)for(auto& p:items)p.age=std::min(p.age+dt,wakeTime);}
    void vehicle(const Actor& v){
        if(v.speed<3.6f)return;
        for(size_t i=0;i<sites.size();i++){
            const auto& s=sites[i];const float dx=v.pos.x-s.x,dz=v.pos.z-s.z;
            if(dx*dx+dz*dz>12.f*12.f||std::abs(v.pos.y-s.base)>.95f)continue;
            for(int j=0;j<perSite;j++){
                auto& w=wakes[i][j];if(w.age<wakeTime)continue;
                const auto sh=sheet(i,j,0.f);if(sh.opacity<.42f)continue;
                const auto gap=rw::sub(sh.pos,v.pos);
                const float rear=gap.x*v.front.x+gap.z*v.front.z,lateral=gap.x*v.front.z-gap.z*v.front.x;
                if(rear> -2.32f||rear< -4.18f||std::abs(lateral)>2.65f)continue;
                const float kick=std::clamp((v.speed-2.8f)*.104f,.23f,.95f)*(1.f-.16f*std::abs(lateral));
                const V lateralDir{v.front.z,0,-v.front.x};
                const float localSide=rw::dot(lateralDir,V{s.zdir,0,-s.xdir})*(lateral<0.f?-1.f:1.f);
                w={0.f,kick,localSide};++pulses;
            }
        }
    }
    int discover(const rw::Matrix& eye,rw::V2d vw,float wet,std::array<Sheet,budget>& output)const{
        struct Candidate{Sheet sheet;float distance,depth;};
        std::array<Candidate,sites.size()*perSite> list{};int n=0;
        const float outer=radius+7.f;
        for(size_t i=0;i<sites.size();i++){
            const auto& s=sites[i]; const float x=s.x-eye.pos.x,z=s.z-eye.pos.z;
            if(x*x+z*z>outer*outer)continue;
            for(int j=0;j<perSite;j++){
                auto sh=sheet(i,j,wet);if(sh.opacity<.023f)continue;
                const auto d=rw::sub(sh.pos,eye.pos);const float depth=rw::dot(d,eye.at),r2=rw::dot(d,d);
                if(depth<.34f||r2>=radius*radius||std::abs(rw::dot(d,eye.up))>depth*vw.y+.41f||std::abs(rw::dot(d,eye.right))>depth*vw.x+.41f)continue;
                sh.opacity*=soft((radius-std::sqrt(r2))/7.f);
                if(sh.opacity>.023f)list[n++]={sh,r2,depth};
            }
        }
        if(n>budget){std::partial_sort(list.begin(),list.begin()+budget,list.begin()+n,[](auto a,auto b){return a.distance<b.distance;});n=budget;}
        std::sort(list.begin(),list.begin()+n,[](auto a,auto b){return a.depth>b.depth;});
        for(int i=0;i<n;i++)output[i]=list[i].sheet;
        return n;
    }
};
