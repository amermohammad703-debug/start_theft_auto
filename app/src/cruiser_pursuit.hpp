#pragma once

// One temporary state for the existing grid sedan; no new actor or emitter.
namespace CruiserPursuit {
constexpr float strikeSpeed=6.6f, minimumPlayerSpeed=4.8f, escapeGap=29.f;
constexpr int lifetime=60*11;
enum class Phase { Patrol, Chase, Return };
enum class End { none, timeout, distance, onFoot };
struct State {
    Phase phase=Phase::Patrol;
    End end=End::none;
    TrafficPose pose{};
    float speed=0.f,steer=0.f,returnSpeed=0.f;
    int ticks=0,count=0,steerBudget=0,rejoinProbe=0;
    // One snapshot per moved fixed step, validated again during the return.
    std::array<TrafficPose,lifetime+1> trace{};
    bool away() const {return phase!=Phase::Patrol;}
    bool chasing() const {return phase==Phase::Chase;}
    void start(TrafficPose at,float pace){
        phase=Phase::Chase;end=End::none;pose=at;speed=pace;steer=returnSpeed=0.f;
        ticks=lifetime;count=1;trace[0]=at;steerBudget=0;
    }
    void endChase(End why){phase=Phase::Return;end=why;speed=steer=returnSpeed=0.f;rejoinProbe=0;}
};
}
