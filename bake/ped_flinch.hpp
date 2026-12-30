#pragma once

// A presentation overlay only. The street actor, walker tracker and collisions are not modified.
struct PedFlinch {
    static constexpr float speedFloor=6.8f, length=1.16f, cooldown=1.88f;
    struct Beat {float age=cooldown;V3d away{}, threat{};float strength=0.f;};
    struct Pose {V3d at;float yaw, mix=0.f, step=0.f;};
    std::array<Beat,maxWalkers> beats{};
    uint64_t triggers=0;
    static float soft(float x){x=clamp(x,0.f,1.f);return x*x*(3.f-2.f*x);}
    static float dot(V3d a,V3d b){return a.x*b.x+a.z*b.z;}
    static bool occluded(const Street& g,V3d a,V3d b){
        a.y+=.71f;b.y+=.77f;
        const auto d=rw::sub(b,a);
        for(const auto& box:g.boxes){
            float near=.035f,far=.992f;
            const auto slab=[&](float o,float v,float lo,float hi){
                if(std::abs(v)<.0001f)return o>=lo&&o<=hi;
                float l=(lo-o)/v,h=(hi-o)/v;if(l>h)std::swap(l,h);
                near=std::max(near,l);far=std::min(far,h);return near<=far;
            };
            if(slab(a.x,d.x,box.lo.x,box.hi.x)&&slab(a.z,d.z,box.lo.z,box.hi.z)&&slab(a.y,d.y,box.lo.y,box.hi.y))return true;
        }
        return false;
    }
    void tick(const Street& g,V3d oldCar){
        for(auto& beat:beats)beat.age=std::min(cooldown,beat.age+dt);
        const float speed=std::abs(g.velocity);
        if(!g.world||!g.driving||g.transfer||!g.grounded||speed<speedFloor)return;
        const auto motion=rw::sub(g.car,oldCar);const float dist=std::hypot(motion.x,motion.z);
        if(dist<speedFloor*dt*.94f||dist>speed*dt*1.25f)return;
        const auto heading=V3d{motion.x/dist,0,motion.z/dist},side=V3d{heading.z,0,-heading.x};
        const auto nose=rw::add(g.car,rw::scale(heading,2.13f));
        const float sideCap=1.78f+soft((speed-speedFloor)/4.6f)*.82f;
        for(size_t i=0;i<g.walkerCount();i++){
            auto& beat=beats[i];if(beat.age<cooldown)continue;
            const auto w=g.walkerPose(i);auto gap=rw::sub(w.at,nose);
            if(std::abs(gap.y)>.52f||std::abs(gap.x)>17.f||std::abs(gap.z)>17.f)continue;
            const float closing=speed-dot(w.dir,heading)*1.25f*g.walkers[i].pace*(1.f-g.walkers[i].stand);
            const float range=dot(gap,heading),time=range/closing;
            if(range<.05f||time>.75f||range>12.f)continue;
            const auto drift=rw::scale(w.dir,time*1.25f*g.walkers[i].pace*(1.f-g.walkers[i].stand));
            const float sideAt=dot(rw::add(gap,drift),side);
            if(std::abs(sideAt)>sideCap||std::abs(dot(gap,side))>3.1f||occluded(g,nose,w.at))continue;
            auto away=rw::scale(side,sideAt<0.f?-1.f:1.f);
            if(std::abs(sideAt)<.12f&&dot(away,w.dir)>.05f)away=rw::scale(away,-1.f);
            beat={0.f,away,nose,.78f+.22f*soft((speed-speedFloor)/3.4f)};++triggers;
        }
    }
    static Pose present(const Street& g,size_t i,TrafficPose w,const Beat& p){
        Pose out{w.at,w.yaw};
        if(p.age>=length)return out;
        const float release=1.f-soft((p.age-.55f)/(length-.55f));
        out.mix=p.strength*soft(p.age/.145f)*release;
        out.step=soft((p.age-.145f)/.33f);
        const float reach=.56f*out.step*release;
        for(float scale:{1.f,.70f,.39f}){
            if(reach<.003f)break;
            auto q=rw::add(w.at,rw::scale(p.away,reach*scale));
            q.y=g.surface(q.x,q.z);if(std::abs(q.y-w.at.y)>.14f)continue;
            const auto mid=rw::scale(rw::add(w.at,q),.5f);
            if(!g.clearStatic(q,.28f)||!g.clearStatic(mid,.26f))continue;
            out.at=q;break;
        }
        const float angle=std::atan2(p.threat.x-w.at.x,p.threat.z-w.at.z);
        out.yaw=w.yaw+clamp(std::remainder(angle-w.yaw,2.f*pi),-1.13f,1.13f)*out.mix;
        return out;
    }
};
