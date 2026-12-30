#pragma once
#include <cmath>
#include <algorithm>
#include <cstdio>
#include <string>
// The one game clock of normal play: it drives day/night, the two seasons, and the weather that follows them.
// One real second is one game minute (a day lasts 24 real minutes); a season lasts two days, winter first.
namespace SkyClock {
constexpr double dayMinutes=1440.,seasonDays=2.,start=8.*60.;
struct Spell{int day;float from,to,strength;}; // day of the four-day year, hours, rain strength
// Days 0-1 are winter, 2-3 summer.
constexpr Spell spells[]={{0,9.f,12.f,.55f},{0,16.f,20.f,1.f},{1,2.f,4.f,.55f},{1,13.f,15.5f,.55f},{1,21.f,23.f,1.f},{3,16.f,17.f,.4f}};
inline float ease(float a,float b,float x){const float f=std::clamp((x-a)/(b-a),0.f,1.f);return f*f*(3.f-2.f*f);}
inline bool summer(double m){return std::fmod(m/dayMinutes,seasonDays*2.)>=seasonDays;}
inline float hour(double m){return float(std::fmod(m,dayMinutes)/60.);}
// 0 full day, 1 night. Summer days are long (05:30-19:30), winter days short (07:00-17:30).
inline float evening(double m){
    const float h=hour(m),rise=summer(m)?5.5f:7.f,set=summer(m)?19.5f:17.5f;
    return 1.f-ease(rise-.75f,rise+.75f,h)*(1.f-ease(set-.75f,set+.75f,h));
}
struct Sky{float drops,wet;};
inline Sky weather(double m){
    Sky s{0.f,0.f};const double year=dayMinutes*seasonDays*2.,at=std::fmod(m,year);
    for(const auto& p:spells){
        const double from=p.day*dayMinutes+p.from*60.,to=p.day*dayMinutes+p.to*60.;
        const float x=float(at-from),length=float(to-from);
        s.drops=std::max(s.drops,p.strength*ease(0.f,20.f,x)*(1.f-ease(length-20.f,length,x)));
        s.wet=std::max(s.wet,ease(5.f,35.f,x)*(1.f-ease(length,length+75.f,x)));
    }
    return s;
}
inline std::string label(double m){
    const int minute=int(std::fmod(m,dayMinutes))/10*10;char out[32];
    std::snprintf(out,sizeof out,"%02d:%02d %s",minute/60,minute%60,summer(m)?"SUMMER":"WINTER");return out;
}
}
