#pragma once
#include "perf.hpp"
// GLES support and the touch/quality bridge for the Android build.
#include <SDL.h>
#include <atomic>
#include <cstring>
#include <mutex>
#include <string>

inline bool usingGles(){
    static const bool es=[]{const char*v=(const char*)glGetString(GL_VERSION);return v&&std::strstr(v,"OpenGL ES");}();
    return es;
}
// Same shader text on both APIs; only the header differs.
inline std::string shaderText(const char*source){
    std::string s=source;
    if(!usingGles())return s;
    const auto at=s.find("#version 330 core");
    if(at!=std::string::npos)s.replace(at,17,"#version 310 es\nprecision highp float;\nprecision highp int;\nprecision highp sampler2D;\nprecision highp samplerCube;");
    return s;
}
// The film look: teal shadows, warm highlights, a little more contrast. Applied as scene shaders
// write their colour, so it costs no extra pass. HUD, map and light effects are left alone.
// Off in retained test fixtures so their pixels stay comparable.
inline bool colorGrade=true;
inline std::string graded(std::string s){
    const auto mark=s.find("//graded");const auto out=s.find("out vec4 ",mark==std::string::npos?0:mark);
    const auto main=s.find("void main(");
    if(!colorGrade||mark==std::string::npos||out==std::string::npos||main==std::string::npos)return s;
    const std::string name=s.substr(out+9,s.find(';',out)-out-9);
    s.replace(main,10,"void scene(");
    s+="\nvoid main(){scene();vec3 a=clamp("+name+".rgb,0.,1.);vec3 c=mix(a,a*a*(3.-2.*a),.45);"
       "float l=dot(c,vec3(.2126,.7152,.0722));c=mix(vec3(l),c,1.12);"
       "c+=vec3(-.035,.020,.055)*(1.-l)*(1.-l)+vec3(.065,.015,-.055)*l*l;"+name+".rgb=clamp(c,0.,1.);}\n";
    return s;
}
inline GLuint sourceShader(GLuint shader,const char*source){
    const std::string s=graded(shaderText(source));const char*p=s.c_str();glShaderSource(shader,1,&p,nullptr);return shader;
}
inline void setDrawBuffer(GLenum buffer){glDrawBuffers(1,&buffer);}

struct TouchInput{
    std::atomic<float> steer{0},forward{0},lookX{0},lookY{0};
    std::atomic<int> held{0},pressed{0},quality{1},state{0};
    std::atomic<bool> blur{true}; // the 120 km/h edge blur, with its off switch
    std::mutex mapLock;bool mapTap=false;float mapX=0,mapY=0;
};
inline TouchInput touch;
enum{TouchBrake=1,TouchRun=2,TouchGlance=4,TouchLeft=8,TouchRight=16,TouchGas=32,TouchReverse=64};
enum{PressEnter=1,PressLeft=2,PressRight=4,PressHazard=8,PressWipers=16,PressMap=32};
struct QualityLevel{int shadow,probe;};
inline constexpr QualityLevel qualityLevels[3]={{1024,96},{1536,192},{2048,256}};

#ifdef __ANDROID__
#include <jni.h>
#define GAME_JNI(ret,name) extern "C" JNIEXPORT ret JNICALL Java_com_starttheftauto_librw_GameActivity_##name
GAME_JNI(void,nativeStick)(JNIEnv*,jclass,jfloat x,jfloat y){touch.steer=x;touch.forward=y;}
GAME_JNI(void,nativeHeld)(JNIEnv*,jclass,jint bits){touch.held=bits;}
GAME_JNI(void,nativePress)(JNIEnv*,jclass,jint bit){touch.pressed|=bit;}
GAME_JNI(void,nativeLook)(JNIEnv*,jclass,jfloat x,jfloat y){touch.lookX=touch.lookX+x;touch.lookY=touch.lookY+y;}
GAME_JNI(void,nativeMapTap)(JNIEnv*,jclass,jfloat x,jfloat y){std::lock_guard<std::mutex>g(touch.mapLock);touch.mapTap=true;touch.mapX=x;touch.mapY=y;}
GAME_JNI(void,nativeQuality)(JNIEnv*,jclass,jint q){touch.quality=q<0?0:q>2?2:q;}
GAME_JNI(void,nativeBlur)(JNIEnv*,jclass,jboolean on){touch.blur=on;}
GAME_JNI(jstring,nativePerf)(JNIEnv*env,jclass){return env->NewStringUTF(perf::text().c_str());}
GAME_JNI(jint,nativeState)(JNIEnv*,jclass){return touch.state;}
#endif
