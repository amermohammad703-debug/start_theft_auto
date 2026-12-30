#pragma once

// One reserved zebra, shared by the authored pedestrian and vehicles which reach it.
enum class CrossingStage {Walk, Enter, CheckWest, Outbound, TurnEast, CheckEast, Inbound, Exit};
struct CrossingState {
    CrossingStage stage=CrossingStage::Walk;
    float step=0,turn=0;
    unsigned returned=0;
    bool reserved() const {return stage==CrossingStage::Outbound||stage==CrossingStage::Inbound;}
    bool checking() const {return stage==CrossingStage::CheckWest||stage==CrossingStage::CheckEast;}
    bool detour() const {return stage!=CrossingStage::Walk;}
    TrafficPose pose(const MarkedCrossing& c)const{
        const float z=c.z(),r=c.radius;
        if(stage==CrossingStage::Enter){
            const float t=step/r;
            return {{c.west-r*std::cos(t),0,z-r+r*std::sin(t)},{std::sin(t),0,std::cos(t)},t};
        }
        if(stage==CrossingStage::Exit){
            const float t=step/r;
            return {{c.west-r*std::sin(t),0,z+r-r*std::cos(t)},{-std::cos(t),0,std::sin(t)},t-pi*.5f};
        }
        float x=c.west,yaw=pi*.5f;
        switch(stage){
            case CrossingStage::Outbound:x=c.west+step;break;
            case CrossingStage::TurnEast:x=c.east;yaw+=turn;break;
            case CrossingStage::CheckEast:x=c.east;yaw=-pi*.5f;break;
            case CrossingStage::Inbound:x=c.east-step;yaw=-pi*.5f;break;
            default:break;
        }
        return {{x,0,z},forward(yaw),yaw};
    }
};
static bool blocksZebra(const MarkedCrossing& c,TrafficPose pose,float padding=0.f){
    const auto r=c.road;
    return carsOverlap({pose.at,pose.dir,1.105f+padding,2.44f+padding},
        {{(r.x0+r.x1)*.5f,0,c.z()},{0,0,1},(r.x1-r.x0)*.5f,(r.z1-r.z0)*.5f});
}
