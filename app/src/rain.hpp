#pragma once

// Independent presentation clock. The pavement stays damp after the last drops.
struct RainState { float drops=0.f,wet=0.f,t=0.f; };
static RainState rainAtSeconds(float seconds){
    const float t=std::fmod(std::max(seconds,0.f),170.f);
    const auto ease=[](float a,float b,float x){const float f=std::clamp((x-a)/(b-a),0.f,1.f);return f*f*(3.f-2.f*f);};
    return {ease(8.f,18.f,t)*(1.f-ease(109.f,122.f,t)),ease(10.f,38.f,t)*(1.f-ease(119.f,157.f,t)),t};
}

// World-anchored cells, two drops per cell at different heights. Each drop is a
// tapered camera-facing ribbon. The depth buffer hides it behind cars and buildings.
static constexpr const char* rainVS=R"GL(#version 330 core
uniform mat4 view,projection;
uniform vec3 eye;
uniform vec2 pixels;
uniform float t,intensity,bold;
uniform int jetCount,steamCount,paperCount;
uniform vec4 papers[8],paperA[8],paperB[8];
uniform vec4 steam[4];
uniform float steamTime,steamLight,steamWet;
uniform vec4 jets[2];
out vec2 ribbon;
out float coverage;
out float water;
out float swirl;
out float paperShade;
float rnd(vec3 p){p=fract(p*.1031+p.zxy*.0419);p+=dot(p,p.yzx+31.31);return fract((p.x+p.y)*p.z);}
vec3 arc(vec3 source,float age,float lift,vec2 radial,float drift){
 return source+vec3(radial.x*age+drift*age*age,lift*age-6.55*age*age,radial.y*age);
}
void main(){
 int i=gl_VertexID/6,j=gl_VertexID%6;
 water=0.;swirl=0.;paperShade=1.;
 if(i<paperCount){
   vec4 origin=papers[i],a=paperA[i],b=paperB[i];
   float x=(j==0||j==3||j==5)?-1.:1.;
   float y=(j==2||j==4||j==5)?1.:-1.;
   vec3 world=origin.xyz+a.xyz*x+b.xyz*y;
   gl_Position=projection*view*vec4(world,1.);
   ribbon=vec2(x,y);coverage=origin.w;water=3.;swirl=a.w;paperShade=b.w;
   return;
 }
 i-=paperCount;
 // First slots are reserved from the rain capacity, not drawn in another pass.
 if(i<jetCount*88){
   int n=i%88;
   vec4 jet=jets[i/88];
   vec3 id=vec3(float(n)*1.21,jet.x,jet.z);
   float seed=rnd(id),age=jet.w;
   float life=1.-smoothstep(1.62,2.75,age);
   float rate=.47+.53*life;
   float phase=6.2831853*rnd(id+1.8);
   vec2 fan=vec2(cos(phase),sin(phase));
   bool core=n<38,splash=n>=75;
   bool stream=n<9;
   float vertical=splash?mix(1.15,2.35,seed):mix(6.25,8.85,seed);
   vertical*=rate;
   float horizontal=splash?mix(.7,2.05,seed):(core?mix(.085,.40,seed):mix(.40,1.50,seed));
   vec2 radial=fan*horizontal;
   float period=vertical*2./13.1;
   float stag=period*rnd(id+4.2);
   float u=stream?(.095+float(n)*.049+sin(age*11.+float(n)*2.)*.030):mod(age+stag,period);
   float spread=splash?.062:core?.135:.065;
   vec3 origin=jet.xyz+vec3(fan.x*spread*rnd(id+9.7),0.,fan.y*spread*rnd(id+9.7));
   if(splash)origin.xz+=fan*(.16+.41*seed)*smoothstep(.05,.42,age);
   float lag=stream?.146:splash?.044:core?.080:.046;
   vec3 a=arc(origin,max(0.,u-lag),vertical,radial,.13);
   vec3 b=arc(origin,u+lag*.66,vertical,radial,.13);
   b.y=max(b.y,jet.y+.008);
   vec4 A=projection*view*vec4(a,1.),B=projection*view*vec4(b,1.);
   float dist=length(origin-eye);
   coverage=(core?.92:splash?.52:.72)*life*smoothstep(0.,.13,age)*smoothstep(0.,.054,u)*
            (1.-smoothstep(period-.10,period,u))*(1.-smoothstep(19.,32.,dist));
   if(u>age||A.w<.30||B.w<.30||coverage<.003){gl_Position=vec4(2.,2.,2.,1.);ribbon=vec2(0.);return;}
   vec2 tang=(B.xy/B.w-A.xy/A.w)*pixels;
   vec2 normal=vec2(tang.y,-tang.x)/max(length(tang),.1);
   float across=(j==0||j==3||j==5)?-1.:1.;
   float along=(j==2||j==4||j==5)?1.:0.;
   vec4 pos=mix(A,B,along);
   float thick=stream?mix(4.8,7.9,seed):core?mix(2.75,5.1,seed):mix(1.30,3.15,seed);
   pos.xy+=across*normal/pixels*pos.w*thick*clamp(9./max(.2,dist),.45,1.7)*mix(1.,.58,along);
   gl_Position=pos;ribbon=vec2(across,along);water=1.;return;
 }
 int si=i-jetCount*88;
 if(si<steamCount*16){
   int k=si%16;
   vec4 flow=steam[si/16];
   vec3 id=vec3(flow.x,float(k)+.24,flow.z);
   float seed=rnd(id),ordinal=float(k)/16.;
   // Power-of-two periods keep a long-running clock continuous at its wrap.
   float age=fract(steamTime*.25+ordinal+rnd(id+4.)*.051);
   float windPhase=steamTime*.09817477+flow.z*.19;
   float sway=sin(windPhase+age*4.9+seed*2.2);
   float x=.66*age*age+sway*age*.30+(rnd(id+9.1)-.5)*(.09+age*.34);
   float y=(1.24+.60*flow.w)*pow(age,.86)+.11*age*sin(5.3*age+seed);
   float z=.35*age*age+sin(windPhase*2.+seed*2.4)*age*.20+(rnd(id+8.)-.5)*(.07+age*.26);
   float loft=.52+.48*steamLight;
   vec3 center=flow.xyz+vec3(x,y*loft,z);
   vec4 A=view*vec4(center,1.);
   float dist=length(center.xz-eye.xz);
   float breath=.72+.28*sin(windPhase*4.+flow.z*.38);
   coverage=flow.w*(.125+.205*steamLight)*breath*(.72+.28*seed)*
        smoothstep(0.,.13,age)*(1.-smoothstep(.52,1.,age))*
        (1.-smoothstep(17.,28.,dist))*smoothstep(.7,1.85,(projection*A).w)*(1.+steamWet*.12);
   if(coverage<.005){gl_Position=vec4(2.,2.,2.,1.);ribbon=vec2(0.);return;}
   float width=(.099+.69*pow(age,1.30))*mix(.71,1.12,seed);
   float height=(.21+.46*age)*mix(.85,1.24,seed);
   float across=(j==0||j==3||j==5)?-1.:1.;
   float along=(j==2||j==4||j==5)?1.:-1.;
   float lean=.23*sway*age+.12;
   A.xy+=vec2(across*width+along*height*lean,along*height);
   gl_Position=projection*A;ribbon=vec2(across,along);swirl=seed*6.28+age*2.6;water=2.;return;
 }
 int cell=i%361,layer=i/361;
 vec2 grid=floor(eye.xz/1.92)+vec2(cell%19-9,cell/19-9);
 vec3 id=vec3(grid,float(layer)*68.+12.);
 float seed=rnd(id),fall=6.5+rnd(id+3.1)*3.1;
 float y=mod(rnd(id+9.)*12.8-t*fall+float(layer)*6.4,12.8);
 float base=floor((eye.y-3.4)/12.8)*12.8;
 if(base+y<eye.y-3.4)base+=12.8;
 vec2 world=1.92*(grid+vec2(rnd(id+13.),rnd(id+21.)))+vec2(.16,-.095)*(12.8-y);
 vec3 a=vec3(world.x,base+y,world.y);
 float len=mix(.145,.345,seed);
 vec3 b=a+vec3(-.16,1.,.095)*len;
 vec4 A=projection*view*vec4(a,1.),B=projection*view*vec4(b,1.);
 vec2 delta=a.xz-eye.xz;
 float dist=length(delta);
 coverage=(.27+.42*seed)*smoothstep(.82,2.7,dist)*(1.-smoothstep(11.2,17.5,dist))*smoothstep(.12,.78,min(y,12.8-y));
 if(A.w<.34||B.w<.34||seed>mix(.18,.94,intensity)||dist>17.5||base+y<.09)coverage=0.;
 coverage*=smoothstep(0.,.45,intensity);
 if(coverage<.002){gl_Position=vec4(2.,2.,2.,1.);ribbon=vec2(0.);return;}
 vec2 tangent=(B.xy/B.w-A.xy/A.w)*pixels;
 vec2 normal=vec2(tangent.y,-tangent.x)/max(length(tangent),.1);
 float across=(j==0||j==3||j==5)?-1.:1.;
 float along=(j==2||j==4||j==5)?1.:0.;
 vec4 pos=mix(A,B,along);
 coverage=min(1.,coverage*(1.+.9*bold));
 pos.xy+=across*normal/pixels*pos.w*mix(1.15,2.04,seed)*(1.+.6*bold)*mix(1.,.36,along);
 gl_Position=pos;
 ribbon=vec2(across,along);
}
)GL";
static constexpr const char* rainFS=R"GL(#version 330 core
in vec2 ribbon;in float coverage;in float water;in float swirl;in float paperShade;uniform float dusk;out vec4 pixel;
void main(){
 if(water>2.5){
   vec2 uv=ribbon*.5+.5;
   bool scrap=swirl>.5;
   float tear=min(min(uv.x,1.-uv.x),min(uv.y,1.-uv.y));
   float foldEdge=(uv.y < .23 && uv.x>.77) ? (uv.y+1.-uv.x)*.45 : 1.;
   float chipped=scrap?(.043+.034*sin(uv.y*19.)+.019*sin(uv.x*27.)):.016;
   float edge=smoothstep(chipped,chipped+.025,min(tear,foldEdge));
   float head=step(.735,uv.y)*step(uv.y,.842)*step(.09,uv.x)*step(uv.x,.88);
   float text=step(.67,fract(uv.y*16.))*step(.10,uv.x)*step(uv.x,.90)*step(uv.y,.68)*step(.19,abs(fract(uv.x*2.)-.50)*2.);
   text*=1.-smoothstep(.35,1.02,fwidth(uv.y)*16.);
   float thumb=step(.53,uv.x)*step(uv.x,.89)*step(.34,uv.y)*step(uv.y,.64);
   vec3 news=mix(vec3(.74,.71,.62),vec3(.38,.36,.31),max(head*.95,max(text*.65,thumb*.76)));
   vec3 wrap=mix(vec3(.55,.48,.37),vec3(.68,.60,.45),.37+.24*sin(uv.y*15.+uv.x*7.));
   vec3 tint=(scrap?wrap:news)*paperShade*mix(vec3(1.),vec3(.62,.67,.73),dusk);
   pixel=vec4(tint*mix(.93,1.03,uv.x),coverage*edge);return;
 }
 if(water>1.5){
   float shape=length(ribbon+vec2(.11*sin(ribbon.y*4.9+swirl),.076*cos(ribbon.x*5.3+swirl)));
   float edge=1.-smoothstep(.10,.94,shape);
   float curl=.70+.30*sin(ribbon.y*5.7+ribbon.x*3.0+swirl)*cos(ribbon.x*4.1-ribbon.y*2.4);
   vec3 tint=mix(vec3(.79,.805,.79),vec3(.62,.665,.71),dusk);
   pixel=vec4(tint,coverage*edge*edge*curl);return;
 }
 float taper=smoothstep(0.,.15,ribbon.y)*(1.-smoothstep(.48,1.,ribbon.y));
 float core=1.-smoothstep(.0,.94,abs(ribbon.x));
 if(water>.5){pixel=vec4(mix(vec3(.78,.89,.92),vec3(.65,.79,.86),dusk),coverage*core*taper);return;}
 pixel=vec4(mix(vec3(.78,.84,.87),vec3(.58,.69,.78),dusk),coverage*core*taper);}
)GL";
