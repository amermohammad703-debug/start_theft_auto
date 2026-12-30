#pragma once

// Walkers run out of the way of his car, wait for it to go, then walk back to their round.
// Drawn only: the walker's route and timing underneath are not touched.
struct PedFlee {
    enum State {Calm,Running,Waiting,Returning};
    struct Actor {State state=Calm;V3d at{},goal{};float yaw=0.f,phase=0.f,quiet=0.f;};
    std::array<Actor,maxWalkers> actors{};
    static float flatDot(V3d a,V3d b){return a.x*b.x+a.z*b.z;}
    static bool reachable(const Street& g,V3d from,V3d to){
        for(int k=1;k<=4;++k){auto q=rw::add(from,rw::scale(rw::sub(to,from),k*.25f));q.y=g.surface(q.x,q.z);
            if(std::abs(q.y-from.y)>.3f||!g.clearStatic(q,.26f))return false;}
        return true;
    }
    // Moves toward the goal and returns true once there.
    static bool step(Actor& a,const Street& g,V3d goal,float speed,float stride){
        V3d d{goal.x-a.at.x,0,goal.z-a.at.z};const float left=std::hypot(d.x,d.z);
        if(left<=speed*dt){a.at=goal;return true;}
        a.at=rw::add(a.at,rw::scale(d,speed*dt/left));a.at.y=g.surface(a.at.x,a.at.z);
        a.yaw=std::atan2(d.x,d.z);a.phase=std::fmod(a.phase+speed*dt/stride,1.f);return false;
    }
    void tick(const Street& g,V3d oldCar){
        if(!g.world)return;
        const V3d motion{g.car.x-oldCar.x,0,g.car.z-oldCar.z};const float moved=std::hypot(motion.x,motion.z),speed=std::abs(g.velocity);
        const bool threat=g.driving&&!g.transfer&&speed>=4.f&&moved>speed*dt*.5f&&moved<speed*dt*1.5f;
        const V3d heading=threat?V3d{motion.x/moved,0,motion.z/moved}:V3d{},side{heading.z,0,-heading.x};
        for(size_t i=0;i<g.walkerCount();++i){
            auto& a=actors[i];const auto w=g.walkerPose(i);
            const V3d here=a.state==Calm?w.at:a.at;
            if(threat&&a.state!=Running){
                const V3d gap=rw::sub(here,g.car);const float ahead=flatDot(gap,heading),beside=flatDot(gap,side);
                if(std::abs(gap.y)<.6f&&ahead>0.f&&ahead<std::min(28.f,3.f+speed*1.6f)&&std::abs(beside)<2.3f){
                    const float near_=beside<0.f?-1.f:1.f;bool found=false;
                    for(const float far_:{3.6f,2.8f,2.0f}){
                        for(const float s:{near_,-near_}){
                            auto q=rw::add(here,rw::scale(side,s*(far_-(s==near_?std::abs(beside)*.4f:0.f))));q.y=g.surface(q.x,q.z);
                            if(!reachable(g,here,q))continue;
                            if(a.state==Calm){a.at=here;a.phase=g.walkers[i].phase;a.yaw=w.yaw;}
                            a.goal=q;a.state=Running;found=true;break;
                        }
                        if(found)break;
                    }
                }
            }
            if(a.state==Running){if(step(a,g,a.goal,4.8f,1.7f)){a.state=Waiting;a.quiet=0.f;}}
            else if(a.state==Waiting){
                a.yaw=std::atan2(g.car.x-a.at.x,g.car.z-a.at.z);
                a.quiet=(flat(a.at,g.car)>10.f||speed<1.5f||!g.driving)?a.quiet+dt:0.f;
                if(a.quiet>1.3f)a.state=Returning;
            }else if(a.state==Returning){if(step(a,g,w.at,2.3f,1.3f))a.state=Calm;}
        }
    }
};
