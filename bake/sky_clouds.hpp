#pragma once
#include <array>
#include <algorithm>
#include <cmath>
#include <cstdint>

namespace SkyClouds {
constexpr int side=256;
constexpr float period=1000.f; // One seamless tile; 2 east and 1 north over a full cycle.
enum class Layer : int { legacy, clear, clouds };
inline std::array<float,2> phase(double seconds){
    const double wrap=seconds/period-std::floor(seconds/period);
    return {float(2.*wrap),float(-wrap)};
}
inline float seed(int x,int y){
    uint32_t n=uint32_t(x)*0x8da6b343u^uint32_t(y)*0xd8163841u^0x973a0031u;
    n=(n^(n>>16))*0x7feb352du;n=(n^(n>>15))*0x846ca68bu;
    return float((n^(n>>16))>>8)*(1.f/16777215.f);
}
inline float noise(float u,float v,int repeat,int layer){
    const float a=u*repeat,b=v*repeat;const int x=int(a),y=int(b);
    const auto fade=[](float t){return t*t*(3.f-2.f*t);};
    const auto blend=[](float a,float b,float s){return a+(b-a)*s;};
    auto cell=[&](int i,int j){return seed(i%repeat+29*layer,j%repeat+17*layer);};
    const float s=fade(a-x),t=fade(b-y);
    return blend(blend(cell(x,y),cell(x+1,y),s),blend(cell(x,y+1),cell(x+1,y+1),s),t);
}
inline std::array<uint8_t,side*side> texture(){
    std::array<uint8_t,side*side> out{};
    for(int y=0;y<side;++y)for(int x=0;x<side;++x){
        const float u=(x+.5f)/side,v=(y+.5f)/side;
        const float value=.55f*noise(u,v,8,0)+.28f*noise(u,v,16,1)+.12f*noise(u,v,32,2)+.05f*noise(u,v,64,3);
        out[y*side+x]=uint8_t(std::lround(255.f*value));
    }
    return out;
}
}
