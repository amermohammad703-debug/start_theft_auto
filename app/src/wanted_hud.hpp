#pragma once

namespace WantedHud {
// Presentation only. Time is read from the existing 60 Hz pursuit state.
enum class Star { hidden, closeHigh, closeLow, fadingHigh, fadingLow };
constexpr int nearEnd=150,closePeriod=30,fadePeriod=72;
constexpr float fadeDistance2=22.f*22.f;
constexpr Star sample(bool chasing,float squaredGap,int remaining,int lifetime){
    if(!chasing)return Star::hidden;
    const int elapsed=lifetime-remaining;
    if(squaredGap>=fadeDistance2||remaining<=nearEnd)
        return elapsed%fadePeriod<34?Star::fadingHigh:Star::fadingLow;
    return elapsed%closePeriod<16?Star::closeHigh:Star::closeLow;
}
}
