#pragma once
#include <sstream>
#include <string_view>

struct Box {V3d lo,hi;};
struct Region {
    float x0,z0,x1,z1;
    bool has(float x,float z)const{return x>=x0&&x<=x1&&z>=z0&&z<=z1;}
};
#include "service_circuit.hpp"
#include "traffic_signals.hpp"
struct Land {Region area;float south,north;};
// Which authored rectangles lie over each 8 m square, in authored order, so a lookup need not walk
// all of them. The island has thousands and the game asks several thousand times a tick.
struct AreaGrid{
    static constexpr float cell=8.f;size_t built=size_t(-1);float x0=0,z0=0;int nx=0,nz=0;std::vector<uint32_t> start,ids;
    struct Span{const uint32_t*a;const uint32_t*b;const uint32_t*begin()const{return a;}const uint32_t*end()const{return b;}size_t size()const{return size_t(b-a);}uint32_t operator[](size_t i)const{return a[i];}};
    template<class Bounds> Span at(size_t count,Bounds bounds,float x,float z){
        if(built!=count){
            built=count;float x1=-1e9f,z1=-1e9f;x0=z0=1e9f;
            for(size_t i=0;i<count;++i){const Region r=bounds(i);x0=std::min(x0,r.x0);z0=std::min(z0,r.z0);x1=std::max(x1,r.x1);z1=std::max(z1,r.z1);}
            nx=count?std::min(512,int((x1-x0)/cell)+1):0;nz=count?std::min(512,int((z1-z0)/cell)+1):0;
            std::vector<std::vector<uint32_t>> bins(size_t(nx)*size_t(nz));
            for(size_t i=0;i<count;++i){const Region r=bounds(i);
                for(int j=std::max(0,int((r.z0-z0)/cell));j<=std::min(nz-1,int((r.z1-z0)/cell));++j)
                    for(int k=std::max(0,int((r.x0-x0)/cell));k<=std::min(nx-1,int((r.x1-x0)/cell));++k)bins[size_t(j)*nx+k].push_back(uint32_t(i));}
            start.assign(bins.size()+1,0);ids.clear();
            for(size_t c=0;c<bins.size();++c){start[c]=uint32_t(ids.size());ids.insert(ids.end(),bins[c].begin(),bins[c].end());}
            start[bins.size()]=uint32_t(ids.size());
        }
        if(!count||x<x0||z<z0)return {nullptr,nullptr};
        const int k=int((x-x0)/cell),j=int((z-z0)/cell);if(k>=nx||j>=nz)return {nullptr,nullptr};
        const size_t c=size_t(j)*nx+k;return {ids.data()+start[c],ids.data()+start[c+1]};
    }
};
struct ParkedSedan {V3d at;float yaw;V3d tint; Box offset;};
constexpr size_t firstEastWalker=9,eastWalkerEnd=12,maxWalkers=70;
struct SidewalkLoop {TrafficSpec track;int direction=1;float start=0;};
struct MarkedCrossing {
    Region road{};int actor=-1;float west=0,east=0,radius=0,entry=0;
    float z()const{return (road.z0+road.z1)*.5f;}
};
struct NamedDistrict {Region area;std::string name;};

struct WorldLayout {
    bool seafront=false;
    std::vector<Region> walks,roads;
    struct RoadLink {float x0,z0,x1,z1,width;};
    std::vector<RoadLink> roadLinks;
    Region roadLinkBounds{1.f,1.f,-1.f,-1.f};
    bool ridge=false;
    std::vector<Land> flats,ramps,ramps_x;
    std::vector<Box> props,unblock;
    // Ground level where the highway was cut through the old city, over whatever ramp or floor was there.
    std::vector<Region> cuts;
    // Smooth hills on the new land: a grid of heights, read between its points.
    struct HillField{float x0,z0,cell;int nx,nz;std::vector<float> h;
        float at(float x,float z)const{
            const float u=(x-x0)/cell,w=(z-z0)/cell;if(u<0||w<0||u>=nx-1||w>=nz-1)return 0.f;
            const int i=int(u),j=int(w),k=j*nx+i;const float a=u-i,b=w-j;
            return (h[k]*(1-a)+h[k+1]*a)*(1-b)+(h[k+nx]*(1-a)+h[k+nx+1]*a)*b;
        }
    };
    std::vector<HillField> hills;
    float rise(float x,float z)const{for(const auto& f:hills){const float v=f.at(x,z);if(v>.02f)return v;}return 0.f;}
    static constexpr size_t maxParking=32;
    std::vector<ParkedSedan> parking;
    TrafficSpec service;
    bool serviceOn=false,civilianOn=false;
    TrafficSpec civilian,grid,cooper,east;
    bool gridOn=false,cooperOn=false,eastOn=false;
    float gridStart=0,cooperStart=0,eastStart=0;
    float civilianStart=0,civilianOffset=0;
    std::array<float,4> civilianTaper{};
    std::vector<SidewalkLoop> sidewalks;
    MarkedCrossing crossing;
    std::vector<NamedDistrict> districts;
    std::vector<std::string> meshes;
    std::vector<V3d> lamps;
    std::array<std::vector<JunctionGate>,4> junctionGates;
    // Which way each authored loop is driven. The seafront city keeps right; older fixtures keep the directions they were recorded with.
    bool serviceBack=false,gridBack=true,cooperBack=true,eastBack=false,keepRight=false;
    std::array<bool,junctionSignals.size()> junctionPresent{};
    static Region region(std::istringstream& in){
        Region r{}; if(!(in>>r.x0>>r.z0>>r.x1>>r.z1)||!std::isfinite(r.x0)||!std::isfinite(r.z0)||!std::isfinite(r.x1)||!std::isfinite(r.z1)||r.x0>=r.x1||r.z0>=r.z1)throw std::runtime_error("Bad world region");return r;
    }
    static Box readBox(std::istringstream& ss){
        Box b{};if(!(ss>>b.lo.x>>b.lo.y>>b.lo.z>>b.hi.x>>b.hi.y>>b.hi.z)||!std::isfinite(b.lo.x)||!std::isfinite(b.lo.y)||!std::isfinite(b.lo.z)||!std::isfinite(b.hi.x)||!std::isfinite(b.hi.y)||!std::isfinite(b.hi.z)||b.lo.x>=b.hi.x||b.lo.y>=b.hi.y||b.lo.z>=b.hi.z)throw std::runtime_error("Bad world box");return b;
    }
    explicit WorldLayout(const std::string& root,bool shoreline=false){
        seafront=shoreline;
        std::ifstream raw(root+"/world/layout.txt");std::string line;
        if(!std::getline(raw,line)||line!="world 1")throw std::runtime_error("Missing or incompatible world layout");
        // The seafront lives in its own file, so retained fixtures keep the city they were recorded in.
        std::stringstream shore;if(seafront)for(const char* name:{"/world/island.txt","/world/seafront.txt","/world/alleys.txt","/world/hills.txt","/world/southhill.txt","/world/terrace_ridge.txt","/world/dense.txt","/world/east.txt","/world/port.txt","/world/south.txt"}){std::ifstream part(root+name);if(!part)throw std::runtime_error("Missing expansion layout");shore<<part.rdbuf();}
        while(std::getline(raw,line)||(seafront&&std::getline(shore,line))){
            std::istringstream in(line);std::string op;
            if(!(in>>op)||op[0]=='#')continue;
            if(op=="replace"){
                std::string from,to;in>>from>>to;
                auto at=std::find(meshes.begin(),meshes.end(),from);if(at==meshes.end())throw std::runtime_error("Nothing to replace");*at=to;
            }else if(op=="mesh"){
                std::string file;in>>file;
                if(file.size()<=4||file.substr(file.size()-4)!=".rwg"||file.find_first_not_of("abcdefghijklmnopqrstuvwxyz0123456789_.")!=std::string::npos||file.find("..")!=std::string::npos)throw std::runtime_error("Bad world mesh name");
                if(std::find(meshes.begin(),meshes.end(),file)!=meshes.end())throw std::runtime_error("Duplicate world mesh");meshes.push_back(file);ridge|=file=="terrace_ridge.rwg";
            }else if(op=="lamp"){
                V3d p{};if(!(in>>p.x>>p.y>>p.z)||!std::isfinite(p.x)||!std::isfinite(p.y)||!std::isfinite(p.z)||p.y<3.f||p.y>18.f||lamps.size()>=128)throw std::runtime_error("Bad street lamp");
                for(auto q:lamps)if(flat(p,q)<.25f)throw std::runtime_error("Duplicate street lamp");
                lamps.push_back(p);
            }else if(op=="walk"||op=="drive") (op=="walk"?walks:roads).push_back(region(in));
            else if(op=="cut"){const auto r=region(in);cuts.push_back(r);walks.push_back(r);roads.push_back(r);}
            else if(op=="hfield"){
                HillField f{};if(!(in>>f.x0>>f.z0>>f.cell>>f.nx>>f.nz)||f.cell<1.f||f.nx<2||f.nz<2||f.nx>128||f.nz>128||hills.size()>=8)throw std::runtime_error("Bad hill");
                f.h.resize(size_t(f.nx*f.nz));for(auto& v:f.h)if(!(in>>v)||!std::isfinite(v)||v<0.f||v>20.f)throw std::runtime_error("Bad hill height");
                hills.push_back(std::move(f));
            }
            else if(op=="road_link"){
                RoadLink l{};
                if(!(in>>l.x0>>l.z0>>l.x1>>l.z1>>l.width)||!std::isfinite(l.x0+l.z0+l.x1+l.z1+l.width)||
                   std::max({std::abs(l.x0),std::abs(l.x1),std::abs(l.z0),std::abs(l.z1)})>100000.f||l.width<1.25f||l.width>8.f||
                   std::hypot(l.x1-l.x0,l.z1-l.z0)<.02f||roadLinks.size()>=384)throw std::runtime_error("Invalid curved road segment");
                Region r{std::min(l.x0,l.x1)-l.width,std::min(l.z0,l.z1)-l.width,std::max(l.x0,l.x1)+l.width,std::max(l.z0,l.z1)+l.width};
                if(roadLinks.empty())roadLinkBounds=r;
                else roadLinkBounds={std::min(r.x0,roadLinkBounds.x0),std::min(r.z0,roadLinkBounds.z0),std::max(r.x1,roadLinkBounds.x1),std::max(r.z1,roadLinkBounds.z1)};
                roadLinks.push_back(l);
            }
            // A new road through an older block takes that block's wall away; it must name one exactly.
            else if(op=="drop"){
                const Box b=readBox(in);auto near=[](V3d a,V3d c){return std::abs(a.x-c.x)<.004f&&std::abs(a.y-c.y)<.004f&&std::abs(a.z-c.z)<.004f;};
                auto at=std::find_if(props.begin(),props.end(),[&](const Box&o){return near(b.lo,o.lo)&&near(b.hi,o.hi);});
                if(at==props.end())throw std::runtime_error("Road cut did not match a block");props.erase(at);
            }
            else if(op=="block"||op=="unblock") (op=="block"?props:unblock).push_back(readBox(in));
            else if(op=="sidewalk_loop"){
                if(sidewalks.size()>=maxWalkers)throw std::runtime_error("Too many sidewalk circuits");
                SidewalkLoop p;auto& track=p.track;
                track.route=region(in);const auto a=track.route;
                if(!(in>>track.radius>>track.speed>>p.direction>>p.start)||!std::isfinite(track.radius)||!std::isfinite(track.speed)||!std::isfinite(p.start)||track.radius<.44f||track.radius>=.5f*std::min(a.x1-a.x0,a.z1-a.z0)||track.speed<.6f||track.speed>1.65f||std::abs(p.direction)!=1||p.start<0||p.start>=ServiceCircuit::length(track))throw std::runtime_error("Bad sidewalk circuit");
                sidewalks.push_back(p);
            }
            else if(op=="marked_crossing"){
                auto& c=crossing;
                if(c.actor>=0||!(in>>c.actor)||c.actor<0||size_t(c.actor)>=sidewalks.size())throw std::runtime_error("Bad crossing walker");
                c.road=region(in);
                if(!(in>>c.west>>c.east>>c.radius)||!std::isfinite(c.west)||!std::isfinite(c.east)||!std::isfinite(c.radius)||
                    !(c.west<c.road.x0&&c.east>c.road.x1)||c.radius<.30f||c.radius>.7f)throw std::runtime_error("Bad crossing landing");
                const auto& w=sidewalks[c.actor];const auto r=w.track.route;const float rr=w.track.radius;
                if(w.direction!=1||std::abs(r.x1+c.radius-c.west)>.001f||c.z()-c.radius<=r.z0+rr||c.z()+c.radius>=r.z1-rr)
                    throw std::runtime_error("Crossing does not join its sidewalk");
                c.entry=2*(r.x1-r.x0-2*rr)+(r.z1-r.z0-2*rr)+1.5f*pi*rr+c.z()-c.radius-(r.z0+rr);
            }
            else if(op=="service_loop"){
                if(serviceOn)throw std::runtime_error("Only one service car is supported");
                service.route=region(in);service.yield=region(in);
                const auto r=service.route;
                if(!(in>>service.radius>>service.speed>>service.gate)||!std::isfinite(service.radius)||!std::isfinite(service.speed)||!std::isfinite(service.gate)||service.radius<1.85f||service.radius>=.5f*std::min(r.x1-r.x0,r.z1-r.z0)||service.speed<.35f||service.speed>3.f||service.gate<1.f||service.gate>r.x1-r.x0-2*service.radius-.7f)throw std::runtime_error("Bad service circuit");
                serviceOn=true;
            }else if(op=="civilian_loop"){
                if(civilianOn)throw std::runtime_error("Only one Market Street civilian car is supported");
                civilian.route=region(in);const auto r=civilian.route;
                auto& z=civilianTaper;
                if(!(in>>civilian.radius>>civilian.speed>>civilianStart>>civilianOffset>>z[0]>>z[1]>>z[2]>>z[3])||
                    !std::isfinite(civilian.radius)||!std::isfinite(civilian.speed)||!std::isfinite(civilianStart)||!std::isfinite(civilianOffset)||
                    civilian.radius<2.1f||civilian.radius>=.5f*std::min(r.x1-r.x0,r.z1-r.z0)||civilian.speed<1.5f||civilian.speed>5.5f||
                    civilianStart<0||civilianStart>=ServiceCircuit::length(civilian)||civilianOffset<0||civilianOffset>=r.x1-r.x0-2.6f||
                    !(r.z0+civilian.radius<z[0]&&z[0]<z[1]&&z[1]<z[2]&&z[2]<z[3]&&z[3]<r.z1-civilian.radius))throw std::runtime_error("Bad civilian circuit");
                civilianOn=true;
            }else if(op=="grid_loop"){
                if(gridOn)throw std::runtime_error("Only one grid car is supported");
                grid.route=region(in);const auto r=grid.route;
                if(!(in>>grid.radius>>grid.speed>>gridStart)||!std::isfinite(grid.radius)||!std::isfinite(grid.speed)||!std::isfinite(gridStart)||
                   grid.radius<2.1f||grid.radius>=.5f*std::min(r.x1-r.x0,r.z1-r.z0)||grid.speed<1.5f||grid.speed>4.5f||
                   gridStart<0||gridStart>=ServiceCircuit::length(grid))throw std::runtime_error("Bad grid circuit");
                gridOn=true;
            }else if(op=="cooper_loop"){
                if(cooperOn)throw std::runtime_error("Only one cooper car is supported");
                cooper.route=region(in);const auto r=cooper.route;
                if(!(in>>cooper.radius>>cooper.speed>>cooperStart)||!std::isfinite(cooper.radius)||!std::isfinite(cooper.speed)||!std::isfinite(cooperStart)||
                   cooper.radius<2.1f||cooper.radius>=.5f*std::min(r.x1-r.x0,r.z1-r.z0)||cooper.speed<1.5f||cooper.speed>4.5f||
                   cooperStart<0||cooperStart>=ServiceCircuit::length(cooper))throw std::runtime_error("Bad cooper circuit");
                cooperOn=true;
            }else if(op=="east_loop"){
                if(eastOn)throw std::runtime_error("Only one Foundry East car is supported");
                east.route=region(in);const auto r=east.route;
                if(!(in>>east.radius>>east.speed>>eastStart)||!std::isfinite(east.radius)||!std::isfinite(east.speed)||!std::isfinite(eastStart)||
                   east.radius<2.1f||east.radius>=.5f*std::min(r.x1-r.x0,r.z1-r.z0)||east.speed<1.5f||east.speed>4.5f||
                   eastStart<0||eastStart>=ServiceCircuit::length(east))throw std::runtime_error("Bad Foundry East circuit");
                eastOn=true;
            }else if(op=="parked_sedan"){
                std::string paint;V3d at{};int heading=-1;
                if(!(in>>paint>>at.x>>at.z>>heading)||!std::isfinite(at.x)||!std::isfinite(at.z)||std::abs(at.x)>100000.f||std::abs(at.z)>100000.f||heading<0||heading>=360||heading%90||parking.size()>=maxParking|| (paint!="slate"&&paint!="sage"&&paint!="ochre"&&paint!="original"))throw std::runtime_error("Bad parked sedan");
                const auto b=readBox(in);
                parking.push_back({at,float(heading)*pi/180.f,paint=="slate"?V3d{.52f,.84f,1.65f}:paint=="sage"?V3d{.52f,.83f,.73f}:paint=="ochre"?V3d{1.05f,.89f,.65f}:V3d{1,1,1},b});
            }else if(op=="flat"||op=="ramps"||op=="ramp_x"){
                const auto r=region(in);float a=0,b=0;
                if(!(in>>a)||!std::isfinite(a))throw std::runtime_error("Bad world surface");b=a;
                if(op!="flat"&&(!(in>>b)||!std::isfinite(b)))throw std::runtime_error("Bad world ramp");
                (op=="flat"?flats:op=="ramp_x"?ramps_x:ramps).push_back({r,a,b});
            }else if(op=="district"){
                auto r=region(in);std::string label;std::getline(in>>std::ws,label);
                if(label.empty()||label.size()>70||label.find_first_not_of("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789 -'")!=std::string::npos)throw std::runtime_error("Bad district label");districts.push_back({r,label});
            }else throw std::runtime_error("Unknown world record: "+op);
            std::string extra;if(in>>extra)throw std::runtime_error("Extra world field: "+line);
        }
        junctionPresent={gridOn,gridOn&&std::find(meshes.begin(),meshes.end(),"freight_road.rwg")!=meshes.end(),gridOn&&cooperOn};
        if(seafront){
            keepRight=true;serviceBack=true;gridBack=false;cooperBack=false;eastBack=true;
            // The East lay-by sits on the far side, so its car now faces the other way.
            for(auto& parked:parking)if(std::abs(parked.at.x-66.13f)<.1f)parked.yaw=pi;
            // The patrol loop's Market Street leg moves across to the other lane.
            if(gridOn)grid.route.x0=2.f*16.19f-grid.route.x0;
            // Likewise Foundry East's western leg, which shares the patrol's northbound lane.
            if(eastOn)east.route.x0=2.f*109.f-east.route.x0;
        }
        if(serviceOn)junctionGates[0]=makeJunctionGates(service,serviceBack);
        if(civilianOn)junctionGates[1]=makeJunctionGates(civilian,true);
        if(gridOn)junctionGates[2]=makeJunctionGates(grid,gridBack);
        if(cooperOn)junctionGates[3]=makeJunctionGates(cooper,cooperBack);
        for(auto& gs:junctionGates)gs.erase(std::remove_if(gs.begin(),gs.end(),[&](auto g){return !junctionPresent[g.junction];}),gs.end());
        for(auto& parked:parking){
            parked.at.y=surface(parked.at.x,parked.at.z);
            if(!walking(parked.at,0.f)||!roadAt(parked.at.x,parked.at.z))throw std::runtime_error("Parked sedan outside authored world");
        }
        if(meshes.empty()||walks.empty()||roads.empty()||flats.empty())throw std::runtime_error("Incomplete world layout");
    }
    static bool contains(const std::vector<Region>& zones,float x,float z){for(const auto& r:zones)if(r.has(x,z))return true;return false;}
    mutable AreaGrid walkGrid,roadGrid,linkGrid,cutGrid,flatGrid,rampGrid,rampXGrid;
    static bool inZones(AreaGrid& g,const std::vector<Region>& zones,float x,float z){
        for(const auto i:g.at(zones.size(),[&](size_t k){return zones[k];},x,z))if(zones[i].has(x,z))return true;return false;}
    // The last authored slope or floor over a point, as walking the list backwards would find it.
    static const Land* topLand(AreaGrid& g,const std::vector<Land>& lands,float x,float z){
        const auto span=g.at(lands.size(),[&](size_t k){return lands[k].area;},x,z);
        for(size_t n=span.size();n--;)if(lands[span[n]].area.has(x,z))return &lands[span[n]];return nullptr;}
    bool walking(V3d q,float r)const{
        for(float dx:{-r,0.f,r})for(float dz:{-r,0.f,r})if(!inZones(walkGrid,walks,q.x+dx,q.z+dz))return false;
        return true;
    }
    bool roadAt(float x,float z)const{
        if(inZones(roadGrid,roads,x,z))return true;
        if(!roadLinkBounds.has(x,z))return false;
        for(const auto i:linkGrid.at(roadLinks.size(),[&](size_t k){const auto& r=roadLinks[k];return Region{std::min(r.x0,r.x1)-r.width,std::min(r.z0,r.z1)-r.width,std::max(r.x0,r.x1)+r.width,std::max(r.z0,r.z1)+r.width};},x,z)){
            const auto& r=roadLinks[i];
            if(x<std::min(r.x0,r.x1)-r.width||x>std::max(r.x0,r.x1)+r.width||z<std::min(r.z0,r.z1)-r.width||z>std::max(r.z0,r.z1)+r.width)continue;
            const float dx=r.x1-r.x0,dz=r.z1-r.z0;
            const float t=clamp(((x-r.x0)*dx+(z-r.z0)*dz)/(dx*dx+dz*dz),0.f,1.f);
            const float a=x-r.x0-t*dx,b=z-r.z0-t*dz;
            if(a*a+b*b<=r.width*r.width)return true;
        }
        return false;
    }
    bool driving(V3d q,float r)const{
        for(float dx:{-r,0.f,r})if(!roadAt(q.x+dx,q.z))return false;
        return true;
    }
    // On the hill the road falls away steadily, so a fast car keeps its wheels on it.
    bool hillside(float x,float z)const{for(const auto& r:ramps_x)if(std::abs(r.north-r.south)>2.f&&r.area.has(x,z))return true;return rise(x,z)>.3f||(seafront&&z>55.f&&x<-9.f)||(ridge&&x>=-10.f&&x<34.2f&&z>=94.f&&z<149.f);}
    bool paved(float x,float z)const{return inZones(cutGrid,cuts,x,z)||topLand(flatGrid,flats,x,z);}
    float surface(float x,float z)const{
        if(inZones(cutGrid,cuts,x,z))return .012f;
        if(const float h=rise(x,z);h>0.f)return .012f+h;
        if(const Land*it=topLand(rampXGrid,ramps_x,x,z))return it->south+(it->north-it->south)*(x-it->area.x0)/(it->area.x1-it->area.x0);
        if(const Land*it=topLand(rampGrid,ramps,x,z))return it->south+(it->north-it->south)*(z-it->area.z0)/(it->area.z1-it->area.z0);
        if(const Land*it=topLand(flatGrid,flats,x,z))return it->south;
        return .088f;
    }
    const std::string* district(V3d p)const{for(auto it=districts.rbegin();it!=districts.rend();++it)if(it->area.has(p.x,p.z))return &it->name;return nullptr;}
    std::string_view positionDistrict(V3d p)const{
        if(const auto* name=district(p))return *name;
        // The world bake emits the original Market Street walk before expansions.
        return walks.front().has(p.x,p.z)?"Market Street":std::string_view{};
    }
    void collision(std::vector<Box>& boxes)const{
        auto near=[](V3d a,V3d b){return std::abs(a.x-b.x)<.004f&&std::abs(a.y-b.y)<.004f&&std::abs(a.z-b.z)<.004f;};
        for(const auto& b:unblock){
            auto at=std::find_if(boxes.begin(),boxes.end(),[&](const Box&o){return near(b.lo,o.lo)&&near(b.hi,o.hi);});
            if(at==boxes.end())throw std::runtime_error("World opening did not match sealed collision");boxes.erase(at);
        }
        boxes.insert(boxes.end(),props.begin(),props.end());
        for(auto q:parking)boxes.push_back({rw::add(q.at,q.offset.lo),rw::add(q.at,q.offset.hi)});
    }
};
