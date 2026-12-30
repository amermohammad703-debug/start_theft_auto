#pragma once

// Inbound directions: northbound (+Z), eastbound (+X), southbound, westbound.
struct JunctionApproach {
    float line,low,high,poleX,poleZ,headX,headZ;
    int inbound;
    V3d along()const{
        constexpr V3d vectors[]={{0,0,1},{1,0,0},{0,0,-1},{-1,0,0}};
        return vectors[inbound];
    }
    bool eastWest()const{return (inbound&1)!=0;}
};
struct JunctionSignal {
    const char* label;
    int offset;
    std::array<JunctionApproach,3> entries;
    static constexpr int green=330,amber=105,allRed=145,half=green+amber+allRed,period=half*2;
    enum State {Red,Amber,Green};
    State state(int tick,bool eastWest)const{
        const int t=(tick+offset+(eastWest?half:0))%period;
        return t<green?Green:t<green+amber?Amber:Red;
    }
};
static constexpr std::array<JunctionSignal,3> junctionSignals{{
    {"Market Street / Lantern Lane",280,{{
        {4.10f,11.65f,20.80f,21.9f,5.13f,17.8f,5.45f,0},
        {18.05f,11.65f,20.80f,10.62f,17.70f,14.25f,16.85f,2},
        {24.75f,5.45f,16.25f,22.35f,17.87f,23.10f,13.75f,3}}}},
    {"Freight Road / Foundry Street",440,{{
        {3.95f,89.00f,99.75f,100.96f,4.45f,95.8f,5.0f,0},
        {86.80f,5.49f,16.29f,87.62f,4.60f,88.2f,8.90f,1},
        {100.32f,5.49f,16.29f,101.15f,17.25f,100.65f,13.65f,3}}}},
    {"Cooper Row / Lantern Lane",89,{{
        {63.05f,30.35f,41.04f,41.9f,64.40f,38.55f,62.85f,2},
        {28.40f,52.42f,61.62f,28.02f,63.10f,29.30f,55.25f,1},
        {43.00f,52.42f,61.62f,44.18f,62.80f,42.60f,59.15f,3}}}}
}};
struct JunctionGate {float phase;uint8_t junction;bool eastWest;};
static float junctionAhead(const JunctionApproach& a,TrafficPose p,float front=0.f){
    const auto d=a.along();
    return a.line*(d.x+d.z)-(p.at.x*d.x+p.at.z*d.z)-front;
}
static std::vector<JunctionGate> makeJunctionGates(const TrafficSpec& track,bool reversed){
    std::vector<JunctionGate> out;
    const float len=ServiceCircuit::length(track),dir=reversed?-1.f:1.f;
    auto at=[&](float s){auto p=ServiceCircuit::sample(track,s*dir);p.dir=rw::scale(p.dir,dir);return p;};
    // Store a route phase 2.60 m before the painted bar for the sedan's nose.
    for(size_t i=0;i<junctionSignals.size();i++)for(const auto& a:junctionSignals[i].entries){
        auto last=at(0);const auto inward=a.along();
        for(float s=.10f;s<=len+.10f;s+=.10f){
            const auto p=at(s);
            const float lateral=a.eastWest()?p.at.z:p.at.x;
            if(lateral>a.low+.60f&&lateral<a.high-.60f&&p.dir.x*inward.x+p.dir.z*inward.z>.89f&&
               junctionAhead(a,last,2.60f)>0.f&&junctionAhead(a,p,2.60f)<=0.f){
                const float x=junctionAhead(a,last,2.60f),y=-junctionAhead(a,p,2.60f);
                const float cross=std::fmod(s-.10f+.10f*x/(x+y),len);
                // A nearby route running across the stop line without entering the intersection is not controlled.
                const auto crossing=at(cross+3.14f);
                if(junctionAhead(a,crossing)<.15f)out.push_back({cross,uint8_t(i),a.eastWest()});
            }
            last=p;
        }
    }
    return out;
}
