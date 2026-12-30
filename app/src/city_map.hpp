#pragma once
#include "hud_font.hpp"
#include "gles_glue.hpp"
// The chart reads the same drivable regions as the simulation. It never owns game state.
class CityMap {
    struct Point {float x,y;};
    struct Color {float r,g,b;};
    struct Vertex {Point p;Color c;};
    static constexpr Color ink{.052f,.086f,.106f}, panel{.079f,.123f,.143f}, sheet{.086f,.139f,.159f};
    static constexpr Color grid{.107f,.164f,.180f}, rule{.245f,.348f,.367f}, low{.65f,.76f,.77f}, white{.94f,.95f,.88f};
    static constexpr Color roadEdge{.21f,.285f,.29f}, roadFill{.53f,.60f,.57f}, teal{.37f,.88f,.77f}, amber{.99f,.75f,.38f};
    static constexpr Color beacon{1.f,.97f,.82f},pinColor{.94f,.55f,.97f};
    static constexpr float pinInset=38.f;
    static constexpr float originX=212.f,originY=258.f,chartScale=2.23f;
    static constexpr float left=64.f,top=33.f,right=896.f,bottom=507.f;
    static constexpr Point radarCenter{90.f,96.f}; // top left, clear of the thumbs
    static constexpr float radarRadius=61.5f,radarZoom=1.68f/chartScale;
    std::vector<Vertex> chart,overlay,glass,radarBackdrop,radarStreets; // glass: half-clear plates under the overlay
    static constexpr int batchCount=4;
    GLuint program=0,vao[batchCount]{},vbo[batchCount]{};
    GLint uCenter=-1,uBasis=-1,uCut=-1;
    struct RestoreGL {
        GLint p,vao,buffer;bool depth,cull,blend;
        RestoreGL(){
            glGetIntegerv(GL_CURRENT_PROGRAM,&p);glGetIntegerv(GL_VERTEX_ARRAY_BINDING,&vao);glGetIntegerv(GL_ARRAY_BUFFER_BINDING,&buffer);
            depth=glIsEnabled(GL_DEPTH_TEST);cull=glIsEnabled(GL_CULL_FACE);blend=glIsEnabled(GL_BLEND);
        }
        ~RestoreGL(){
            glBindBuffer(GL_ARRAY_BUFFER,buffer);glBindVertexArray(vao);glUseProgram(p);
            if(depth)glEnable(GL_DEPTH_TEST);if(cull)glEnable(GL_CULL_FACE);if(blend)glEnable(GL_BLEND);
        }
    };
    const WorldLayout& world;
    const bool dockCalloutClear;
    static constexpr std::array<V3d,4> routeA={V3d{36,0,-69.8f},{16,0,-69.8f},{16,0,10.9f},{54,0,10.9f}};
    static constexpr std::array<V3d,4> routeB={V3d{36,0,-69.8f},{94.4f,0,-69.8f},{94.4f,0,10.9f},{104,0,10.9f}};
    // The camera shows +x on its left, so the seafront map flips east and west to match what is on screen.
    bool mirrored()const{return world.seafront;}
    float mx(float x)const{return mirrored()?707.f-x:x;}
    Point localProject(V3d p)const{return {mx(originX+p.x*chartScale),originY-p.z*chartScale};}
    const bool expanded,eastWing;
    bool tall()const{return std::find(world.meshes.begin(),world.meshes.end(),"hills.rwg")!=world.meshes.end();}
    bool docks()const{return std::find(world.meshes.begin(),world.meshes.end(),"port.rwg")!=world.meshes.end();}
    bool island()const{return std::find(world.meshes.begin(),world.meshes.end(),"island.rwg")!=world.meshes.end();}
    float mapOriginX()const{return island()?320.f:originX;}
    float mapScale()const{return island()?.36f:docks()?.91f:world.ridge?1.035f:tall()?1.15f:expanded?1.93f:chartScale;}
    float mapOriginY()const{return island()?270.f:docks()?280.f:world.ridge?263.f:tall()?260.f:expanded?291.f:originY;}
    // Street names were placed on the flat city sheet; move them with the smaller hill sheet.
    Point shifted(Point p)const{return tall()?Point{mapOriginX()+(p.x-originX)*(mapScale()/1.93f),mapOriginY()+(p.y-291.f)*(mapScale()/1.93f)}:p;}
    Point project(V3d p)const{return {mx(mapOriginX()+p.x*mapScale()),mapOriginY()-p.z*mapScale()};}
    Point onChart(V3d p,bool radar)const{return radar?localProject(p):project(p);}
    static Point plus(Point a,Point b){return {a.x+b.x,a.y+b.y};}
    static Point mul(Point a,float b){return {a.x*b,a.y*b};}
    struct RadarPin {Point offset;float radius;};
    static RadarPin radarPin(Point offset,float length){
        if(length<14.f)return {offset,16.6f};
        if(length<=pinInset)return {offset,6.3f};
        return {mul(offset,pinInset/length),9.4f};
    }
    static Point clearPin(Point offset,RadarPin pin,Point north){
        const auto distance2=[](Point a,Point b){const float x=a.x-b.x,y=a.y-b.y;return x*x+y*y;};
        const float margin=pin.radius+8.5f;
        if(distance2(offset,pin.offset)>=margin*margin)return offset;
        const float radius=std::hypot(offset.x,offset.y);
        const auto unit=mul(offset,1.f/radius);
        const auto clear=[&](Point target){
            return distance2(target,pin.offset)>=margin*margin&&distance2(target,north)>=16.6f*16.6f;
        };
        // Prefer the nearest point on the same bearing. When a pin fills that
        // slot against the North marker, use a small, bounded lateral step.
        for(int step=1;step<=27;++step)for(float sign:{-1.f,1.f}){
            const float r=radius+sign*step;
            if(r>=22.f&&r<=49.f){const auto target=mul(unit,r);if(clear(target))return target;}
        }
        const Point side{-unit.y,unit.x};
        for(float sine:{.1391731f,.2756374f,.4067366f,.5299193f}){
            const float cosine=std::sqrt(1.f-sine*sine);
            for(float r:{radius,28.f,39.f,48.f})for(float sign:{-1.f,1.f}){
                const auto target=mul(plus(mul(unit,cosine),mul(side,sine*sign)),r);
                if(r>=22.f&&r<=49.f&&clear(target))return target;
            }
        }
        return offset;
    }
    static void triangle(std::vector<Vertex>& v,Point a,Point b,Point c,Color col){v.insert(v.end(),{Vertex{a,col},Vertex{b,col},Vertex{c,col}});}
    static void quad(std::vector<Vertex>&v,Point a,Point b,Point c,Point d,Color col){triangle(v,a,b,c,col);triangle(v,a,c,d,col);}
    static void box(std::vector<Vertex>&v,float x,float y,float w,float h,Color col){quad(v,{x,y},{x+w,y},{x+w,y+h},{x,y+h},col);}
    static void line(std::vector<Vertex>&v,Point a,Point b,float w,Color col){
        const float dx=b.x-a.x,dy=b.y-a.y,len=std::hypot(dx,dy);
        if(len<.001f)return;
        const Point n{-dy*w*.5f/len,dx*w*.5f/len};
        quad(v,plus(a,n),plus(b,n),plus(b,mul(n,-1)),plus(a,mul(n,-1)),col);
    }
    static void circle(std::vector<Vertex>&v,Point p,float r,Color c){
        const int n=r>30.f?80:24;
        for(int i=0;i<n;i++){
            const float a=i*2*pi/n,b=(i+1)*2*pi/n;
            triangle(v,p,plus(p,{std::cos(a)*r,std::sin(a)*r}),plus(p,{std::cos(b)*r,std::sin(b)*r}),c);
        }
    }
    // Clockwise alternating outer tips and recessed points.
    static constexpr std::array<Point,10> starTips{{{0.f,-1.f},{.286f,-.393f},{.951f,-.309f},
        {.462f,.150f},{.588f,.809f},{0.f,.488f},{-.588f,.809f},
        {-.462f,.150f},{-.951f,-.309f},{-.286f,-.393f}}};
    static void wantedStar(std::vector<Vertex>& v,WantedHud::Star style){
        using WantedHud::Star;
        if(style==Star::hidden)return;
        // A single original badge above the radar remains clear of every pin and north pose.
        const auto& unit=starTips;
        constexpr Point center{radarCenter.x+49.f,radarCenter.y-73.f};
        auto fan=[&](float radius,Color top,Color lower,Point origin){
            for(size_t n=0;n<unit.size();++n){
                const Point a=unit[n],b=unit[(n+1)%unit.size()];
                triangle(v,origin,plus(origin,mul(a,radius)),plus(origin,mul(b,radius)),a.y+b.y<.34f?top:lower);
            }
        };
        const bool fading=style==Star::fadingHigh||style==Star::fadingLow;
        const bool high=style==Star::closeHigh||style==Star::fadingHigh;
        const Color edge=fading?Color{.54f,.60f,.63f}:Color{.91f,.56f,.22f};
        const Color top=fading?(high?Color{.82f,.87f,.90f}:Color{.36f,.43f,.47f}):(high?Color{1.0f,.86f,.43f}:Color{.63f,.38f,.14f});
        const Color lower=fading?(high?Color{.59f,.65f,.69f}:Color{.24f,.30f,.34f}):(high?Color{.91f,.55f,.20f}:Color{.43f,.25f,.095f});
        fan(17.f,ink,ink,plus(center,{.65f,1.4f}));
        fan(16.7f,ink,ink,center);
        fan(13.7f,edge,edge,center);
        fan(11.5f,top,lower,center);
    }
    static void pinDiamond(std::vector<Vertex>&v,Point p,float r){
        auto diamond=[&](float d,Color col){quad(v,plus(p,{0,-d}),plus(p,{d,0}),plus(p,{0,d}),plus(p,{-d,0}),col);};
        diamond(r+2,ink);diamond(r,pinColor);circle(v,p,r*.32f,ink);
    }
    // Arial-metric lettering (HudFont). A line never gets wider than the old 6-units-a-letter layout.
    static void text(std::vector<Vertex>&v,char const* s,float x,float y,float scale,Color c){
        const auto glyphOf=[](char k)->const HudFont::Glyph&{return HudFont::glyphs[k>=32&&k<127?k-32:0];};
        float natural=0;int letters=0;for(const char* k=s;*k;++k,++letters)natural+=glyphOf(*k).advance;
        const float room=(6.f*float(letters)-.6f)*scale,squeeze=natural*scale>room?room/(natural*scale):1.f;
        for(;*s;++s){const auto& g=glyphOf(*s);
            for(int i=g.first;i+2<g.first+g.count;i+=3){
                const auto at=[&](int n){return Point{x+HudFont::points[n][0]*scale*squeeze,y+HudFont::points[n][1]*scale};};
                triangle(v,at(i),at(i+1),at(i+2),c);}
            x+=g.advance*scale*squeeze;
        }
    }
    void badge(Point p,char ch,Color c){circle(chart,p,10.f,ink);circle(chart,p,8.5f,c);char name[]{ch,'\0'};text(chart,name,p.x-3.5f,p.y-5.1f,1.45f,ink);}
    void callout(const char* name,float x,float y,Point from,Point to){
        {const Point at=shifted({x,y});x=at.x;y=at.y;from=shifted(from);to=shifted(to);}
        if(mirrored()){x=717.f-x-(std::char_traits<char>::length(name)*9.45f+8);from.x=mx(from.x);to.x=mx(to.x);if(std::string_view(name)=="DOCK LINK")x-=42.f;if(std::string_view(name)=="SEA ROAD")x+=16.f;}
        line(chart,from,to,1.05f,low);circle(chart,to,2.3f,low);
        box(chart,x-5,y-3,std::char_traits<char>::length(name)*9.45f+8,17,ink);
        text(chart,name,x,y,1.575f,white);
    }
    void route(std::vector<Vertex>&v,const std::array<V3d,4>&points,bool dash,bool radar=false)const{
        const Color col=dash?amber:teal;
        for(size_t i=1;i<points.size();i++){
            const Point a=onChart(points[i-1],radar),b=onChart(points[i],radar),d{b.x-a.x,b.y-a.y};
            const float len=std::hypot(d.x,d.y);
            line(v,a,b,9,ink);circle(v,a,4.5f,ink);circle(v,b,4.5f,ink);
            if(dash){for(float j=0;j<len;j+=17.f)line(v,plus(a,mul(d,j/len)),plus(a,mul(d,std::min(len,j+10.f)/len)),4.2f,col);}
            else{line(v,a,b,3.7f,col);circle(v,a,1.85f,col);circle(v,b,1.85f,col);}
        }
    }
    static void arrow(std::vector<Vertex>&v,Point p,float heading,float k,Color c){
        const Point d{std::sin(heading),-std::cos(heading)}, n{-d.y,d.x};
        const Point tip=plus(p,mul(d,11*k)),back=plus(p,mul(d,-6*k));
        quad(v,tip,plus(back,mul(n,6*k)),plus(p,mul(d,-2*k)),plus(back,mul(n,-6*k)),c);
    }
    void pavement(std::vector<Vertex>&v,bool radar=false)const{
        // The beach is ground the player can walk, drawn as a quiet sand strip under the roads.
        if(world.seafront){
            const auto a_=onChart({-66.f,0,56.f},radar),b_=onChart({-56.3f,0,-182.f},radar);
            box(v,std::min(a_.x,b_.x),a_.y,std::abs(b_.x-a_.x),b_.y-a_.y,{.55f,.47f,.31f});
        }
        // Build the two passes separately so adjoining road pieces read as one at the seams.
        for(float pad:{2.f,0.f}){
            const auto col=pad>0?roadEdge:roadFill;
            for(auto r:world.roads){
                const auto a=onChart({r.x0,0,r.z1},radar), b=onChart({r.x1,0,r.z0},radar);
                box(v,std::min(a.x,b.x)-pad,a.y-pad,std::abs(b.x-a.x)+2*pad,b.y-a.y+2*pad,col);
            }
            const float scale=radar?chartScale:mapScale();
            for(const auto& r:world.roadLinks){
                const float width=r.width*scale+pad;
                const auto a=onChart({r.x0,0,r.z0},radar),b=onChart({r.x1,0,r.z1},radar);
                line(v,a,b,2.f*width,col);circle(v,a,width,col);circle(v,b,width,col);
            }
        }
        // Alleys are footpaths: thin, quieter lines, only where the quarter is loaded.
        if(std::find(world.meshes.begin(),world.meshes.end(),"alleys.rwg")!=world.meshes.end()){
            static constexpr float paths[][5]{
#include "alley_paths.inc"
            };
            const float width=radar?3.4f:4.2f;
            for(const auto& s:paths){
                const auto a=onChart({s[0],0,s[1]},radar),b=onChart({s[2],0,s[3]},radar);
                line(v,a,b,width,low);circle(v,a,width*.5f,low);circle(v,b,width*.5f,low);
            }
        }
        if(std::find(world.meshes.begin(),world.meshes.end(),"east.rwg")!=world.meshes.end()){
            static constexpr float paths[][5]{
#include "east_paths.inc"
            };
            const float width=radar?3.4f:4.2f;
            for(const auto& s:paths){
                const auto a=onChart({s[0],0,s[1]},radar),b=onChart({s[2],0,s[3]},radar);
                line(v,a,b,width,low);circle(v,a,width*.5f,low);circle(v,b,width*.5f,low);
            }
        }
        if(std::find(world.meshes.begin(),world.meshes.end(),"dense.rwg")!=world.meshes.end()){
            static constexpr float paths[][5]{
#include "dense_paths.inc"
            };
            for(const auto& s:paths){
                const float width=radar?2.4f:3.f;
                const auto a=onChart({s[0],0,s[1]},radar),b=onChart({s[2],0,s[3]},radar);
                line(v,a,b,width,low);circle(v,a,width*.5f,low);circle(v,b,width*.5f,low);
            }
        }
        if(std::find(world.meshes.begin(),world.meshes.end(),"southhill.rwg")!=world.meshes.end()){
            static constexpr float paths[][5]{
#include "south_paths.inc"
            };
            const float width=radar?3.4f:4.2f;
            for(const auto& s:paths){
                const auto a=onChart({s[0],0,s[1]},radar),b=onChart({s[2],0,s[3]},radar);
                line(v,a,b,width,low);circle(v,a,width*.5f,low);circle(v,b,width*.5f,low);
            }
        }
    }
    void prepare(){
        box(chart,left-4,top-4,right-left+8,bottom-top+8,ink);
        box(chart,left,top,right-left,bottom-top,rule);
        box(chart,left+1,top+1,right-left-2,bottom-top-2,panel);
        box(chart,64,33,832,57,ink);box(chart,64,89,832,1,rule);
        text(chart,"SALT HARBOR",88,46,3,white);text(chart,"CITY MAP",90,73,1.45f,low);
        
#ifdef __ANDROID__
text(chart,"TAP TO SET A PIN",445,53,1.35f,white);
#else
text(chart,"LEFT CLICK TO PIN",445,53,1.35f,white);
#endif

        
#ifdef __ANDROID__

#else
text(chart,"RIGHT CLICK TO CLEAR",445,70,1.35f,low);
#endif

        
#ifdef __ANDROID__

#else
box(chart,766,52,27,24,sheet);text(chart,"M",776,58,1.7f,white);text(chart,"CLOSE",804,59,1.85f,white);
#endif

        box(chart,85,105,537,375,rule);box(chart,86,106,535,373,sheet);
        for(float x=100;x<620;x+=10*mapScale())box(chart,x,107,1,371,grid);
        for(float y=115;y<479;y+=10*mapScale())box(chart,87,y,533,1,grid);
        pavement(chart);
        if(hasBothRoutes()){
            route(chart,routeA,false);route(chart,routeB,true);
            const auto origin=project(routeA[0]);circle(chart,origin,4.f,ink);circle(chart,origin,2.f,white);
            badge(project({16,0,-39}),'A',teal);badge(project({94.4f,0,-44}),'B',amber);
        }
        if(std::find(world.meshes.begin(),world.meshes.end(),"seafront.rwg")!=world.meshes.end())callout("SEA ROAD",99,352,{140,348},{145,325});
        if(std::find(world.meshes.begin(),world.meshes.end(),"southhill.rwg")!=world.meshes.end())callout("SOUTH HILL",285,560,{283,565},{222,545});
        if(std::find(world.meshes.begin(),world.meshes.end(),"east.rwg")!=world.meshes.end()){const auto at=project({156.f,0,-132.f});const float x=mirrored()?at.x-60.f:at.x+12.f;box(chart,x,452,108,16,ink);text(chart,"EAST HILLS",x+6,455,1.55f,white);}
        if(docks()){const auto at=project({150.f,0,116.f});const float x=mirrored()?at.x-112.f:at.x+14.f;box(chart,x,at.y-8.f,108,16,ink);text(chart,"NORTH DOCKS",x+6,at.y-5.f,1.45f,white);}
        if(tall()&&!world.ridge)callout("HARBOR HILL",214.f,44.f,{212.f,51.f},{186.f,56.f});
        if(world.ridge){
            // The loop sits where the old Harbor Hill name was, so that name moves to the west side.
            line(chart,{mx(146),126},project({-35.f,0,110.f}),1.f,low);circle(chart,project({-35.f,0,110.f}),2.3f,low);
            {const float x=mirrored()?500.f:91.f;box(chart,x,110,116,16,ink);text(chart,"HARBOR HILL",x+4,113,1.55f,white);}
            const auto at=project({40.f,0,124.f});
            line(chart,at,{mx(298),120},1.f,low);circle(chart,at,2.3f,low);
            {const float x=mirrored()?277.f:294.f;box(chart,x,109,136,16,ink);text(chart,"TERRACE RIDGE",x+6,112,1.55f,white);}
        }
        if(std::find(world.meshes.begin(),world.meshes.end(),"alleys.rwg")!=world.meshes.end())callout("OLD QUARTER",252,256,{247,258},{196,247});
        if(expanded){
            callout("COOPER ROW",377,119,{373,125},{353,123});
            callout("LANTERN LANE",364,188,{359,193},{326,181});
            callout("NORTH MARKET",99,181,{210,186},{242,193});
            if(eastWing){
                callout("FOUNDRY EAST",451,151,{505,167},{513,184});
                callout("FOUNDRY STREET",471,227,{465,231},{423,219});
            }else callout("FOUNDRY STREET",472,205,{465,210},{422,211});
            callout("MARKET STREET",97,279,{217,284},{241,284});
            callout("FREIGHT ROAD",440,333,{435,338},{395,338});
            if(dockCalloutClear)callout("DOCK LINK",319,449,{314,454},{288,427});
            else callout("DOCK LINK",298,437,{293,443},{280,423});
            callout("SOUTH LOADING",102,445,{221,451},{235,451});
        }else{
        callout("NORTH MARKET",99,152,{210,158},{236,165});
        callout("LANTERN LANE",303,110,{356,124},{356,131});
        callout("FOUNDRY STREET",480,170,{475,176},{468,176});
        callout("MARKET STREET",97,252,{217,257},{236,257});
        callout("FREIGHT ROAD",460,306,{455,311},{438,311});
        callout("DOCK LINK",313,431,{308,436},{298,424});
        callout("SOUTH LOADING",102,449,{221,454},{237,454});
        }
        {const float x=mirrored()?115.f:590.f;text(chart,"N",x-5,116,2,white);arrow(chart,{x,147},0,1.2f,low);}
        line(chart,{550,451},{550+20*mapScale(),451},2.f,low);box(chart,550,447,1.5f,9,low);box(chart,550+20*mapScale()-.6f,447,1.5f,9,low);
        text(chart,"20 M",557,461,1.45f,low);
        box(chart,638,105,1,375,rule);
        text(chart,"YOUR POSITION",661,124,1.65f,low);
        box(chart,659,183,211,1,rule);
        if(hasBothRoutes()){
            text(chart,"FROM THE HARBOR",661,207,1.65f,low);
            badge({669,243},'A',teal);line(chart,{686,243},{719,243},3,teal);
            text(chart,"MARKET STREET",661,260,1.72f,white);text(chart,"ORIGINAL ROUTE",661,277,1.45f,low);
            badge({669,322},'B',amber);for(int i=0;i<3;i++)box(chart,685+i*12,321,7,3,amber);
            text(chart,"FREIGHT ROAD",661,339,1.72f,white);text(chart,"EAST CONNECTOR",661,356,1.45f,low);
        }
        box(chart,659,394,211,1,rule);circle(chart,{671,420},9,ink);arrow(chart,{671,421},0,.65f,beacon);
        text(chart,"HEADING",688,414,1.55f,low);
        text(chart,"TRAFFIC STAYS LIVE",661,458,1.48f,low);
    }
    void prepareRadar(){
        const auto p=radarCenter;
        circle(radarBackdrop,plus(p,{1.4f,2.4f}),67.f,ink);
        circle(radarBackdrop,p,66.f,ink);
        circle(radarBackdrop,p,64.f,rule);
        circle(radarBackdrop,p,62.f,sheet);
        pavement(radarStreets,true);
        if(hasBothRoutes()){route(radarStreets,routeA,false,true);route(radarStreets,routeB,true,true);}
        box(radarBackdrop,65,radarCenter.y+70.f,50,17,ink);
        
#ifdef __ANDROID__
text(radarBackdrop,"MAP",78,radarCenter.y+74.f,1.35f,white);
#else
text(radarBackdrop,"M MAP",72,radarCenter.y+74.f,1.35f,white);
#endif

    }
    static GLuint shader(GLenum type,const char* source){
        GLuint s=glCreateShader(type);sourceShader(s,source);glCompileShader(s);GLint ok;glGetShaderiv(s,GL_COMPILE_STATUS,&ok);
        if(!ok){char why[1024]{};glGetShaderInfoLog(s,sizeof(why),nullptr,why);glDeleteShader(s);throw std::runtime_error(std::string("City map shader: ")+why);}return s;
    }
    void bindBuffer(int i){
        glBindVertexArray(vao[i]);glBindBuffer(GL_ARRAY_BUFFER,vbo[i]);
        glEnableVertexAttribArray(0);glVertexAttribPointer(0,2,GL_FLOAT,GL_FALSE,sizeof(Vertex),nullptr);
        glEnableVertexAttribArray(1);glVertexAttribPointer(1,3,GL_FLOAT,GL_FALSE,sizeof(Vertex),reinterpret_cast<const void*>(offsetof(Vertex,c)));
    }
    bool hasBothRoutes()const{
        return std::find(world.meshes.begin(),world.meshes.end(),"freight_road.rwg")!=world.meshes.end();
    }
    void initialize(){
        constexpr const char* vs=R"GL(#version 330 core
layout(location=0)in vec2 p;layout(location=1)in vec3 rgb;
uniform vec4 center;
uniform vec2 basis;
out vec3 c;
out vec2 screen;
void main(){
    vec2 q=p-center.xy;
    screen=center.zw+vec2(basis.x*q.x+basis.y*q.y,-basis.y*q.x+basis.x*q.y);
    gl_Position=vec4(screen.x/480.-1.,1.-screen.y/270.,0.,1.);c=rgb;
}
)GL";
        constexpr const char* fs=R"GL(#version 330 core
in vec3 c;in vec2 screen;out vec4 pixel;
uniform vec3 cut;
void main(){if(cut.z>0.&&length(screen-cut.xy)>cut.z)discard;pixel=vec4(c,1.);}
)GL";
        const auto v=shader(GL_VERTEX_SHADER,vs),f=shader(GL_FRAGMENT_SHADER,fs);
        program=glCreateProgram();glAttachShader(program,v);glAttachShader(program,f);glLinkProgram(program);glDeleteShader(v);glDeleteShader(f);
        GLint ok;glGetProgramiv(program,GL_LINK_STATUS,&ok);if(!ok)throw std::runtime_error("City map program link failed");
        uCenter=glGetUniformLocation(program,"center");uBasis=glGetUniformLocation(program,"basis");uCut=glGetUniformLocation(program,"cut");
        prepare();prepareRadar();glGenVertexArrays(batchCount,vao);glGenBuffers(batchCount,vbo);
        auto upload=[&](int i,const auto& data){bindBuffer(i);glBufferData(GL_ARRAY_BUFFER,data.size()*sizeof(Vertex),data.data(),GL_STATIC_DRAW);};
        upload(0,chart);upload(2,radarBackdrop);upload(3,radarStreets);bindBuffer(1);
    }
    void activate(){
        if(!program)initialize();
        glDisable(GL_DEPTH_TEST);glDisable(GL_CULL_FACE);glDisable(GL_BLEND);glUseProgram(program);
    }
    void flatTransform(){glUniform4f(uCenter,0,0,0,0);glUniform2f(uBasis,1,0);glUniform3f(uCut,0,0,0);}
    void drawBatch(int i,size_t count){glBindVertexArray(vao[i]);glDrawArrays(GL_TRIANGLES,0,count);}
    void drawOverlay(){
        glBindVertexArray(vao[1]);glBindBuffer(GL_ARRAY_BUFFER,vbo[1]);
        if(!glass.empty()){
            // Constant alpha, so the flat shader stays as it is. The renderer's own blend factors are put back.
            GLint src,dst,srcA,dstA;GLfloat was[4];
            glGetIntegerv(GL_BLEND_SRC_RGB,&src);glGetIntegerv(GL_BLEND_DST_RGB,&dst);
            glGetIntegerv(GL_BLEND_SRC_ALPHA,&srcA);glGetIntegerv(GL_BLEND_DST_ALPHA,&dstA);glGetFloatv(GL_BLEND_COLOR,was);
            glEnable(GL_BLEND);glBlendColor(0,0,0,.5f);glBlendFunc(GL_CONSTANT_ALPHA,GL_ONE_MINUS_CONSTANT_ALPHA);
            glBufferData(GL_ARRAY_BUFFER,glass.size()*sizeof(Vertex),glass.data(),GL_STREAM_DRAW);
            glDrawArrays(GL_TRIANGLES,0,glass.size());
            glBlendFuncSeparate(src,dst,srcA,dstA);glBlendColor(was[0],was[1],was[2],was[3]);glDisable(GL_BLEND);
            glass.clear();
        }
        glBufferData(GL_ARRAY_BUFFER,overlay.size()*sizeof(Vertex),overlay.data(),GL_STREAM_DRAW);
        glDrawArrays(GL_TRIANGLES,0,overlay.size());
    }
public:
    struct PoliceMark {V3d at;std::array<float,2> flash;};
    explicit CityMap(const WorldLayout& layout,bool clearDockCallout=false):world(layout),dockCalloutClear(clearDockCallout),expanded(std::find(layout.meshes.begin(),layout.meshes.end(),"cooper_row.rwg")!=layout.meshes.end()),eastWing(std::find(layout.meshes.begin(),layout.meshes.end(),"foundry_east.rwg")!=layout.meshes.end()){}
    CityMap(const CityMap&)=delete;
    ~CityMap(){if(program){glDeleteProgram(program);glDeleteBuffers(batchCount,vbo);glDeleteVertexArrays(batchCount,vao);}}
    bool available()const{return hasBothRoutes();}
    void validate()const{
        if(!hasBothRoutes())return;
        for(const auto& route:{routeA,routeB})for(size_t i=1;i<route.size();i++)for(int t=0;t<=100;t++){
            const auto p=rw::add(route[i-1],rw::scale(rw::sub(route[i],route[i-1]),t*.01f));
            if(!WorldLayout::contains(world.roads,p.x,p.z))throw std::runtime_error("City map guide left the drivable layout");
        }
        for(auto r:world.roads){
            const Point a=project({r.x0,0,r.z1}),b=project({r.x1,0,r.z0});
            if(std::min(a.x,b.x)<88||a.y<107||std::max(a.x,b.x)>618||b.y>477)throw std::runtime_error("City map crops a drivable edge");
        }
    }
    bool includesCooperRow()const{return expanded;}
    std::array<float,2> chartPixel(V3d p)const{const auto q=project(p);return {q.x,q.y};}
    std::optional<V3d> pick(float x,float y)const{
        if(!available()||x<96||x>610||y<(expanded?107:116)||y>469)return {};
        const V3d p{(mx(x)-mapOriginX())/mapScale(),0.f,(mapOriginY()-y)/mapScale()};
        if(!world.walking(p,0.f)&&!world.roadAt(p.x,p.z))return {};
        return p;
    }
    static int distanceMeters(V3d at,V3d destination){
        return int(std::round(std::hypot(destination.x-at.x,destination.z-at.z)));
    }
    static std::string_view positionArea(const WorldLayout& world,V3d at,bool accurate){
        const auto district=world.positionDistrict(at);
        return !district.empty()?district:accurate?"SALT HARBOR":"Market Street";
    }
    void draw(V3d at,float heading,bool car,const std::optional<V3d>& destination,bool rangeLabel=false,bool areaLabel=false,bool accuratePosition=false,bool keepEdgeMarker=false){
        const RestoreGL restore;
        activate();flatTransform();drawBatch(0,chart.size());
        overlay.clear();
        std::string area(positionArea(world,at,accuratePosition));
        if(area.size()>22)area=area.substr(0,22);
        text(overlay,area.c_str(),661,145,1.62f,white);text(overlay,car?"DRIVING":"ON FOOT",661,165,1.35f,low);
        const Point p=project(at);
        if(destination){
            const auto target=project(*destination);
            const bool close=std::hypot(target.x-p.x,target.y-p.y)<15.f;
            if(close){circle(overlay,target,16.7f,ink);circle(overlay,target,15.3f,pinColor);circle(overlay,target,13.9f,ink);}
            else pinDiamond(overlay,target,8.f);
            pinDiamond(overlay,{671,445},5.5f);text(overlay,"DESTINATION PIN",688,439,1.45f,white);
            if(areaLabel)if(const auto* district=world.district(*destination);district&&!district->empty()){
                constexpr float x=661.f,y=373.f;
                const float scale=std::min(1.45f,141.f/(6.f*float(district->size())));
                box(overlay,x,y,209.f,17.f,ink);
                box(overlay,x,y,2.f,17.f,pinColor);
                text(overlay,"PIN IN",x+7.f,y+4.15f,1.25f,low);
                text(overlay,district->c_str(),x+61.f,y+(17.f-7.f*scale)*.5f,scale,white);
            }
            if(rangeLabel){
                const auto label="PIN DISTANCE  "+std::to_string(distanceMeters(at,*destination))+" M";
                constexpr float x=661.f,y=477.f,scale=1.45f;
                const float w=11.f+float(label.size())*6.f*scale;
                box(overlay,x,y,w,17.f,ink);
                box(overlay,x,y,2.f,17.f,pinColor);
                text(overlay,label.c_str(),x+7.f,y+3.45f,scale,white);
            }
        }
        if(p.x>=97&&p.x<=609&&p.y>=118&&p.y<=469){circle(overlay,p,13,ink);circle(overlay,p,11,teal);circle(overlay,p,9.5f,ink);arrow(overlay,p,mirrored()?-heading:heading,.84f,beacon);}
        else if(keepEdgeMarker&&p.x>=86.f&&p.x<=621.f&&p.y>=106.f&&p.y<=479.f&&world.walking(at,0.f)){
            // Keep the heading inside the chart. Clicks, projection and distances stay exact.
            const Point marker{std::clamp(p.x,95.f,612.f),std::clamp(p.y,115.f,470.f)};
            circle(overlay,marker,9.f,ink);circle(overlay,marker,7.5f,teal);
            circle(overlay,marker,6.2f,ink);arrow(overlay,marker,mirrored()?-heading:heading,.57f,beacon);
        }
        drawOverlay();
    }
    bool busted=false; // the arrest banner
    void drawRadar(V3d at,float heading,const std::optional<V3d>& destination,WantedHud::Star wanted=WantedHud::Star::hidden,const std::optional<PoliceMark>& police={},bool rangeLabel=false,std::string_view district={},std::optional<int> speed={},bool reversing=false,bool boardingHint=false,bool separateRadarMarkers=false,bool seatedPlayer=false,std::string_view clock={},std::string_view speech={},std::optional<std::array<int,3>> purse={}){
        const RestoreGL restore;
        activate();flatTransform();drawBatch(2,radarBackdrop.size());
        const auto atChart=localProject(at);
        const float turn=mirrored()?-heading:heading,c=std::cos(turn),s=std::sin(turn);
        glUniform4f(uCenter,atChart.x,atChart.y,radarCenter.x,radarCenter.y);
        glUniform2f(uBasis,radarZoom*c,radarZoom*s);
        glUniform3f(uCut,radarCenter.x,radarCenter.y,radarRadius);
        drawBatch(3,radarStreets.size());
        flatTransform();overlay.clear();
        const auto offsetOf=[&](V3d where){
            const auto here=localProject(where);
            const float x=(here.x-atChart.x)*radarZoom,y=(here.y-atChart.y)*radarZoom;
            return Point{c*x+s*y,-s*x+c*y};
        };
        const Point towardNorth{-56.f*s,-56.f*c};
        if(police){
            const auto here=localProject(police->at);
            const float x=(here.x-atChart.x)*radarZoom,y=(here.y-atChart.y)*radarZoom;
            Point offset{c*x+s*y,-s*x+c*y};
            const float len=std::hypot(offset.x,offset.y);
            if(len>.01f){
                // Keep the arrow, north label and destination ahead of this marker.
                // The tiny center clearance preserves bearing at very close range.
                offset=mul(offset,std::clamp(len,23.f,49.f)/len);
                const auto north=Point{-56.f*s,-56.f*c};
                if(std::hypot(offset.x-north.x,offset.y-north.y)<15.f)offset=mul(offset,41.f/std::max(41.f,len));
                if(separateRadarMarkers&&destination){
                    const auto pin=offsetOf(*destination);
                    offset=clearPin(offset,radarPin(pin,std::hypot(pin.x,pin.y)),towardNorth);
                }
                const auto m=plus(radarCenter,offset);
                auto diamond=[&](float r,Color col){quad(overlay,plus(m,{0,-r}),plus(m,{r,0}),plus(m,{0,r}),plus(m,{-r,0}),col);};
                diamond(7.45f,ink);diamond(5.9f,Color{.78f,.82f,.81f});diamond(4.75f,ink);
                const auto& f=police->flash;
                const Color red{.61f+f[0]*.39f,.20f+f[0]*.18f,.26f+f[0]*.15f};
                const Color blue{.20f+f[1]*.22f,.39f+f[1]*.30f,.73f+f[1]*.27f};
                const auto t=plus(m,{0,-4.1f}),b=plus(m,{0,4.1f});
                triangle(overlay,t,b,plus(m,{-4.1f,0}),red);
                triangle(overlay,t,plus(m,{4.1f,0}),b,blue);
            }
        }
        if(destination){
            const Point offset=offsetOf(*destination);
            const float len=std::hypot(offset.x,offset.y);
            if(len<14.f){
                // The heading arrow keeps priority even when the two world points coincide.
                const auto marker=plus(radarCenter,offset);
                circle(overlay,marker,16.6f,ink);circle(overlay,marker,15.2f,pinColor);circle(overlay,marker,13.5f,ink);
            }else if(len<=pinInset)pinDiamond(overlay,plus(radarCenter,offset),6.3f);
            else{
                // Leave room around the rim for the independent north marker.
                const auto marker=plus(radarCenter,mul(offset,pinInset/len));
                circle(overlay,marker,9.4f,ink);
                const float a=std::atan2(offset.x,-offset.y);
                arrow(overlay,marker,a,.82f,pinColor);
            }
        }
        const auto north=plus(radarCenter,{-56.f*s,-56.f*c});
        circle(overlay,north,8.2f,ink);circle(overlay,north,7.2f,rule);circle(overlay,north,6.f,ink);
        text(overlay,"N",north.x-3.1f,north.y-4.35f,1.24f,white);
        circle(overlay,radarCenter,12.4f,ink);circle(overlay,radarCenter,10.9f,teal);circle(overlay,radarCenter,9.3f,ink);
        if(seatedPlayer){
            // The front of the sedan still points to the top of the radar.
            const auto at=[&](float x,float y){return plus(radarCenter,{x,y});};
            quad(overlay,at(-2.8f,-7.7f),at(2.8f,-7.7f),at(4.1f,-4.8f),at(-4.1f,-4.8f),beacon);
            box(overlay,radarCenter.x-4.1f,radarCenter.y-4.8f,8.2f,11.5f,beacon);
            for(float y:{-4.7f,2.7f})for(float x:{-5.9f,3.8f})box(overlay,radarCenter.x+x,radarCenter.y+y,2.1f,2.9f,beacon);
            quad(overlay,at(-2.1f,-4.6f),at(2.1f,-4.6f),at(3.0f,-1.1f),at(-3.0f,-1.1f),ink);
            box(overlay,radarCenter.x-2.4f,radarCenter.y+2.7f,4.8f,1.55f,ink);
        }else arrow(overlay,radarCenter,0.f,.84f,beacon);
        if(speed){
            const auto label=std::to_string(*speed)+" KM/H";
            constexpr float x=164.f,y=radarCenter.y+23.f,scale=1.55f;
            box(overlay,x,y,11.f+float(label.size())*6.f*scale,18.f,ink);
            box(overlay,x,y,2.2f,18.f,teal);
            text(overlay,label.c_str(),x+7.f,y+3.55f,scale,white);
            if(reversing){
                const float tag=x+13.f+float(label.size())*6.f*scale;
                box(overlay,tag,y,19.f,18.f,ink);
                box(overlay,tag,y+16.f,19.f,2.f,teal);
                text(overlay,"R",tag+5.65f,y+3.55f,scale,white);
            }
        }
        if(busted){
            box(overlay,292.f,168.f,376.f,78.f,ink);
            box(overlay,292.f,243.f,376.f,3.f,teal);
            text(overlay,"BUSTED",355.f,186.f,7.f,white);
        }
        if(boardingHint&&!speed){
            constexpr float x=164.f,y=radarCenter.y+23.f;
            box(overlay,x,y,127.f,18.f,ink);
            box(overlay,x+3.f,y+2.f,14.f,14.f,teal);
            text(overlay,"E",x+6.65f,y+3.6f,1.55f,ink);
            text(overlay,"ENTER SEDAN",x+22.f,y+3.6f,1.50f,white);
        }
        if(destination&&rangeLabel){
            const auto label=std::to_string(distanceMeters(at,*destination))+" M";
            constexpr float x=164.f,y=radarCenter.y+48.f,scale=1.55f;
            box(overlay,x,y,11.f+float(label.size())*6.f*scale,18.f,ink);
            box(overlay,x,y,2.2f,18.f,pinColor);
            text(overlay,label.c_str(),x+7.f,y+3.55f,scale,white);
        }
        if(!district.empty()){
            
#ifdef __ANDROID__
            constexpr float right=932.f,y=206.f; // under the buttons, counters and stars
#else
            constexpr float right=932.f,y=485.f;
#endif

            const float scale=std::min(2.15f,308.f/(6.f*float(district.size())));
            const float w=12.f+6.f*scale*float(district.size()),h=24.f;
            box(overlay,right-w,y,w,h,ink);
            box(overlay,right-w,y+h-2.f,w,2.f,teal);
            const std::string name(district);
            text(overlay,name.c_str(),right-w+6.f,y+3.5f,scale,white);
        }
        if(!clock.empty()){
            const std::string now(clock);const float w=14.f+6.f*1.55f*float(now.size()),x=radarCenter.x-w*.5f,y=radarCenter.y+91.f;
            box(overlay,x,y,w,18.f,ink);box(overlay,x,y+16.f,w,2.f,teal);
            text(overlay,now.c_str(),x+7.f,y+3.f,1.55f,white);
        }
        if(!speech.empty()){
            const std::string said(speech);const float scale=2.6f,w=20.f+6.f*scale*float(said.size()),x=480.f-w*.5f,y=430.f;
            box(overlay,x,y,w,32.f,ink);box(overlay,x,y+30.f,w,2.f,teal);
            text(overlay,said.c_str(),x+10.f,y+7.f,scale,white);
        }
        if(purse){ // health and armour side by side, money under them
#ifdef __ANDROID__
            constexpr float top=96.f; // under the touch buttons
#else
            constexpr float top=14.f;
#endif
            constexpr float plate=72.f,plateTall=96.f,right=928.f-plate-10.f,wide=13.f,tall=23.f,thick=3.7f,step=18.5f,edge=1.6f;
            const Color red{.95f,.07f,.09f},blue{.08f,.40f,1.f},black{.02f,.02f,.02f},green{.16f,.90f,.24f},rim{.98f,.98f,.98f};
            const auto number=[&](int n,int width){std::string s=std::to_string(n);return std::string(std::max(0,width-int(s.size())),'0')+s;};
            // No panel: every shape is stamped round itself in its edge colour, then filled.
            const auto edged=[&](Color fill,Color line_,auto&& shape){
                for(int dx=-1;dx<=1;++dx)for(int dy=-1;dy<=1;++dy)if(dx||dy)shape(float(dx)*edge,float(dy)*edge,line_);
                shape(0.f,0.f,fill);
            };
            // Digital clock figures: seven bevelled bars with a slight lean. '$' is a 5 struck through.
            const auto clockText=[&](const std::string& what,float x,float y,Color fill,Color line_){
                edged(fill,line_,[&](float dx,float dy,Color c){
                    float at_=x;
                    for(char ch:what){
                        const auto pt=[&](float px,float py){return Point{at_+px+(tall-py)*.11f+dx,y+py+dy};};
                        const auto bar=[&](float x0,float y0,float x1,float y1){
                            const float h=thick*.5f;
                            if(y0==y1){quad(overlay,pt(x0+h,y0-h),pt(x1-h,y0-h),pt(x1-h,y0+h),pt(x0+h,y0+h),c);
                                triangle(overlay,pt(x0,y0),pt(x0+h,y0-h),pt(x0+h,y0+h),c);triangle(overlay,pt(x1,y0),pt(x1-h,y0+h),pt(x1-h,y0-h),c);}
                            else{quad(overlay,pt(x0-h,y0+h),pt(x0+h,y0+h),pt(x0+h,y1-h),pt(x0-h,y1-h),c);
                                triangle(overlay,pt(x0,y0),pt(x0+h,y0+h),pt(x0-h,y0+h),c);triangle(overlay,pt(x0,y1),pt(x0-h,y1-h),pt(x0+h,y1-h),c);}
                        };
                        static constexpr int lit[10]={0x3f,0x06,0x5b,0x4f,0x66,0x6d,0x7d,0x07,0x7f,0x6f}; // bits a..g
                        const int m=ch=='$'?lit[5]:ch>='0'&&ch<='9'?lit[ch-'0']:0;
                        const float l=thick*.5f,r=wide-l,t=l,mid=tall*.5f,bot=tall-l,g=.5f;
                        if(m&1)bar(l+g,t,r-g,t);
                        if(m&2)bar(r,t+g,r,mid-g);
                        if(m&4)bar(r,mid+g,r,bot-g);
                        if(m&8)bar(l+g,bot,r-g,bot);
                        if(m&16)bar(l,mid+g,l,bot-g);
                        if(m&32)bar(l,t+g,l,mid-g);
                        if(m&64)bar(l+g,mid,r-g,mid);
                        if(ch=='$'){bar(wide*.5f,-3.5f,wide*.5f,t+1.5f);bar(wide*.5f,bot-1.5f,wide*.5f,tall+3.5f);}
                        at_+=step;
                    }
                });
            };
            constexpr float three=step*2.f+wide,armor=right-three,life=armor-24.f-three-24.f;
            // Held weapon in an upright plate, right of the counters, as tall as both rows and the stars.
            // No weapons exist yet, so always the fist (punches and kicks).
            {
                constexpr float k=1.12f;
                const float fx=right+10.f,fy=top+1.f;
                box(glass,fx,fy,plate,plateTall,{.02f,.02f,.02f});
                const Color skin{.98f,.98f,.98f},ink_{.02f,.02f,.02f};
                const auto round=[&](float x,float y,float w,float h,float r,Color c){
                    box(overlay,x+r,y,w-2.f*r,h,c);box(overlay,x,y+r,w,h-2.f*r,c);
                    for(float cx:{x+r,x+w-r})for(float cy:{y+r,y+h-r})circle(overlay,{cx,cy},r,c);
                };
                // Each part carries its own outline, so later parts draw the creases over earlier ones.
                const auto part=[&](float x,float y,float w,float h,float r){
                    const float px=fx+plate*.5f+(x-29.5f)*k,py=fy+plateTall*.5f+(y-32.5f)*k,o=2.4f;
                    w*=k;h*=k;r*=k;
                    round(px-o,py-o,w+2.f*o,h+2.f*o,r+o,ink_);round(px,py,w,h,r,skin);
                };
                part(15.f,44.f,32.f,19.f,4.f);                       // wrist
                part(5.f,22.f,52.f,28.f,10.f);                       // palm
                part(2.f,6.f,13.5f,28.f,6.5f);part(16.f,2.f,13.5f,32.f,6.5f);  // curled fingers
                part(30.f,3.f,13.5f,31.f,6.5f);part(44.f,8.f,13.f,26.f,6.2f);
                part(3.f,31.f,41.f,14.f,7.f);                        // thumb across the front
            }
            // Heart: two lobes and a point.
            const float hx=life-15.f,hy=top+15.f;
            edged(red,rim,[&](float dx,float dy,Color c){
                circle(overlay,{hx-5.f+dx,hy-2.f+dy},6.1f,c);circle(overlay,{hx+5.f+dx,hy-2.f+dy},6.1f,c);
                triangle(overlay,{hx-10.9f+dx,hy+dy},{hx+10.9f+dx,hy+dy},{hx+dx,hy+11.5f+dy},c);});
            clockText(number((*purse)[0],3),life,top+4.f,red,rim);
            // Shield: flat top and pointed foot.
            const float sx=armor-15.f;
            edged(blue,rim,[&](float dx,float dy,Color c){
                box(overlay,sx-10.5f+dx,top+5.f+dy,21.f,10.f,c);
                triangle(overlay,{sx-10.5f+dx,top+15.f+dy},{sx+10.5f+dx,top+15.f+dy},{sx+dx,top+27.f+dy},c);});
            clockText(number((*purse)[1],3),armor,top+4.f,blue,rim);
            const std::string money=number((*purse)[2],7);const float left=right-step*float(money.size()-1)-wide;
            clockText("$",left-step-4.f,top+39.f,black,green);
            clockText(money,left,top+39.f,black,green);
            // Six wanted stars under the money, lit from the right. Only the one-level police chase exists so far.
            {
                const int level=wanted==WantedHud::Star::hidden?0:1;
                // The old badge blinked while the police were losing him; the lit star keeps that.
                const bool dim=wanted==WantedHud::Star::fadingLow;
                const Color gold{.72f,.52f,.04f};
                for(int n=0;n<6;++n){
                    const Point c0{right-13.f-29.f*float(n),top+84.f};
                    edged(n<level&&!dim?gold:black,rim,[&](float dx,float dy,Color c){
                        const Point o{c0.x+dx,c0.y+dy};
                        for(size_t i=0;i<starTips.size();++i)triangle(overlay,o,plus(o,mul(starTips[i],13.f)),plus(o,mul(starTips[(i+1)%starTips.size()],13.f)),c);});
                }
            }
        }
        if(!purse)wantedStar(overlay,wanted); // with the counters up, the row of stars replaces the badge
        drawOverlay();
    }
};
