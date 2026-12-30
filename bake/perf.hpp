#pragma once
// On-screen speed readout and a self-running comparison test for a phone with no debugger.
#include <SDL.h>
#include <cstdio>
#include <mutex>
#include <string>
namespace perf{
// The laps cover the whole frame, so their sum is the frame time.
enum{Update,Prep,Shadow,Probe,Scene,Swap,Rest,People,Idle,Count};
enum{Normal,HalfRes,PlainLight,Parts,Modes};
enum{GpuShadow,GpuCity,GpuProps,GpuSky,GpuEffects,GpuMap,GpuShow,GpuCount};
inline double ms[Count]={},gpu[GpuCount]={};inline int ticks=0;inline long calls[2]={},verts[2]={};inline Uint64 at=0,gpuAt=0;
inline int mode=Normal;
// Where the triangles (and, in the BY PART test, the graphics time) go. Shadow casting is included in the triangles.
enum{ATown,AShore,ARidge,ALamps,APeople,ACars,AParked,AOther,Areas};
inline int cat=AOther;inline long area[Areas]={};inline double areaMs[Areas]={};inline int drawnPeople=0,drawnCars=0;
inline double since_(Uint64&mark){const auto now=SDL_GetPerformanceCounter();const double d=mark?double(now-mark)*1000./SDL_GetPerformanceFrequency():0.;mark=now;return d;}
inline void lap(int slot){ms[slot]+=since_(at);}
// Parts mode only: the caller waits for the graphics chip first, then marks.
inline void gpuStart(){since_(gpuAt);}
inline void gpuLap(int slot){gpu[slot]+=since_(gpuAt);}
inline void gpuArea(int a){areaMs[a]+=since_(gpuAt);}
inline void reset(){for(double&v:ms)v=0;for(double&v:gpu)v=0;for(long&v:area)v=0;for(double&v:areaMs)v=0;ticks=0;calls[0]=calls[1]=verts[0]=verts[1]=0;}
inline std::mutex lock;inline std::string live,result;
inline std::string text(){std::lock_guard<std::mutex>g(lock);return result.empty()?live:live+"\n"+result;}
inline bool testing=false;inline int frames=0;inline Uint64 since=0,testSince=0;inline std::string table;
inline void startTest(){testing=true;mode=Normal;frames=0;reset();testSince=SDL_GetPerformanceCounter();since=testSince;std::lock_guard<std::mutex>g(lock);result="TEST running, do not touch the screen (about 30 seconds)";table.clear();}
inline void frame(int w,int h){
    const auto now=SDL_GetPerformanceCounter();const double freq=double(SDL_GetPerformanceFrequency());
    if(!since)since=now;
    char line[240];
    if(testing){
        static const char*names[Modes]={"NORMAL","HALF resolution","PLAIN (no lighting)","BY PART"};
        const double t=double(now-testSince)/freq;
        if(t<2.){frames=0;reset();since=now;return;} // let the change settle
        ++frames;
        if(t<7.)return;
        const double secs=double(now-since)/freq,n=frames;
        if(mode==Parts)std::snprintf(line,sizeof line,"BY PART ms: shadow %.0f, city %.0f, props %.0f, sky %.0f, effects %.0f, map %.0f, show %.0f",gpu[0]/n,(gpu[1]+areaMs[0]+areaMs[1]+areaMs[2]+areaMs[3]+areaMs[4]+areaMs[5]+areaMs[6]+areaMs[7])/n,gpu[2]/n,gpu[3]/n,gpu[4]/n,gpu[5]/n,gpu[6]/n);
        else std::snprintf(line,sizeof line,"%s: %.1f fps  %dx%d  (%.0f ms: game %.0f, people %.0f, prep %.0f, shadow %.0f, scene %.0f, wait %.0f, other %.0f)",names[mode],n/secs,w,h,1000.*secs/n,ms[Update]/n,ms[People]/n,ms[Prep]/n,ms[Shadow]/n,(ms[Scene]+ms[Probe])/n,ms[Swap]/n,ms[Rest]/n);
        table+=line;table+="\n";
        if(mode==Parts){std::snprintf(line,sizeof line,"AREAS ms: town %.0f, shore+beach %.0f, hill+ridge %.0f, lamps %.0f, people %.0f, cars %.0f, parked %.0f",areaMs[0]/n,areaMs[1]/n,areaMs[2]/n,areaMs[3]/n,areaMs[4]/n,areaMs[5]/n,areaMs[6]/n);table+=line;table+="\n";}
        frames=0;reset();testSince=since=now;
        if(mode+1<Modes){++mode;return;}
        testing=false;mode=Normal;
        std::lock_guard<std::mutex>g(lock);result="TEST done, please screenshot\n"+table;return;
    }
    ++frames;
    const double secs=double(now-since)/freq;
    if(secs<.7)return;
    const double n=frames;
    std::snprintf(line,sizeof line,"%.0f fps  %dx%d  |  ms: game %.0f  people %.0f  prep %.0f  draw %.0f  wait %.0f  other %.0f  idle %.0f",n/secs,w,h,ms[Update]/n,ms[People]/n,ms[Prep]/n,(ms[Shadow]+ms[Probe]+ms[Scene])/n,ms[Swap]/n,ms[Rest]/n,ms[Idle]/n);
    char tris[240];std::snprintf(tris,sizeof tris,"\nk tris: town %.0f  shore %.0f  ridge %.0f  lamps %.0f  people %.0f (%d)  cars %.0f (%d)  parked %.0f  other %.0f",
        area[0]/n/3000,area[1]/n/3000,area[2]/n/3000,area[3]/n/3000,area[4]/n/3000,drawnPeople,area[5]/n/3000,drawnCars,area[6]/n/3000,area[7]/n/3000);
    {std::lock_guard<std::mutex>g(lock);live=std::string(line)+tris;}
    frames=0;reset();since=now;
}
}
