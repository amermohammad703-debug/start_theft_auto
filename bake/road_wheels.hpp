#pragma once
// Centres of the existing tire meshes in sedan-local metres. Same pivot for roll and steer.
constexpr float tireRadius=.39312f, wheelHalfTrack=.927045f, maxRoadSteer=.275f;
constexpr V3d wheelPivots[4]={{-wheelHalfTrack,.39312f,1.34190f},{wheelHalfTrack,.39312f,1.34190f},
                             {-wheelHalfTrack,.39312f,-1.35513f},{wheelHalfTrack,.39312f,-1.35513f}};
struct RoadWheels {
    std::array<float,4> spin{};
    float steer=0;
    void advance(float ds,float yawDelta){
        for(int i=0;i<4;i++) {
            // Shared longitudinal movement, with a small inner/outer path correction.
            const float travelled=ds-wheelPivots[i].x*yawDelta;
            spin[i]=std::remainder(spin[i]+travelled/tireRadius,2*pi);
        }
    }
    float heading(int i) const {
        if(i>=2) return 0;
        // Small Ackermann-style split at lock, keeping the inner tire turned further.
        return steer*(steer*wheelPivots[i].x>0?1.10f:.91f);
    }
    rw::Matrix pose(const rw::Matrix& car,int i)const{
        auto p=wheelPivots[i];
        const auto swivel=attach(car,p,heading(i),{0,1,0});
        return attach(swivel,p,spin[i],{1,0,0});
    }
};
