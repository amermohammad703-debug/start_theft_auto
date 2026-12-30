#pragma once
// Phone lighting: the same colours, sun, shadows, street detail and lamps as the full
// shader, cut to a size a mid-range mobile GPU can run. No per-pixel room tracing,
// street mirrors or layered road noise, and no discard (it disables hidden-surface rejection).
inline constexpr const char* meshLiteFS=R"GL(#version 330 core
//graded
in vec3 w,n,col,lp;in vec2 texuv;in vec4 sv;flat in int surface;
uniform sampler2D albedo,shadowMap;uniform samplerCube marketProbe;
uniform vec3 eye,sun,vehicle,person,paintTint,walkerSpot[9],wear,airAmbient,airDirect,airScatter,shopGlow;
uniform vec2 policeLens;uniform float dusk,bulbs,pavementWet,footY;uniform vec4 airState,vehicleLenses;
uniform int plainLight,useTex,walking,useProbe,glassMode,showWalkerContact[9],localLampCount,headlightCount;
uniform int daylight,facades,flesh,nightlife,daydepth,windows,roads,carGloss,carPads,streetMaterials,richness;
uniform vec4 carPad[6];uniform float carHeight[6];uniform float carSlope[6];
uniform ivec2 junctionAspect;uniform vec4 localLamp[8],headShape[3],headDirection[3];
out vec4 outColor;
float hash(vec2 a){vec3 p=fract(vec3(a.xyx)*.1031);p+=dot(p,p.yzx+33.33);return fract((p.x+p.y)*p.z);}
float noise(vec2 p){vec2 i=floor(p),f=fract(p);vec2 u=f*f*(3.-2.*f);return mix(mix(hash(i),hash(i+vec2(1,0)),u.x),mix(hash(i+vec2(0,1)),hash(i+1.),u.x),u.y);}
float shadowAt(vec2 uv,float z){return step(z,texture(shadowMap,uv).r);}
float shadowTerm(float nl){
 vec3 p=sv.xyz*.5+.5;if(any(lessThan(p,vec3(.001)))||any(greaterThan(p,vec3(.999))))return 1.;
 float z=p.z-(daydepth!=0?.00125+.0026*(1.-nl):.00048+.00115*(1.-nl));
 if(richness==0)return mix(.35,1.,shadowAt(p.xy,z));
 vec2 d=vec2(.9)/vec2(textureSize(shadowMap,0));
 float s=shadowAt(p.xy+d,z)+shadowAt(p.xy-d,z)+shadowAt(p.xy+vec2(d.x,-d.y),z)+shadowAt(p.xy+vec2(-d.x,d.y),z);
 return mix(.35,1.,s*.25);
}
vec3 environment(vec3 d){float k=clamp(d.y*.85+.12,0.,1.);return mix(mix(vec3(.61,.55,.45),vec3(.42,.54,.66),k),vec3(.235,.319,.451),dusk);}
vec3 facadeTone(vec3 plate){
 float k=fract(sin(dot(floor(plate*41.),vec3(12.99,78.23,37.71)))*43758.55);
 return k<.2?vec3(1.62,.82,.58):k<.4?vec3(1.55,1.30,.72):k<.6?vec3(.62,1.05,1.12):k<.8?vec3(1.50,1.45,1.34):vec3(.68,.72,.98);
}
void main(){
 if(plainLight==1){outColor=vec4(useTex==1?col*texture(albedo,texuv).rgb:col,1);return;}
 vec3 toEye=eye-w;float dist=length(toEye);vec3 V=toEye/max(dist,.001);vec3 N=normalize(n);
 if(glassMode==1||glassMode==2){
  float face=dot(N,V),g=1.-abs(face),grazing=g*g*g,nearSide=face>=0.?1.:.43;
  float opacity=(.105+.51*grazing)*mix(.60,1.,nearSide),fresnel=(.162+.46*grazing)*nearSide;
  vec3 reflected=environment(reflect(-V,face>=0.?N:-N))*fresnel;
  outColor=vec4(vec3(.125,.192,.23)*opacity+(glassMode==1?reflected:vec3(0)),opacity+(glassMode==1?.22*fresnel:0.));return;
 }
 int material=surface==30||surface==31?0:surface==12?2:surface==13?10:((surface>=14&&surface<=17)||surface==24||surface>=28)?7:surface>=25?3:surface;
 vec3 baseTex=useTex!=0?texture(albedo,texuv).rgb:vec3(1);
 vec3 A=pow(max(vec3(.008),col*baseTex*(material==4?paintTint:vec3(1.))),vec3(2.06));
 float rough=.84,shine=.023,env=.013,wet=0.;
 float near=1.-smoothstep(12.,34.,dist),mid=1.-smoothstep(30.,75.,dist);
 vec3 glow=vec3(0);
 if(material==1){
  float broad=noise(w.xz*.43),fine=noise(w.xz*19.);
  A*=mix(.76,1.09,broad)*(1.+(fine-.5)*.38*near);
  if(daylight!=0&&N.y>.9){
   A*=mix(.86,1.16,noise(w.xz*.135+55.));
   A=mix(A,dot(A,vec3(.21,.71,.08))*vec3(.76,.99,1.36),.92*(1.-.6*dusk));
  }
  float gutter=1.-smoothstep(0.,.86,min(abs(w.x-11.40),abs(w.x-21.02)));
  float tracks=max(1.-smoothstep(.1,.72,abs(w.x-13.4)),1.-smoothstep(.1,.72,abs(w.x-18.32)));
  A*=(1.-gutter*.30)*(1.-tracks*.10*(.5+broad));
  if(roads!=0&&N.y>.9&&w.y<.05&&richness>0){
   vec2 q=w.xz;float seal=1.-smoothstep(.004,.014,abs(noise(q*vec2(.42,.23))-.5));
   A*=1.-seal*.30*mid;
  }
  rough=.74;shine=.08;env=.018;
  if(pavementWet>0.&&N.y>.55){wet=pavementWet*mix(.47,1.,broad);A*=mix(vec3(1),vec3(.58,.62,.67),wet);rough=mix(rough,.27,wet);shine=mix(shine,.66,wet);env+=wet*.14;}
 }else if(material==2||material==3){
  float stain=noise(vec2(w.x+w.z,w.y*1.7)*.6);
  A*=mix(.73,1.16,stain);
  if(w.y<1.10&&abs(N.y)<.65)A*=mix(.72,1.,smoothstep(0.,1.1,w.y));
  if(material==3){
   float glass=smoothstep(.09,.11,baseTex.b-baseTex.r);env=.015+glass*.047;
   if(streetMaterials!=0&&surface==3&&useTex!=0&&abs(N.y)<.28){
    bool store=all(equal(textureSize(albedo,0),ivec2(512,341)));float keep=0.;
    if(store){
     vec2 p=texuv*vec2(512.,341.);keep=step(152.,p.y)*(1.-step(215.,p.y));
     float shop=step(29.,p.x)*step(p.x,175.)+step(201.,p.x)*step(p.x,291.)+step(319.,p.x)*step(p.x,481.);
     shop*=step(232.,p.y)*step(p.y,311.)*step(2.6,abs(p.x-102.))*step(2.6,abs(p.x-401.));
     float column=clamp(floor((p.x-38.)/121.),0.,3.),row=step(80.,p.y);vec2 u=p-vec2(45.+121.*column,35.+58.*row);
     float pane=step(2.,u.x)*step(u.x,65.)*step(2.,u.y)*step(u.y,33.)*step(1.2,abs(u.x-33.));
     glass=max(pane,shop);
     if(nightlife!=0&&dusk>.52){
      float on=smoothstep(.52,.86,dusk),seed=hash(vec2(dot(col,vec3(21.7,53.1,73.3)),column+row*4.+.5));
      vec3 tone=hash(vec2(seed,shop))<.6?vec3(1.,.66,.31):vec3(.75,.86,.74);
      float lum=dot(baseTex,vec3(.3,.6,.1));
      glow=(tone*(lum*lum*3.+.12)*shop+mix(vec3(.55,.27,.08),vec3(.62,.44,.20),seed)*pane*step(.44,seed)*(.6+lum*lum*14.))*on;
     }else if(windows!=0&&glass>.5){
      // Daytime panes: a dim shelved interior under a sky reflection that grows at a glance.
      float f=1.-clamp(dot(N,V),0.,1.),along=abs(N.x)>abs(N.z)?w.z:w.x;
      vec2 shelf=vec2(along*3.1,(w.y-.25)/.52);
      float item=hash(floor(shelf));
      vec3 room=vec3(.020,.017,.014)*(1.+w.y*.35);
      if(shop>.5&&w.y<2.05){
       vec3 goods=item<.3?vec3(.16,.04,.025):item<.55?vec3(.20,.13,.03):item<.75?vec3(.03,.09,.07):vec3(.16,.15,.13);
       if(step(.14,fract(shelf.y))*step(fract(shelf.y),.45+.4*item)*step(.12,fract(shelf.x))>0.)room=goods*.55;
       if(fract(shelf.y)<.10)room=vec3(.075,.048,.025);
      }
      A=room;glow=environment(reflect(-V,N))*(.07+.40*f*f);
     }
    }
    vec3 plaster=mix(vec3(.65,.70,.73),vec3(1.26,1.22,1.12),noise(vec2(w.x+w.z,w.y)*vec2(.29,1.51)));
    A*=mix(vec3(1),plaster*facadeTone(col),mid*(1.-glass)*(1.-keep));
   }
  }else if(N.y>.95&&w.y>.04&&w.y<.16&&daylight!=0){
   vec2 size=vec2(.78,.73),g=w.xz/size,f=fract(g);
   float joint=min(min(f.x,1.-f.x)*size.x,min(f.y,1.-f.y)*size.y);
   A*=mix(1.,mix(.78,1.17,hash(floor(g)+.37)),mid)*(1.-mid*.46*(1.-smoothstep(.006,.022,joint)));
   A*=1.+(noise(w.xz*11.)-.5)*.34*near;
  }
  if(material==2&&pavementWet>0.&&N.y>.82&&w.y<1.3){A*=1.-pavementWet*.16;env+=pavementWet*.018;}
 }else if(material==4){rough=.17;shine=1.15;env=.16;A=max(vec3(0),mix(vec3(dot(A,vec3(.21,.71,.08))),A,1.50))*.84*mix(.62,1.,smoothstep(.30,.62,lp.y));
  if(abs(lp.x)>.93&&lp.y>.40&&lp.y<1.02)A*=1.-.6*(1.-smoothstep(.006,.014,min(abs(lp.z+.22),abs(lp.z-.78))))*(1.-smoothstep(9.,26.,dist));
 }else if(material==5){rough=.19;shine=.68;env=.29;A*=.63;}
 else if(material==6){rough=.86;shine=.022;}
 else if(material==7){rough=.33;shine=.53;env=.11;}
 else if(material==8){rough=.80;shine=.043;
  if(flesh==1){rough=.50;shine=.09;A*=vec3(1.08,.99,.93)*wear;}
  else if(flesh==2){bool denim=A.b>A.r*1.12;if(denim){A*=vec3(.93,1.,1.11);}else{rough=.36;shine=.19;if(abs(wear.r-wear.g)+abs(wear.g-wear.b)>.001)A=vec3(dot(A,vec3(.30,.55,.15)))*wear;else A*=wear;}}
  else if(flesh==3){rough=.34;shine=.11;A*=.78;}
  else if(flesh==4){rough=.45;A*=.82*wear;}
 }else if(material==9){
  float row=floor(w.y*7.2);vec2 m=vec2((w.x+w.z)*2.9+.5*mod(row,2.),w.y*7.2),f=fract(m);
  float mortar=max(1.-smoothstep(.028,.066,min(f.x,1.-f.x)),1.-smoothstep(.04,.11,min(f.y,1.-f.y)));
  A*=mix(1.,mix(.71,1.17,hash(floor(m))),mid);
  A=mix(A,vec3(.27,.235,.19),mortar*.45*near);
  if(streetMaterials!=0&&abs(N.y)<.17&&w.y>.73){
   A*=mix(vec3(.62,.69,.73),vec3(1.29,1.10,.90),noise(vec2(abs(N.x)>abs(N.z)?w.z:w.x,w.y)*vec2(.64,.93)));
   A*=facadeTone(col)*mix(1.,1.34,dusk);
  }
 }else if(material==10){A*=1.-smoothstep(.61,.83,noise(w.xz*26.))*.42;}
 else if(material==11){rough=.52;shine=.25;env=.06;}
 if(daylight!=0&&(material==2||material==3||material==9)&&abs(N.y)<.3&&w.y>0.&&w.y<1.5)A*=mix(.52,1.,smoothstep(.04,.95,w.y));
 // Ledges, piers and cornices on the plain masonry blocks.
 if(facades!=0&&material==9&&abs(N.y)<.17&&w.y>.73){
  float run=abs(N.x)>abs(N.z)?w.z:w.x;
  float across=fract(run/2.25),level=fract((w.y-1.74)/2.9);
  float trim=step(.93,level)+step(abs(across-.5),.37)*step(.79,level)*step(level,.85);
  float shade=step(.86,level)*step(level,.93)*.6;
  float far_=1.-smoothstep(55.,120.,dist);
  A=mix(A,vec3(.40,.35,.265),min(trim,1.)*far_*.86);A*=1.-shade*far_;
 }
 float nl=max(dot(N,sun),0.);float vis=shadowTerm(nl);
 if(airState.x>.5)vis=mix(vis,1.,airState.y*.67);
 vec3 ambient=mix(vec3(.34,.394,.455),vec3(.125,.174,.265),dusk)*(.54+.46*max(0.,N.y))+mix(vec3(.13,.111,.084),vec3(.031,.025,.031),dusk)*(1.-max(N.y,0.));
 float contact=1.;
 if((material==1||material==2)&&N.y>.60){
  if(carGloss==0){contact*=mix(.64,1.,smoothstep(.12,1.52,length((w.xz-vehicle.xz)*vec2(.92,.53))));}
  else for(int k=0;k<carPads;k++){
   vec2 rel=w.xz-carPad[k].xy,fwd=carPad[k].zw;
   if(dot(rel,rel)>9.)continue;
   if(abs(w.y-carHeight[k]-carSlope[k]*clamp(dot(rel,fwd),-1.9,1.9))>.22)continue;
   vec2 q=vec2(abs(dot(rel,vec2(fwd.y,-fwd.x)))-.58,abs(dot(rel,fwd))-1.88);
   contact*=mix(.14,1.,smoothstep(-.30,.66,length(max(q,0.))+min(max(q.x,q.y),0.)-.30));
  }
  if(walking==1)contact*=mix(.55,1.,smoothstep(.035,.45,length(w.xz-person.xz)));
  for(int j=0;j<9;j++)if(showWalkerContact[j]==1){vec2 d=w.xz-walkerSpot[j].xz;if(dot(d,d)<.36&&abs(w.y-walkerSpot[j].y)<.11)contact*=mix(.55,1.,smoothstep(.065,.55,length(d)));}
 }
 vec3 warmSun=mix(vec3(1.13,.91,.69),vec3(.19,.085,.047),dusk)*nl*vis;
 vec3 light=ambient*mix(.87,1.,vis);
 light=airState.x>.5?light*airAmbient+warmSun*airDirect:light+warmSun;
 float lit=smoothstep(.0,.34,nl*vis);
 if(daydepth!=0){
  float clear_=clamp((1.-dusk*1.35)*(1.-airState.y),0.,1.);
  light*=mix(vec3(1),mix(vec3(.55,.65,.90),vec3(1.42,1.27,1.04),smoothstep(.40,.98,vis)*smoothstep(.02,.22,nl)),clear_);
  if(abs(N.y)<.3&&flesh==0&&material!=4&&material!=5&&material!=7)light*=mix(1.,mix(.66,1.,smoothstep(.05,3.4,w.y)),clear_);
 }
 if(daylight!=0&&airState.x>.5){
  float clear=clamp((1.-dusk)*(1.-airState.y)*(1.-min(1.,airState.z*1.35)),0.,1.);
  light*=mix(vec3(1),mix(vec3(.76,.88,1.12),vec3(1.24,1.11,.93),lit),clear);
 }
 if(bulbs>.001){
  for(int i=0;i<localLampCount;i++){
   vec3 L=localLamp[i].xyz-w;float sq=dot(L,L);
   if(L.y<=.09||sq>=240.)continue;
   vec3 dir=L*inversesqrt(sq);
   light+=vec3(1.,.66,.32)*bulbs*localLamp[i].w*(smoothstep(.48,.92,dir.y)*(1.-smoothstep(25.,72.,sq))*27./(7.+sq)+smoothstep(.12,.80,dir.y)*(1.-smoothstep(70.,240.,sq))*30./(13.+sq))*(.15+.85*max(0.,dot(N,dir)));
  }
 }
 for(int i=0;i<headlightCount;i++){
  vec3 D=w-headShape[i].xyz;if(dot(D.xz,D.xz)>361.)continue;
  vec4 aim=headDirection[i];float s=dot(D.xz,aim.xy),side=dot(D.xz,vec2(aim.y,-aim.x));
  if(s<=.025||s>=18.||abs(side)>1.3+s*.26||abs(D.y)>1.85)continue;
  float spread=.20+s*.156,limit=side<0.?aim.z:aim.w;
  float beam=headShape[i].w*3.10*smoothstep(.025,1.05,s)/(1.+s*s*.041)*max(.29*max(N.y,0.),max(0.,dot(N,-normalize(vec3(D.x,min(-.6,D.y),D.z)))))
   *(1.-smoothstep(spread*.43,spread,abs(abs(side)-(.53+min(s,13.)*.021))))*(1.-smoothstep(.07,.53+max(0.,-D.y)*.28,max(0.,D.y+s*.045)))*(1.-smoothstep(max(0.,limit-3.),limit,s));
  light+=vec3(1.,.89,.72)*beam;
 }
 float nv=clamp(dot(N,V),0.,1.),g=1.-nv,fres=g*g*g;
 float spec=shine>.03?pow(max(dot(N,normalize(V+sun)),0.),mix(98.,6.,rough))*shine*mix(.49,1.40,fres)*vis*nl*(1.-dusk*.90):0.;
 vec3 R=reflect(-V,N);
 vec3 refl=environment(R)*env*(.10+.90*fres);
 if(carGloss!=0&&material==4){
  vec3 above=mix(vec3(.82,.84,.86),vec3(.20,.24,.36),dusk)*(1.-.45*airState.y);
  vec3 mirror=mix(vec3(.040,.034,.028),mix(above,environment(R)*.72,smoothstep(.02,.42,R.y)),smoothstep(-.09,.05,R.y));
  if(useProbe==1&&richness>0)mirror=mix(mirror,pow(textureLod(marketProbe,R,rough*5.).rgb,vec3(2.)),.45);
  refl+=mirror*(.085+.52*fres);
 }
 if(surface==31)A*=(.90+.2*noise(w.xz*9.))*mix(.58,1.,smoothstep(-.40,-.26,w.y));
 if(surface==30){
  float a=noise(w.xz*.9),b=noise(w.xz*2.6);
  vec3 M=normalize(vec3((a-.5)*.34,1.,(b-.5)*.34)+vec3(n.x,0.,n.z)*1.7),Rw=reflect(-V,M);
  float f=1.-clamp(dot(M,V),0.,1.);f=.04+.96*f*f*f*f*f;
  A=mix(vec3(.004,.040,.070),vec3(.012,.115,.135),smoothstep(-105.,-68.,w.x))*mix(1.,.3,dusk);
  A=mix(A,vec3(.006,.058,.088)*mix(1.,.3,dusk),smoothstep(-62.,-44.,w.x));
  refl=environment(vec3(Rw.x,max(Rw.y,0.),Rw.z))*f*.42;spec=0.;
  A=mix(A,vec3(.62,.66,.66),smoothstep(-69.4,-67.8,w.x+a*.6)*.6*step(.5,b)*(1.-smoothstep(-64.,-60.,w.x)));
  if(w.y>-.395){A*=clamp(1.+dot(n.xz,vec2(.85,.55))*1.5,.55,1.6);A=mix(A,vec3(.50,.56,.58),smoothstep(.52,.76,w.y+.40)*smoothstep(.40,.70,b));}
 }
 vec3 C=(A*light+spec*vec3(1.,.88,.73)+refl+glow)*contact;
 if(surface==12||surface==13)C+=vec3(1.,.70,.38)*bulbs*vec3(1.85,1.43,.84);
 if(surface>=25&&surface<=27){
  int i=surface-25;vec2 p=texuv*vec2(512.,341.);
  float panel=step(22.,p.x)*step(p.x,490.)*step(159.5,p.y)*step(p.y,189.);
  vec3 letters=i==0?vec3(1.,.77,.50):i==1?vec3(.56,.85,1.):vec3(.94,1.,.67);
  C+=shopGlow[i]*panel*letters*smoothstep(.46,.83,dot(baseTex,vec3(.23,.67,.10)))*.42;
 }
 if(surface==14&&vehicleLenses.x>.001)C+=vec3(1.,.91,.77)*vehicleLenses.x*1.09*max(.40,nv)*(.45+.69*col.r);
 if(surface==15)C+=(vec3(.29,.012,.010)*vehicleLenses.y+vec3(.89,.039,.025)*vehicleLenses.z)*max(.25,nv)*(.65+.63*col.r);
 if(surface==16||surface==17||surface==24){
  float signal=vehicleLenses.w;bool reverse=signal>2.5;if(reverse)signal-=4.;
  if((surface==16&&signal>0.)||(surface==17&&(signal<0.||signal>1.5)))C+=vec3(1.19,.37,.025)*max(.32,nv)*(.57+.55*col.r);
  if(surface==24&&reverse)C+=vec3(1.42,1.47,1.56)*max(.65,nv);
 }
 if(surface==28||surface==29)C+=(surface==28?vec3(1.89,.030,.061):vec3(.036,.305,2.04))*policeLens[surface-28]*(.68+.32*nv);
 if(surface>=18&&surface<=23){
  int k=surface-18,aspect=k<3?junctionAspect.x:junctionAspect.y;
  if(k%3==aspect)C+=(aspect==0?vec3(1.22,.052,.028):aspect==1?vec3(1.22,.55,.026):vec3(.028,.95,.39))*(.76+.24*nv);
 }
 if(flesh!=0){
  float clear_=(1.-dusk)*(1.-airState.y*.75);
  C*=mix(.66,1.,smoothstep(-.05,1.05,w.y-footY));
  float wrap=clamp((dot(N,sun)+.35)/1.35,0.,1.);
  C*=mix(vec3(1),mix(vec3(.74,.82,.98),vec3(1.34,1.19,.98),wrap),clear_);
  C+=g*g*(flesh>=3?.12:.60)*vec3(.17,.22,.31)*(1.-dusk)*(.45+.55*clamp(N.y*.6+.5,0.,1.));
 }
 if(airState.x>.5){
  float away=1.-exp(-max(0.,dist-10.)*mix(.0052,.0122,airState.y)*(.53+.47/(1.+max(0.,(w.y+eye.y)*.5)*.12)));
  vec3 air=airScatter+vec3(.065,.026,.004)*airState.z*max(0.,dot(-V,sun));
  float emissive=((surface>=18&&surface<=24)||surface==12||surface==13||surface>=28)?.66:1.;
  C=mix(C,air,away*.86*emissive);
 }else C=mix(C,mix(vec3(.46,.45,.43),vec3(.113,.158,.243),dusk),(1.-exp(-max(0.,dist-13.)*.0048))*(.80+.20*exp(-w.y*.14))*.88);
 C=C/(1.+C*.29);
 // House and cafe windows on the ridge, lit after dusk.
 if(surface==32)C+=vec3(.62,.34,.11)*bulbs;
 outColor=vec4(pow(max(C,0.),vec3(.46)),1);
}
)GL";
