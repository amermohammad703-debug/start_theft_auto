#pragma once
// Frame-rate first: all lighting is worked out once per corner in the vertex shader and
// the pixel shader is a texture fetch. No sun shadows, reflections or per-pixel detail.
inline constexpr const char* fastVSBody=R"GL(
{
 int material=surface==30||surface==31?0:surface==12?2:surface==13?10:((surface>=14&&surface<=17)||surface==24||surface>=28)?7:surface>=25?3:surface;
 vec3 N=n,V=eye-w;float dist=length(V);V/=max(dist,.001);
 vec3 tint=col;
 if(material==4)tint*=paintTint;
 if(flesh==1&&material==8)tint*=wear;else if(flesh==2&&material==8)tint=mix(tint,vec3(dot(tint,vec3(.3,.55,.15)))*wear,step(.001,abs(wear.r-wear.g)+abs(wear.g-wear.b)));else if(flesh==4)tint*=wear;
 if(streetMaterials!=0&&(surface==3||material==9)&&abs(N.y)<.28&&w.y>.73){
  float k=fract(sin(dot(floor(col*41.),vec3(12.99,78.23,37.71)))*43758.55);
  vec3 tone=k<.2?vec3(1.62,.82,.58):k<.4?vec3(1.55,1.30,.72):k<.6?vec3(.62,1.05,1.12):k<.8?vec3(1.50,1.45,1.34):vec3(.68,.72,.98);
  tint*=pow(tone,vec3(.47));
 }
 if(material==1&&daylight!=0&&N.y>.9)tint=mix(tint,vec3(dot(tint,vec3(.25,.6,.15)))*vec3(.9,1.,1.14),.8*(1.-.6*dusk));
 float nl=max(dot(N,sun),0.);
 vec3 light=mix(vec3(.34,.394,.455),vec3(.125,.174,.265),dusk)*(.54+.46*max(0.,N.y))+mix(vec3(.13,.111,.084),vec3(.031,.025,.031),dusk)*(1.-max(N.y,0.));
 vec3 direct=mix(vec3(1.13,.91,.69),vec3(.19,.085,.047),dusk)*nl*.9;
 vec3 shadeOnly=airState.x>.5?light*airAmbient:light;
 light=airState.x>.5?light*airAmbient+direct*airDirect:light+direct;
 vec3 withSun=light;
 bool groundPixels=level==2&&n.y>.7&&w.y<.6;
 if(bulbs>.001&&!groundPixels)for(int i=0;i<localLampCount;i++){
  vec3 L=localLamp[i].xyz-w;float sq=dot(L,L);
  if(L.y<=.09||sq>=240.)continue;
  vec3 dir=L*inversesqrt(sq);
  light+=vec3(1.,.66,.32)*bulbs*localLamp[i].w*smoothstep(.12,.80,dir.y)*(1.-smoothstep(70.,240.,sq))*(.3+.7*max(0.,dot(N,dir)))*42./(13.+sq);
 }
 for(int i=0;i<headlightCount;i++){
  vec3 D=w-headShape[i].xyz;vec4 aim=headDirection[i];float s=dot(D.xz,aim.xy),side=dot(D.xz,vec2(aim.y,-aim.x));
  if(s<=.025||s>=18.||abs(side)>1.3+s*.26||abs(D.y)>1.85)continue;
  light+=vec3(1.,.89,.72)*headShape[i].w*1.3/(1.+s*s*.02)*(1.-s/18.);
 }
 // Where shadows are drawn, sunlit faces turn warmer and shade cooler so forms read.
 float warm=level>=1&&daydepth!=0?clamp((1.-dusk*1.35)*(1.-airState.y),0.,1.):0.;
 float open_=smoothstep(.02,.22,nl);
 vec3 unlit=max(light-(withSun-shadeOnly)*.9,vec3(0))*mix(vec3(1),vec3(.80,.90,1.12),warm);
 light*=mix(vec3(1),mix(vec3(.80,.90,1.12),vec3(1.42,1.27,1.06),open_),warm);
 vLight=tint*pow(light/(1.+light*.14),vec3(.46));
 // In shadow only the sun is lost; lamps stay.
 vShadow=pow(min(unlit/max(light,vec3(.001)),vec3(1)),vec3(.46));
 vEmit=vec3(0);
 float nv=max(dot(N,V),0.);
 if(material==4){
  vec3 R=reflect(-V,N);float g=1.-nv,s=max(dot(R,sun),0.);s*=s;s*=s;s*=s;
  vEmit+=mix(vec3(.55,.62,.74),vec3(.14,.16,.28),dusk)*g*g*.55*smoothstep(-.1,.2,R.y)+vec3(.8,.72,.55)*s*s*(1.-dusk)*.6;
 }
 if(surface==12||surface==13)vEmit=vec3(1.,.82,.45)*bulbs;
 if(surface==32)vEmit=vec3(.80,.46,.17)*bulbs;
 if(surface==14)vEmit=vec3(1.,.93,.80)*vehicleLenses.x*.8;
 if(surface==15)vEmit=vec3(.45,.02,.01)*vehicleLenses.y+vec3(.8,.08,.05)*vehicleLenses.z;
 if(surface==16||surface==17||surface==24){
  float signal=vehicleLenses.w;bool reverse=signal>2.5;if(reverse)signal-=4.;
  if((surface==16&&signal>0.)||(surface==17&&(signal<0.||signal>1.5)))vEmit=vec3(.9,.45,.02);
  if(surface==24&&reverse)vEmit=vec3(.8);
 }
 if(surface==28||surface==29)vEmit=(surface==28?vec3(1.,.08,.1):vec3(.1,.35,1.))*policeLens[surface-28];
 if(surface>=18&&surface<=23){int k=surface-18,aspect=k<3?junctionAspect.x:junctionAspect.y;if(k%3==aspect)vEmit=aspect==0?vec3(1.,.15,.1):aspect==1?vec3(1.,.65,.1):vec3(.1,.95,.5);}
 // Film pass (on approval only): darker wall feet, free because it is worked out per corner.
 if(cine!=0&&abs(N.y)<.35&&material!=4&&flesh==0&&surface!=30)vLight*=mix(.68,1.,smoothstep(0.,2.8,w.y));
 vec3 air=airState.x>.5?airScatter:mix(vec3(.46,.45,.43),vec3(.113,.158,.243),dusk);
 vFog=(1.-exp(-max(0.,dist-10.)*(airState.x>.5?mix(.0046,.0105,airState.y):.0048)))*.86;
 vAir=pow(air/(1.+air*.29),vec3(.46));
 // Haze over the far town, where the small fittings are no longer drawn. The towers, drawn at 100, stay clear above it.
 if(haze!=0)vFog=1.-(1.-vFog)*(1.-.14*smoothstep(45.,100.,dist))*(1.-.24*smoothstep(95.,180.,dist));
 if(cine!=0)vAir+=vec3(.13,.075,.020)*pow(max(dot(-V,sun),0.),3.)*(1.-dusk);
 if(surface==30){vLight=mix(vec3(.05,.24,.30),vec3(.02,.07,.12),dusk);
  vLight=mix(vLight,mix(vec3(.085,.165,.19),vec3(.03,.06,.09),dusk),airState.y); // a grey sea under a grey sky
  if(w.y>-.395){ // a swell: faces toward the light brighten a little, only the tops catch some foam
   vLight*=clamp(1.+dot(n.xz,vec2(.85,.55))*.9,.82,1.2);vLight=mix(vLight,vec3(.42,.48,.52)*mix(1.,.45,dusk),.22*smoothstep(.27,.36,w.y+.40));}}
 // Night haze: the far end of the street softens into the air.
 if(fxLevel>0){vFog=1.-(1.-vFog)*(1.-.24*dusk*smoothstep(7.,75.,dist));vAir+=vec3(.022,.017,.020)*dusk;}
}
)GL";
inline constexpr const char* fastVSHead=R"GL(uniform int haze,cine,fxLevel,level,daydepth,greenery,daylight,streetMaterials,flesh,localLampCount,headlightCount;
uniform vec3 eye,sun,paintTint,wear,airAmbient,airDirect,airScatter;uniform vec2 policeLens;uniform float dusk,bulbs;uniform vec4 airState,vehicleLenses;
uniform ivec2 junctionAspect;uniform vec4 localLamp[8],headShape[3],headDirection[3];
out vec3 vLight,vShadow,vEmit,vAir;out float vFog;
)GL";
inline constexpr const char* fastFS=R"GL(#version 330 core
//graded
in vec3 w,n,col,lp,vLight,vShadow,vEmit,vAir;in vec2 texuv;in vec4 sv;in float vFog;flat in int surface;
uniform sampler2D albedo,shadowMap;uniform int useTex,glassMode,plainLight,nightlife,level,daydepth,localLampCount;uniform float dusk,bulbs;
uniform vec4 localLamp[8];uniform vec3 sun;
out vec4 outColor;
uniform int fxLevel;uniform sampler2D wearTile;
uniform float calm; // 0..1 at very high speed: the road loses its fine grain, fading in step with the blur
float boxGap(vec2 p,vec2 lo,vec2 hi){return length(max(max(lo-p,p-hi),vec2(0)));}
// Worn surfaces from one small tiling picture: r broad patches, g grain, b cracks and scratches, a speckle.
void weather(inout vec3 C){
 if(surface==1&&n.y>.9){
  vec4 a=texture(wearTile,w.xz/11.),b=texture(wearTile,w.zx/3.7);
  C*=1.+(b.a-.5)*.42+(a.g-.5)*.34;
  C*=1.-.24*smoothstep(.60,.68,a.r);
  C*=1.-.50*a.b*smoothstep(.42,.62,texture(wearTile,w.xz/53.).r);
 }else if(surface==2&&n.y>.9){
  vec4 a=texture(wearTile,w.xz/7.3);
  C*=1.+(a.g-.5)*.22-.24*smoothstep(.56,.74,a.r);
  C*=1.-.30*a.b*smoothstep(.45,.65,texture(wearTile,w.xz/41.).r);
 }else if((surface==2||surface==3)&&abs(n.y)<.3){
  vec2 f=vec2(abs(n.x)>abs(n.z)?w.z:w.x,w.y);
  vec4 a=texture(wearTile,f/8.),s=texture(wearTile,vec2(f.x/2.6,f.y/19.));
  float low=1.-smoothstep(.2,1.9,w.y);
  C*=1.+(a.g-.5)*.26-.22*smoothstep(.52,.72,s.r)-.18*low*a.r;
  C=mix(C,C*vec3(1.05,.66,.42),smoothstep(.56,.70,a.r)*(.35+.65*low));
 }else if(surface==4){
  vec2 f=vec2((lp.z+lp.x)*.45,(lp.y+.12*lp.z)*5.);
  float scratch=texture(wearTile,f).b*smoothstep(.58,.70,texture(wearTile,vec2(lp.z,lp.y+lp.x)*.37).r);
  C+=vec3(.30,.28,.26)*scratch*(1.-.55*dusk);
 }
}
float shadowAt(vec2 uv,float z){return step(z,texture(shadowMap,uv).r);}
uniform int cine,softShadow;uniform float seaTime;uniform vec3 eye;
vec3 water(vec3 body){
 float t=seaTime;
 vec4 a=texture(wearTile,w.xz/23.+vec2(t*.013,t*.005)),b=texture(wearTile,w.zx/8.3-vec2(t*.026,t*.019));
 vec3 M=normalize(vec3((a.r-.5)*.55+(b.g-.5)*.40,1.,(a.g-.5)*.40+(b.r-.5)*.55));
 vec3 V=normalize(eye-w),R=reflect(-V,M);
 float fres=.04+.96*pow(1.-clamp(dot(M,V),0.,1.),4.);
 vec3 sky=mix(mix(vec3(.74,.78,.82),vec3(.30,.50,.78),clamp(R.y*2.2,0.,1.)),mix(vec3(.20,.21,.30),vec3(.05,.07,.16),clamp(R.y*2.,0.,1.)),dusk);
 float g=max(dot(R,sun),0.);
 vec3 c=body*(.82+.36*a.r)+vec3(0.,.012,.018)*(b.r-.5)*8.;
 return mix(c,sky,clamp(fres*.85,0.,.75))+vec3(1.,.86,.62)*(pow(g,110.)*1.1+pow(g,14.)*.10)*(1.-dusk*.8);
}
void main(){
 if(glassMode!=0){outColor=vec4(vec3(.06,.10,.13),glassMode==1?.34:.26);return;}
 vec3 base=useTex!=0?texture(albedo,texuv).rgb:vec3(1);
 if(plainLight==1){outColor=vec4(col*base,1);return;}
 vec3 C=base*vLight;
 // Sun shadows from MEDIUM up.
 if(level>=1){
  vec3 p=sv.xyz*.5+.5;
  if(all(greaterThan(p,vec3(.001)))&&all(lessThan(p,vec3(.999)))){
   float nl=max(dot(n,sun),0.),z=p.z-(daydepth!=0?.00125+.0026*(1.-nl):.00048+.00115*(1.-nl)),s;
   if(softShadow!=0){vec2 sz=vec2(textureSize(shadowMap,0)),q=p.xy*sz-.5,f=fract(q),o=(floor(q)+.5)/sz,d=1./sz;
    s=mix(mix(shadowAt(o,z),shadowAt(o+vec2(d.x,0.),z),f.x),mix(shadowAt(o+vec2(0.,d.y),z),shadowAt(o+d,z),f.x),f.y);}
   else if(level==1)s=shadowAt(p.xy,z);
   else{vec2 d=vec2(.9)/vec2(textureSize(shadowMap,0));
    s=.25*(shadowAt(p.xy+d,z)+shadowAt(p.xy-d,z)+shadowAt(p.xy+vec2(d.x,-d.y),z)+shadowAt(p.xy+vec2(-d.x,d.y),z));}
   C*=mix(vShadow,vec3(1),s);
  }
 }
 if(cine!=0&&surface==30)C=water(C);
 // Paving slabs on the pavements.
 if(surface==2&&n.y>.95&&w.y>.04&&w.y<.16&&calm<.999){
  vec2 size=vec2(.78,.73),g=w.xz/size,f=fract(g),slab=floor(g);
  vec2 fw=fwidth(w.xz);float blur=max(fw.x,fw.y),keep=1.-smoothstep(.05,.16,blur);
  float joint=min(min(f.x,1.-f.x)*size.x,min(f.y,1.-f.y)*size.y);
  float tone=fract(sin(dot(slab,vec2(12.9898,78.233)))*43758.5453);
  C*=1.+((tone-.5)*.16-.32*(1.-smoothstep(.008,.014+blur,joint)))*keep*(1.-calm);
 }
 // Round lamp pools on the ground, HIGH only.
 if(level==2&&bulbs>.001&&n.y>.7&&w.y<.6){
  float pool=0.;
  for(int i=0;i<localLampCount;i++){vec3 L=localLamp[i].xyz-w;float sq=dot(L,L);if(L.y>.09&&sq<240.)pool+=localLamp[i].w*(1.-smoothstep(70.,240.,sq))*40./(12.+sq);}
  C+=base*col*vec3(.95,.66,.34)*min(pool*bulbs,2.2);
 }
 bool road=n.y>.9&&(surface==1||surface==2);
 if(fxLevel>0&&!(road&&calm>=.999)){vec3 plain=C;weather(C);if(road)C=mix(C,plain,calm);}
 C+=vEmit;
 // Lit shop and upstairs windows after dark.
 if(nightlife!=0&&surface==3&&dusk>.52&&useTex!=0&&textureSize(albedo,0).x==512){
  vec2 p=texuv*vec2(512.,341.);
  bool shop=p.y>232.&&p.y<311.&&((p.x>29.&&p.x<175.)||(p.x>201.&&p.x<291.)||(p.x>319.&&p.x<481.));
  vec2 u=vec2(mod(p.x-45.,121.),mod(p.y-35.,58.));
  bool room=p.x>45.&&p.x<473.&&p.y>35.&&p.y<126.&&u.x<64.&&u.y<32.;
  if(shop||room)C+=vec3(.62,.44,.20)*smoothstep(.52,.86,dusk)*(.35+base.g);
  // Glow: lit windows spill onto the wall around them.
  if(fxLevel>0){
   float gap=min(min(boxGap(p,vec2(29,232),vec2(175,311)),boxGap(p,vec2(201,232),vec2(291,311))),boxGap(p,vec2(319,232),vec2(481,311)));
   float k=clamp(floor((p.x-16.)/121.),0.,3.),r=step(80.,p.y);
   gap=min(gap,boxGap(p,vec2(45.+121.*k,35.+58.*r),vec2(109.+121.*k,67.+58.*r)));
   C+=vec3(.50,.31,.12)*exp(-gap/6.)*(gap>0.?.85:.28)*smoothstep(.52,.86,dusk);
  }
 }
 outColor=vec4(mix(C,vAir,vFog),1);
}
)GL";
inline constexpr const char* fastSkyFS=R"GL(#version 330 core
//graded
in vec2 uv;uniform vec3 front,right,up,sun;uniform vec2 ext,drift;uniform float dusk,overcast,clouds;uniform sampler2D cloudTile;out vec4 outColor;
uniform int cine;
// A painted stand-in for a photographed sky: deep zenith, hazy horizon, sun, two cloud layers.
vec3 film(vec3 d){
 float h=clamp(d.y,0.,1.),s=max(dot(d,sun),0.);
 float toward=max(dot(normalize(d.xz+vec2(1e-5)),normalize(sun.xz)),0.);
 vec3 day=mix(vec3(.82,.80,.76),vec3(.46,.65,.88),smoothstep(0.,.17,h));
 day=mix(day,vec3(.13,.30,.64),smoothstep(.12,.75,h));
 day=mix(day,vec3(1.,.82,.60),toward*toward*(1.-smoothstep(.02,.30,h))*.65);
 vec3 eve=mix(mix(vec3(.34,.28,.42),vec3(.90,.44,.22),toward*toward),vec3(.06,.09,.22),smoothstep(.01,.32,h));
 vec3 c=mix(day,eve,dusk);
 float s2=s*s,s8=s2*s2*s2*s2,s64=s8*s8*s8*s8;
 c+=vec3(1.,.84,.55)*(s8*.22+s64*.38+smoothstep(.9993,.9997,s))*(1.-dusk*.85)*(1.-overcast);
 if(d.y>0.){
  vec2 uv_=d.xz/(d.y+.22);
  float a=texture(cloudTile,uv_*.19+drift).r,b=texture(cloudTile,uv_*.55+drift*1.7+vec2(.37,.11)).r;
  float n_=a*.72+b*.28,k=smoothstep(.47,.68,n_)*smoothstep(.015,.16,d.y);
  vec3 lit=mix(vec3(1.,.97,.92),vec3(.95,.55,.38),dusk),base=mix(vec3(.56,.65,.80),vec3(.15,.15,.28),dusk);
  c=mix(c,mix(lit,base,smoothstep(.55,.80,n_))+vec3(.20,.14,.07)*s8*(1.-dusk),k*.92);
 }
 return c;
}
void main(){
 vec3 d=normalize(front+right*(uv.x*2.-1.)*ext.x+up*(uv.y*2.-1.)*ext.y);
 float h=clamp(d.y*1.8,0.,1.);
 vec3 day=mix(vec3(.72,.76,.80),vec3(.32,.52,.78),h),night=mix(vec3(.20,.21,.30),vec3(.05,.07,.16),h);
 float g=max(dot(d,sun),0.);g*=g;g*=g;g*=g;
 vec3 c=mix(day,night,dusk)+vec3(.35,.22,.10)*g*(1.-dusk*.6);
 // One cloud picture, drifting; HIGH only.
 if(clouds>0.&&d.y>0.){
  float k=smoothstep(.45,.80,texture(cloudTile,d.xz/(d.y+.30)*.22+drift).r)*smoothstep(.02,.22,d.y)*clouds;
  c=mix(c,mix(vec3(.93,.92,.90),vec3(.11,.12,.18),dusk)*(1.-.35*overcast),k);
 }
 if(cine!=0)c=film(d);
 outColor=vec4(mix(c,vec3(dot(c,vec3(.3,.6,.1))),overcast*.6),1);
}
)GL";
