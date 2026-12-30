#pragma once
#include "engine_loops.hpp"
#include "engine_sedan.hpp"
#include <algorithm>
#include <array>
#include <cmath>
// The player's engine (synthesised) and footsteps (recorded) so they follow speed, gears and each footfall.
struct EngineVoice {
    static constexpr float rate=24000.f,top[5]={6.f,10.f,14.f,18.f,23.f};
    int gear=0;float rpm=850,load=0,shift=0,low=0;
    float wanted(float v,int g)const{return 850.f+std::min(v/top[g],1.12f)*5000.f;}
    // Called a few hundred times a second: the gearbox and the revs.
    void think(float speed,float throttle,bool reverse,float dt){
        const float v=std::abs(speed);
        if(!truck){thinkSedan(v,throttle,reverse,dt);return;}
        if(shift>0)shift-=dt;
        else if(!reverse&&gear<4&&throttle>.1f&&wanted(v,gear)>5300.f){++gear;shift=.24f;}
        else if(gear>0&&(reverse||wanted(v,gear)<(throttle>.1f?2700.f:3100.f))){--gear;shift=.14f;}
        float goal=wanted(v,gear);
        // Pulling away, the clutch slips and the revs run ahead of the wheels.
        if(gear==0&&throttle>.1f)goal=std::max(goal,850.f+1500.f*std::max(0.f,1.f-v/4.f)+goal*.12f);
        const float speedUp=shift>0?9000.f:throttle>.1f?5200.f:2600.f,speedDown=shift>0?11000.f:3200.f;
        rpm=rpm<goal?std::min(goal,rpm+speedUp*dt):std::max(goal,rpm-speedDown*dt);
        const float pull=shift>0?.05f:throttle;
        load+=(pull-load)*std::min(1.f,dt*(pull>load?14.f:8.f));
    }
    // Recorded loops, pitched with the revs as the early-2000s games did: idle low down, a mid-rev loop above.
    bool truck=false;double idleAt=0,midAt=0;
    template<size_t A>static float read(const int16_t(&l)[A],double&at,double step){
        const size_t i=size_t(at),j=i+1<A?i+1:0;const float t=float(at-double(i));
        const float v=(l[i]+(l[j]-l[i])*t)/32768.f;at+=step;while(at>=double(A))at-=double(A);return v;
    }
    // Passenger cars, three sections: neutral idle; a climb through four gears; one held top note at top speed.
    static constexpr float sedanTop[4]={7.f,12.5f,17.3f,22.f},sedanStart[4]={0.f,.48f,.54f,.60f},idleHz=71.f,topHz=176.f;
    float aim=0,climb=0,smooth=0,pull=0,pullSmooth=0,gassed=0;double idlePos=0,now=0,next=0;
    std::array<float,4096> ring{};uint32_t dice=0x2545f491;int run=2,mark=0,left=0;
    void thinkSedan(float v,float throttle,bool reverse,float dt){
        if(shift>0)shift-=dt;
        if(reverse)gear=0;
        else if(gear<3&&throttle>.1f&&v>=sedanTop[gear]){++gear;shift=.22f;}
        else while(gear>0&&v<sedanTop[gear-1]-1.f)--gear;
        const float low_=gear?sedanTop[gear-1]:0.f;
        float r=sedanStart[gear]+(1.f-sedanStart[gear])*std::clamp((v-low_)/(sedanTop[gear]-low_),0.f,1.f);
        gassed=throttle>.1f?gassed+dt:0.f;
        if(gear==0&&throttle>.1f)r=std::max(r,std::min(.45f,gassed*1.8f));
        aim=r;load=shift>0?.35f:throttle>.1f?1.f:.3f;pull=throttle>.1f?1.f:0.f;
        rpm=850.f+climb*5000.f;
    }
    int roll(int n){dice^=dice<<13;dice^=dice>>17;dice^=dice<<5;return int(dice%uint32_t(n));}
    // Lays down one recorded engine cycle at exactly the wanted rate. Cycles are reshuffled, so nothing repeats on a beat.
    void cycle(){
        if(left<=0||mark>=sedanRuns[run].count-2){run=roll(3);mark=roll(std::max(1,sedanRuns[run].count-90));left=45+roll(45);}
        const SedanMark m=sedanMarks[sedanRuns[run].first+mark];
        const float jitter=1.f+.002f*(float(roll(2001)-1000)/577.f),per=rate/(idleHz+(topHz-idleHz)*smooth)*jitter;
        const int n=int(2.f*per+.5f);float g[1024];double energy=0;
        for(int i=0;i<n;++i){const double at=double(m.at)-m.length+2.*m.length*i/n;const int j=int(at);const float t=float(at-j);
            g[i]=(sedanCycles[j]+(sedanCycles[j+1]-sedanCycles[j])*t)/32768.f;energy+=g[i]*g[i];}
        const float gain=.14f/(float(std::sqrt(energy/n))+1e-6f);const long start=long(next)-n/2;
        for(int i=0;i<n;++i)if(start+i>=long(now))ring[size_t(start+i)&4095u]+=g[i]*gain*(.5f-.5f*std::cos(6.2831853f*i/n));
        next+=per;++mark;--left;
    }
    float sedanSample(){
        climb=climb<aim?std::min(aim,climb+2.2f/rate):std::max(aim,climb-3.2f/rate);
        smooth+=(climb-smooth)/(.012f*rate);pullSmooth+=(load-pullSmooth)/(.012f*rate);
        while(next<now+512.)cycle();
        const size_t at=size_t(now)&4095u;const float drive=ring[at];ring[at]=0;now+=1.;
        const float idle=read(sedanIdle,idlePos,1.);
        const float w=std::clamp(std::max(smooth/.22f,pull*std::min(1.f,gassed/.2f)),0.f,1.f)*1.5708f;
        const float x=idle*std::cos(w)+drive*(.75f+.25f*smooth)*(.65f+.35f*pullSmooth)*std::sin(w);
        return std::tanh(x*2.2f)*sedanGain;
    }
    static constexpr float sedanGain=.72f;
    float sample(){
        if(!truck)return sedanSample();
        const float fire=rpm/30.f,t=std::min(1.f,std::max(0.f,(rpm-1100.f)/1100.f)),up=t*t*(3.f-2.f*t);
        float idle,mid;
        if(truck){idle=read(truckIdleLoop,idleAt,fire/truckIdleHz);mid=read(truckMidLoop,midAt,fire/truckMidHz);}
        else{idle=read(engineIdleLoop,idleAt,fire/engineIdleHz);mid=read(engineMidLoop,midAt,fire/engineMidHz);}
        const float x=idle*std::cos(up*1.5708f)+mid*std::sin(up*1.5708f);
        // Off the throttle the sound closes up and softens.
        low+=(x-low)*(.30f+.65f*load);
        return std::tanh(low*1.3f)*(.55f+.35f*load+.10f*(rpm/6000.f));
    }
};
// A shoe landing: a soft heel thump, then the sole scuffing. Every step differs a little.
#include "foot_takes.hpp"
#include "water_takes.hpp"
// One recorded step per footfall, chosen by what is underfoot and never the same take twice running.
struct FootVoice {
    enum Ground{Paved,Soft,Sand,Water};
    const StepTake* take=nullptr;int last=-1;float cursor=0,rate=1,gain=1;
    uint32_t noise=0x9e3779b9;
    float white(){noise^=noise<<13;noise^=noise>>17;noise^=noise<<5;return (noise&65535)/32767.5f-1.f;}
    template<int N>const StepTake* pick(const StepTake(&takes)[N]){
        last=last<0||last>=N?0:(last+1+int((white()*.5f+.5f)*(N-1.001f)))%N;return &takes[last];
    }
    void step(float pace,Ground ground=Paved){
        take=ground==Water?pick(waterTakes):ground==Sand?pick(sandTakes):ground==Soft?pick(softTakes):pick(pavedTakes);
        const float run=std::min(1.f,std::max(0.f,(pace-2.4f)/1.6f));
        cursor=0;rate=1.f+.05f*white()+.02f*run;gain=(1.f+.14f*white())*(1.f+.25f*run);
    }
    float sample(){
        if(!take)return 0.f;
        const int i=int(cursor);if(i+1>=take->size){take=nullptr;return 0.f;}
        const float t=cursor-i,v=take->pcm[i]*(1.f-t)+take->pcm[i+1]*t;cursor+=rate;return v*gain/32767.f;
    }
};
#include "skid_loop.hpp"
// Tyres squealing while the car's tail is out. Silent for taps and straight roads.
struct SkidVoice {
    float level=0,aim=0,pitch=1;double at=0;
    void think(float slide,float speed){
        const float s=std::clamp((std::abs(slide)-.13f)/.17f,0.f,1.f),v=std::clamp((std::abs(speed)-7.f)/5.f,0.f,1.f);
        aim=s*v;pitch=.90f+.07f*s+.10f*std::clamp((std::abs(speed)-8.f)/14.f,0.f,1.f);
    }
    float sample(){
        level+=(aim-level)*(aim>level?1.f/(.05f*24000):1.f/(.11f*24000));
        if(level<.002f&&aim==0.f){level=0;at=0;return 0.f;}
        constexpr size_t n=sizeof(skidLoop)/sizeof(skidLoop[0]);
        const size_t i=size_t(at),j=i+1<n?i+1:0;const float t=float(at-double(i));
        const float v=(skidLoop[i]+(skidLoop[j]-skidLoop[i])*t)/32768.f;at+=pitch;if(at>=double(n))at-=double(n);
        return v*level*.75f;
    }
};
