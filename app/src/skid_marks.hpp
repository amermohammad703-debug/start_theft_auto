#pragma once

// Rear-tire contact strips in world space. This is a presentation effect only.
struct SkidMarks {
    static constexpr int cap=512,life=258;
    struct Edge {rw::V3d left{},right{};float strength=0.f;};
    struct Strip {Edge a{},b{};int born=0;};
    std::array<Strip,cap> strips{};
    std::array<Edge,2> last{};
    std::array<bool,2> continuing{};
    int head=0,count=0,tick=0;
    uint64_t revision=0,total=0;
    void clear(){head=count=tick=0;continuing={};++revision;total=0;}
    void clock(){
        ++tick;
        while(count&&tick-strips[head].born>=life){head=(head+1)%cap;--count;++revision;}
    }
    void stop(){continuing={};}
    void record(int side,const Edge& a,const Edge& b){
        if(!continuing[side])last[side]=a;
        continuing[side]=true;
        const auto d=rw::sub(b.left,last[side].left);const float gap=d.x*d.x+d.z*d.z;
        if(gap<.32f*.32f)return;
        if(gap>.96f*.96f||std::abs(d.y)>.25f){last[side]=b;return;}
        if(count==cap){head=(head+1)%cap;--count;}
        strips[(head+count)%cap]={last[side],b,tick};
        ++count;++revision;++total;last[side]=b;
    }
};
