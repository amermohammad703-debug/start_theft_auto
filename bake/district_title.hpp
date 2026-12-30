#pragma once

// Presentation only. Stick to a name long enough to avoid chatter on district seams.
class DistrictTitle {
    std::string_view settled,pending;
    int stable=0,remaining=0;
    bool initialized=false;
public:
    static constexpr int confirmTicks=21,holdTicks=168;
    void step(std::string_view area){
        if(remaining>0)--remaining;
        if(!initialized){initialized=true;settled=pending=area;return;}
        if(area!=pending){pending=area;stable=0;}
        if(area==settled)return;
        if(++stable==confirmTicks){settled=area;remaining=area.empty()?0:holdTicks;}
    }
    std::string_view shown()const{return remaining>0&&pending==settled?settled:std::string_view{};}
};
