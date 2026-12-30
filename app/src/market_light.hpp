#pragma once
#include <memory>
#include "perf.hpp"
#include "market_lite.hpp"
#include "market_fast.hpp"
#include "diag.hpp"
#include "gles_glue.hpp"
#include "splash.hpp"
// OpenGL materials and shadow pass hosted by librw's camera/framebuffer.
#include <algorithm>
#include <unordered_map>
#include <array>
#include <cstdint>
#include <cstddef>
#include <cstring>
#include <fstream>
#include <stdexcept>
#include <string>
#include <vector>
#include "rain.hpp"
#include "wind_litter.hpp"
#include "sedan_exhaust.hpp"
#include "engine_smoke.hpp"
#include "tire_blowout.hpp"
#include "skid_marks.hpp"
#include "harbor_gulls.hpp"
#include "street_pigeons.hpp"
#include "palm_breeze.hpp"
#include "chimney_smoke.hpp"
#include "sky_clouds.hpp"
#include "shop_signs.hpp"
#include "street_lamps.hpp"
#include "yard_fences.hpp"
#include "bollard_wear.hpp"
#include "street_steam.hpp"

struct LitVertex{float x,y,z,u,v,r,g,b,nx,ny,nz,kind;};
inline constexpr size_t maxOmissionRuns=StreetLamps::sites.size()*5+YardFences::sites.size()*3;
struct LampRun{GLint first,end;size_t index;};
struct CullSeg{GLint first,end;float lo[3],hi[3];};
// The solid core of a building. What lies wholly behind one, seen from the eye, is not sent to the screen.
struct Occluder{float lo[3],hi[3];};
inline void boundSegments(std::vector<CullSeg>&out,const std::vector<LitVertex>&data){
    constexpr size_t step=600;out.clear();
    for(size_t first=0;first<data.size();first+=step){
        const size_t end=std::min(data.size(),first+step);
        CullSeg s{GLint(first),GLint(end),{data[first].x,data[first].y,data[first].z},{data[first].x,data[first].y,data[first].z}};
        for(size_t i=first+1;i<end;++i){const float p[3]={data[i].x,data[i].y,data[i].z};for(int k=0;k<3;++k){s.lo[k]=std::min(s.lo[k],p[k]);s.hi[k]=std::max(s.hi[k],p[k]);}}
        out.push_back(s);
    }
}
struct LitBatch{std::shared_ptr<LitBatch> far;GLuint proxyVao=0,proxyVbo=0;GLsizei proxyCount=0;std::vector<CullSeg> segs;std::vector<LampRun> lampRuns;uint64_t lampMask=0;uint32_t texture=0;GLsizei count=0;GLuint vao=0,vbo=0;rw::V3d center{};float reach=0.f;};
// Tops of the authored planter shrubs, gathered as street meshes load.
inline std::vector<rw::V3d>& shrubTops(){static std::vector<rw::V3d> v;return v;}
inline void gatherShrubs(const std::vector<LitVertex>&data){
    for(size_t j=0;j+2<data.size();j+=3){
        const LitVertex* t=&data[j];
        if(t[0].kind!=2.f||t[0].r<.235f||t[0].r>.305f||t[0].g<.365f||t[0].g>.428f||std::abs(t[0].b-.20f)>.004f)continue;
        for(int k=0;k<3;k++){
            const auto&a=t[k];const auto&b=t[(k+1)%3];const auto&c=t[(k+2)%3];
            if(a.y<b.y+.4f||a.y<c.y+.4f)continue;
            bool seen=false;for(const auto&q:shrubTops())if(std::abs(q.x-a.x)<.05f&&std::abs(q.z-a.z)<.05f){seen=true;break;}
            if(!seen&&shrubTops().size()<600)shrubTops().push_back({a.x,a.y,a.z});
        }
    }
}
// A lighter copy of a small model, used only to cast its shadow. Corners closer than
// 6 cm (about one shadow texel) are merged, so the shadow looks the same.
inline std::vector<LitVertex> shadowProxy(const std::vector<LitVertex>&data,float size=.06f){
    std::vector<LitVertex> out;
    std::unordered_map<uint64_t,const LitVertex*> cells;cells.reserve(data.size());
    const auto cell=[size](float v){return uint64_t(int64_t(std::floor(v/size))&0x1fffff);};
    const auto pick=[&](const LitVertex&v){
        const uint64_t key=cell(v.x)|(cell(v.y)<<21)|(cell(v.z)<<42);
        return cells.emplace(key,&v).first->second;
    };
    for(size_t i=0;i+2<data.size();i+=3){
        const LitVertex*a=pick(data[i]),*b=pick(data[i+1]),*c=pick(data[i+2]);
        if(a==b||b==c||a==c)continue;
        LitVertex t[3]={data[i],data[i+1],data[i+2]};const LitVertex*at[3]={a,b,c};
        for(int k=0;k<3;++k){t[k].x=at[k]->x;t[k].y=at[k]->y;t[k].z=at[k]->z;out.push_back(t[k]);}
    }
    return out;
}
struct LitModel{
    LitModel()=default;
    std::vector<LitBatch> batches,panes;
    std::array<int,3> shopFaces{};
    bool carShell=false;
    int area=0; // perf::ATown and friends
    GLsizei bollardBaseCount=0;
    // While set, each batch loaded also gets a thinned copy for drawing it far away.
    static inline float thinCell=0.f;
    static LitBatch upload(uint32_t tex,const std::vector<LitVertex>&data){
        LitBatch b;b.texture=tex;b.count=static_cast<GLsizei>(data.size());
        glGenVertexArrays(1,&b.vao);glBindVertexArray(b.vao);
        glGenBuffers(1,&b.vbo);glBindBuffer(GL_ARRAY_BUFFER,b.vbo);glBufferData(GL_ARRAY_BUFFER,data.size()*sizeof(LitVertex),data.data(),GL_STATIC_DRAW);
        const GLint sizes[]{3,2,3,3,1};const size_t offsets[]{0,3,5,8,11};
        for(GLuint j=0;j<5;j++){glEnableVertexAttribArray(j);glVertexAttribPointer(j,sizes[j],GL_FLOAT,GL_FALSE,sizeof(LitVertex),(const void*)(offsets[j]*sizeof(float)));}
        boundSegments(b.segs,data);
        // Overhead conductors are thinner than a shadow texel and would print dashed lines on the road,
        // so the batch casts from a copy without them.
        const auto wire=[](const LitVertex&v){return std::abs(v.r-.0913f)<1e-4f&&std::abs(v.g-.0917f)<1e-4f&&std::abs(v.b-.0919f)<1e-4f;};
        if(std::any_of(data.begin(),data.end(),wire)){
            std::vector<LitVertex> solid;solid.reserve(data.size());
            for(size_t i=0;i+2<data.size();i+=3)if(!wire(data[i]))solid.insert(solid.end(),data.begin()+i,data.begin()+i+3);
            b.proxyCount=GLsizei(solid.size());
            glGenVertexArrays(1,&b.proxyVao);glBindVertexArray(b.proxyVao);
            glGenBuffers(1,&b.proxyVbo);glBindBuffer(GL_ARRAY_BUFFER,b.proxyVbo);glBufferData(GL_ARRAY_BUFFER,solid.size()*sizeof(LitVertex),solid.data(),GL_STATIC_DRAW);
            for(GLuint j=0;j<5;j++){glEnableVertexAttribArray(j);glVertexAttribPointer(j,sizes[j],GL_FLOAT,GL_FALSE,sizeof(LitVertex),(const void*)(offsets[j]*sizeof(float)));}
            glBindVertexArray(b.vao);glBindBuffer(GL_ARRAY_BUFFER,b.vbo);
        }else if(data.size()>600&&!std::getenv("GAME_NOPROXY")){
            float lo[3]={1e9f,1e9f,1e9f},hi[3]={-1e9f,-1e9f,-1e9f};
            for(const auto&g:b.segs)for(int k=0;k<3;++k){lo[k]=std::min(lo[k],g.lo[k]);hi[k]=std::max(hi[k],g.hi[k]);}
            if(hi[0]-lo[0]<7.f&&hi[1]-lo[1]<7.f&&hi[2]-lo[2]<7.f){
                const auto light=shadowProxy(data);
                if(!light.empty()&&light.size()<data.size()*7/10){
                    b.proxyCount=GLsizei(light.size());
                    glGenVertexArrays(1,&b.proxyVao);glBindVertexArray(b.proxyVao);
                    glGenBuffers(1,&b.proxyVbo);glBindBuffer(GL_ARRAY_BUFFER,b.proxyVbo);glBufferData(GL_ARRAY_BUFFER,light.size()*sizeof(LitVertex),light.data(),GL_STATIC_DRAW);
                    const GLint sizes[]{3,2,3,3,1};const size_t offsets[]{0,3,5,8,11};
                    for(GLuint j=0;j<5;j++){glEnableVertexAttribArray(j);glVertexAttribPointer(j,sizes[j],GL_FLOAT,GL_FALSE,sizeof(LitVertex),(const void*)(offsets[j]*sizeof(float)));}
                    glBindVertexArray(b.vao);glBindBuffer(GL_ARRAY_BUFFER,b.vbo);
                }
            }
        }
        if(data.size())for(const auto&v:data)b.center=rw::add(b.center,rw::scale(rw::V3d{v.x,v.y,v.z},1.f/data.size()));
        glBindVertexArray(0);
        if(thinCell>0.f){const float size=thinCell;thinCell=0.f;const auto few=shadowProxy(data,size);
            if(!few.empty()&&few.size()<data.size()*9/10)b.far=std::make_shared<LitBatch>(upload(tex,few));
            thinCell=size;}
        return b;
    }
    static inline bool splitSmall=false;
    // Stable sort of whole triangles into ground squares; owned fittings keep their order at the end.
    template<class Owned> static void groupByPlace(std::vector<LitVertex>&data,Owned owned){
        constexpr float cell=14.f;
        const size_t tris=data.size()/3;std::vector<std::pair<uint64_t,uint32_t>> key;key.reserve(tris);
        for(uint32_t t=0;t<tris;++t){const LitVertex*v=&data[t*3];
            const float x=(v[0].x+v[1].x+v[2].x)/3.f,z=(v[0].z+v[1].z+v[2].z)/3.f;
            key.push_back({owned(v)?UINT64_MAX:(uint64_t(uint32_t(int(std::floor(z/cell))+4096))<<32)|uint32_t(int(std::floor(x/cell))+4096),t});}
        std::stable_sort(key.begin(),key.end(),[](const auto&a,const auto&b){return a.first<b.first;});
        std::vector<LitVertex> out;out.reserve(data.size());
        for(const auto&q:key)out.insert(out.end(),data.begin()+q.second*3,data.begin()+q.second*3+3);
        data.swap(out);
    }
    static constexpr float smallCircle=50.f,middleCircle=100.f; // diameters, metres ahead
    // His three-circle idea, in the game since he asked for it on Dec 30. NOCIRCLES turns it off for comparisons.
    static bool circles(){static const bool on=std::getenv("NOCIRCLES")==nullptr;return on;}
    // Whole loose objects only (joined corners), never part of a larger surface, so nothing gets holes.
    void addSmall(uint32_t texture,std::vector<LitVertex>&data){
        const size_t tris=data.size()/3;std::vector<uint32_t> par(tris);for(uint32_t i=0;i<tris;++i)par[i]=i;
        const auto find=[&](uint32_t k){while(par[k]!=k)k=par[k]=par[par[k]];return k;};
        std::unordered_map<uint64_t,uint32_t> seen;seen.reserve(data.size());
        for(size_t i=0;i<tris*3;++i){const auto&v=data[i];
            const uint64_t key=(uint64_t(uint32_t(std::lround(v.x*40.f))&0x1fffff)<<42)|(uint64_t(uint32_t(std::lround(v.y*40.f))&0x1fffff)<<21)|uint64_t(uint32_t(std::lround(v.z*40.f))&0x1fffff);
            const auto r=seen.emplace(key,uint32_t(i/3));if(!r.second)par[find(uint32_t(i/3))]=find(r.first->second);}
        struct Extent{float lo[3]={1e9f,1e9f,1e9f},hi[3]={-1e9f,-1e9f,-1e9f};};
        std::vector<Extent> ext(tris);
        for(size_t i=0;i<tris*3;++i){auto&e=ext[find(uint32_t(i/3))];const float q[3]={data[i].x,data[i].y,data[i].z};for(int k=0;k<3;++k){e.lo[k]=std::min(e.lo[k],q[k]);e.hi[k]=std::max(e.hi[k],q[k]);}}
        std::vector<std::pair<uint64_t,uint32_t>> part[3];float big=1.25f,bigReach=circles()?LitModel::middleCircle:90.f;
        float shell=1.25f,shellReach=0.f;if(circles()){shell=3.2f;shellReach=LitModel::middleCircle;} // small fittings on far buildings: the outer shape stays, the trim goes
        if(const char*e=std::getenv("SHELL"))std::sscanf(e,"%f %f",&shell,&shellReach);std::vector<LitVertex> keep;keep.reserve(data.size());
        for(uint32_t t=0;t<tris;++t){const auto&e=ext[find(t)];const float size=std::max({e.hi[0]-e.lo[0],e.hi[1]-e.lo[1],e.hi[2]-e.lo[2]});
            if(size>=shell){keep.insert(keep.end(),data.begin()+t*3,data.begin()+t*3+3);continue;}
            const auto&v=data[t*3];part[size<.6f?0:size<big?1:2].push_back({(uint64_t(uint32_t(int(v.z/24.f)+512))<<32)|uint32_t(int(v.x/24.f)+512),t});}
        for(int n=0;n<3;++n)if(!part[n].empty()){
            std::sort(part[n].begin(),part[n].end());std::vector<LitVertex> out;out.reserve(part[n].size()*3);
            for(const auto&q:part[n])out.insert(out.end(),data.begin()+q.second*3,data.begin()+q.second*3+3);
            auto b=upload(texture,out);b.reach=n==2?shellReach:n?bigReach:circles()?LitModel::smallCircle:48.f;batches.push_back(std::move(b));}
        data.swap(keep);
    }
    using FallingGeometry=std::array<std::vector<LitVertex>,StreetLamps::sites.size()>;
    using FenceGeometry=std::array<std::array<std::vector<LitVertex>,YardFences::maxBays>,YardFences::sites.size()>;
    explicit LitModel(const std::string &file,bool separateGlass=false,size_t paneCount=6,bool sedanLenses=false,FallingGeometry* moving=nullptr,FenceGeometry* dividers=nullptr,std::vector<LitVertex>* solidCopy=nullptr,bool wearBollards=false){
        std::vector<size_t> fixtureIds;
        if(moving)for(size_t i=0;i<StreetLamps::sites.size();++i){const auto mesh=StreetLamps::sites[i].mesh;
            if(StreetLamps::movable(i)&&file.size()>mesh.size()&&file.compare(file.size()-mesh.size()-1,mesh.size()+1,std::string("/")+std::string(mesh))==0)fixtureIds.push_back(i);
        }
        std::vector<size_t> fenceIds;
        if(dividers)for(size_t i=0;i<YardFences::sites.size();++i){const auto mesh=YardFences::sites[i].mesh;
            if(file.size()>mesh.size()&&file.compare(file.size()-mesh.size()-1,mesh.size()+1,std::string("/")+std::string(mesh))==0)fenceIds.push_back(i);
        }
        carShell=file.find("/sedan")!=std::string::npos||file.find("/civilian_")!=std::string::npos||file.find("/grid_")!=std::string::npos;
        size_t lensCount=0,rearCount=0;bool reverseInserts=false;std::array<int,4> signalCount{};
        std::ifstream f(file,std::ios::binary);uint32_t magic=0,n=0;
        f.read((char*)&magic,4);f.read((char*)&n,4);
        if(!f||magic!=0x32574752||n>128)throw std::runtime_error("Unsupported market lighting mesh "+file);
        for(uint32_t i=0;i<n;i++){
            uint32_t texture=0,count=0;f.read((char*)&texture,4);f.read((char*)&count,4);
            if(!f||count%3||count>3000000)throw std::runtime_error("Invalid street mesh batch");
            std::vector<LitVertex> data(count);f.read((char*)data.data(),count*sizeof(LitVertex));
            if(!f)throw std::runtime_error("Truncated street mesh");
            gatherShrubs(data);
            if(texture==2||texture==4||texture==70){
                std::vector<LitVertex> mounts;
                for(size_t j=0;j+5<data.size();j+=3){
                    const int sign=ShopSigns::face(texture,&data[j]);
                    if(sign>=0&&ShopSigns::face(texture,&data[j+3])==sign){
                        shopFaces[sign]+=2;ShopSigns::mount(&data[j],sign,mounts);j+=3;
                    }
                }
                data.insert(data.end(),mounts.begin(),mounts.end());
            }
            if(sedanLenses)for(size_t j=0;j<data.size();j+=3){
                const auto lens=[](const LitVertex&v){return v.kind==7.f&&v.nz>.95f&&v.z>2.30f&&std::abs(v.x)>.38f&&std::abs(v.x)<.68f&&v.y>.64f&&v.y<.75f&&v.r>.50f&&v.g>.50f;};
                if(lens(data[j])&&lens(data[j+1])&&lens(data[j+2])){for(size_t k=j;k<j+3;k++)data[k].kind=14.f;++lensCount;}
                const auto rear=[](const LitVertex&v){return v.kind==7.f&&v.nz<-.95f&&v.z< -2.30f&&std::abs(v.x)>.38f&&std::abs(v.x)<.68f&&v.y>.64f&&v.y<.75f&&v.r>.36f&&v.g<.14f;};
                if(rear(data[j])&&rear(data[j+1])&&rear(data[j+2])){for(size_t k=j;k<j+3;k++)data[k].kind=15.f;++rearCount;}
                const auto amber=[](const LitVertex&v){return v.kind==7.f&&std::abs(v.nz)>.95f&&std::abs(v.z)>2.27f&&std::abs(v.x)>.68f&&std::abs(v.x)<.825f&&v.y>.64f&&v.y<.75f&&v.r>.50f&&v.g>.14f&&v.g<.40f;};
                if(amber(data[j])&&amber(data[j+1])&&amber(data[j+2])){
                    const size_t idx=(data[j].z>0.f?2:0)+(data[j].x>0.f?1:0);
                    ++signalCount[idx];
                    for(size_t k=j;k<j+3;k++)data[k].kind=data[j].x>0.f?16.f:17.f;
                }
            }
            if(sedanLenses&&texture==0&&rearCount==24&&!reverseInserts){
                reverseInserts=true;
                // Narrow, smoked clear inserts sit low inside the existing inner rear cluster.
                // The model's red outer lenses and upper ribs stay red while reversing.
                for(float side:{-1.f,1.f}){
                    const auto point=[&](float x,float y){
                        return LitVertex{side*x,y,-2.3758f+(x-.395f)*.215f,0,0,.29f,.32f,.33f,side*.2102f,0,-.97766f,24.f};
                    };
                    const auto a=point(.406f,.654f),b=point(.520f,.654f),c=point(.520f,.684f),d=point(.406f,.684f);
                    if(side>0.f)data.insert(data.end(),{a,b,c,a,c,d});else data.insert(data.end(),{a,c,b,a,d,c});
                }
            }
            if(!separateGlass){
                if(count){
                    if(solidCopy){if(texture||!solidCopy->empty())throw std::runtime_error("Traffic body expected one untextured batch");*solidCopy=data;}
                    if(splitSmall&&!solidCopy&&fixtureIds.empty()&&fenceIds.empty()&&!wearBollards)addSmall(texture,data);
                    // The world is stored road by road. Grouped by place instead, a stretch is a small patch,
                    // so what is behind the camera or behind a building can be left out patch by patch.
                    const bool grid=splitSmall&&!solidCopy&&!std::getenv("NOGRID");
                    if(grid)groupByPlace(data,[&](const LitVertex*t){
                        for(const auto i:fixtureIds)if(StreetLamps::owns(StreetLamps::sites[i],t))return true;
                        for(const auto i:fenceIds)if(YardFences::owns(YardFences::sites[i],t)||YardFences::attachedSign(i,t))return true;
                        return false;});
                    auto batch=upload(texture,data);
                    if(texture==0&&(!fixtureIds.empty()||!fenceIds.empty()))for(size_t j=0;j<data.size();j+=3){
                      const auto mark=[&](size_t index){
                        if(!batch.lampRuns.empty()&&batch.lampRuns.back().index==index&&batch.lampRuns.back().end==GLint(j))batch.lampRuns.back().end+=3;
                        else batch.lampRuns.push_back({GLint(j),GLint(j+3),index});
                        batch.lampMask|=StreetLamps::bit(index);
                      };
                      for(const auto i:fixtureIds){
                        const auto& p=StreetLamps::sites[i];
                        if(!StreetLamps::owns(p,&data[j]))continue;
                        mark(i);
                        for(size_t k=j;k<j+3;++k){auto v=data[k];v.x-=p.root.x;v.y-=p.root.y;v.z-=p.root.z;
                            if(v.kind==12.f||v.kind==13.f){
                                v.kind=v.kind==12.f?2.f:10.f;
                                v.r*=.35f;v.g*=.38f;v.b*=.46f;
                            }
                            moving->at(i).push_back(v);
                        }
                        break;
                      }
                      for(const auto i:fenceIds)if(YardFences::owns(YardFences::sites[i],&data[j])||YardFences::attachedSign(i,&data[j])){
                        mark(42+i);YardFences::split(YardFences::sites[i],&data[j],dividers->at(i));break;
                      }
                    }
                    if(texture==0&&!fenceIds.empty()){
                        for(const auto i:fenceIds){
                            const int before=int(data.size());const auto& s=YardFences::sites[i];
                            for(int k=0;k<s.bays;++k){
                                auto& bay=dividers->at(i)[k];const size_t native=bay.size();
                                if(native==0)throw std::runtime_error("Missing native fence "+std::to_string(i));
                                YardFences::wire(s,k,bay);data.insert(data.end(),bay.begin()+native,bay.end());
                            }
                            batch.lampRuns.push_back({before,int(data.size()),42+i});batch.lampMask|=YardFences::tag(i);
                        }
                    }
                    if(texture==0&&wearBollards){
                        if(bollardBaseCount)throw std::runtime_error("South Loading unexpectedly has multiple untextured batches");
                        bollardBaseCount=GLsizei(data.size());
                        BollardWear::append(data);
                        if(data.size()!=size_t(bollardBaseCount)+BollardWear::extraVertices)throw std::runtime_error("Bollard wear exceeded vertex budget");
                    }
                    if(texture==0&&(wearBollards||!fenceIds.empty())){
                        glBindBuffer(GL_ARRAY_BUFFER,batch.vbo);
                        glBufferData(GL_ARRAY_BUFFER,data.size()*sizeof(LitVertex),data.data(),GL_STATIC_DRAW);
                        boundSegments(batch.segs,data);
                        batch.count=bollardBaseCount?bollardBaseCount:GLsizei(data.size());
                    }
                    if(batch.lampRuns.size()>maxOmissionRuns)throw std::runtime_error("Street fixture ranges exceed batch bound");
                    batches.push_back(std::move(batch));
                }
                continue;
            }
            std::vector<LitVertex> body;body.reserve(data.size());
            for(size_t j=0;j<data.size();){
                bool pane=data[j].kind==5.f;size_t step=pane?6:3;
                // Curved panes of the lofted bodies are marked u=7 and run for as many triangles as the curve needs.
                if(pane&&data[j].u==7.f){step=0;while(j+step<data.size()&&data[j+step].kind==5.f&&data[j+step].u==7.f)step+=3;}
                if(j+step>data.size())throw std::runtime_error("Incomplete separated sedan pane");
                for(size_t k=j;k<j+step;k++)if((data[k].kind==5.f)!=pane)throw std::runtime_error("Mixed sedan face material");
                if(pane)panes.push_back(upload(texture,{data.begin()+j,data.begin()+j+step}));
                else body.insert(body.end(),data.begin()+j,data.begin()+j+step);
                j+=step;
            }
            if(!body.empty()){
                if(solidCopy){if(texture||!solidCopy->empty())throw std::runtime_error("Player body expected one untextured batch");*solidCopy=body;}
                batches.push_back(upload(texture,body));
            }
        }
        if(sedanLenses&&(!reverseInserts||lensCount!=24||rearCount!=24||signalCount!=std::array<int,4>{6,6,6,6}))throw std::runtime_error("Vehicle frame did not match the expected front, red rear and amber lenses");
        if(separateGlass&&panes.size()!=paneCount)throw std::runtime_error("Expected two windshields and four separated side panes");
    }
    explicit LitModel(const std::vector<LitVertex>& v){if(!v.empty())batches.push_back(upload(0,v));}
    ~LitModel(){for(const auto* list:{&batches,&panes})for(auto &b:*list){if(b.far){glDeleteBuffers(1,&b.far->vbo);glDeleteVertexArrays(1,&b.far->vao);if(b.far->proxyVao){glDeleteBuffers(1,&b.far->proxyVbo);glDeleteVertexArrays(1,&b.far->proxyVao);}}glDeleteBuffers(1,&b.vbo);glDeleteVertexArrays(1,&b.vao);if(b.proxyVao){glDeleteBuffers(1,&b.proxyVbo);glDeleteVertexArrays(1,&b.proxyVao);}}}
    LitModel(LitModel&&o) noexcept : shopFaces(o.shopFaces),bollardBaseCount(o.bollardBaseCount),area(o.area) { batches.swap(o.batches);panes.swap(o.panes); }
    LitModel(const LitModel&)=delete;
};
struct HeadlightPair{rw::V3d nose{},forward{};float leftRange=18.f,rightRange=18.f;bool player=false;};
static float headlightFade(float evening){
    const float t=std::clamp((evening-.58f)/.20f,0.f,1.f);
    return t*t*(3.f-2.f*t);
}
class MarketLight{
    int shadow_side=2048, probe_side=192;
    std::vector<GLuint> images;
    GLuint shade=0,shadow=0,sky=0,beacon=0,rain=0,exhaust=0,vao=0,depth=0,fbo=0,cube=0,probeFbo=0,probeDepth=0,cloudTile=0;
    GLuint skids=0,skidVao=0,skidVbo=0;
    GLuint foamShade=0,foamVao=0,foamVbo=0;
    uint64_t skidRevision=0;
    GLsizei skidVertices=0;
    std::array<GLint,4> skidU{};
    GLuint chimney=0;
    std::array<GLint,8> chimneyU{};
    GLuint palms=0,palmVao=0,palmVbo=0;
    GLsizei palmVertices=0;
    std::array<GLint,7> palmU{};
    GLuint gulls=0;
    std::array<GLuint,2> birdVao{},birdVbo{};
    std::array<GLsizei,2> birdVertices{};
    std::array<GLint,7> birdU{};
    bool probeReady=false;rw::V3d probePos{};
    const void* probeSource=nullptr;
    const std::vector<rw::V3d>* lamps=nullptr;
    static constexpr int lampLimit=8;
    static constexpr int headlightLimit=3;
    float dusk=0.f,bulbs=0.f,headlights=0.f;
    RainState weather{};
    std::array<HeadlightPair,6> headSources{};
    int headSourceCount=0,lastStreetLights=0,lastHeadlights=0;
    uint64_t hiddenLampMask=0;
    std::array<rw::V3d,lampLimit> lastLamps{};
    GLint headShape=-1,headCount=-1,lampDirection=-1,lensLevel=-1,junctionAspect=-1;
    std::array<float,4> lensSent{-1.f,-1.f,-1.f,0.f};
    GLint lightDusk=-1,lightBulbs=-1,skyDusk=-1,streetWet=-1,skyRain=-1,lampShapes=-1,lampCount=-1;
    GLint shopGlowUniform=-1,shopRivetsUniform=-1;bool shopRivets=false;std::array<float,3> shopGlow{};
    GLint policeLensUniform=-1,yardPatchUniform=-1,foundryPaintUniform=-1,planterSoilUniform=-1;bool yardPatch=false,foundryPaint=false,planterSoil=false;
    GLint skyCloudLayer=-1,skyCloudPhase=-1;
    GLint airStateU=-1,airAmbientU=-1,airDirectU=-1,airScatterU=-1,airSkyU=-1;
    bool cityAir=false,streetMaterials=false,wetGlow=false,daylight=false,facades=false,carGloss=false,greenery=false,people=false,nightlife=false,daydepth=false,windows=false,roads=false,horizon=false,surfaces=false,carFx=false;
    GLint nightlifeU=-1,daydepthU=-1,windowsU=-1,roadsU=-1,surfaceU=-1,carBodyU=-1;
    GLint greeneryU=-1,peopleU=-1,fleshU=-1,footYU=-1;
    GLuint palmsLush=0,foliage=0,palmLushVao=0,palmLushVbo=0;GLsizei palmLushVertices=0;
    GLint carGlossU=-1,carPadsU=-1,carPadU=-1,carHeightU=-1,carSlopeU=-1,seaTimeU=-1;
    float seaTime=0.f;
    int padCount=0;std::array<float,24> pads{};std::array<float,6> padHeights{},padSlopes{};
    GLint facadesU=-1;
    GLint daylightU=-1;
    GLint wetGlowU=-1;
    GLuint halo=0;
    GLint streetMaterialsU=-1;
    std::array<float,4> airState{};
    std::array<float,3> airAmbient{},airDirect{},airScatter{};
    void updateCityAir(){
        const auto mix=[](float a,float b,float t){return a+(b-a)*t;};
        const auto ease=[](float a,float b,float x){const float f=std::clamp((x-a)/(b-a),0.f,1.f);return f*f*(3.f-2.f*f);};
        const float storm=std::max(weather.drops,weather.wet*.36f);
        const float gold=ease(.06f,.48f,dusk)*(1.f-ease(.54f,.94f,dusk))*(1.f-storm*.88f);
        const float blue=ease(.48f,1.f,dusk);
        airState={cityAir?1.f:0.f,storm,gold,blue};
        airAmbient={mix(.82f,.76f,storm)+gold*.05f,mix(.95f,.94f,storm),mix(1.15f,1.21f,storm)+blue*.035f};
        airDirect={mix(1.22f,.48f,storm)+gold*.42f,mix(1.16f,.64f,storm)+gold*.13f,mix(1.17f,.80f,storm)-gold*.10f};
        const std::array<float,3> dry={mix(.37f,.070f,blue)+gold*.090f,mix(.44f,.104f,blue)+gold*.022f,mix(.54f,.178f,blue)};
        const std::array<float,3> rain={mix(.32f,.116f,blue),mix(.39f,.161f,blue),mix(.46f,.225f,blue)};
        for(int i=0;i<3;++i)airScatter[i]=mix(dry[i],rain[i],storm*.88f);
    }
    std::array<GLint,7> exhaustU{};
    std::array<GLint,2> tireCenterU{-1,-1};
    rw::V3d sun=rw::normalize(rw::V3d{-.40f,.78f,.46f});
    using M=std::array<float,16>;
    M lightMatrix{};
    void placeSunShadow(rw::V3d center,bool moving){
        const auto r=rw::normalize(rw::cross(rw::V3d{0,1,0},sun));const auto u=rw::cross(sun,r);
        constexpr float sx=56,sy=64,sz=80;
        // Move the shadow box in whole steps of 64 texels, so the city's shadows
        // stay valid until it really moves. The texel grid itself is unchanged.
        const auto coarse=[this](float q,float range){const float step=64.f*2.f*range/float(shadow_side);return std::round(q/step)*step;};
        const auto snap=[this](float q,float range){const float pixel=2.f*range/float(shadow_side);return std::round(q/pixel)*pixel;};
        const float x=rw::dot(r,center),y=rw::dot(u,center);
        lightMatrix={r.x/sx,u.x/sy,-sun.x/sz,0,r.y/sx,u.y/sy,-sun.y/sz,0,r.z/sx,u.z/sy,-sun.z/sz,0,
            -(moving?(caching?coarse(x,sx):snap(x,sx)):x)/sx,-(moving?(caching?coarse(y,sy):snap(y,sy)):y)/sy,(moving&&caching?coarse(rw::dot(sun,center),sz):rw::dot(sun,center))/sz,1};
    }
    static GLuint compile(GLenum kind,const char*source){
        GLuint s=glCreateShader(kind);sourceShader(s,source);glCompileShader(s);GLint ok;glGetShaderiv(s,GL_COMPILE_STATUS,&ok);
        if(!ok){char e[2500];glGetShaderInfoLog(s,sizeof(e),nullptr,e);throw std::runtime_error(std::string("GLSL ")+e);}return s;
    }
    static GLuint program(const char*vs,const char*fs){
        if(const char*dir=std::getenv("DUMPSH")){static int n=0;++n;int k=0;for(const char*src:{vs,fs}){std::string s=shaderText(src);const auto at=s.find("#version 330 core");
            if(at!=std::string::npos)s.replace(at,17,"#version 310 es\nprecision highp float;\nprecision highp int;\nprecision highp sampler2D;\nprecision highp samplerCube;");
            std::ofstream(std::string(dir)+"/"+std::to_string(n)+(k++?".frag":".vert"))<<graded(s);}}
        GLuint p=glCreateProgram(),v=compile(GL_VERTEX_SHADER,vs),f=compile(GL_FRAGMENT_SHADER,fs);
        glAttachShader(p,v);glAttachShader(p,f);glLinkProgram(p);glDeleteShader(v);glDeleteShader(f);GLint ok;glGetProgramiv(p,GL_LINK_STATUS,&ok);
        if(!ok){char e[2500];glGetProgramInfoLog(p,sizeof(e),nullptr,e);throw std::runtime_error(std::string("GL program ")+e);}return p;
    }
    static void vec(GLuint p,const char*n,rw::V3d v){glUniform3f(glGetUniformLocation(p,n),v.x,v.y,v.z);}
    static void mat(GLuint p,const char*n,const M&m){glUniformMatrix4fv(glGetUniformLocation(p,n),1,GL_FALSE,m.data());}
    static void slot(GLuint p,const char*n,int x){glUniform1i(glGetUniformLocation(p,n),x);}
    static M model(const rw::Matrix* t){
        if(!t)return {1,0,0,0, 0,1,0,0, 0,0,1,0, 0,0,0,1};
        return {t->right.x,t->right.y,t->right.z,0, t->up.x,t->up.y,t->up.z,0, t->at.x,t->at.y,t->at.z,0, t->pos.x,t->pos.y,t->pos.z,1};
    }
    static constexpr const char* meshVS=R"GL(#version 330 core
layout(location=0)in vec3 pos;layout(location=1)in vec2 uv;layout(location=2)in vec3 rgb;layout(location=3)in vec3 norm;layout(location=4)in float kind;
uniform mat4 view,projection,model,light;
uniform vec4 tireCenter;
uniform vec4 womanA,womanB,womanC; // place and facing; wave, head, talk, sway; arm, time, step, on
uniform float womanWalk;
out vec3 w,n,col,lp;out vec2 texuv;out vec4 sv;flat out int surface;
void main(){vec4 q=model*vec4(pos,1);
if(tireCenter.w>0.){
    float y=q.y-tireCenter.y;
    q.y-=.098;
    if(rgb.r<.15){
        float foot=1.-smoothstep(-.365,-.145,y);
        q.y+=foot*.098;
        vec3 axle=normalize(vec3(model[0].x,0.,model[0].z));
        q.xyz+=axle*clamp(dot(axle,q.xyz-tireCenter.xyz)*10.,-1.,1.)*.036*foot;
    }
}
vec3 nn=mat3(model)*norm;
if(womanC.w>0.){ // the standing women: weight shifts, talking hands, a wave, the head following
    float c=womanA.z,s=womanA.w,side=womanC.x,t=womanC.y;
    vec2 d=q.xz-womanA.xy;
    vec3 p=vec3(d.x*c-d.y*s,q.y-.09,d.x*s+d.y*c),m=vec3(nn.x*c-nn.z*s,nn.y,nn.x*s+nn.z*c);
    float a=(kind>7.9&&kind<8.45)?clamp((kind-8.)/.4,0.,1.):0.;
    if(a>0.&&p.x*side>0.){
        float fore=(1.-smoothstep(1.08,1.17,p.y))*a;
        float g=womanB.z*(1.15+.28*sin(t*3.3))*fore,psi=side*womanB.x*(1.75+.38*sin(t*8.))*fore;
        vec2 e=vec2(side*.19,1.12);
        mat2 bend=mat2(cos(g),-sin(g),sin(g),cos(g)); // forearm comes forward
        vec2 r=bend*vec2(p.y-e.y,p.z);p.y=r.x+e.y;p.z=r.y;m.yz=bend*m.yz;
        mat2 up=mat2(cos(psi),sin(psi),-sin(psi),cos(psi));
        p.xy=up*(p.xy-e)+e;m.xy=up*m.xy;
        float phi=side*(womanB.x*1.35+womanB.z*.16)*a;
        vec2 sh=vec2(side*.15,1.40);
        mat2 lift=mat2(cos(phi),sin(phi),-sin(phi),cos(phi));
        p.xy=lift*(p.xy-sh)+sh;m.xy=lift*m.xy;
    }
    float h=womanB.y*smoothstep(1.50,1.58,p.y)*(1.-a);
    mat2 turn=mat2(cos(h),-sin(h),sin(h),cos(h));
    vec2 k=turn*vec2(p.x,p.z-.03);p.x=k.x;p.z=k.y+.03;m.xz=turn*m.xz;
    float low=smoothstep(.12,1.15,p.y);
    p.x+=womanB.w*low;p.z+=womanB.w*.35*smoothstep(1.0,1.6,p.y);
    if(womanWalk>0.){
        float ph=womanC.z,sx=clamp(p.x/.035,-1.,1.),leg=1.-smoothstep(.55,.93,p.y);
        // A short street stride: hips swing, the trailing knee folds, the free arm answers.
        float hip=womanWalk*.40*sin(ph)*sx*leg,knee=womanWalk*.55*max(0.,cos(ph)*-sx)*(1.-smoothstep(.40,.55,p.y));
        mat2 bend=mat2(cos(knee),sin(knee),-sin(knee),cos(knee));
        vec2 r=bend*vec2(p.y-.50,p.z);p.y=r.x+.50;p.z=r.y;
        mat2 swing=mat2(cos(hip),sin(hip),-sin(hip),cos(hip));
        r=swing*vec2(p.y-.92,p.z);p.y=r.x+.92;p.z=r.y;m.yz=swing*m.yz;
        if(a>0.&&p.x*side>0.){float g=womanWalk*.42*sin(ph)*-side*a*(1.-womanB.x);mat2 arm=mat2(cos(g),sin(g),-sin(g),cos(g));
            r=arm*vec2(p.y-1.40,p.z);p.y=r.x+1.40;p.z=r.y;m.yz=arm*m.yz;}
        p.y+=womanWalk*.022*abs(cos(ph))*smoothstep(.55,.93,p.y);
    }
    q.xyz=vec3(womanA.x+p.x*c+p.z*s,p.y+.09,womanA.y-p.x*s+p.z*c);
    nn=vec3(m.x*c+m.z*s,m.y,-m.x*s+m.z*c);
}
w=q.xyz;n=normalize(nn);col=rgb;texuv=uv;surface=int(kind+.5);lp=pos;sv=light*q;gl_Position=projection*view*q;}
)GL";
    static constexpr const char* meshFS=R"GL(#version 330 core
//graded
in vec3 w,n,col,lp;in vec2 texuv;in vec4 sv;flat in int surface;
uniform sampler2D albedo,shadowMap;uniform samplerCube marketProbe;
uniform vec3 eye,sun,vehicle,person,paintTint,walkerSpot[9];
uniform vec3 wear;
uniform vec2 policeLens;
uniform int plainLight,useTex,walking,useProbe,glassMode,showWalkerContact[9],localLampCount,headlightCount;
uniform float dusk,bulbs,pavementWet;
uniform vec4 airState;
uniform int streetMaterials;
uniform int wetGlow;
uniform int daylight;
uniform int facades;
uniform int greenery;
uniform int people,flesh;
uniform int nightlife;
// Warm light leaving the shop windows that line Market Street (x 5.5 facing east, x 26.4 facing west).
vec3 shopSpill(vec3 at,vec3 N){
  vec3 sum=vec3(0);
  float along=smoothstep(-77.5,-74.,at.z)*(1.-smoothstep(13.,17.5,at.z));
  if(along<=0.||at.y>4.2)return sum;
  for(int side=0;side<2;++side){
    float d=side==0?at.x-5.5:26.4-at.x;
    if(d< -.05||d>10.)continue;
    float bay=at.z/4.1+float(side)*.37,k=floor(bay),h=fract(sin(k*91.7+float(side)*17.3)*4375.85);
    float open_=.30+.70*smoothstep(.02,.30,fract(bay))*(1.-smoothstep(.70,.98,fract(bay)));
    vec3 tone=h<.55?vec3(1.,.62,.26):h<.82?vec3(.92,.82,.62):vec3(.45,.80,.72);
    float fall=exp(-d/2.6)*(1.-smoothstep(6.,10.,d))*(1.-smoothstep(2.6,4.2,at.y));
    float facing=clamp(N.x*(side==0?-1.:1.),0.,1.)*.8+max(N.y,0.)*.75;
    sum+=tone*fall*open_*facing*(.65+.6*h);
  }
  return sum*along*1.35;
}
uniform float footY;
// A soft shadow that leans away from the sun, with a darker pool under the shoes.
float standShade(vec2 d,vec2 away,float day){
  float t=clamp(dot(d,away),0.,1.7),r=length(d-away*t);
  float cast_=(1.-smoothstep(.07,.27+.09*t,r))*(1.-t/1.9);
  return 1.-max(cast_*.56*day,(1.-smoothstep(.04,.30,length(d)))*.44);
}
uniform int carGloss,carPads;
uniform vec4 carPad[6];
uniform float carHeight[6];
uniform float carSlope[6];
uniform float seaTime;
uniform vec3 airAmbient,airDirect,airScatter;
uniform vec3 shopGlow;uniform int shopRivets,yardPatch,foundryPaint,planterSoil;
uniform vec4 vehicleLenses;
uniform ivec2 junctionAspect;
uniform vec4 localLamp[8],headShape[3],headDirection[3];
out vec4 outColor;
float hash(vec2 a){vec3 p=fract(vec3(a.xyx)*.1031);p+=dot(p,p.yzx+33.33);return fract((p.x+p.y)*p.z);}
float noise(vec2 p){vec2 i=floor(p),f=fract(p);vec2 u=f*f*(3.-2.*f);return mix(mix(hash(i),hash(i+vec2(1,0)),u.x),mix(hash(i+vec2(0,1)),hash(i+1.),u.x),u.y);}
uniform int daydepth;
float shadowTerm(vec3 N){vec3 p=sv.xyz*.5+.5;if(any(lessThan(p,vec3(.001)))||any(greaterThan(p,vec3(.999))))return 1.;
 float b=.00048+.00115*(1.-max(dot(N,sun),0.));if(daydepth!=0)b=.00125+.0026*(1.-max(dot(N,sun),0.));float shadowed=0.;vec2 px=1./vec2(textureSize(shadowMap,0));
 for(int j=-1;j<=1;++j)for(int i=-1;i<=1;++i)shadowed+=step(p.z-b,texture(shadowMap,p.xy+vec2(i,j)*px*1.55).r);
 return mix(.35,1.,shadowed/9.);}
vec3 environment(vec3 d){float k=clamp(d.y*.85+.12,0.,1.);vec3 c=mix(vec3(.61,.55,.45),vec3(.42,.54,.66),k);float sunGlow=pow(max(dot(d,sun),0.),22.);return mix(c+vec3(.63,.42,.22)*sunGlow,vec3(.235,.319,.451)+vec3(.20,.095,.035)*sunGlow,dusk); }
uniform int windows,roads,surfaceFx,carBody;
// What a pane mirrors: drifting cloud in the sky, or the block across the street with its own windows.
vec3 paneMirror(vec3 at,vec3 R,vec3 N){
  float lean=1.-clamp(dot(R,N),0.,1.),reach=20./max(dot(R,N),.28),rise=at.y+R.y*reach+7.5*lean*lean;
  float along=abs(N.x)>abs(N.z)?at.z+R.z*reach:at.x+R.x*reach;
  float block=floor(along/7.3),h=7.+6.*hash(vec2(block,3.7));
  vec3 sky=mix(vec3(.62,.68,.74),vec3(.19,.33,.55),clamp(R.y*1.6,0.,1.));
  vec2 c=R.xz/(max(R.y,0.)+.28);
  float cloud=smoothstep(.42,.78,noise(c*2.1+vec2(along*.05,0.))*.65+noise(c*6.3)*.35);
  sky=mix(sky,vec3(.86,.85,.83),cloud*.8);
  vec3 wall=mix(vec3(.22,.13,.08),vec3(.34,.27,.17),hash(vec2(block,9.1)));
  vec2 f=fract(vec2(along/1.7,rise/2.7));
  float hole=step(.24,f.x)*step(f.x,.74)*step(.30,f.y)*step(f.y,.78)*step(1.2,rise);
  wall=mix(wall,vec3(.045,.065,.095),hole*.85);
  if(rise<.35)wall=vec3(.10,.095,.09);
  return mix(wall,sky,smoothstep(h-.08,h+.08,rise));
}
// A shallow lit room traced behind the glass, so shelves and side walls shift as the camera moves.
vec3 paneRoom(vec3 at,vec3 N,vec3 V,float seed){
  vec3 T=normalize(cross(vec3(0,1,0),N));
  vec3 d=vec3(dot(-V,T),-V.y,max(dot(V,N),.08));
  float u=dot(at,T)/3.1,cell=floor(u);
  vec3 o=vec3(fract(u)*3.1,at.y,0.);
  float back=1.9/d.z;
  float side=abs(d.x)>.001?((d.x>0.?3.1-o.x:o.x)/abs(d.x)):1e4;
  float level=abs(d.y)>.001?((d.y>0.?2.75-o.y:o.y-.25)/abs(d.y)):1e4;
  float t=min(back,min(side,level));vec3 q=o+d*t;
  float k=fract(sin(cell*57.31+seed*91.7)*43758.5);
  vec3 paint=k<.33?vec3(.30,.20,.10):k<.66?vec3(.11,.19,.20):vec3(.22,.21,.18);
  if(level<=min(back,side)){
    if(d.y>0.)return paint*.9+vec3(.75,.68,.50)*step(abs(q.z-.9),.12)*step(abs(fract(q.x*.9)-.5),.3);
    return paint*.32*(.8+.4*step(.5,fract(q.x*2.)+0.)*step(.5,fract(q.z*2.)));
  }
  float shade=1.-.45*clamp(q.z/1.9,0.,1.);
  if(side<back)return paint*.55*shade;
  vec3 col=paint*.62;
  float shelf=fract((q.y-.25)/.52),slot=floor(q.x*4.6),row=floor((q.y-.25)/.52);
  float item=hash(vec2(slot+cell*13.,row+seed*7.));
  if(q.y<2.05){
    vec3 goods=item<.25?vec3(.46,.09,.05):item<.5?vec3(.55,.34,.05):item<.72?vec3(.07,.24,.16):item<.86?vec3(.55,.52,.44):vec3(.06,.11,.28);
    float tall=.45+.4*hash(vec2(slot,row*3.1+cell));
    col=mix(col,goods,step(.12,shelf)*step(shelf,.12+tall*.8)*step(.10,fract(q.x*4.6))*step(fract(q.x*4.6),.88));
    col=mix(col,vec3(.23,.14,.07),step(shelf,.11));
  }
  return col*(.75+.35*smoothstep(.3,2.6,q.y));
}
vec3 facadeTone(vec3 plate){
 float k=fract(sin(dot(floor(plate*41.),vec3(12.99,78.23,37.71)))*43758.55);
 if(k<.2) return vec3(1.62,.82,.58);  // terracotta
 if(k<.4) return vec3(1.55,1.30,.72); // ochre
 if(k<.6) return vec3(.62,1.05,1.12); // faded teal
 if(k<.8) return vec3(1.50,1.45,1.34);// limewash
 return vec3(.68,.72,.98);            // slate blue
}
void main(){
 if(plainLight==1){outColor=vec4(useTex==1?col*texture(albedo,texuv).rgb:col,1);return;}
 int material=surface==30||surface==31?0:surface==12?2:surface==13?10:((surface>=14&&surface<=17)||surface==24||surface>=28)?7:surface>=25?3:surface;
 vec3 N=normalize(n);vec3 V=normalize(eye-w);
 if(glassMode==1||glassMode==2){
   float face=dot(N,V),grazing=pow(1.-abs(face),3.2);
   vec3 fixedNormal=face>=0.?N:-N;
   vec3 reflection=reflect(-V,fixedNormal);
   float nearSide=face>=0.?1.:.43;
   float opacity=(.105+.51*grazing)*mix(.60,1.,nearSide);
   vec3 paneTint=vec3(.125,.192,.23);
   vec3 skyEnv=environment(reflection);
   vec3 streetEnv=useProbe!=0?textureLod(marketProbe,reflection,.68+grazing*.13).rgb:skyEnv;
   float fresnel=(.162+.46*grazing)*nearSide;
   float shine=pow(max(dot(reflection,sun),0.),119.)*.21*nearSide*(1.-dusk*.94);
   streetEnv*=mix(vec3(1),vec3(.57,.63,.75),dusk);
   vec3 reflected=(mix(skyEnv,streetEnv,.91)*fresnel+shine*vec3(1.,.88,.73));
   float reflectedCoverage=.22*fresnel;
   outColor=vec4(paneTint*opacity+(glassMode==1?reflected:vec3(0)),opacity+(glassMode==1?reflectedCoverage:0.));
   return;
 }
 vec3 baseTex=useTex!=0?texture(albedo,texuv).rgb:vec3(1);
 vec3 A=pow(max(vec3(.008),col*baseTex*(material==4?paintTint:vec3(1.))),vec3(2.06));
 vec2 worldUv=w.xz;float broad=noise(worldUv*.43);float speck=noise(worldUv*27.5);
 float localRough=.84;float shine=.023;float env=.013;float wetRoad=0.;
 float facadeGlass=0.,facadeLit=0.;vec3 windowGlow=vec3(0);float shopPane=0.,roomPane=0.,paneSeed=0.;
 if(material==1){
   float patchValue=clamp(noise(worldUv*vec2(1.5,.48))*.80+broad*.37,0.,1.);float moist=smoothstep(.62,.82,patchValue);
   A*=mix(.76,1.09,broad)*mix(.88,1.10,speck)*mix(1.,.77,moist);
   // A shallow repair on the old loading apron, limited to its original
   // asphalt surface; no decal overlap, raised mesh or physics change.
   if(airState.x>.5)A*=mix(.94,1.045,smoothstep(.1,.86,broad*.77+speck*.23));
   if(yardPatch!=0&&N.y>.9&&abs(w.y)<.032){
     vec2 p=w.xz-vec2(22.6,-85.95);
     if(abs(p.x)<1.80&&abs(p.y)<1.02){
       float fade=1.-smoothstep(13.,19.,distance(w,eye));
       vec2 q=vec2(p.x+p.y*.12,p.y-p.x*.09);
       float n0=noise(q*11.4),n1=noise(q*31.7);
       float seam=max(abs(q.x)-1.46,abs(q.y)-.65)+(n0-.5)*.075;
       float cover=1.-smoothstep(-.027,.035,seam);
       float rim=smoothstep(-.089,-.029,seam)*cover;
       A*=1.-fade*(cover*(.115+.070*n1)+rim*(.070+.13*n0));
     }
   }
   float gutter=1.-smoothstep(0.,.86,min(abs(w.x-11.40),abs(w.x-21.02)));
   float scuff=smoothstep(.53,.84,noise(worldUv*vec2(4.1,1.14)));
   A*=1.-gutter*(.21+scuff*.26);
   float tracks=max(1.-smoothstep(.1,.72,abs(w.x-13.4)),1.-smoothstep(.1,.72,abs(w.x-18.32)));
   A*=1.-tracks*.10*(.5+broad);
   float cracks=smoothstep(.794,.85,noise(worldUv*vec2(6.7,1.4)+18.));A*=1.-cracks*.135;
   if(daylight!=0&&N.y>.9){
     float away=distance(w,eye),near=1.-smoothstep(14.,34.,away),mid=1.-smoothstep(45.,90.,away);
     // Pale chippings in dark binder.
     float stone=noise(worldUv*19.),chip=smoothstep(.66,.86,noise(worldUv*47.+3.));
     A*=1.+near*((stone-.5)*.42+chip*.34);
     // Utility cuts: darker newer asphalt with a tarred edge.
     vec2 cell=floor(worldUv/vec2(5.3,6.1));float pick=hash(cell+17.);
     if(pick>.60){
       vec2 q=worldUv-(cell+.5)*vec2(5.3,6.1)-(vec2(hash(cell+3.),hash(cell+9.))-.5)*vec2(1.6,1.8);
       vec2 half_=vec2(.55+1.0*hash(cell+29.),.5+1.2*hash(cell+41.));
       float edge=max(abs(q.x)-half_.x,abs(q.y)-half_.y)+(noise(worldUv*7.)-.5)*.10;
       float inside=1.-smoothstep(-.03,.03,edge),seam=1.-smoothstep(.015,.055,abs(edge));
       A*=1.-mid*(surfaceFx!=0?inside*(pick>.82?-.09:.10)+seam*.07:inside*(pick>.82?-.34:.34)+seam*.50);
     }
     // Wandering sealed cracks.
     float vein=abs(noise(worldUv*.62+noise(worldUv*2.3)*.55+41.)-.5);
     float sealed=(1.-smoothstep(.006,.020,vein))*smoothstep(.35,.6,noise(worldUv*.19+7.))*mid;
     A*=1.-sealed*(surfaceFx!=0?.07:.50);
     A*=1.-smoothstep(.70,.86,noise(worldUv*vec2(2.6,.9)+91.))*.26*mid;
     A*=mix(.86,1.16,smoothstep(.2,.8,noise(worldUv*.135+55.)));
     // Weathered asphalt reads neutral grey, not brown earth.
     A=mix(A,dot(A,vec3(.21,.71,.08))*vec3(.76,.99,1.36),.92*(1.-.6*dusk));
   }
   vec3 bump=vec3(noise(worldUv*42.+vec2(.22,0))-.5,0,noise(worldUv*42.+vec2(0,.22))-.5);N=normalize(N+bump*.074);
   localRough=mix(.74,.30,moist);shine=mix(.08,.42,moist);env=mix(.018,.115,moist);
   if(pavementWet>0. && N.y>.55){
     wetRoad=pavementWet*mix(.47,1.,smoothstep(.24,.82,patchValue+.12*broad));
     A*=mix(vec3(1.),vec3(.58,.62,.67),wetRoad);
     N=normalize(mix(N,vec3(0.,1.,0.),wetRoad*.29));
     localRough=mix(localRough,.27,wetRoad);
     shine=mix(shine,.66,wetRoad);env+=wetRoad*.113;
     if(airState.x>.5){
       // Broad shallow sky streaks, using the existing road noise and best-fit wetness.
       float pool=smoothstep(.42,.74,patchValue+.14*broad)*wetRoad;
       localRough=mix(localRough,.19,pool*.70);
       env+=pool*.095;
     }
   }
 } else if(material==2||material==3){
   float stain=mix(noise(w.xz*.40+w.y*.67),noise(vec2(w.z,w.y)*1.9+w.x*.27),.58);
   A*=mix(.73,1.16,stain)*mix(.90,1.08,speck);
   if(w.y<1.10&&abs(N.y)<.65)A*=mix(.72,1.,smoothstep(0.,1.1,w.y));
   // Keep the existing coping and shade only the interior soil bed.
   if(planterSoil!=0&&material==2&&N.y>.98&&abs(w.y-.5791)<.004&&distance(col,vec3(.59,.54,.42))<.004){
     vec2 q=w.xz-vec2(37.45,49.48);
     if(abs(q.x)<1.019&&abs(q.y)<.341){
       float inset=1.-smoothstep(-.011,.0,max(abs(q.x)-1.015,abs(q.y)-.337));
       float crumb=noise(q*49.),mulch=noise(q*vec2(26.,43.)+12.);
       vec3 dirt=vec3(.28,.192,.116)*(.57+.47*crumb+.27*mulch);
       A=mix(A,A*dirt,inset*(1.-smoothstep(9.,14.,distance(w,eye))));
     }
   }
   if(material==3){float glass=smoothstep(.09,.11,baseTex.b-baseTex.r);env=.015+glass*.047;
     if(streetMaterials!=0&&surface==3&&useTex!=0&&abs(N.y)<.28){
       vec2 face=vec2(abs(N.x)>abs(N.z)?w.z:w.x,w.y);
       float finish=noise(face*vec2(.29,1.51));
       float streak=noise(face*vec2(2.32,.45));
       float ground=(1.-smoothstep(.22,2.30,w.y))*smoothstep(.25,.68,streak);
       float distanceFade=1.-smoothstep(34.,83.,length(eye-w));
       bool storefront=all(equal(textureSize(albedo,0),ivec2(512,341)));
       float signKeep=0.;
       if(storefront){
         vec2 p=texuv*vec2(512.,341.);
         float column=clamp(floor((p.x-38.)/121.),0.,3.);
         float row=step(80.,p.y);
         vec2 upper=p-vec2(45.+121.*column,35.+58.*row);
         float pane=smoothstep(1.,3.,upper.x)*(1.-smoothstep(64.,67.,upper.x))
                   *smoothstep(1.,3.,upper.y)*(1.-smoothstep(32.,35.,upper.y));
         float groundPane=smoothstep(228.,232.,p.y)*(1.-smoothstep(254.,282.,p.y));
         float shop=smoothstep(25.,32.,p.x)*(1.-smoothstep(168.,175.,p.x))
                   +smoothstep(200.,207.,p.x)*(1.-smoothstep(286.,293.,p.x))
                   +smoothstep(316.,323.,p.x)*(1.-smoothstep(474.,481.,p.x));
         float glassValue=smoothstep(.14,.28,dot(baseTex,vec3(.20,.68,.12)));
         glass=max(pane,groundPane*shop*.71)*glassValue;
         signKeep=step(152.,p.y)*(1.-step(215.,p.y));
         // Plate tint and pane index give stable occupancy without a moving world-space mask.
         float windowSeed=hash(vec2(dot(col,vec3(21.7,53.1,73.3)),column+row*4.));
         float fadeOn=smoothstep(.55+windowSeed*.18,.74+windowSeed*.19,dusk);
         facadeLit=pane*glassValue*fadeOn*step(.65,windowSeed)*distanceFade;
       }
       if(storefront&&windows!=0){
         vec2 p=texuv*vec2(512.,341.);
         float a=smoothstep(29.,32.,p.x)*(1.-smoothstep(175.,178.,p.x));
         float b=smoothstep(201.,204.,p.x)*(1.-smoothstep(291.,294.,p.x));
         float c=smoothstep(319.,322.,p.x)*(1.-smoothstep(481.,484.,p.x));
         // Frames and centre mullions stay solid.
         float mull=1.-(1.-smoothstep(2.,3.2,abs(p.x-102.)))-(1.-smoothstep(2.,3.2,abs(p.x-401.)));
         float lettering=b*(1.-smoothstep(20.,24.,abs(p.x-246.)))*(1.-smoothstep(5.,8.,abs(p.y-251.)));
         float handle=b*(1.-smoothstep(8.,10.,abs(p.x-277.)))*(1.-smoothstep(3.,5.,abs(p.y-280.)));
         shopPane=(a+b+c)*smoothstep(231.,233.,p.y)*(1.-smoothstep(310.,312.,p.y))*mull*(1.-lettering)*(1.-handle);
         paneSeed=hash(vec2(dot(col,vec3(31.7,17.1,53.3)),b+c*2.+1.));
         float column=clamp(floor((p.x-38.)/121.),0.,3.),row=step(80.,p.y);
         vec2 upper=p-vec2(45.+121.*column,35.+58.*row);
         roomPane=smoothstep(1.,3.,upper.x)*(1.-smoothstep(64.,67.,upper.x))*smoothstep(1.,3.,upper.y)*(1.-smoothstep(32.,35.,upper.y))
           *smoothstep(.6,1.8,abs(upper.x-33.));
         if(roomPane>0.)paneSeed=hash(vec2(dot(col,vec3(21.7,53.1,73.3)),column+row*4.+.5));
       }
       if(storefront&&nightlife!=0){
         float on=smoothstep(.52,.86,dusk);
         vec2 p=texuv*vec2(512.,341.);
         vec3 lin=pow(baseTex,vec3(2.2));float lum=dot(lin,vec3(.3,.6,.1));
         // Ground-floor glazing: two display bays and the door, lit from a ceiling strip.
         float a=smoothstep(29.,33.,p.x)*(1.-smoothstep(174.,178.,p.x));
         float b=smoothstep(201.,205.,p.x)*(1.-smoothstep(290.,294.,p.x));
         float c=smoothstep(319.,323.,p.x)*(1.-smoothstep(480.,484.,p.x));
         float glassArea=(a+b+c)*smoothstep(231.,234.,p.y)*(1.-smoothstep(309.,313.,p.y));
         float bayId=b+c*2.,h=hash(vec2(dot(col,vec3(31.7,17.1,53.3)),bayId+1.));
         vec3 tone=h<.55?vec3(1.,.66,.31):h<.82?vec3(.95,.86,.66):vec3(.52,.86,.78);
         float height=clamp((p.y-233.)/78.,0.,1.);
         float strip=(1.-smoothstep(1.5,4.5,abs(p.y-240.)))*smoothstep(.35,.55,abs(fract(p.x/37.)-.5)+.2);
         vec3 inside=tone*(vec3(lum*4.2+.085)+lin*2.6)*mix(1.45,.62,height)+tone*strip*1.3;
         windowGlow=inside*glassArea*on*(.56+.26*h);
         // Upstairs rooms: more of them occupied, warm lamps with the odd television.
         float column=clamp(floor((p.x-38.)/121.),0.,3.),row=step(80.,p.y);
         vec2 upper=p-vec2(45.+121.*column,35.+58.*row);
         float pane=smoothstep(1.,3.,upper.x)*(1.-smoothstep(64.,67.,upper.x))*smoothstep(1.,3.,upper.y)*(1.-smoothstep(32.,35.,upper.y));
         float seed=hash(vec2(dot(col,vec3(21.7,53.1,73.3)),column+row*4.+.5));
         vec3 room=seed>.90?vec3(.13,.22,.40):mix(vec3(.55,.27,.08),vec3(.62,.44,.20),fract(seed*7.));
         float blind=1.-.45*step(upper.y,36.*fract(seed*3.3)*.6);
         float mullion=smoothstep(.6,2.,abs(upper.x-33.));
         windowGlow+=room*pane*step(.44,seed)*on*blind*mullion*(.6+2.2*lum*8.)*(.7+.3*upper.y/35.);
       }
       // Weathered plaster and patchy limewash; never recolor the retailer's lettering.
       vec3 plaster=mix(vec3(.65,.70,.73),vec3(1.26,1.22,1.12),finish);
       float age=(1.-.29*ground)*(1.-.21*pavementWet*streak);
       A*=mix(vec3(1),plaster*age,distanceFade*(1.-glass)*(1.-signKeep));
       // Each building plate gets its own street-scale paint tone.
       A*=mix(vec3(1),facadeTone(col),(1.-glass)*(1.-signKeep));
       facadeGlass=glass*distanceFade;
     }
   }
   if(material==2&&pavementWet>0.&&N.y>.82&&w.y<1.3){A*=1.-pavementWet*.16;env+=pavementWet*.018;}
 } else if(material==4){localRough=.29;shine=.95;env=.16;}
 else if(material==5){localRough=.19;shine=.68;env=.29;A*=.63;}
 else if(material==6){localRough=.86;shine=.022;}
 else if(material==7){localRough=.33;shine=.53;env=.11;}
 else if(material==8){localRough=.80;shine=.043;
   if(flesh==1){localRough=.50;shine=.090;A*=vec3(1.08,.99,.93)*wear;}
   else if(flesh==2){
     bool denim=A.b>A.r*1.12;
     float fine=1.-smoothstep(3.,9.,distance(eye,w));
     if(denim){localRough=.90;shine=.030;A*=1.+(noise(texuv*vec2(300.,130.))-.5)*.36*fine+(noise(texuv*26.)-.5)*.24;A*=vec3(.93,1.0,1.11);}
     else{localRough=.36;shine=.19;env=.035;A*=1.+(noise(texuv*170.)-.5)*.34*fine+(noise(texuv*31.)-.5)*.24;A=mix(A,vec3(dot(A,vec3(.30,.55,.15))),step(.001,abs(wear.r-wear.g)+abs(wear.g-wear.b)))*wear;}
   }
   else if(flesh==3){localRough=.34;shine=.11;env=.008;A*=.78;}
   else if(flesh==4){localRough=.45;shine=.030;env=.004;A*=.82*wear;}
 }
 else if(material==9){
   float row=floor(w.y*7.2);vec2 masonry=vec2((w.x+w.z)*2.9+.5*mod(row,2.),w.y*7.2);
   vec2 f=fract(masonry);float seam=max(1.-smoothstep(.021,.055,min(f.x,1.-f.x)),1.-smoothstep(.025,.075,min(f.y,1.-f.y)));
   float variation=mix(.71,1.17,hash(floor(masonry)));
   A*=variation*(1.-seam*.30)*mix(.73,1.10,noise(vec2(w.x+w.z,w.y)*.81));
   if(streetMaterials!=0&&abs(N.y)<.17&&w.y>.73){
     vec2 face=vec2(abs(N.x)>abs(N.z)?w.z:w.x,w.y);
     float fade=1.-smoothstep(31.,86.,length(w-eye));
     float course=mix(.77,1.19,hash(floor(masonry)+vec2(6.2,3.6)));
     vec3 clay=mix(vec3(.62,.69,.73),vec3(1.29,1.10,.90),noise(face*vec2(.64,.93)));
     float run=1.-.23*smoothstep(.34,.76,noise(face*vec2(2.05,.31)))*pavementWet;
     float footing=1.-.19*(1.-smoothstep(.78,2.36,w.y));
     // Fine mortar corners disappear with distance; the larger clay variation stays readable.
     float ledge=smoothstep(.04,.15,f.y)-smoothstep(.18,.24,f.y);
     A*=mix(vec3(1),clay*course*run*footing*(.91+.22*ledge),fade);
     A*=facadeTone(col)*mix(1.,1.34,dusk);
     localRough=mix(.84,.56,pavementWet*fade*.55);
     env+=pavementWet*fade*.012;
   }
 }
 else if(material==10){
   float peeling=smoothstep(.61,.83,noise(w.xz*26.));A*=1.-peeling*.42;
   // Scuff the four existing Foundry road marks without changing their outline.
   if(foundryPaint!=0&&N.y>.96&&abs(w.y-.017)<.002&&abs(w.z-49.8)<.112&&w.x>59.83&&w.x<62.77){
     vec2 p=w.xz-vec2(60.1,49.8);
     float edge=smoothstep(.033,.107,abs(p.y));
     float drag=noise(p*vec2(13.,28.)+vec2(.4,2.1));
     float grain=noise(p*vec2(38.,71.)+vec2(7.6,1.));
     float flecks=smoothstep(.46,.76,drag)*smoothstep(.27,.78,grain);
     float wear=(.19+.42*edge)*flecks;
     A*=1.-wear*(1.-smoothstep(9.,15.,distance(w,eye)));
   }
 }
 else if(material==11){localRough=.52;shine=.25;env=.06;}
 if(daylight!=0){
   float away=distance(w,eye),mid=1.-smoothstep(30.,75.,away);
   if(material==2&&N.y>.95&&w.y>.04&&w.y<.16){
     // Cast flags: tone per slab, grooved joints, dirt along joints and dropped gum.
     vec2 size=vec2(.78,.73),g=w.xz/size,f=fract(g),slab=floor(g);
     float joint=min(min(f.x,1.-f.x)*size.x,min(f.y,1.-f.y)*size.y);
     A*=mix(1.,mix(.78,1.17,hash(slab+.37)),mid);
     A*=1.-mid*(.46*(1.-smoothstep(.006,.022,joint))+.17*(1.-smoothstep(.02,.20,joint))*noise(w.xz*5.));
     A*=1.-mid*.38*smoothstep(.80,.90,noise(w.xz*11.+23.));
     A*=mix(.82,1.12,noise(w.xz*.55+13.));
     A*=1.+(noise(w.xz*36.)-.5)*.30*(1.-smoothstep(10.,24.,away));
   }
   if((material==2||material==3||material==9)&&abs(N.y)<.3&&w.y>.0&&w.y<1.5){
     // Splash-back and contact darkening where walls meet the ground.
     float ragged=w.y+(noise(vec2((w.x+w.z)*3.1,w.y*4.))-.5)*.26;
     A*=mix(.52,1.,smoothstep(.04,.95,ragged));
   }
 }
 // Car bodies: flake paint, shut lines, ribbed lamps and tread.
 if(carBody!=0){
   float near=1.-smoothstep(9.,26.,distance(w,eye));
   float ax=abs(lp.x),az=abs(lp.z);
   if(material==4){
     A*=1.+(noise(lp.xz*85.+lp.y*63.)-.5)*.22*near;
     A=max(vec3(0),mix(vec3(dot(A,vec3(.21,.71,.08))),A,1.50))*.84;
     localRough=.17;shine=1.15;
     float d=1e3;
     // Door shuts and sill on the flanks.
     if(ax>.93&&lp.y>.40&&lp.y<1.02){d=min(abs(lp.z+.22),abs(lp.z-.78));d=min(d,abs(lp.z-1.62)+step(lp.y,.62));}
     if(ax>.93&&lp.z>-.22&&lp.z<1.62)d=min(d,abs(lp.y-.44));
     // Boot and bonnet lids.
     if(lp.y>.86&&az>1.36&&az<2.16&&ax<.82)d=min(d,min(abs(ax-.73),abs(az-1.43)));
     if(az>2.14&&lp.y>.60&&lp.y<.97&&ax<.80){d=min(d,abs(ax-.745));d=min(d,abs(lp.y-.615));}
     float line=1.-smoothstep(.006,.014,d);
     A*=1.-line*.72*near;
     A*=1.+(1.-smoothstep(.004,.012,abs(d-.022)))*.28*near;
     // Darker lower cladding grounds the body.
     A*=mix(.62,1.,smoothstep(.30,.62,lp.y));
   }else if(surface!=5&&az>2.18&&col.r>.38&&col.g<.40){
     // Lamp lenses: prisms across a deep red or amber shell.
     float rib=step(.45,fract(lp.x*31.)),band=step(.5,fract(lp.y*29.));
     A*=mix(1.,.46+.46*rib+.10*band,near);
     localRough=.16;shine=.85;env=.30;
   }else if(material==7&&col.g>.38&&abs(col.r-col.g)<.08&&col.b>.38){
     localRough=.12;shine=1.1;env=.55;A*=mix(.80,1.25,smoothstep(-.3,.6,N.y));
   }
 }
 // Wall relief: bevelled brickwork and jointed, weathered concrete panels.
 if(surfaceFx!=0&&(material==9||material==2)&&abs(N.y)<.3&&w.y>(material==9?.45:1.1)){
   float away=distance(w,eye),mid=1.-smoothstep(26.,70.,away),near=1.-smoothstep(12.,34.,away);
   vec3 T=normalize(cross(vec3(0,1,0),N));vec2 face=vec2(dot(w,T),w.y);
   if(material==9){
     float row=floor(w.y*7.2);vec2 m=vec2((w.x+w.z)*2.9+.5*mod(row,2.),w.y*7.2),f=fract(m);
     float bx=smoothstep(.83,.98,f.x)-(1.-smoothstep(.02,.17,f.x));
     float by=smoothstep(.76,.97,f.y)-(1.-smoothstep(.03,.24,f.y));
     vec3 along=abs(N.x)>abs(N.z)?vec3(0,0,1):vec3(1,0,0);
     N=normalize(N+(along*bx*.42+vec3(0,1,0)*by*.70)*near);
     float k=hash(floor(m)+9.3);
     if(k>.84)A*=mix(1.,.55,mid);else if(k<.14)A*=mix(vec3(1.),vec3(1.55,1.22,.94),mid);
     float mortar=max(1.-smoothstep(.028,.066,min(f.x,1.-f.x)),1.-smoothstep(.04,.11,min(f.y,1.-f.y)));
     A=mix(A,vec3(.27,.235,.19)*(.78+.44*noise(face*9.)),mortar*.50*mid);
     A*=1.+(noise(face*vec2(34.,41.))-.5)*.40*near;
     A*=1.-.34*smoothstep(.54,.82,noise(face*vec2(2.6,.34)+3.))*mid;
   }else{
     vec2 size=vec2(2.4,1.45),g=face/size,f=fract(g);
     float dx=min(f.x,1.-f.x)*size.x,dy=min(f.y,1.-f.y)*size.y;
     float groove=1.-smoothstep(.014,.040,min(dx,dy)),lip=1.-smoothstep(.0,.085,(1.-f.y)*size.y);
     A*=mix(1.,mix(.83,1.14,hash(floor(g)+4.)),mid);A*=1.-groove*.46*mid;
     N=normalize(N+vec3(0,1,0)*lip*.55*near);
     float streak=smoothstep(.50,.80,noise(vec2(face.x*5.5,face.y*.42)))*smoothstep(.1,.95,f.y);
     A*=1.-streak*.36*mid;
     A*=mix(.76,1.18,noise(face*.55+7.)*.65+noise(face*2.7)*.35);
     A*=1.+(noise(face*31.)-.5)*.24*near;
     float tie=length(vec2(dx-.27,dy-.24));A*=1.-(1.-smoothstep(.022,.042,tie))*.55*near;
   }
 }
 // Road surface: stone grain, tar seals, repairs, wheel tracks, drain grates and gutter damp.
 if(roads!=0&&(surface==1||surface==10||surface==11)&&N.y>.9&&w.y<.05){
   float away=distance(w,eye),near=1.-smoothstep(9.,26.,away),mid=1.-smoothstep(34.,80.,away);
   vec2 q=w.xz;
   // Aggregate relief catches the low sun and the lamps.
   float e=.018;float g0=noise(q*41.),gx=noise((q+vec2(e,0))*41.),gz=noise((q+vec2(0,e))*41.);
   N=normalize(N+vec3(g0-gx,0.,g0-gz)*.34*near);
   float stone=hash(floor(q*47.));
   if(surface==1){
     A*=1.+near*(1.-smoothstep(5.,13.,away))*(step(.90,stone)*.55-step(stone,.10)*.28);
     A*=mix(1.,mix(.60,1.45,noise(q*.21+4.)),mid);
   }
   bool lanes=q.x>11.25&&q.x<21.1&&q.y>-80.&&q.y<19.;
   // Hot-poured tar over wandering cracks.
   float warp=noise(q*1.9)*.55;
   float crack=1.-smoothstep(.004,.016,abs(noise(q*vec2(.42,.23)+warp)-.5));
   crack*=smoothstep(.42,.62,noise(q*.11+9.))*mid;
   // Cut and filled repairs.
   vec2 cell=floor(q/vec2(3.4,6.2)),f=(q-cell*vec2(3.4,6.2))/vec2(3.4,6.2);
   float pick=hash(cell+17.),inset=min(min(f.x-.12,.80-f.x)*3.4,min(f.y-.18,.74-f.y)*6.2);
   if(surface==1&&pick>.70){
     float body=smoothstep(.0,.04,inset),rim=(1.-smoothstep(.02,.06,abs(inset)))*mid;
     A*=mix(1.,surfaceFx!=0?(pick>.85?.90:1.12):(pick>.85?.70:1.55),body*mid);A*=1.-rim*(surfaceFx!=0?.10:.65);
   }
   if(surfaceFx!=0){
     // Short broken hairline seals in place of continuous black loops.
     float hair=(1.-smoothstep(.002,.008,abs(noise(q*vec2(.42,.23)+warp)-.5)))*smoothstep(.60,.78,noise(q*.57+2.))*mid;
     A*=1.-hair*.34;shine+=hair*.06;
     // Broad oil, dust and resurfacing tones.
     float broadTone=noise(q*.33+19.)*.6+noise(q*1.45+5.)*.4;
     A*=mix(1.,mix(.78,1.24,broadTone),mid);
     A=mix(A,A*vec3(1.16,1.05,.90),smoothstep(.55,.85,noise(q*.19+61.))*mid);
   }else{A*=1.-crack*.82;shine+=crack*.22;localRough=mix(localRough,.28,crack);}
   if(lanes){
     float lane=q.x<16.1?q.x-13.65:q.x-18.55;
     float track=1.-smoothstep(.10,.52,abs(abs(lane)-.82));
     track*=.72+.28*noise(vec2(q.x*3.,q.y*.31));
     A*=1.-track*.50*mid;localRough=mix(localRough,.34,track*.8);shine+=track*.11;env+=track*.022;
     float drip=(1.-smoothstep(.05,.40,abs(lane)))*smoothstep(.55,.82,noise(vec2(q.x*4.,q.y*1.3)));
     A*=1.-drip*.55*mid;shine+=drip*.12;
     // Dust swept into the gutter, with damp that mirrors the sky.
     float edge=min(q.x-11.25,21.1-q.x);
     float grit=1.-smoothstep(.05,.62,edge);
     A=mix(A,vec3(.17,.135,.09)*(.6+.8*noise(q*17.)),grit*.55*mid);
     float damp=(1.-smoothstep(.25,1.25,edge))*smoothstep(.46,.64,noise(q*vec2(1.3,.34)+31.));
     A*=1.-damp*.55;localRough=mix(localRough,.09,damp);shine+=damp*.45;env+=damp*.34;N=normalize(mix(N,vec3(0,1,0),damp));
     // Drain grates against the kerb.
     float run=mod(q.y+3.,13.7)-1.;
     float gx2=edge-.27;
     float grate=(1.-smoothstep(.19,.21,abs(gx2)))*(1.-smoothstep(.40,.42,abs(run)));
     if(grate>0.){
       float slot=step(.42,fract(run*11.));
       vec3 iron=mix(vec3(.105,.085,.062),vec3(.006),slot*(1.-smoothstep(.13,.16,abs(gx2))));
       A=mix(A,iron,grate);shine=mix(shine,.35,grate);localRough=mix(localRough,.35,grate);
     }
   }
 }
 // Kerb stones: worn pale edge and joints where the pavement meets the road.
 if(roads!=0&&material==2&&w.y>.02&&w.y<.19&&w.z>-82.&&w.z<20.){
   float d=min(abs(w.x-11.25),abs(w.x-21.1));
   if(d<.34){
     float mid=1.-smoothstep(30.,70.,distance(w,eye)),joint=1.-smoothstep(.008,.022,abs(fract(w.z/1.15)-.5)*1.15);
     float stoneTone=mix(1.05,1.55,hash(vec2(floor(w.z/1.15+.5),w.x>16.?1.:0.)));
     A*=mix(1.,stoneTone*(1.-joint*.75)*(.85+.3*noise(w.xz*19.)),mid);
     if(N.y<.5)A*=mix(1.,.62+.38*smoothstep(.02,.12,w.y),mid);
   }
 }
 // Glazing and occupied rooms for the block elevations that rebuild_geometry authored as flat slate panes.
 vec3 roomLit=vec3(0);
 if(streetMaterials!=0&&surface==7&&abs(N.y)<.2&&w.y>.73){
   bool slate=distance(col,vec3(.19,.225,.22))<.006;
   bool yard=distance(col,vec3(.34,.36,.32))<.006||distance(col,vec3(.31,.335,.297))<.006;
   bool south=slate&&w.z>69.3&&w.z<72.7&&N.z<-.5;
   bool north=slate&&w.z<-40.&&N.z>.5;
   if(south||north||yard){
     float facing=clamp(dot(N,V),0.,1.);
     vec3 mirror=environment(reflect(-V,N));
     float sheen=.07+.30*pow(1.-facing,3.);
     A=vec3(.014,.026,.041);localRough=.16;shine=.70;env=.14;
     float lit=0.;
     if(south||north){
       float block,column,floorIndex,across,up;
       if(south){
         float c=w.x<10.5?5.2:w.x<25.?17.75:31.3, pitch=(w.x<10.5?9.5:w.x<25.?13.5:11.6)*.227;
         block=c;column=floor((w.x-c)/pitch+2.);floorIndex=floor((w.y-1.48)/2.78+.5);
         across=(w.x-c)/pitch+2.-column-.5;across*=pitch/1.17;up=(w.y-1.48-floorIndex*2.78)/1.25;
       }else{
         block=floor((w.x+18.3)/11.);float c=-12.8+11.*block;column=floor((w.x-c)/2.253+2.);floorIndex=floor((w.y-1.74)/2.93+.5);
         across=(w.x-c)/2.253+2.-column-.5;across*=2.253/1.29;up=(w.y-1.74-floorIndex*2.93)/1.34;
       }
       float seed=hash(vec2(block*7.31+column*3.17,floorIndex*5.93+block));
       lit=step(nightlife!=0?.34:.48,seed)*smoothstep(.42,.72,dusk);
       // Sash bars, a drawn blind and uneven lamp fall-off keep each room different.
       float sash=1.-.55*max(1.-smoothstep(.018,.034,abs(across)),1.-smoothstep(.018,.034,abs(up-.06)));
       float blind=1.-.42*step(.5-.62*hash(vec2(seed,4.2)),up);
       float fall=.62+.38*(1.-smoothstep(.05,.62,length(vec2(across*.8,up+.12))));
       vec3 lamp=seed>.90?vec3(.34,.50,.72):mix(vec3(.93,.50,.17),vec3(.98,.74,.40),hash(vec2(seed,9.1)));
       roomLit=lamp*lit*sash*blind*fall*(.55+.45*hash(vec2(seed,2.7)))*(nightlife!=0?1.45:1.);
       // Daylight panes catch a broad diagonal of sky.
       sheen+=.05*smoothstep(-.18,.22,across*.55+up)*(1.-dusk*.75);
       sheen*=sash;
       if(windows!=0){roomPane=smoothstep(.55,.95,sash);paneSeed=seed;}
     }
     if(yard){sheen*=.42;env=.07;}
     roomLit+=mirror*sheen*(1.-lit);
   }
 }
 // The solid shrub cones give way to leaf clusters.
 if(greenery!=0&&surface==2&&col.r>.235&&col.r<.305&&col.g>.365&&col.g<.428&&abs(col.b-.20)<.004)discard;
 // Masonry architecture on the plain blocks: ledges, lintels, piers, cornices and plinths.
 if(facades!=0&&material==9&&abs(N.y)<.17&&w.y>.73){
   float away=distance(w,eye),mid=1.-smoothstep(55.,120.,away);
   vec3 stone=vec3(.40,.35,.265)*mix(.86,1.12,noise(vec2(w.x+w.z,w.y)*2.3));
   float trim=0.,shade=0.;
   bool south=w.z>69.3&&w.z<72.7&&N.z<-.5&&w.x>.4&&w.x<37.2;
   bool north=w.z<-40.&&N.z>.5&&w.x>-18.3&&w.x<47.7&&distance(col,vec3(.32,.31,.279))>.02;
   if(south||north){
     float centre,wide,top,pitch,base,storey;
     if(south){
       centre=w.x<10.5?5.2:w.x<25.?17.75:31.3;wide=w.x<10.5?9.5:w.x<25.?13.5:11.6;top=w.x<10.5?9.7:w.x<25.?11.6:15.1;
       pitch=wide*.227;base=1.48;storey=2.78;
     }else{
       float block=floor((w.x+18.3)/11.);centre=-12.8+11.*block;wide=9.48;top=9.3+mod(block*7.,5.)*4.6;
       pitch=2.253;base=1.74;storey=2.93;
     }
     float across=(w.x-centre)/pitch+2.,dx=(fract(across)-.5)*pitch;
     float level=floor((w.y-base)/storey+.5),dy=w.y-base-level*storey;
     bool column=across>0.&&across<4.&&level<floor((top-(south?1.:1.8))/storey)&&abs(w.x-centre)<wide*.5;
     if(column){
       if(abs(dx)<.84&&dy>.75&&dy<1.02)trim=1.;
       if(abs(dx)<.84&&dy>.66&&dy<=.75)shade=.55;
       if(abs(dx)<.76&&dy<-.75&&dy>-1.3)shade=.42*(1.-smoothstep(.75,1.3,-dy))*noise(vec2(w.x*11.,w.y*1.7));
     }
     if(w.y<top-.9){
       float ledge=dy-(storey*.5);ledge=dy<0.?dy+storey*.5:ledge;
       if(abs(ledge)<.15)trim=1.;
       if(ledge<-.15&&ledge>-.38)shade=.68;
       float pier=abs(across-floor(across+.5))*pitch;
       if(across>.5&&across<3.5&&pier<.17){A*=1.62;}
       if(across>.5&&across<3.5&&pier>=.17&&pier<.27)shade=max(shade,.40);
     }
     float side=wide*.5-abs(w.x-centre);
     if(side>0.&&side<.42&&w.y<top){trim=step(.5,fract(w.y*1.9));A*=1.28;}
     if(w.y>top-.62&&w.y<top+.16){trim=1.;if(w.y<top-.40)trim=step(.45,fract(w.x*3.1));}
     if(w.y>top-.90&&w.y<=top-.62)shade=.62;
   }else{
     float run=abs(N.x)>abs(N.z)?w.z:w.x;
     float bay=run/3.35,pier=abs(bay-floor(bay+.5))*3.35;
     if(pier<.19){A*=1.75;}
     else if(pier<.31)shade=.45;
     if(w.y<.98){trim=.62;}
     if(w.y>=.98&&w.y<1.07)shade=.55;
     if(w.y>2.02&&w.y<2.14){trim=1.;}
     if(w.y>1.90&&w.y<=2.02)shade=.48;
     float pipe=abs(run/10.4+.27-floor(run/10.4+.27+.5))*10.4;
     if(pipe<.052){A=vec3(.024,.030,.033);trim=0.;shade=0.;localRough=.4;shine=.35;}
     else if(pipe<.11)shade=max(shade,.55);
   }
   A=mix(A,stone,trim*mid*.86);
   A*=1.-shade*mid*(1.-trim);
 }
 float lambert=max(dot(N,sun),0.);float vis=shadowTerm(N);
 if(airState.x>.5)vis=mix(vis,1.,airState.y*.67);
 float skyExposure=.54+.46*max(0.,N.y);
 vec3 ambient=vec3(.34,.394,.455)*skyExposure+vec3(.13,.111,.084)*(1.-max(N.y,0.));
 ambient=mix(ambient,vec3(.125,.174,.265)*skyExposure+vec3(.031,.025,.031)*(1.-max(N.y,0.)),dusk);
 float contact=1.;
 if((material==1||material==2)&&N.y>.60){
 if(carGloss==0){float d=length((w.xz-vehicle.xz)*vec2(.92,.53));contact*=mix(.64,1.,smoothstep(.12,1.52,d));}
 else for(int k=0;k<carPads;k++){
   // A shadow the shape and heading of each car, darkest under the floor.
   vec2 rel=w.xz-carPad[k].xy,fwd=carPad[k].zw;
   // The footprint leans with the road under the two axles, so it stays put over a rise.
   if(abs(w.y-carHeight[k]-carSlope[k]*clamp(dot(rel,fwd),-1.9,1.9))>.22)continue;
   vec2 q=vec2(abs(dot(rel,vec2(fwd.y,-fwd.x)))-.58,abs(dot(rel,fwd))-1.88);
   float gap=length(max(q,0.))+min(max(q.x,q.y),0.)-.30;
   contact*=mix(.14,1.,smoothstep(-.30,.66,gap));
 }
 if(walking==1)contact*=mix(.69,1.,smoothstep(.035,.51,length(w.xz-person.xz)));
 for(int j=0;j<9;j++)if(showWalkerContact[j]==1 && abs(w.y-walkerSpot[j].y)<.11)contact*=mix(.62,1.,smoothstep(.065,.59,length(w.xz-walkerSpot[j].xz)));}
 if(people!=0&&(material==1||material==2)&&N.y>.60){
   vec2 away=-normalize(sun.xz+vec2(.0001,0.));float day=(1.-dusk)*(1.-airState.y*.8);
   if(walking==1)contact*=standShade(w.xz-person.xz,away,day);
   for(int j=0;j<9;j++)if(showWalkerContact[j]==1&&abs(w.y-walkerSpot[j].y)<.11)contact*=standShade(w.xz-walkerSpot[j].xz,away,day);
 }
 vec3 light=ambient*mix(.87,1.,vis)+mix(vec3(1.13,.91,.69),vec3(.19,.085,.047),dusk)*lambert*vis;
 if(airState.x>.5){
   vec3 oldDirect=mix(vec3(1.13,.91,.69),vec3(.19,.085,.047),dusk)*lambert*vis;
   // Rebalance daylight and skylight only; lamp, emissive and beam intensities stay independent.
   light=(light-oldDirect)*airAmbient+oldDirect*airDirect;
 }
 // Deeper form by day: cool, darker shade against a warm sunlit side, and soft occlusion where surfaces meet.
 if(daydepth!=0){
   float clear_=clamp((1.-dusk*1.35)*(1.-airState.y),0.,1.);
   float open_=smoothstep(.40,.98,vis)*smoothstep(.02,.22,lambert);
   light*=mix(vec3(1),mix(vec3(.55,.65,.90),vec3(1.42,1.27,1.04),open_),clear_);
   if(abs(N.y)<.3&&flesh==0&&material!=4&&material!=5&&material!=7)light*=mix(1.,mix(.66,1.,smoothstep(.05,3.4,w.y)),clear_);
   if(N.y>.7&&w.y<.6&&w.z>-77.&&w.z<17.){
     float d=min(abs(w.x-5.5),abs(w.x-26.4));
     light*=1.-.40*exp(-d*1.5)*(1.-dusk);
   }
 }
 vec3 warm=vec3(1.,.70,.38);vec3 wetGlint=vec3(0.);
 if(bulbs>.001){
   for(int i=0;i<localLampCount;i++){
     vec3 L=localLamp[i].xyz-w;float sq=dot(L,L);
     if(L.y<=.09)continue;
     if(wetRoad>.01 && sq<550.){
       // Reflect the already-selected bulb. Stretch the lobe lengthwise toward the eye, not across the road.
       vec2 direction=V.xz/max(length(V.xz),.02);
       float across=dot(L.xz,vec2(-direction.y,direction.x));
       float along=dot(L.xz,direction);
       float glint=(1.-smoothstep(.13,.92+.05*abs(along),abs(across)))
                  *smoothstep(-2.,3.,-along)*(1.-smoothstep(6.8,19.,-along));
       wetGlint+=warm*glint*wetRoad*bulbs*localLamp[i].w*(.071+.054*broad+.018*speck);
     }
     if(sq>=72.)continue;
     float inv=inversesqrt(sq);vec3 dir=L*inv;
     float spot=smoothstep(.48,.92,dir.y)*(1.-smoothstep(25.,72.,sq));
     float levels=bulbs*localLamp[i].w*spot*max(0.,dot(N,dir))*27./(7.+sq);
     light+=warm*levels;
   }
 }
 if(nightlife!=0&&surface!=1000){
   float on=smoothstep(.52,.86,dusk);
   // A wider, softer skirt around every selected street lamp, on road, walls, cars and people.
   for(int i=0;i<localLampCount;i++){
     vec3 L=localLamp[i].xyz-w;float sq=dot(L,L);
     if(L.y<=.09||sq>=240.)continue;
     vec3 dir=L*inversesqrt(sq);
     light+=vec3(1.,.64,.28)*bulbs*localLamp[i].w*smoothstep(.12,.80,dir.y)*(1.-smoothstep(70.,240.,sq))*(.15+.85*max(0.,dot(N,dir)))*30./(13.+sq);
   }
   if(on>0.)light+=shopSpill(w,N)*on;
 }
 if(headlightCount>0){
   for(int i=0;i<headlightCount;i++){
     vec4 emitter=headShape[i];
     vec3 D=w-emitter.xyz;
     if(dot(D.xz,D.xz)>361.)continue;
     vec4 aim=headDirection[i];
     float s=dot(D.xz,aim.xy), side=dot(D.xz,vec2(aim.y,-aim.x));
     if(s<=.025||s>=18.||abs(side)>1.3+s*.26||abs(D.y)>1.85)continue;
     float limit=side<0.?aim.z:aim.w;
     float spread=.20+s*.156;
     float lateral=abs(abs(side)-(.53+min(s,13.)*.021));
     float shape=1.-smoothstep(spread*.43,spread,lateral);
     float drop=1.-smoothstep(.07,.53+max(0.,-D.y)*.28,max(0.,D.y+s*.045));
     float reach=(1.-smoothstep(max(0.,limit-3.),limit,s));
     float fall=smoothstep(.025,1.05,s)/(1.+s*s*.041);
     vec3 ray=vec3(D.x,min(-.6,D.y),D.z);
     float facing=max(.29*max(N.y,0.),max(0.,dot(N,-normalize(ray))));
     float beam=emitter.w*3.10*fall*facing*shape*drop*reach;
     light+=vec3(1.0,.89,.72)*beam;
     if(wetRoad>.01)wetGlint+=vec3(.90,.91,.87)*beam*wetRoad*(.08+.06*broad);
   }
 }
 // Long broken reflections of street lamps and car lamps across the wet road.
 if(wetGlow!=0&&wetRoad>.01){
   vec2 toward=V.xz/max(length(V.xz),.02),side=vec2(-toward.y,toward.x);
   float broken=.42+1.16*noise(vec2(dot(w.xz,side)*1.3,dot(w.xz,toward)*4.7));
   for(int i=0;i<localLampCount;i++){
     vec2 L=localLamp[i].xz-w.xz;float across=dot(L,side),run=-dot(L,toward);
     float streak=exp(-across*across/(.07+.004*abs(run)))*smoothstep(-1.5,3.,run)*(1.-smoothstep(11.,34.,run));
     wetGlint+=vec3(1.,.60,.22)*streak*broken*wetRoad*bulbs*localLamp[i].w*.40;
   }
   for(int i=0;i<headlightCount;i++){
     vec2 fwd=headDirection[i].xy;vec2 nose=headShape[i].xz,tail=nose-fwd*4.45;
     bool behind=dot(eye.xz-tail,fwd)<0.;
     for(int k=-1;k<=1;k+=2){
       vec2 L=(behind?tail:nose)+vec2(fwd.y,-fwd.x)*(.56*float(k))-w.xz;float across=dot(L,side),run=-dot(L,toward);
       float streak=exp(-across*across/(.035+.003*abs(run)))*smoothstep(-.3,1.2,run)*(1.-smoothstep(4.,15.,run));
       wetGlint+=(behind?vec3(.95,.035,.018):vec3(.72,.76,.80))*streak*broken*wetRoad*headShape[i].w*.34;
     }
   }
 }
 vec3 H=normalize(V+sun);float fres=pow(1.-max(dot(N,V),0.),5.);
 float spec=pow(max(dot(N,H),0.),mix(98.,6.,localRough))*shine*mix(.49,1.40,fres)*vis*lambert*(1.-dusk*.90);
 vec3 reflected=reflect(-V,N);
 vec3 refl=environment(reflected)*env*(.10+.90*fres);
 if(useProbe==1&&(material==4||material==5||material==7)){
   vec3 localScene=pow(textureLod(marketProbe,reflected,localRough*5.).rgb,vec3(2.0))*mix(vec3(1),vec3(.34,.42,.62),dusk);
   float coat=material==5?.28:material==4?.081:.23;
   refl=mix(refl,localScene*coat*(.45+.55*fres),.87);
 }
 if(material==5)refl+=environment(reflected)*.036;
 if(facadeGlass>.002){
   // Architecture gets a broad sky response, not the player-car reflection probe.
   float sheen=(.045+.16*fres)*facadeGlass;
   refl+=environment(reflected)*sheen*mix(.86,1.18,airState.y);
 }
 // Lacquered paint: deeper body colour, a mirrored sky and horizon, a hard sun glint and lamp sparks.
 if(carGloss!=0&&material==4){
   float facing=clamp(dot(N,V),0.,1.),edge=pow(1.-facing,3.);
   vec3 R=reflect(-V,N);
   A=max(vec3(0),mix(vec3(dot(A,vec3(.21,.71,.08))),A,1.42))*mix(.40,.86,smoothstep(.05,.9,facing));
   vec3 high=environment(vec3(R.x,max(R.y,0.),R.z));
   vec3 rim=mix(vec3(.82,.84,.86),vec3(.20,.24,.36),dusk)*(1.-.45*airState.y);
   vec3 above=mix(rim,high*.72,smoothstep(.02,.42,R.y));
   vec3 below=mix(vec3(.040,.034,.028),vec3(.012,.012,.016),dusk);
   vec3 mirror=mix(below,above,smoothstep(-.09,.05,R.y));
   // A crisp horizon line runs along the flanks, as on waxed bodywork.
   mirror+=rim*.55*exp(-pow((R.y-.07)*13.,2.));
   refl+=mirror*(.085+.52*edge)*mix(1.,greenery!=0?.14:.62,smoothstep(.55,.98,N.y));
   float glint=pow(max(dot(N,normalize(V+sun)),0.),220.)*vis*(1.-dusk*.92)*(1.-airState.y*.85);
   refl+=vec3(1.,.90,.72)*glint*2.2*(greenery!=0?mix(1.,.22,smoothstep(.55,.92,N.y)):1.);
   if(bulbs>.001)for(int i=0;i<localLampCount;i++){
     vec3 L=localLamp[i].xyz-w;float sq=dot(L,L);
     float spark=pow(max(dot(R,L*inversesqrt(sq)),0.),46.)*(1.-smoothstep(150.,700.,sq));
     refl+=vec3(1.,.66,.30)*spark*bulbs*localLamp[i].w*.85;
   }
 }
 // Late sun: warm the lit side, cool the shaded side so blocks read as solid forms.
 if(wetGlow!=0&&airState.x>.5&&airState.z>.01){
   light*=mix(vec3(1),mix(vec3(.78,.89,1.17),vec3(1.46,1.13,.76),smoothstep(.0,.30,lambert*vis)),min(1.,airState.z*1.35));
 }
 // Clear daytime: warm key light against a cool sky fill.
 if(daylight!=0&&airState.x>.5){
   float clear=(1.-dusk)*(1.-airState.y)*(1.-min(1.,airState.z*1.35));
   light*=mix(vec3(1),mix(vec3(.76,.88,1.12),vec3(1.24,1.11,.93),smoothstep(.0,.34,lambert*vis)),clamp(clear,0.,1.));
 }
 if(surface==31){
   // Sand: grain, footprints, and a darker wet band by the water.
   A*=.90+.2*noise(w.xz*9.)+.08*noise(w.xz*37.);
   A*=mix(.58,1.,smoothstep(-.40,-.26,w.y));
 }
 if(surface==30){
   // Moving swell, sky reflection, sun sparkle and a foam line at the shore.
   vec2 p=w.xz;float t=seaTime;
   float a=noise(p*.35+vec2(t*.35,t*.12)),b=noise(p*.9-vec2(t*.5,t*.28)),c=noise(p*2.6+vec2(-t*.7,t*.9));
   vec3 M=normalize(vec3((a-.5)*.34+(c-.5)*.16,1.,(b-.5)*.34)+vec3(n.x,0.,n.z)*1.7);
   vec3 V=normalize(eye-w),R=reflect(-V,M);
   float fres=.04+.96*pow(1.-clamp(dot(M,V),0.,1.),5.);
   vec3 deep=mix(vec3(.004,.040,.070),vec3(.012,.115,.135),smoothstep(-105.,-68.,w.x))*mix(1.,.3,dusk);
   deep=mix(deep,vec3(.006,.058,.088)*mix(1.,.3,dusk),smoothstep(-62.,-44.,w.x)); // open water round the island
   vec3 sky=environment(vec3(R.x,max(R.y,0.),R.z))*mix(1.,.34,dusk)*mix(1.,.7,airState.y);
   float glint=pow(max(dot(R,sun),0.),140.)*(1.-dusk*.9)*(1.-airState.y*.85);
   A=deep;refl=sky*fres*.42+vec3(1.,.9,.7)*glint*.9;spec=0.;
   float foam=smoothstep(-69.4,-67.8,w.x+.8*sin(t*.9+p.y*.21)+a*.6)*smoothstep(.50,.78,c)*(1.-smoothstep(-64.,-60.,w.x));
   A=mix(A,vec3(.62,.66,.66),foam*.85);
   A=mix(A,vec3(.50,.56,.58),.3*smoothstep(.27,.36,w.y+.40)*smoothstep(.42,.72,c*.6+a*.4)); // broken crests in a swell
   if(w.y>-.395){A*=clamp(1.+dot(n.xz,vec2(.85,.55))*.9,.82,1.2);}
 }
 vec3 C=(A*light+spec*vec3(1.,.88,.73)+refl+wetGlint)*contact;
 if(carBody!=0){
   float face=clamp(dot(N,V),0.,1.),fres=pow(1.-face,3.);
   vec3 R=reflect(-V,N);
   vec3 street=paneMirror(w,R,N)*mix(vec3(1),vec3(.34,.38,.55),dusk)*mix(1.,.72,airState.y)*mix(vec3(1),vec3(1.20,.90,.66),min(1.,airState.z*1.3));
   street*=street;
   if(material==4){
     float side=(1.-smoothstep(.45,.85,N.y))*smoothstep(-.55,-.20,N.y);
     C+=street*(.055+.42*fres)*side;
     // Two soft studio-like bands where the flanks turn toward the sky.
     float band=exp(-pow((R.y-.22)*11.,2.))+.55*exp(-pow((R.y-.48)*7.,2.));
     C+=mix(vec3(.62,.70,.84),vec3(.10,.12,.22),dusk)*band*(.11+.30*fres)*side*contact;
     float sky_=smoothstep(.6,.95,N.y);
     C+=mix(vec3(.10,.17,.34),vec3(.035,.045,.11),dusk)*sky_*(.04+.30*fres)*(.55+.9*noise(R.xz*3.+w.xz*.04));
     // Waxed highlight lines along the shoulder, waist crease and bumper lip.
     float crease=exp(-pow((lp.y-.905)*55.,2.))+.65*exp(-pow((lp.y-.665)*70.,2.))+.5*exp(-pow((lp.y-.455)*70.,2.));
     C+=mix(mix(vec3(.55,.62,.74),vec3(.92,.62,.36),min(1.,airState.z*1.3)),vec3(.09,.11,.22),dusk)*crease*.36*side*contact;
     // Upper panels catch the open sky, lower ones the dark road.
     C*=mix(.80,1.14,smoothstep(.40,1.02,lp.y));
   }else if(surface!=5&&abs(lp.z)>2.18&&col.r>.38&&col.g<.40){
     vec3 lamp=pow(col,vec3(2.2));
     C+=lamp*(.015+.035*pow(face,3.))*(1.-.45*dusk)+street*(.05+.30*fres);
   }else if(material==7&&col.g>.38&&abs(col.r-col.g)<.08&&col.b>.38){
     C+=street*(.30+.40*fres);
   }
 }
 if(facadeLit>.002)C+=vec3(.080,.043,.015)*facadeLit;
 if(surface==12||surface==13)C+=warm*bulbs*vec3(1.85,1.43,.84);
 if(surface>=25&&surface<=27){
   int i=surface-25;float level=shopGlow[i];
   vec2 p=texuv*vec2(512.,341.);
   float cover=0.;
   if(shopRivets!=0){
     float fade=1.-smoothstep(9.,12.,distance(eye,w));
     if(fade>0.){
       // Two small, recessed fasteners per end. Atlas-local coordinates keep
       // them on the mounted panel and out of its lettering.
       vec2 q=vec2(min(abs(p.x-26.),abs(p.x-486.)),min(abs(p.y-163.),abs(p.y-185.)));
       q.x*=1.16;
       float d=length(q);
       cover=fade*(1.-smoothstep(1.6,2.45,d));
       float cap=1.-smoothstep(.90,1.70,d);
       float recess=1.-smoothstep(.20,.66,abs(q.y-q.x*.40));
       vec3 metal=mix(vec3(.085,.068,.051),vec3(.29,.24,.18),cap*(1.-recess*.65));
       C=mix(C,metal*(light*.63+.06)+refl*.17,cover);
     }
   }
   if(level>0.){
     float panel=(smoothstep(19.,25.,p.x)*(1.-smoothstep(487.,493.,p.x)))*
                 (smoothstep(157.5,161.5,p.y)*(1.-smoothstep(187.5,191.,p.y)));
     float ink=smoothstep(.46,.83,dot(baseTex,vec3(.23,.67,.10)));
     vec3 letters=i==0?vec3(1.,.77,.50):i==1?vec3(.56,.85,1.):vec3(.94,1.,.67);
     vec3 strip=i==0?vec3(.15,.044,.022):i==1?vec3(.033,.095,.12):vec3(.080,.097,.033);
     C+=level*panel*(1.-cover)*(strip*.52+letters*ink*.42);
   }
 }
 if(surface==14&&vehicleLenses.x>.001)C+=vec3(1.,.91,.77)*vehicleLenses.x*1.09*max(.40,dot(N,V))*(.45+.69*col.r);
 if(surface==15&&(vehicleLenses.y>.001||vehicleLenses.z>.001)){
   vec3 rear=vec3(.29,.012,.010)*vehicleLenses.y+vec3(.89,.039,.025)*vehicleLenses.z;
   C+=rear*max(.25,dot(N,V))*(.65+.63*col.r);
 }
 if(surface==16||surface==17||surface==24){
   float signal=vehicleLenses.w;
   bool reverse=signal>2.5;
   if(reverse)signal-=4.;
   if((surface==16&&(signal>0.))||(surface==17&&(signal<0.||signal>1.5)))
     C+=vec3(1.19,.37,.025)*max(.32,dot(N,V))*(.57+.55*col.r);
   if(surface==24&&reverse)C+=vec3(1.42,1.47,1.56)*max(.65,dot(N,V));
 }
 if(surface==28||surface==29){
   float pulse=policeLens[surface-28];
   vec3 emission=surface==28?vec3(1.89,.030,.061):vec3(.036,.305,2.04);
   C+=emission*pulse*(.68+.32*max(0.,dot(N,V)));
 }
 if(surface>=18&&surface<=23){
   int k=surface-18,aspect=k<3?junctionAspect.x:junctionAspect.y;
   if(k%3==aspect){
      vec3 lit=aspect==0?vec3(1.22,.052,.028):aspect==1?vec3(1.22,.55,.026):vec3(.028,.95,.39);
      C+=lit*(.76+.24*max(0.,dot(N,V)));
   }
 }
 C+=roomLit+windowGlow;
 // Daylight glass: a traced shop behind the lower panes, blinds upstairs, and a mirrored sky and street on both.
 if(windows!=0&&shopPane+roomPane>.001){
   float clear_=1.-smoothstep(.50,.80,dusk);
   float face=clamp(dot(N,V),0.,1.),fres=pow(1.-face,3.);
   vec3 R=reflect(-V,N);
   // Panes are never perfectly flat.
   R=normalize(R+vec3(0.,(noise(vec2(w.x+w.z,w.y)*1.7)-.5)*.10,0.));
   vec3 mirror=paneMirror(w,R,N)*mix(vec3(1),vec3(.80,.84,.88),airState.y)*mix(vec3(1),vec3(1.18,.92,.70),min(1.,airState.z*1.3));
   float shown=clear_*(1.-smoothstep(55.,95.,distance(eye,w)));
   if(shopPane>.001){
     vec3 inside=paneRoom(w,N,V,paneSeed);
     vec3 glass=mix(inside,mirror,.17+.45*fres);
     C=mix(C,glass,shopPane*shown);
   }else{
     float level=fract((w.y-1.48)/2.78),blind=step(.62-.5*fract(paneSeed*5.3),fract(level+.5));
     vec3 inside=mix(vec3(.022,.028,.036),mix(vec3(.30,.25,.17),vec3(.22,.24,.25),step(.5,fract(paneSeed*11.))),blind*step(.3,fract(paneSeed*3.7))*.8);
     vec3 glass=mix(inside,mirror,.38+.42*fres);
     C=mix(C,glass,roomPane*shown);
   }
 }
 // Sculpt people: grounded legs, warm sun side, cool shade and a sky rim around the silhouette.
 if(flesh!=0){
   float nv=clamp(dot(N,V),0.,1.),day=1.-dusk,clear_=day*(1.-airState.y*.75);
   C*=mix(.66,1.,smoothstep(-.05,1.05,w.y-footY));
   float wrap=clamp((dot(N,sun)+.35)/1.35,0.,1.);
   C*=mix(vec3(1),mix(vec3(.74,.82,.98),vec3(1.34,1.19,.98),smoothstep(.12,.82,wrap)),clear_);
   float rim=pow(1.-nv,2.4)*(.45+.55*clamp(N.y*.6+.5,0.,1.));
   float edge_=flesh==4?.16:flesh==3?.08:.78;
   C+=rim*edge_*(vec3(.17,.22,.31)*day+vec3(.30,.20,.10)*clear_*wrap+vec3(.050,.075,.150)*dusk+vec3(.115,.070,.028)*bulbs);
   if(flesh==1)C+=A*vec3(.24,.065,.030)*(1.-abs(dot(N,sun)))*day;
 }
 float dist=length(eye-w);
 if(airState.x>.5){
   float groundAir=1./(1.+max(0.,(w.y+eye.y)*.5)*.12);
   float rate=mix(.0052,.0122,airState.y);
   float distanceAir=(1.-exp(-max(0.,dist-10.)*rate*(.53+.47*groundAir)));
   vec3 air=airScatter+vec3(.065,.026,.004)*airState.z*max(0.,dot(-V,sun));
   if(wetGlow!=0)air+=vec3(.070,.042,.030)*airState.y*airState.w+vec3(.20,.085,.012)*airState.z*pow(max(0.,dot(-V,sun)),3.);
   // Retain strong signal and lamp colors as they recede into the air.
   float emissive=((surface>=18&&surface<=24)||surface==12||surface==13||surface>=28)?.66:1.;
   C=mix(C,air,distanceAir*.86*emissive);
 }else{
   float haze=1.-exp(-max(0.,dist-13.)*.0048);haze*=.80+.20*exp(-w.y*.14);
   C=mix(C,mix(vec3(.46,.45,.43),vec3(.113,.158,.243),dusk),haze*.88);
 }
 C=C/(1.+C*.29);
 // House and cafe windows on the ridge, lit after dusk.
 if(surface==32)C+=vec3(.62,.34,.11)*bulbs;
 outColor=vec4(pow(max(C,0.),vec3(.46)),1);
}
)GL";
    static constexpr const char* shadowVS=R"GL(#version 330 core
layout(location=0)in vec3 pos;layout(location=1)in vec2 uv;layout(location=2)in vec3 rgb;layout(location=4)in float kind;uniform mat4 model,light;uniform vec4 tireCenter;
void main(){vec4 q=model*vec4(pos,1);
if(tireCenter.w>0.){
    float y=q.y-tireCenter.y;
    q.y-=.098;
    if(rgb.r<.15){
        float foot=1.-smoothstep(-.365,-.145,y);
        q.y+=foot*.098;
        vec3 axle=normalize(vec3(model[0].x,0.,model[0].z));
        q.xyz+=axle*clamp(dot(axle,q.xyz-tireCenter.xyz)*10.,-1.,1.)*.036*foot;
    }
}
gl_Position=light*q;if(kind>5.5&&kind<6.5&&uv.x>1.5)gl_Position=vec4(2.,2.,2.,1.);
}
)GL";
    static constexpr const char* shadowFS=R"GL(#version 330 core
void main(){}
)GL";
    static constexpr const char* skyVS=R"GL(#version 330 core
out vec2 uv;
void main(){vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2);uv=p;gl_Position=vec4(p*2.-1.,1,1);}
)GL";
    static constexpr const char* skyFS=R"GL(#version 330 core
//graded
in vec2 uv;uniform vec3 front,right,up,sun;uniform vec2 ext;uniform float dusk,overcast;uniform sampler2D cloudTile;uniform int cloudLayer;uniform vec2 cloudPhase;uniform vec4 airState;uniform float skyGlow;uniform int farSky,seaView;out vec4 outColor;
float hash(vec2 x){vec3 p=fract(vec3(x.xyx)*.1031);p+=dot(p,p.yzx+33.33);return fract((p.x+p.y)*p.z);}
float n(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),mix(hash(i+vec2(0,1)),hash(i+1.),f.x),f.y);}
// Cumulus density from the sharedValue tile; whole-number octaves keep the drift seamless.
float heap(vec2 c){return texture(cloudTile,c-cloudPhase).r*.62+texture(cloudTile,c*3.-cloudPhase*3.+.37).r*.26+texture(cloudTile,c*7.-cloudPhase*7.+.71).r*.12;}
vec3 grandSky(vec3 ray){
 float h=clamp(ray.y,0.,1.),gold=airState.x>.5?airState.z:0.,storm=overcast,night=smoothstep(.80,.96,dusk);
 vec2 flatRay=normalize(ray.xz+vec2(1e-5));
 vec2 sunFlat=normalize(sun.xz);
 float toward=max(dot(flatRay,sunFlat),0.),west=pow(max(dot(flatRay,normalize(vec2(-.82,.57))),0.),3.);
 float s=max(dot(ray,sun),0.);
 vec3 day=mix(vec3(.77,.79,.80),vec3(.47,.64,.85),smoothstep(0.,.16,h));
 day=mix(day,vec3(.17,.34,.66),smoothstep(.12,.72,h));
 day=mix(day,mix(vec3(.98,.60,.30),day,smoothstep(.02,.34,h)),min(1.,gold*1.25)*(.35+.65*toward));
 vec3 low=mix(vec3(.34,.30,.46),vec3(.93,.42,.18),west);
 vec3 eve=mix(low,vec3(.16,.20,.40),smoothstep(.02,.22,h));eve=mix(eve,vec3(.045,.075,.18),smoothstep(.18,.75,h));
 eve=mix(eve,mix(vec3(.19,.17,.25),vec3(.035,.055,.13),smoothstep(0.,.45,h)),night*.75);
 vec3 color=mix(day,eve,dusk);
 // Sun: disc, tight halo and a broad warm wash.
 vec3 sunTint=mix(vec3(1.,.93,.78),vec3(1.,.55,.22),min(1.,max(gold,dusk)*1.2));
 color+=sunTint*(pow(s,9.)*.16+pow(s,90.)*.34)*(1.-night)*(1.-storm);
 color=mix(color,sunTint*1.1,smoothstep(.99955,.99975,s)*(1.-night)*(1.-storm));
 // Stars once the sky is dark.
 vec2 star=vec2(atan(ray.z,ray.x)*190.,ray.y*260.);
 float twinkle=step(.9965,hash(floor(star)))*(1.-smoothstep(.12,.34,length(fract(star)-.5)));
 color+=vec3(.75,.80,.92)*twinkle*night*smoothstep(.08,.30,h)*(1.-storm);
 // High thin streaks, then heaped cloud with a sunlit side and a shaded base.
 vec2 wide=ray.xz/(.10+h);
 float streak=texture(cloudTile,vec2(dot(wide,vec2(.031,.012)),dot(wide,vec2(-.09,.21)))-cloudPhase).r;
 vec3 lit=mix(vec3(.99,.97,.93),vec3(1.,.72,.45),min(1.,gold*1.2));
 vec3 duskLit=mix(vec3(.45,.30,.42),vec3(1.,.50,.30),west);
 lit=mix(lit,mix(duskLit,vec3(.17,.17,.25),night),dusk);
 color=mix(color,lit,smoothstep(.55,.82,streak)*.42*smoothstep(.06,.30,h)*(1.-storm));
 vec2 c=ray.xz/(.17+h)*.19+vec2(.11,.53);
 float d=heap(c),cover=.50-storm*.17;
 float body=smoothstep(cover,cover+.13,d)*smoothstep(.015,.13,h);
 float shade=clamp((d-heap(c+sunFlat*.022))*4.5+.42,0.,1.);
 vec3 base=mix(vec3(.52,.60,.73),vec3(.56,.42,.48),min(1.,gold*1.2));
 base=mix(base,mix(vec3(.14,.14,.27),vec3(.055,.07,.14),night),dusk);
 vec3 cloud=mix(base,lit,shade);
 cloud+=sunTint*pow(s,7.)*(1.-smoothstep(cover+.03,cover+.22,d))*.55*(1.-night);
 color=mix(color,cloud,body*.94);
 vec3 gray=mix(vec3(.50,.55,.62),vec3(.17,.20,.28),dusk)*(.78+.30*d);
 color=mix(color,gray,storm*.74);
 // Hills, then two ranks of far towers standing in the haze.
 float a=atan(ray.z,ray.x)/6.2831853+.5;
 vec3 air=mix(vec3(.70,.72,.73),mix(vec3(.45,.27,.30),vec3(.10,.11,.19),night),dusk);
 air=mix(air,vec3(.92,.62,.38),gold*toward*.7);air=mix(air,gray,storm*.7);
 vec3 stone=mix(vec3(.24,.32,.45),vec3(.045,.055,.11),dusk);
 float ridge=.020+.030*n(vec2(a*38.,3.))+.010*n(vec2(a*150.,9.));
 ridge*=smoothstep(.30,.62,n(vec2(a*9.,21.)));
 // Out to sea there is only water and haze: no hills or towers to the west.
 float ashore=seaView==2?0.:seaView!=0?1.-smoothstep(.45,.70,-ray.x/max(length(ray.xz),.001)):1.;
 ridge=mix(-.2,ridge,ashore);
 color=mix(color,mix(air,stone,.34),1.-smoothstep(ridge-.0016,ridge+.0016,ray.y));
 for(int rank=0;rank<2;++rank){
   float count=rank==0?210.:126.,u=a*count,id=floor(u),x=fract(u);
   float town=smoothstep(.28,.68,n(vec2(id*.075+float(rank)*7.,1.)));
   if(ashore<.5)continue;
   float r=hash(vec2(id,float(rank)*13.+2.));
   float top=(rank==0?.016+.070*r*r:.008+.034*r)*(.35+.65*town);
   float half_=.30+.18*hash(vec2(id,8.+float(rank)));
   float tower=step(abs(x-.5),half_)*(1.-smoothstep(top-.0012,top+.0012,ray.y));
   // Stepped crowns and masts on the taller ones.
   if(r>.72)tower=max(tower,step(abs(x-.5),half_*.45)*(1.-step(top+.008,ray.y)));
   if(r>.90)tower=max(tower,step(abs(x-.5),.035)*(1.-step(top+.026,ray.y)));
   vec3 wall=mix(air,stone,(rank==0?.55:.80)*(1.-storm*.55));
   wall*=1.+.20*step(.5,x)*(1.-dusk)-.06;
   vec2 pane=vec2(x*5.,ray.y*520.);
   float glazed=step(.22,fract(pane.x))*step(.35,fract(pane.y));
   wall+=(1.-dusk)*.045*glazed;
   float on=step(.74,hash(floor(pane)+vec2(id*3.1,float(rank))))*glazed;
   wall+=vec3(1.,.72,.38)*on*smoothstep(.55,.90,dusk)*(rank==0?.45:.75);
   color=mix(color,wall,tower);
 }
 return color;
}
void main(){vec2 screen=uv*2.-1.;vec3 ray=normalize(front+right*screen.x*ext.x+up*screen.y*ext.y);
 float h=clamp(ray.y,0.,1.);vec3 color=mix(vec3(.74,.72,.66),vec3(.36,.50,.65),smoothstep(0.,.75,h));
 float cloud=.5;
 if(cloudLayer==0){
   vec2 coords=ray.xz/(.24+h)*1.7;cloud=n(coords)*.56+n(coords*2.2+4.)*.28+n(coords*4.1+23.)*.16;
   color=mix(color,vec3(.78,.77,.73),smoothstep(.44,.76,cloud)*smoothstep(.01,.21,h)*.88);
 }
 color+=vec3(.21,.145,.078)*pow(max(dot(ray,sun),0.),12.);
 float level=smoothstep(.00,.61,h);
 float west=pow(max(dot(normalize(vec3(ray.x,0.,ray.z)),normalize(vec3(-.82,0.,.57))),0.),4.);
 vec3 horizon=mix(vec3(.31,.345,.455),vec3(.63,.315,.20),west);
 vec3 evening=mix(horizon,vec3(.105,.163,.309),level);
 if(cloudLayer==0){
   evening=mix(evening,evening*.86+vec3(.083,.061,.050),smoothstep(.42,.72,cloud)*smoothstep(.015,.24,h));
 }
 color=mix(color,evening,dusk);
 vec3 gray=mix(vec3(.61,.65,.69),vec3(.22,.265,.34),dusk);
 color=mix(color,gray*(cloudLayer==0?.81+.19*cloud:1.),overcast*(cloudLayer==0?.56:.62));
 if(cloudLayer==2){
   // Intersect a flat sky layer in world direction, fade into the horizon haze.
   vec2 tile=ray.xz/(.23+h)*vec2(.143,.217)+vec2(.325,.492)-cloudPhase;
   float density=texture(cloudTile,tile).r;
   float edge=smoothstep(.455-overcast*.12,.69-overcast*.10,density)*smoothstep(.015,.24,h);
   float crown=smoothstep(.52,.71,density);
   vec3 dayBody=mix(vec3(.68,.72,.75),vec3(.89,.865,.80),crown);
   vec3 duskBody=mix(vec3(.21,.238,.33),vec3(.46,.29,.26),west*.81);
   duskBody+=crown*mix(vec3(.067,.064,.065),vec3(.22,.123,.068),west);
   vec3 dry=mix(dayBody,duskBody,dusk);
   vec3 wet=mix(vec3(.48,.51,.54),vec3(.195,.214,.258),dusk)+crown*vec3(.078,.083,.091);
   color=mix(color,mix(dry,wet,overcast*.90),edge*mix(.86,.84,overcast));
 }
 if(airState.x>.5){
   float storm=airState.y,gold=airState.z,blue=airState.w;
   float high=smoothstep(.02,.68,h);
   vec3 clearGrade=mix(vec3(.93,1.015,1.10),vec3(.79,.98,1.16),high);
   vec3 cool=mix(vec3(.53,.60,.67),vec3(.215,.292,.396),blue);
   vec3 warmth=vec3(.20,.088,.025)*gold*(.30+.70*west)*(1.-smoothstep(.03,.45,h));
   color=mix(color*clearGrade+warmth,mix(color*vec3(.77,.90,1.08),cool,.35*(1.-high)),storm*.90);
 }
 if(skyGlow>.5&&airState.x>.5){
   // Sodium city glow under rain cloud, and a low burning sun at golden hour.
   color+=vec3(.120,.066,.038)*exp(-h*6.5)*airState.y*airState.w;
   color+=vec3(.40,.19,.035)*airState.z*pow(max(dot(ray,sun),0.),4.)*(1.-smoothstep(.08,.72,h));
 }
 if(farSky!=0)color=grandSky(ray);
 outColor=vec4(color,1);}
)GL";
public:
    GLuint shadeFull=0,shadeLite=0;
    // The mesh vertex shader, with the full shader's leaf-cone discard moved here.
    static std::string liteVS(){
        std::string v=meshVS;
        const auto at=v.find("uniform vec4 tireCenter;");v.insert(at,"uniform int greenery;\n");
        const auto end=v.rfind('}');
        v.insert(end,"\nif(greenery!=0&&surface==2&&rgb.r>.235&&rgb.r<.305&&rgb.g>.365&&rgb.g<.428&&abs(rgb.b-.20)<.004)gl_Position=vec4(2,2,2,1);");
        return v;
    }
    GLuint shadeFast=0,skyFast=0;bool fast=false;
    static std::string fastVS(){
        std::string v=liteVS();
        v.insert(v.find("uniform vec4 tireCenter;"),fastVSHead);
        const auto end=v.rfind('}');
        // The body reuses w, n and surface set above by the ordinary vertex code.
        v.insert(end,fastVSBody);
        const auto at=v.find("uniform int greenery;\n");v.erase(at,std::string("uniform int greenery;\n").size());
        return v;
    }
    // Trees' leaf cards (surface 6, u of 2 and up) are cut into leaf shapes. Cutting pixels out costs a GPU
    // some of its early rejection, so only the programs that draw trees do it; everything else is untouched.
    // Their uniforms are copied from the main program each time, so the two always light alike.
    struct Copied{GLint from,to;GLenum type;};
    struct LeafProgram{GLuint of=0,id=0;std::vector<Copied> uniforms;};
    LeafProgram leafFull,leafFast;GLuint beforeLeaves=0;
    static LeafProgram makeLeaves(GLuint of,const char*vs,const char*fs){
        std::string f=fs;const auto at=f.find("void main(){");
        f.insert(at+12,"\n if(surface==6&&texuv.x>1.5){float card=floor(texuv.x*.5);vec2 p=vec2(texuv.x-2.*card,texuv.y);if(length(p-.5)>.53)discard;"
            "vec2 g=p*3.,c=floor(g),l=g-c-.5;float h=fract(sin(dot(c+card*vec2(1.7,4.3),vec2(12.9898,78.233)))*43758.5453),a=h*6.283;"
            "l=mat2(cos(a),sin(a),-sin(a),cos(a))*l;if(abs(l.x)>.6||abs(l.y)>.37*(1.-l.x*l.x*2.75))discard;}\n");
        LeafProgram out;out.of=of;out.id=program(vs,f.c_str());
        GLint n=0;glGetProgramiv(out.id,GL_ACTIVE_UNIFORMS,&n);
        for(GLint i=0;i<n;++i){char name[128];GLint size=0;GLenum type=0;glGetActiveUniform(out.id,GLuint(i),sizeof(name),nullptr,&size,&type,name);
            std::string base=name;const auto br=base.rfind("[0]");if(br!=std::string::npos&&br==base.size()-3)base.erase(br);
            for(GLint e=0;e<size;++e){const std::string full=size>1?base+"["+std::to_string(e)+"]":std::string(name);
                const GLint from=glGetUniformLocation(of,full.c_str()),to=glGetUniformLocation(out.id,full.c_str());
                if(from>=0&&to>=0)out.uniforms.push_back({from,to,type});}}
        return out;
    }
    void beginLeaves(){
        LeafProgram& l=shade==shadeFast?leafFast:leafFull;
        if(!l.id){if(shade==shadeFast){const std::string v=fastVS();l=makeLeaves(shade,v.c_str(),fastFS);}else l=makeLeaves(shade,meshVS,meshFS);}
        glUseProgram(l.id);
        for(const auto&u:l.uniforms){GLfloat f[16];GLint v[4];
            switch(u.type){
            case GL_FLOAT:glGetUniformfv(l.of,u.from,f);glUniform1fv(u.to,1,f);break;
            case GL_FLOAT_VEC2:glGetUniformfv(l.of,u.from,f);glUniform2fv(u.to,1,f);break;
            case GL_FLOAT_VEC3:glGetUniformfv(l.of,u.from,f);glUniform3fv(u.to,1,f);break;
            case GL_FLOAT_VEC4:glGetUniformfv(l.of,u.from,f);glUniform4fv(u.to,1,f);break;
            case GL_FLOAT_MAT3:glGetUniformfv(l.of,u.from,f);glUniformMatrix3fv(u.to,1,GL_FALSE,f);break;
            case GL_FLOAT_MAT4:glGetUniformfv(l.of,u.from,f);glUniformMatrix4fv(u.to,1,GL_FALSE,f);break;
            case GL_INT_VEC2:glGetUniformiv(l.of,u.from,v);glUniform2iv(u.to,1,v);break;
            case GL_INT_VEC3:glGetUniformiv(l.of,u.from,v);glUniform3iv(u.to,1,v);break;
            case GL_INT_VEC4:glGetUniformiv(l.of,u.from,v);glUniform4iv(u.to,1,v);break;
            default:glGetUniformiv(l.of,u.from,v);glUniform1iv(u.to,1,v);break;
            }}
        beforeLeaves=shade;shade=l.id;locateShade();
    }
    void endLeaves(){shade=beforeLeaves;locateShade();glUseProgram(shade);}
    bool shadowsOn=true,effects=true,fullSky=true;
    // Glow, night haze and worn surfaces, set by play from MEDIUM up; 0 leaves frames as they were.
    int fx=0;GLuint wearMap=0,cone=0;
    void makeWearMap(){
        constexpr int S=256;std::vector<unsigned char> px(S*S*4);
        const auto hash=[](int x,int y,int k){uint32_t h=uint32_t(x)*374761393u+uint32_t(y)*668265263u+uint32_t(k)*2246822519u;h=(h^(h>>13))*1274126177u;return float((h^(h>>16))&65535)/65535.f;};
        const auto noise=[&](float u,float v,int cells,int k){
            const float x=u*cells,y=v*cells;const int i=int(std::floor(x)),j=int(std::floor(y));float a=x-i,b=y-j;a=a*a*(3-2*a);b=b*b*(3-2*b);
            const auto at=[&](int p,int q){return hash(((p%cells)+cells)%cells,((q%cells)+cells)%cells,k);};
            return (at(i,j)*(1-a)+at(i+1,j)*a)*(1-b)+(at(i,j+1)*(1-a)+at(i+1,j+1)*a)*b;
        };
        for(int y=0;y<S;++y)for(int x=0;x<S;++x){
            const float u=float(x)/S,v=float(y)/S;
            const float broad=noise(u,v,5,1)*.65f+noise(u,v,13,2)*.35f,grain=noise(u,v,29,3)*.6f+noise(u,v,71,4)*.4f;
            const float line=std::abs(noise(u,v,7,5)*.8f+noise(u,v,23,6)*.2f-.5f),crack=std::max(0.f,1.f-line/.028f)*(noise(u,v,4,7)>.45f?1.f:0.f);
            const float value[4]={broad,grain,crack,hash(x,y,8)};
            for(int c=0;c<4;++c)px[size_t((y*S+x)*4+c)]=static_cast<unsigned char>(std::min(1.f,std::max(0.f,value[c]))*255.f);
        }
        glActiveTexture(GL_TEXTURE7);glGenTextures(1,&wearMap);glBindTexture(GL_TEXTURE_2D,wearMap);
        glTexImage2D(GL_TEXTURE_2D,0,GL_RGBA8,S,S,0,GL_RGBA,GL_UNSIGNED_BYTE,px.data());glGenerateMipmap(GL_TEXTURE_2D);
        glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_LINEAR_MIPMAP_LINEAR);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_LINEAR);
        glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_S,GL_REPEAT);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_T,GL_REPEAT);
        glActiveTexture(GL_TEXTURE0);
    }
    // The film pass from his video (sky, water, haze, wall feet, spray), on since his yes of Dec 30.
    int cine=0,softShadow=std::getenv("SOFT")?1:0;
    float rush=0.f; // how far the view has widened at speed
    // Very high speed only (120 km/h up): how strongly the edges blur and the road calms, 0..1.
    float calm=0.f;
    GLuint blurProgram=0,blurVao=0,blurTex=0,blurFbo=0;int blurW=0,blurH=0;GLenum blurFormat=0;bool blurBroken=false;
    // The finished 3D picture is copied only in two side strips and smeared toward the centre there.
    void speedBlur(){
        if(calm<=.01f||blurBroken)return;
        GLint view[4],target=0,samples=0,oldProgram=0,oldVao=0,oldTex=0,oldActive=0;
        glGetIntegerv(GL_VIEWPORT,view);glGetIntegerv(GL_FRAMEBUFFER_BINDING,&target);glGetIntegerv(GL_SAMPLE_BUFFERS,&samples);
        glGetIntegerv(GL_CURRENT_PROGRAM,&oldProgram);glGetIntegerv(GL_VERTEX_ARRAY_BINDING,&oldVao);
        glGetIntegerv(GL_ACTIVE_TEXTURE,&oldActive);glActiveTexture(GL_TEXTURE0);glGetIntegerv(GL_TEXTURE_BINDING_2D,&oldTex);
        if(!blurProgram){
            blurProgram=program(R"GL(#version 330 core
out vec2 uv;uniform vec2 span;
const vec2 c[6]=vec2[6](vec2(0,0),vec2(1,0),vec2(1,1),vec2(0,0),vec2(1,1),vec2(0,1));
void main(){vec2 q=c[gl_VertexID];uv=vec2(mix(span.x,span.y,q.x),q.y);gl_Position=vec4(uv*2.-1.,0.,1.);}
)GL",R"GL(#version 330 core
in vec2 uv;uniform sampler2D picture;uniform float amount;out vec4 pixel;
void main(){
 vec2 away=uv-vec2(.5,.52),step_=away*(.050*amount)/4.;
 vec3 c=texture(picture,uv).rgb+texture(picture,uv-step_).rgb+texture(picture,uv-step_*2.).rgb+texture(picture,uv-step_*3.).rgb+texture(picture,uv-step_*4.).rgb;
 pixel=vec4(c*.2,amount*smoothstep(.27,.44,abs(uv.x-.5)));
}
)GL");
            glGenVertexArrays(1,&blurVao);
        }
        // A multisampled picture can only be resolved into the very same format.
        GLint alpha=0;glGetFramebufferAttachmentParameteriv(GL_FRAMEBUFFER,target?GL_COLOR_ATTACHMENT0:
#ifdef GL_BACK_LEFT
            GL_BACK_LEFT,
#else
            GL_BACK,
#endif
            GL_FRAMEBUFFER_ATTACHMENT_ALPHA_SIZE,&alpha);
        // A multisampled picture only resolves into its very own format, and phones hand out 565 or 8-bit surfaces.
        GLint red=8,green=8;const GLenum back=target?GL_COLOR_ATTACHMENT0:
#ifdef GL_BACK_LEFT
            GL_BACK_LEFT;
#else
            GL_BACK;
#endif
        glGetFramebufferAttachmentParameteriv(GL_FRAMEBUFFER,back,GL_FRAMEBUFFER_ATTACHMENT_RED_SIZE,&red);
        glGetFramebufferAttachmentParameteriv(GL_FRAMEBUFFER,back,GL_FRAMEBUFFER_ATTACHMENT_GREEN_SIZE,&green);
        const GLenum formats[3]={green==6?GLenum(0x8D62)/*RGB565*/:red==10?GLenum(GL_RGB10_A2):alpha?GLenum(GL_RGBA8):GLenum(GL_RGB8),
                                 alpha?GLenum(GL_RGB8):GLenum(GL_RGBA8),GLenum(0x8D62)};
        const int W=view[2],H=view[3];
        const auto make=[&](GLenum format){
            if(W==blurW&&H==blurH&&format==blurFormat)return;
            if(!blurTex){glGenTextures(1,&blurTex);glGenFramebuffers(1,&blurFbo);}
            const bool four=format==GL_RGBA8||format==GL_RGB10_A2;
            glBindTexture(GL_TEXTURE_2D,blurTex);glTexImage2D(GL_TEXTURE_2D,0,GLint(format),W,H,0,four?GL_RGBA:GL_RGB,
                format==GL_RGB10_A2?GLenum(0x8368):format==0x8D62?GLenum(0x8363):GLenum(GL_UNSIGNED_BYTE),nullptr);
            for(auto [k,v]:{std::pair<GLenum,GLint>{GL_TEXTURE_MIN_FILTER,GL_LINEAR},{GL_TEXTURE_MAG_FILTER,GL_LINEAR},{GL_TEXTURE_WRAP_S,GL_CLAMP_TO_EDGE},{GL_TEXTURE_WRAP_T,GL_CLAMP_TO_EDGE}})glTexParameteri(GL_TEXTURE_2D,k,v);
            glBindFramebuffer(GL_FRAMEBUFFER,blurFbo);glFramebufferTexture2D(GL_FRAMEBUFFER,GL_COLOR_ATTACHMENT0,GL_TEXTURE_2D,blurTex,0);glBindFramebuffer(GL_FRAMEBUFFER,GLuint(target));
            blurW=W;blurH=H;blurFormat=format;
        };
        const GLboolean scissor=glIsEnabled(GL_SCISSOR_TEST),blend=glIsEnabled(GL_BLEND),depthOn=glIsEnabled(GL_DEPTH_TEST),cull=glIsEnabled(GL_CULL_FACE);
        GLboolean mask=GL_TRUE;glGetBooleanv(GL_DEPTH_WRITEMASK,&mask);glDisable(GL_SCISSOR_TEST);
        const int strip=W*27/100,lefts[2]={0,W-strip};
        bool got=false;
        for(int f=0;f<3&&!got;++f){
            make(blurFormat&&!f?blurFormat:formats[f]);
            glBindTexture(GL_TEXTURE_2D,blurTex);
            while(glGetError()!=GL_NO_ERROR){}
            for(int x:lefts){
                if(samples>0){glBindFramebuffer(GL_DRAW_FRAMEBUFFER,blurFbo);glBlitFramebuffer(view[0]+x,view[1],view[0]+x+strip,view[1]+H,view[0]+x,view[1],view[0]+x+strip,view[1]+H,GL_COLOR_BUFFER_BIT,GL_NEAREST);glBindFramebuffer(GL_DRAW_FRAMEBUFFER,GLuint(target));}
                else glCopyTexSubImage2D(GL_TEXTURE_2D,0,x,0,view[0]+x,view[1],strip,H);
            }
            got=glGetError()==GL_NO_ERROR;
            if(!got)blurFormat=0;
        }
        if(!got){ // a driver that will not give the picture back: no blur rather than black sides
            SDL_Log("speed blur unavailable: samples %d red %d green %d alpha %d",samples,red,green,alpha);
            blurBroken=true;glBindTexture(GL_TEXTURE_2D,GLuint(oldTex));glActiveTexture(GLenum(oldActive));if(scissor)glEnable(GL_SCISSOR_TEST);return;}
        GLint src=0,dst=0,srcA=0,dstA=0;glGetIntegerv(GL_BLEND_SRC_RGB,&src);glGetIntegerv(GL_BLEND_DST_RGB,&dst);glGetIntegerv(GL_BLEND_SRC_ALPHA,&srcA);glGetIntegerv(GL_BLEND_DST_ALPHA,&dstA);
        glUseProgram(blurProgram);glBindVertexArray(blurVao);glDisable(GL_DEPTH_TEST);glDepthMask(GL_FALSE);glDisable(GL_CULL_FACE);glEnable(GL_BLEND);glBlendFunc(GL_SRC_ALPHA,GL_ONE_MINUS_SRC_ALPHA);
        glUniform1i(glGetUniformLocation(blurProgram,"picture"),0);glUniform1f(glGetUniformLocation(blurProgram,"amount"),calm);
        const GLint span=glGetUniformLocation(blurProgram,"span");
        glUniform2f(span,0.f,.23f);glDrawArrays(GL_TRIANGLES,0,6);glUniform2f(span,.77f,1.f);glDrawArrays(GL_TRIANGLES,0,6);
        glBlendFuncSeparate(GLenum(src),GLenum(dst),GLenum(srcA),GLenum(dstA));if(!blend)glDisable(GL_BLEND);if(depthOn)glEnable(GL_DEPTH_TEST);if(cull)glEnable(GL_CULL_FACE);if(scissor)glEnable(GL_SCISSOR_TEST);glDepthMask(mask);
        glBindTexture(GL_TEXTURE_2D,GLuint(oldTex));glActiveTexture(GLenum(oldActive));glUseProgram(GLuint(oldProgram));glBindVertexArray(GLuint(oldVao));
    }
    float roadCalm=0.f; // calm, unless a measurement switches it off
    void useShading(bool lite,int quality){
        roadCalm=std::getenv("NOCALM")?0.f:calm;
        fast=lite;shadowsOn=!lite||quality>=1;effects=fullSky=!lite||quality>=2;
        const GLuint wanted=lite?shadeFast:shadeFull;
        if(wanted!=shade){shade=wanted;locateShade();tireCenterU={-1,-1};}
        if(lite){
            if(!wearMap)makeWearMap();
            glActiveTexture(GL_TEXTURE7);glBindTexture(GL_TEXTURE_2D,wearMap);glActiveTexture(GL_TEXTURE0);
            glUseProgram(shade);slot(shade,"level",quality);slot(shade,"fxLevel",fx);slot(shade,"cine",cine);slot(shade,"softShadow",softShadow);slot(shade,"haze",LitModel::circles()?1:0);glUniform1f(glGetUniformLocation(shade,"seaTime"),seaTime);slot(shade,"wearTile",7);
            glUniform1f(glGetUniformLocation(shade,"calm"),roadCalm);
        }
    }
    void locateShade(){
        lightDusk=glGetUniformLocation(shade,"dusk");
        lightBulbs=glGetUniformLocation(shade,"bulbs");
        streetWet=glGetUniformLocation(shade,"pavementWet");
        shopGlowUniform=glGetUniformLocation(shade,"shopGlow");
        shopRivetsUniform=glGetUniformLocation(shade,"shopRivets");
        policeLensUniform=glGetUniformLocation(shade,"policeLens");
        yardPatchUniform=glGetUniformLocation(shade,"yardPatch");
        foundryPaintUniform=glGetUniformLocation(shade,"foundryPaint");
        planterSoilUniform=glGetUniformLocation(shade,"planterSoil");
        airStateU=glGetUniformLocation(shade,"airState");
        airAmbientU=glGetUniformLocation(shade,"airAmbient");
        airDirectU=glGetUniformLocation(shade,"airDirect");
        airScatterU=glGetUniformLocation(shade,"airScatter");
        streetMaterialsU=glGetUniformLocation(shade,"streetMaterials");
        wetGlowU=glGetUniformLocation(shade,"wetGlow");
        daylightU=glGetUniformLocation(shade,"daylight");
        facadesU=glGetUniformLocation(shade,"facades");
        greeneryU=glGetUniformLocation(shade,"greenery");
        peopleU=glGetUniformLocation(shade,"people");
        nightlifeU=glGetUniformLocation(shade,"nightlife");
        daydepthU=glGetUniformLocation(shade,"daydepth");
        windowsU=glGetUniformLocation(shade,"windows");
        roadsU=glGetUniformLocation(shade,"roads");
        surfaceU=glGetUniformLocation(shade,"surfaceFx");
        carBodyU=glGetUniformLocation(shade,"carBody");
        fleshU=glGetUniformLocation(shade,"flesh");
        footYU=glGetUniformLocation(shade,"footY");
        carGlossU=glGetUniformLocation(shade,"carGloss");
        carPadsU=glGetUniformLocation(shade,"carPads");
        carPadU=glGetUniformLocation(shade,"carPad[0]");
        carHeightU=glGetUniformLocation(shade,"carHeight[0]");
        carSlopeU=glGetUniformLocation(shade,"carSlope[0]");
        seaTimeU=glGetUniformLocation(shade,"seaTime");
        lampShapes=glGetUniformLocation(shade,"localLamp[0]");
        lampCount=glGetUniformLocation(shade,"localLampCount");
        headShape=glGetUniformLocation(shade,"headShape[0]");
        headCount=glGetUniformLocation(shade,"headlightCount");
        lampDirection=glGetUniformLocation(shade,"headDirection[0]");
        lensLevel=glGetUniformLocation(shade,"vehicleLenses");
        junctionAspect=glGetUniformLocation(shade,"junctionAspect");
    }
    explicit MarketLight(const std::string&path,const std::vector<rw::V3d>& fixtures):lamps(&fixtures){
        shade=shadeFull=program(meshVS,meshFS);{const std::string v=liteVS();shadeLite=program(v.c_str(),meshLiteFS);}{const std::string v=fastVS();shadeFast=program(v.c_str(),fastFS);}skyFast=program(skyVS,fastSkyFS);shadow=program(shadowVS,shadowFS);sky=program(skyVS,skyFS);glGenVertexArrays(1,&vao);
        lightDusk=glGetUniformLocation(shade,"dusk");lightBulbs=glGetUniformLocation(shade,"bulbs");skyDusk=glGetUniformLocation(sky,"dusk");skyRain=glGetUniformLocation(sky,"overcast");streetWet=glGetUniformLocation(shade,"pavementWet");
        shopGlowUniform=glGetUniformLocation(shade,"shopGlow");shopRivetsUniform=glGetUniformLocation(shade,"shopRivets");policeLensUniform=glGetUniformLocation(shade,"policeLens");yardPatchUniform=glGetUniformLocation(shade,"yardPatch");foundryPaintUniform=glGetUniformLocation(shade,"foundryPaint");planterSoilUniform=glGetUniformLocation(shade,"planterSoil");
        airStateU=glGetUniformLocation(shade,"airState");airAmbientU=glGetUniformLocation(shade,"airAmbient");airDirectU=glGetUniformLocation(shade,"airDirect");airScatterU=glGetUniformLocation(shade,"airScatter");airSkyU=glGetUniformLocation(sky,"airState");
        streetMaterialsU=glGetUniformLocation(shade,"streetMaterials");
        wetGlowU=glGetUniformLocation(shade,"wetGlow");
        daylightU=glGetUniformLocation(shade,"daylight");
        facadesU=glGetUniformLocation(shade,"facades");
        greeneryU=glGetUniformLocation(shade,"greenery");
        peopleU=glGetUniformLocation(shade,"people");nightlifeU=glGetUniformLocation(shade,"nightlife");daydepthU=glGetUniformLocation(shade,"daydepth");windowsU=glGetUniformLocation(shade,"windows");roadsU=glGetUniformLocation(shade,"roads");surfaceU=glGetUniformLocation(shade,"surfaceFx");carBodyU=glGetUniformLocation(shade,"carBody");fleshU=glGetUniformLocation(shade,"flesh");footYU=glGetUniformLocation(shade,"footY");
        carGlossU=glGetUniformLocation(shade,"carGloss");carPadsU=glGetUniformLocation(shade,"carPads");
        carPadU=glGetUniformLocation(shade,"carPad[0]");carHeightU=glGetUniformLocation(shade,"carHeight[0]");carSlopeU=glGetUniformLocation(shade,"carSlope[0]");seaTimeU=glGetUniformLocation(shade,"seaTime");
        glUseProgram(sky);slot(sky,"cloudTile",0);skyCloudLayer=glGetUniformLocation(sky,"cloudLayer");skyCloudPhase=glGetUniformLocation(sky,"cloudPhase");
        const auto tile=SkyClouds::texture();glGenTextures(1,&cloudTile);glBindTexture(GL_TEXTURE_2D,cloudTile);
        glTexImage2D(GL_TEXTURE_2D,0,GL_R8,SkyClouds::side,SkyClouds::side,0,GL_RED,GL_UNSIGNED_BYTE,tile.data());glGenerateMipmap(GL_TEXTURE_2D);
        glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_LINEAR_MIPMAP_LINEAR);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_LINEAR);
        glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_S,GL_REPEAT);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_T,GL_REPEAT);
        lampShapes=glGetUniformLocation(shade,"localLamp[0]");lampCount=glGetUniformLocation(shade,"localLampCount");
        headShape=glGetUniformLocation(shade,"headShape[0]");headCount=glGetUniformLocation(shade,"headlightCount");
        lampDirection=glGetUniformLocation(shade,"headDirection[0]");lensLevel=glGetUniformLocation(shade,"vehicleLenses");junctionAspect=glGetUniformLocation(shade,"junctionAspect");
        glGenFramebuffers(1,&fbo);glGenTextures(1,&depth);glBindTexture(GL_TEXTURE_2D,depth);
        glTexImage2D(GL_TEXTURE_2D,0,GL_DEPTH_COMPONENT24,shadow_side,shadow_side,0,GL_DEPTH_COMPONENT,GL_UNSIGNED_INT,nullptr);
        glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_NEAREST);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_NEAREST);
        glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_S,GL_CLAMP_TO_EDGE);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_T,GL_CLAMP_TO_EDGE);
        glBindFramebuffer(GL_FRAMEBUFFER,fbo);glFramebufferTexture2D(GL_FRAMEBUFFER,GL_DEPTH_ATTACHMENT,GL_TEXTURE_2D,depth,0);setDrawBuffer(GL_NONE);glReadBuffer(GL_NONE);
        if(glCheckFramebufferStatus(GL_FRAMEBUFFER)!=GL_FRAMEBUFFER_COMPLETE)throw std::runtime_error("Incomplete market shadow framebuffer");
        glBindFramebuffer(GL_FRAMEBUFFER,0);
        glGenTextures(1,&cube);glBindTexture(GL_TEXTURE_CUBE_MAP,cube);
        for(int i=0;i<6;i++)glTexImage2D(GL_TEXTURE_CUBE_MAP_POSITIVE_X+i,0,GL_RGBA8,probe_side,probe_side,0,GL_RGBA,GL_UNSIGNED_BYTE,nullptr);
        glTexParameteri(GL_TEXTURE_CUBE_MAP,GL_TEXTURE_MIN_FILTER,GL_LINEAR_MIPMAP_LINEAR);glTexParameteri(GL_TEXTURE_CUBE_MAP,GL_TEXTURE_MAG_FILTER,GL_LINEAR);
        glTexParameteri(GL_TEXTURE_CUBE_MAP,GL_TEXTURE_WRAP_S,GL_CLAMP_TO_EDGE);glTexParameteri(GL_TEXTURE_CUBE_MAP,GL_TEXTURE_WRAP_T,GL_CLAMP_TO_EDGE);glTexParameteri(GL_TEXTURE_CUBE_MAP,GL_TEXTURE_WRAP_R,GL_CLAMP_TO_EDGE);
        if(!usingGles())glEnable(GL_TEXTURE_CUBE_MAP_SEAMLESS);
        glGenFramebuffers(1,&probeFbo);glGenRenderbuffers(1,&probeDepth);glBindRenderbuffer(GL_RENDERBUFFER,probeDepth);glRenderbufferStorage(GL_RENDERBUFFER,GL_DEPTH_COMPONENT24,probe_side,probe_side);
        glBindFramebuffer(GL_FRAMEBUFFER,probeFbo);glFramebufferRenderbuffer(GL_FRAMEBUFFER,GL_DEPTH_ATTACHMENT,GL_RENDERBUFFER,probeDepth);glBindFramebuffer(GL_FRAMEBUFFER,0);
        placeSunShadow({15.f,0,-40.f},false);
        images.push_back(0);
        for(int i=1;i<=90;i++){
            const auto filename=path+"/tex_"+std::to_string(i)+".png";if(!std::ifstream(filename))break;
            rw::Image *im=rw::readPNG(filename.c_str());if(im==nullptr)throw std::runtime_error("Cannot decode "+filename);
            im->convertTo32();GLuint tex=0;glGenTextures(1,&tex);glBindTexture(GL_TEXTURE_2D,tex);
            glPixelStorei(GL_UNPACK_ALIGNMENT,1);glPixelStorei(GL_UNPACK_ROW_LENGTH,im->stride/4);
            glTexImage2D(GL_TEXTURE_2D,0,GL_RGBA8,im->width,im->height,0,GL_RGBA,GL_UNSIGNED_BYTE,im->pixels);
            glPixelStorei(GL_UNPACK_ROW_LENGTH,0);glGenerateMipmap(GL_TEXTURE_2D);
            glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_LINEAR_MIPMAP_LINEAR);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_LINEAR);
            glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_S,GL_REPEAT);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_T,GL_REPEAT);
            images.push_back(tex);im->destroy();
        }
    }
    ~MarketLight(){glDeleteTextures(1,&cloudTile);glDeleteFramebuffers(1,&probeFbo);glDeleteRenderbuffers(1,&probeDepth);glDeleteTextures(1,&cube);glDeleteFramebuffers(1,&fbo);glDeleteTextures(1,&depth);for(auto t:images)if(t)glDeleteTextures(1,&t);glDeleteVertexArrays(1,&vao);glDeleteProgram(shadeFull);glDeleteProgram(shadeLite);glDeleteProgram(shadeFast);glDeleteProgram(skyFast);glDeleteProgram(shadow);glDeleteProgram(sky);if(beacon)glDeleteProgram(beacon);if(rain)glDeleteProgram(rain);if(exhaust)glDeleteProgram(exhaust);if(skids){glDeleteProgram(skids);glDeleteBuffers(1,&skidVbo);glDeleteVertexArrays(1,&skidVao);}if(chimney)glDeleteProgram(chimney);if(palms){glDeleteProgram(palms);glDeleteBuffers(1,&palmVbo);glDeleteVertexArrays(1,&palmVao);}if(gulls){glDeleteProgram(gulls);glDeleteBuffers(2,birdVbo.data());glDeleteVertexArrays(2,birdVao.data());}}
    void fixtures(const std::vector<V3d>& f){lamps=&f;}
    void hiddenLamps(uint64_t mask){if(mask!=hiddenLampMask)probeReady=false;hiddenLampMask=mask;}
    bool hasLamp(rw::V3d p)const{for(int i=0;i<lastStreetLights;i++)if(rw::length(rw::sub(p,lastLamps[i]))<.002f)return true;return false;}
    size_t textureCount()const{return images.size()-1;}
    void evening(float factor,bool enabled=true,bool cars=true){
        dusk=std::clamp(factor,0.f,1.f);
        const float x=std::clamp((dusk-.42f)/.43f,0.f,1.f);
        bulbs=enabled?x*x*(3.f-2.f*x):0.f;
        headlights=cars?headlightFade(dusk):0.f;headSourceCount=0;
    }
    void setCityAir(bool enable,rw::V3d eye,rw::V3d forward){
        cityAir=enable;
        if(!enable){sun=rw::normalize(rw::V3d{-.40f,.78f,.46f});placeSunShadow({15.f,0,-40.f},false);airState[0]=0.f;return;}
        updateCityAir();
        // The old map was anchored at South Loading even while driving across town.
        // Recenter the same map in light-space texel increments; no extra shadow pass.
        // The sun moves in small steps so stored city shadows survive between them.
        const float sunDusk=caching?std::round(dusk*64.f)/64.f:dusk;
        const float sunlight=std::clamp(sunDusk*1.30f,0.f,1.f);
        sun=rw::normalize(rw::V3d{-.40f-.27f*sunlight,.78f-.32f*sunlight,.46f+.08f*sunlight});
        if(daydepth){
            // A lower afternoon sun throws building and pole shadows across the streets; dusk is unchanged.
            const float k=1.f-std::clamp((sunDusk-.40f)/.30f,0.f,1.f);
            sun=rw::normalize(rw::add(rw::scale(sun,1.f-k),rw::scale(rw::normalize(rw::V3d{-.66f,.50f-.05f*sunlight,.40f}),k)));
        }
        placeSunShadow({eye.x+8.f*forward.x,0.f,eye.z+8.f*forward.z},true);
    }
    void setStreetMaterials(bool enable){streetMaterials=enable;}
    void setYardPatch(bool enable){yardPatch=enable;}
    void setFoundryPaint(bool enable){foundryPaint=enable;}
    void setPlanterSoil(bool enable){planterSoil=enable;}
    void setShopRivets(bool enable){shopRivets=enable;}
    void setShopGlow(bool enable){shopGlow=enable?ShopSigns::glow(dusk):std::array<float,3>{};}
    bool headlightActive()const{return headlights>.001f;}
    void headlightSource(const HeadlightPair&p){
        if(headSourceCount>=int(headSources.size()))throw std::runtime_error("Headlight source list exceeds active vehicle count");
        headSources[headSourceCount++]=p;
    }
    void lenses(bool on,float tail=0.f,float brake=0.f,float signal=0.f,bool reverse=false){
        // Signal is -1/0/1/2. Offset by four to carry the independent reverse state.
        sendLenses({on?headlights:0.f,tail,brake,signal+(reverse?4.f:0.f)});
    }
    void cruiserLenses(std::array<float,2> beat){glUniform2fv(policeLensUniform,1,beat.data());}
    void alarmLenses(){sendLenses({1.f,0.f,0.f,2.f});}
    void sendLenses(const std::array<float,4>& value){
        if(value!=lensSent){glUniform4fv(lensLevel,1,value.data());lensSent=value;}
    }
    std::array<int,3> lightStats()const{return {headSourceCount,lastHeadlights,lastStreetLights};}
    void selectLamps(rw::V3d eye,bool live){
        glUniform1f(lightBulbs,live?bulbs:0.f);lenses(false);
        if(!live){glUniform1i(lampCount,0);glUniform1i(headCount,0);return;}
        lastStreetLights=lastHeadlights=0;
        std::array<float,lampLimit*4> packed{};
        std::array<float,headlightLimit*4> cone{},aim{};
        if(headlightActive()&&headSourceCount){
            struct Pick{float rank=0,distance=0;int index=0;};
            std::array<Pick,std::tuple_size<decltype(headSources)>::value> picks{};
            for(int i=0;i<headSourceCount;i++){
                const auto diff=rw::sub(headSources[i].nose,eye);
                const float d=std::sqrt(diff.x*diff.x+diff.z*diff.z);
                picks[i]={d-(headSources[i].player?20.f:0.f),d,i};
            }
            std::sort(picks.begin(),picks.begin()+headSourceCount,[](const Pick&a,const Pick&b){return a.rank<b.rank;});
            const float boundary=headSourceCount>headlightLimit?picks[headlightLimit].rank:41.f;
            for(int i=0;i<std::min(headSourceCount,headlightLimit);i++){
                const auto& pick=picks[i];const auto& q=headSources[pick.index];
                const float edge=std::clamp(std::min(36.f-pick.distance,boundary-pick.rank)/8.f,0.f,1.f);
                const float power=headlights*edge*edge*(3.f-2.f*edge);
                if(power<=.005f||std::max(q.leftRange,q.rightRange)<.25f)continue;
                const int j=(lastHeadlights++)*4;
                cone[j]=q.nose.x;cone[j+1]=q.nose.y;cone[j+2]=q.nose.z;cone[j+3]=power;
                aim[j]=q.forward.x;aim[j+1]=q.forward.z;aim[j+2]=q.leftRange;aim[j+3]=q.rightRange;
            }
        }
        if(bulbs>.001f){
            const int available=lampLimit-lastHeadlights;
            std::array<float,lampLimit+1> ranks; ranks.fill(58.f*58.f);
            std::array<rw::V3d,lampLimit+1> selected{};
            for(auto p:*lamps){
                const auto diff=rw::sub(p,eye);const float d=diff.x*diff.x+diff.z*diff.z;
                for(int i=0;i<=lampLimit;i++)if(d<ranks[i]){
                    for(int j=lampLimit;j>i;j--){ranks[j]=ranks[j-1];selected[j]=selected[j-1];}
                    ranks[i]=d;selected[i]=p;break;
                }
            }
            const float cutoff=std::sqrt(ranks[lampLimit]);
            for(int i=0;i<available&&ranks[i]<58.f*58.f;i++){
                const auto p=selected[i];const float scale=std::clamp((cutoff-std::sqrt(ranks[i]))/14.f,0.f,1.f);
                lastLamps[lastStreetLights]=p;const int j=(lastStreetLights++)*4;
                packed[j]=p.x;packed[j+1]=p.y;packed[j+2]=p.z;packed[j+3]=scale*scale*(3.f-2.f*scale);
            }
        }
        glUniform1i(lampCount,lastStreetLights);if(lastStreetLights)glUniform4fv(lampShapes,lastStreetLights,packed.data());
        glUniform1i(headCount,lastHeadlights);
        if(lastHeadlights){glUniform4fv(headShape,lastHeadlights,cone.data());glUniform4fv(lampDirection,lastHeadlights,aim.data());}
    }
    bool caching=!std::getenv("GAME_NOCACHE"),blitChecked=false;
    GLuint staticDepth=0,staticFbo=0;int staticSide=0;M staticMatrix{};uint64_t staticKey=0,staticMask=0;bool staticValid=false,staticCopied=false;
    // Returns true when the city's shadows must be drawn again into the cache.
    bool beginStaticShadow(uint64_t key){
        staticCopied=caching;
        if(!staticCopied)return false;
        if(staticValid&&staticSide==shadow_side&&staticMatrix==lightMatrix&&staticKey==key&&staticMask==uint64_t(hiddenLampMask))return false;
        if(!staticFbo){glGenFramebuffers(1,&staticFbo);glGenTextures(1,&staticDepth);}
        if(staticSide!=shadow_side){
            glActiveTexture(GL_TEXTURE0);glBindTexture(GL_TEXTURE_2D,staticDepth);
            glTexImage2D(GL_TEXTURE_2D,0,GL_DEPTH_COMPONENT24,shadow_side,shadow_side,0,GL_DEPTH_COMPONENT,GL_UNSIGNED_INT,nullptr);
            glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_NEAREST);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_NEAREST);
            glBindFramebuffer(GL_FRAMEBUFFER,staticFbo);glFramebufferTexture2D(GL_FRAMEBUFFER,GL_DEPTH_ATTACHMENT,GL_TEXTURE_2D,staticDepth,0);setDrawBuffer(GL_NONE);glReadBuffer(GL_NONE);
        }
        staticSide=shadow_side;staticMatrix=lightMatrix;staticKey=key;staticMask=uint64_t(hiddenLampMask);staticValid=true;
        beginShadowInto(staticFbo,true);
        return true;
    }
    void beginShadow(){
        if(!staticCopied){beginShadowInto(fbo,true);return;}
        beginShadowInto(fbo,false);
        glBindFramebuffer(GL_READ_FRAMEBUFFER,staticFbo);
        if(!blitChecked)while(glGetError()!=GL_NO_ERROR){}
        glBlitFramebuffer(0,0,shadow_side,shadow_side,0,0,shadow_side,shadow_side,GL_DEPTH_BUFFER_BIT,GL_NEAREST);
        glBindFramebuffer(GL_READ_FRAMEBUFFER,fbo);
        // A driver that refuses the copy goes back to drawing every shadow each frame.
        if(!blitChecked){blitChecked=true;if(glGetError()!=GL_NO_ERROR){caching=false;diag::note("shadow copy unsupported");}}
    }
    void beginShadowInto(GLuint target,bool clear){glBindFramebuffer(GL_FRAMEBUFFER,target);glViewport(0,0,shadow_side,shadow_side);glEnable(GL_DEPTH_TEST);glDepthMask(GL_TRUE);glColorMask(GL_FALSE,GL_FALSE,GL_FALSE,GL_FALSE);glDisable(GL_BLEND);glDisable(GL_CULL_FACE);glDisable(GL_SCISSOR_TEST);if(clear)glClear(GL_DEPTH_BUFFER_BIT);glUseProgram(shadow);mat(shadow,"light",lightMatrix);}
    void endShadow(){glBindFramebuffer(GL_FRAMEBUFFER,0);glColorMask(GL_TRUE,GL_TRUE,GL_TRUE,GL_TRUE);}
    void skyFrame(rw::V3d ahead,rw::V3d right,rw::V3d up,int width,int height,float fx,float fy,bool live,SkyClouds::Layer layer=SkyClouds::Layer::legacy,double seconds=0.){
        glViewport(0,0,width,height);glDisable(GL_DEPTH_TEST);glDepthMask(GL_FALSE);glDisable(GL_BLEND);glDisable(GL_CULL_FACE);glUseProgram(sky);
        glUniform1f(skyDusk,live?dusk:0.f);glUniform1f(skyRain,live?weather.drops:0.f);
        glUniform1f(glGetUniformLocation(sky,"skyGlow"),live&&wetGlow?1.f:0.f);
        glUniform1i(glGetUniformLocation(sky,"farSky"),live&&horizon?1:0);glUniform1i(glGetUniformLocation(sky,"seaView"),seaView);
        if(live)glUniform4fv(airSkyU,1,airState.data());else glUniform4f(airSkyU,0,0,0,0);
        glUniform1i(skyCloudLayer,int(layer));
        if(layer==SkyClouds::Layer::clouds){
            const auto phase=SkyClouds::phase(seconds);glUniform2f(skyCloudPhase,phase[0],phase[1]);
            glActiveTexture(GL_TEXTURE0);glBindTexture(GL_TEXTURE_2D,cloudTile);
        }
        vec(sky,"front",ahead);vec(sky,"right",right);vec(sky,"up",up);vec(sky,"sun",sun);glUniform2f(glGetUniformLocation(sky,"ext"),fx,fy);
        glBindVertexArray(vao);if(skyLast){glDepthFunc(GL_LEQUAL);glEnable(GL_DEPTH_TEST);}glDrawArrays(GL_TRIANGLES,0,3);glDepthMask(GL_TRUE);glEnable(GL_DEPTH_TEST);glDepthFunc(GL_LEQUAL);if(!skyLast)glClear(GL_DEPTH_BUFFER_BIT);
    }
    // The sky is painted after the solid world, only on the pixels nothing covered.
    bool skyLast=false,skyPending=false;int skyW=0,skyH=0;SkyClouds::Layer skyLayerNow=SkyClouds::Layer::legacy;double skySeconds=0.;rw::Camera*skyCamera=nullptr;
    void paintSky(rw::Camera*camera,int width,int height,SkyClouds::Layer layer,double seconds){
        skyCamera=camera;skyW=width;skyH=height;skyLayerNow=layer;skySeconds=seconds;skyPending=true;
        glViewport(0,0,width,height);glDisable(GL_SCISSOR_TEST);glColorMask(GL_TRUE,GL_TRUE,GL_TRUE,GL_TRUE);glDepthMask(GL_TRUE);glEnable(GL_DEPTH_TEST);glDepthFunc(GL_LEQUAL);glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
    }
    void finishSky(){
        if(!skyPending)return;
        skyPending=false;skyLast=true;
        const auto&m=skyCamera->getFrame()->matrix;
        if(fast){
            glViewport(0,0,skyW,skyH);glDisable(GL_BLEND);glDisable(GL_CULL_FACE);glEnable(GL_DEPTH_TEST);glDepthFunc(GL_LEQUAL);glDepthMask(GL_FALSE);glUseProgram(skyFast);
            vec(skyFast,"front",m.at);vec(skyFast,"right",rw::scale(m.right,-1));vec(skyFast,"up",m.up);vec(skyFast,"sun",sun);
            glUniform2f(glGetUniformLocation(skyFast,"ext"),.544f*(1.f+.22f*rush)*skyW/skyH,.544f*(1.f+.22f*rush));
            glActiveTexture(GL_TEXTURE0);glBindTexture(GL_TEXTURE_2D,cloudTile);slot(skyFast,"cloudTile",0);
            slot(skyFast,"cine",cine);glUniform1f(glGetUniformLocation(skyFast,"clouds"),fullSky?1.f:0.f);glUniform1f(glGetUniformLocation(skyFast,"overcast"),weather.drops);
            const auto phase=SkyClouds::phase(skySeconds);glUniform2f(glGetUniformLocation(skyFast,"drift"),phase[0],phase[1]);glUniform1f(glGetUniformLocation(skyFast,"dusk"),dusk);
            glBindVertexArray(vao);glDrawArrays(GL_TRIANGLES,0,3);glDepthMask(GL_TRUE);
        }else skyFrame(m.at,rw::scale(m.right,-1),m.up,skyW,skyH,.544f*skyW/skyH,.544f,true,skyLayerNow,skySeconds);
        skyLast=false;glBindVertexArray(0);glUseProgram(shade);
    }
    void streetUniforms(const M&v,const M&p,rw::V3d eye,rw::V3d car,rw::V3d person,bool onFoot,bool sampleProbe){
        sceneViewProj=mul(p,v);eyeAt=eye;
        glUseProgram(shade);slot(shade,"plainLight",perf::mode==perf::PlainLight?1:0);
        glUseProgram(shade);slot(shade,"glassMode",0);slot(shade,"showWalkerContact[0]",0);slot(shade,"showWalkerContact[1]",0);slot(shade,"showWalkerContact[2]",0);slot(shade,"showWalkerContact[3]",0);slot(shade,"showWalkerContact[4]",0);slot(shade,"showWalkerContact[5]",0);slot(shade,"showWalkerContact[6]",0);slot(shade,"showWalkerContact[7]",0);slot(shade,"showWalkerContact[8]",0);mat(shade,"view",v);mat(shade,"projection",p);mat(shade,"light",lightMatrix);
        glUniform1i(yardPatchUniform,sampleProbe&&yardPatch);glUniform1i(foundryPaintUniform,sampleProbe&&foundryPaint);glUniform1i(planterSoilUniform,sampleProbe&&planterSoil);glUniform1i(shopRivetsUniform,sampleProbe&&shopRivets);glUniform1f(lightDusk,sampleProbe?dusk:0.f);glUniform1f(streetWet,sampleProbe?weather.wet:0.f);selectLamps(eye,sampleProbe);
        if(sampleProbe)glUniform3fv(shopGlowUniform,1,shopGlow.data());else glUniform3f(shopGlowUniform,0.f,0.f,0.f);
        glUniform1i(streetMaterialsU,sampleProbe&&streetMaterials);
        glUniform1i(wetGlowU,sampleProbe&&wetGlow);
        glUniform1i(daylightU,sampleProbe&&daylight);
        glUniform1i(facadesU,sampleProbe&&facades);
        glUniform1i(greeneryU,sampleProbe&&greenery);
        glUniform1i(nightlifeU,sampleProbe&&nightlife);
        glUniform1i(daydepthU,sampleProbe&&daydepth);
        glUniform1i(windowsU,sampleProbe&&windows);
        glUniform1i(roadsU,sampleProbe&&roads);
        glUniform1i(surfaceU,sampleProbe&&surfaces);
        glUniform1i(peopleU,sampleProbe&&people);glUniform1i(fleshU,0);
        glUniform1f(seaTimeU,seaTime);glUniform1i(carGlossU,sampleProbe&&carGloss);glUniform1i(carPadsU,sampleProbe&&carGloss?padCount:0);
        if(sampleProbe&&carGloss&&padCount){glUniform4fv(carPadU,padCount,pads.data());glUniform1fv(carHeightU,padCount,padHeights.data());glUniform1fv(carSlopeU,padCount,padSlopes.data());}
        if(sampleProbe&&cityAir){glUniform4fv(airStateU,1,airState.data());glUniform3fv(airAmbientU,1,airAmbient.data());glUniform3fv(airDirectU,1,airDirect.data());glUniform3fv(airScatterU,1,airScatter.data());}
        else glUniform4f(airStateU,0,0,0,0);
        vec(shade,"eye",eye);vec(shade,"sun",sun);vec(shade,"vehicle",car);vec(shade,"person",person);slot(shade,"walking",onFoot);
        glActiveTexture(GL_TEXTURE2);glBindTexture(GL_TEXTURE_CUBE_MAP,sampleProbe?cube:0);slot(shade,"marketProbe",2);slot(shade,"useProbe",sampleProbe);
        glActiveTexture(GL_TEXTURE1);glBindTexture(GL_TEXTURE_2D,depth);slot(shade,"shadowMap",1);slot(shade,"albedo",0);glActiveTexture(GL_TEXTURE0);
    }
    void setQuality(int shadowSide,int probeSide){
        if(shadowSide==shadow_side&&probeSide==probe_side)return;
        shadow_side=shadowSide;probe_side=probeSide;
        glActiveTexture(GL_TEXTURE0);glBindTexture(GL_TEXTURE_2D,depth);
        glTexImage2D(GL_TEXTURE_2D,0,GL_DEPTH_COMPONENT24,shadow_side,shadow_side,0,GL_DEPTH_COMPONENT,GL_UNSIGNED_INT,nullptr);
        glBindTexture(GL_TEXTURE_CUBE_MAP,cube);
        for(int i=0;i<6;i++)glTexImage2D(GL_TEXTURE_CUBE_MAP_POSITIVE_X+i,0,GL_RGBA8,probe_side,probe_side,0,GL_RGBA,GL_UNSIGNED_BYTE,nullptr);
        glBindRenderbuffer(GL_RENDERBUFFER,probeDepth);glRenderbufferStorage(GL_RENDERBUFFER,GL_DEPTH_COMPONENT24,probe_side,probe_side);
        probeReady=false;
    }
    void refreshProbe(const std::vector<const LitModel*>& maps,rw::V3d car){
        if(probeReady&&probeSource==&maps&&rw::length(rw::sub(car,probePos))<5.f)return;
        probeSource=&maps;
        probePos=car;occlude=false;
        const rw::V3d e=rw::add(car,rw::V3d{0,1.35f,0});
        const std::array<rw::V3d,6> fronts={{{1,0,0},{-1,0,0},{0,1,0},{0,-1,0},{0,0,1},{0,0,-1}}};
        const std::array<rw::V3d,6> ups={{{0,-1,0},{0,-1,0},{0,0,1},{0,0,-1},{0,-1,0},{0,-1,0}}};
        const M p={1,0,0,0, 0,1,0,0, 0,0,-1.005f,-1, 0,0,-.21f,0};
        glBindFramebuffer(GL_FRAMEBUFFER,probeFbo);setDrawBuffer(GL_COLOR_ATTACHMENT0);
        for(int side=0;side<6;side++){
            glFramebufferTexture2D(GL_FRAMEBUFFER,GL_COLOR_ATTACHMENT0,GL_TEXTURE_CUBE_MAP_POSITIVE_X+side,cube,0);
            if(glCheckFramebufferStatus(GL_FRAMEBUFFER)!=GL_FRAMEBUFFER_COMPLETE)throw std::runtime_error("Incomplete street reflection framebuffer");
            const auto f=fronts[side],r=rw::cross(f,ups[side]),u=rw::cross(r,f);
            M v={r.x,u.x,-f.x,0,r.y,u.y,-f.y,0,r.z,u.z,-f.z,0,-rw::dot(r,e),-rw::dot(u,e),rw::dot(f,e),1};
            skyFrame(f,r,u,probe_side,probe_side,1,1,false);
            streetUniforms(v,p,e,car,rw::V3d{},false,false);for(auto* map:maps)draw(*map,nullptr,false);
        }
        glBindFramebuffer(GL_FRAMEBUFFER,0);glBindTexture(GL_TEXTURE_CUBE_MAP,cube);glGenerateMipmap(GL_TEXTURE_CUBE_MAP);probeReady=true;
    }
    void beginStreet(rw::Camera*cam,rw::V3d car,rw::V3d person,bool onFoot){
        M v,p;std::memcpy(v.data(),&cam->devView,sizeof(v));std::memcpy(p.data(),&cam->devProj,sizeof(p));
        streetUniforms(v,p,cam->getFrame()->matrix.pos,car,person,onFoot,fast||probeReady);
        {const auto at=cam->getFrame()->matrix.at;const float l=std::sqrt(at.x*at.x+at.z*at.z);aheadAt=l>.2f?rw::V3d{at.x/l,0,at.z/l}:rw::V3d{0,0,0};}
        pickOccluders();
    }
    static constexpr size_t walkerContactLimit=9;
    void walkerContact(size_t i,rw::V3d point){static const char* flags[]={"showWalkerContact[0]","showWalkerContact[1]","showWalkerContact[2]","showWalkerContact[3]","showWalkerContact[4]","showWalkerContact[5]","showWalkerContact[6]","showWalkerContact[7]","showWalkerContact[8]"};static const char* spots[]={"walkerSpot[0]","walkerSpot[1]","walkerSpot[2]","walkerSpot[3]","walkerSpot[4]","walkerSpot[5]","walkerSpot[6]","walkerSpot[7]","walkerSpot[8]"};slot(shade,flags[i],1);vec(shade,spots[i],point);}
    rw::V3d eyeAt{},aheadAt{};M sceneViewProj{},cullModel{};
    std::vector<Occluder> occluders,nearOccluders;bool occlude=false;
    void loadOccluders(const std::string& file){
        occluders.clear();std::ifstream in(file);Occluder o{};
        while(in>>o.lo[0]>>o.lo[1]>>o.lo[2]>>o.hi[0]>>o.hi[1]>>o.hi[2])occluders.push_back(o);
    }
    // The few buildings that fill the most of the view from here.
    void pickOccluders(){
        nearOccluders.clear();occlude=false;
        static const bool off=std::getenv("NOOCC")!=nullptr;if(off||occluders.empty())return;
        const float e[3]={eyeAt.x,eyeAt.y,eyeAt.z};std::vector<std::pair<float,const Occluder*>> ranked;
        for(const auto&o:occluders){
            const float dx=std::max({o.lo[0]-e[0],e[0]-o.hi[0],0.f}),dz=std::max({o.lo[2]-e[2],e[2]-o.hi[2],0.f}),d2=dx*dx+dz*dz;
            if(d2>70.f*70.f||(d2<.25f&&e[1]<o.hi[1]+.5f))continue;
            const float cx=.5f*(o.lo[0]+o.hi[0])-e[0],cz=.5f*(o.lo[2]+o.hi[2])-e[2];
            if(cx*aheadAt.x+cz*aheadAt.z<-12.f)continue;
            ranked.push_back({((o.hi[0]-o.lo[0])+(o.hi[2]-o.lo[2]))*(o.hi[1]-o.lo[1])/(d2+4.f),&o});
        }
        const size_t n=std::min<size_t>(ranked.size(),32);
        std::partial_sort(ranked.begin(),ranked.begin()+long(n),ranked.end(),[](const auto&a,const auto&b){return a.first>b.first;});
        for(size_t i=0;i<n;++i)nearOccluders.push_back(*ranked[i].second);
        occlude=n>0;
    }
    // Every corner of the stretch's box must be cut off by the same solid box; that covers all that is inside.
    bool hidden(const CullSeg&g,const M&world)const{
        constexpr float pad=.25f;const float e[3]={eyeAt.x,eyeAt.y,eyeAt.z};float c[8][3];
        for(int i=0;i<8;++i){const float x=(i&1)?g.hi[0]+pad:g.lo[0]-pad,y=(i&2)?g.hi[1]+pad:g.lo[1]-pad,z=(i&4)?g.hi[2]+pad:g.lo[2]-pad;
            for(int k=0;k<3;++k)c[i][k]=world[k]*x+world[4+k]*y+world[8+k]*z+world[12+k]-e[k];}
        for(const auto&o:nearOccluders){
            int i=0;
            for(;i<8;++i){
                float t0=0.f,t1=1.f;
                for(int k=0;k<3&&t0<=t1;++k){
                    const float d=c[i][k],lo=o.lo[k]-e[k],hi=o.hi[k]-e[k];
                    if(std::abs(d)<1e-6f){if(lo>0.f||hi<0.f)t0=2.f;continue;}
                    float a=lo/d,b=hi/d;if(a>b)std::swap(a,b);t0=std::max(t0,a);t1=std::min(t1,b);
                }
                if(t0>t1)break;
            }
            if(i==8)return true;
        }
        return false;
    }
    // His three circles: each touches the eye and reaches forward, so detail ends sooner toward the sides
    // than straight ahead. Within bubble_ metres everything stays, whichever way he turns.
    static constexpr float bubble_=30.f;bool culling=!std::getenv("GAME_NOCULL");
    static M mul(const M&a,const M&b){M r{};for(int c=0;c<4;++c)for(int row=0;row<4;++row)for(int k=0;k<4;++k)r[c*4+row]+=a[k*4+row]*b[c*4+k];return r;}
    // Draws only the stretches of the batch whose bounds can reach the current pass.
    // Nothing that could touch a pixel is skipped, so the picture is unchanged.
    void submit(const LitBatch&b,GLuint prog,bool isShadow){
        // Eyebrow cards: painted into the skin textures instead, since these need alpha the renderer does not blend.
        for(const uint32_t brow:{11u,17u,23u,29u,39u,49u,57u,65u})if(b.texture==brow)return;
        std::vector<std::pair<GLint,GLint>>&runs=visibleRuns;runs.clear();runNear.clear();
        if(!culling||b.segs.empty())runs.push_back({0,b.count});
        else{
            const M m=mul(isShadow?lightMatrix:sceneViewProj,cullModel);
            float planes[6][4];
            for(int i=0;i<6;++i){const int axis=i/2;const float sign=(i&1)?-1.f:1.f;for(int k=0;k<4;++k)planes[i][k]=m[k*4+3]+sign*m[k*4+axis];}
            constexpr float pad=.75f;
            for(const auto&g:b.segs){
                if(g.first>=b.count)break;
                bool visible=true;
                if(b.reach>0.f){const float e[3]={eyeAt.x,eyeAt.y,eyeAt.z};float d2=0.f;
                    for(int k=0;k<3;++k){const float d=std::max({g.lo[k]-e[k],e[k]-g.hi[k],0.f});d2+=d*d;}
                    // How squarely ahead the stretch lies, taken at its most forward corner.
                    float ahead=1.f;
                    if(LitModel::circles()&&(aheadAt.x!=0.f||aheadAt.z!=0.f)){const float x=(aheadAt.x>0?g.hi[0]:g.lo[0])-e[0],z=(aheadAt.z>0?g.hi[2]:g.lo[2])-e[2],cx=.5f*(g.lo[0]+g.hi[0])-e[0],cz=.5f*(g.lo[2]+g.hi[2])-e[2];
                        const float len=std::sqrt(cx*cx+cz*cz);ahead=len>1.f?clamp((x*aheadAt.x+z*aheadAt.z)/std::max(len,1.f),0.f,1.f):1.f;}
                    const float limit=std::max(bubble_,b.reach*ahead)*(1.f-.35f*roadCalm);
                    if(d2>limit*limit)continue;}
                for(const auto&pl:planes){
                    float d=pl[3];for(int k=0;k<3;++k)d+=pl[k]*(pl[k]>0?g.hi[k]+pad:g.lo[k]-pad);
                    if(d<0){visible=false;break;}
                }
                if(!visible)continue;
                if(occlude&&!isShadow&&hidden(g,cullModel))continue;
                const GLint end=std::min<GLint>(g.end,b.count);
                if(!runs.empty()&&g.first-runs.back().second<=600)runs.back().second=end;else runs.push_back({g.first,end});
                if(sortRuns){float n2=0.f;const float at_[3]={eyeAt.x,eyeAt.y,eyeAt.z};for(int k=0;k<3;++k){const float d=std::max({g.lo[k]-at_[k],at_[k]-g.hi[k],0.f});n2+=d*d;}
                    if(runNear.size()<runs.size())runNear.push_back(n2);else runNear.back()=std::min(runNear.back(),n2);}
            }
        }
        if(runs.empty())return;
        if(isShadow&&b.proxyCount&&b.lampRuns.empty()){
            glBindVertexArray(b.proxyVao);glDrawArrays(GL_TRIANGLES,0,b.proxyCount);++perf::calls[1];perf::verts[1]+=b.proxyCount;perf::area[perf::cat]+=b.proxyCount;return;
        }
        if(!isShadow){GLuint tex=b.texture<images.size()?images[b.texture]:0;glBindTexture(GL_TEXTURE_2D,tex);slot(prog,"useTex",tex?1:0);}
        glBindVertexArray(b.vao);
        // Nearest stretches first, so what stands hidden behind them is never shaded.
        if(sortRuns&&runs.size()>1&&runNear.size()==runs.size()){
            runOrder.clear();for(size_t i=0;i<runs.size();++i)runOrder.push_back({runNear[i],runs[i]});
            std::stable_sort(runOrder.begin(),runOrder.end(),[](const auto&a_,const auto&b_){return a_.first<b_.first;});
            for(size_t i=0;i<runs.size();++i)runs[i]=runOrder[i].second;}
        const auto emit=[&](GLint first,GLint end){
            for(const auto&run:runs){const GLint x=std::max(first,run.first),y=std::min(end,run.second);
                if(x<y){glDrawArrays(GL_TRIANGLES,x,y-x);++perf::calls[isShadow];perf::verts[isShadow]+=y-x;perf::area[perf::cat]+=y-x;}}
        };
        // Skip exactly the damaged faces, preserving draw order of the intact batch.
        GLint first=0;
        if(b.lampMask&hiddenLampMask)for(const auto& run:b.lampRuns)if(hiddenLampMask&StreetLamps::bit(run.index)){
            emit(first,run.first);first=run.end;
        }
        emit(first,b.count);
    }
    std::vector<std::pair<GLint,GLint>> visibleRuns;std::vector<float> runNear;std::vector<std::pair<float,std::pair<GLint,GLint>>> runOrder;
    bool sortRuns=false; // only for the solid, unmoved world
    bool useFar=false;
    void draw(const LitModel&m,const rw::Matrix*t,bool isShadow,bool legacyGlass=false,rw::V3d paintTint={1,1,1},const LitBatch* overrideBody=nullptr){
        const GLuint p=isShadow?shadow:shade;cullModel=model(t);mat(p,"model",cullModel);
        if(!isShadow)vec(p,"paintTint",paintTint);
        if(!isShadow)glUniform1i(carBodyU,carFx&&m.carShell);
        static const bool sorting=!std::getenv("NOSORT");sortRuns=sorting&&!isShadow&&!t;
        if(overrideBody)submit(*overrideBody,p,isShadow);else for(auto&b:m.batches)submit(useFar&&b.far?*b.far:b,p,isShadow);sortRuns=false;
        if(legacyGlass)for(auto&b:m.panes)submit(b,p,isShadow);
        if(!isShadow&&m.carShell)glUniform1i(carBodyU,0);
        glBindVertexArray(0);
    }
    // Pose uniforms for one standing woman; on=0 puts the program back to rigid meshes.
    void poseWoman(const std::array<float,12>& v,float walk){
        const GLuint p=shade;
        glUniform1f(glGetUniformLocation(p,"womanWalk"),walk);
        glUniform4fv(glGetUniformLocation(p,"womanA"),1,v.data());
        glUniform4fv(glGetUniformLocation(p,"womanB"),1,v.data()+4);
        glUniform4fv(glGetUniformLocation(p,"womanC"),1,v.data()+8);
    }
    void drawFlatWheel(const LitModel& wheel,const rw::Matrix& pose,rw::V3d center,bool isShadow){
        const size_t slot=isShadow?1:0;
        if(tireCenterU[slot]<0)tireCenterU[slot]=glGetUniformLocation(isShadow?shadow:shade,"tireCenter");
        glUniform4f(tireCenterU[slot],center.x,center.y,center.z,1.f);
        draw(wheel,&pose,isShadow);
        glUniform4f(tireCenterU[slot],0.f,0.f,0.f,0.f);
    }
    void drawJunction(const LitModel& m,bool shadow,int ns,int ew){if(!shadow)glUniform2i(junctionAspect,ns,ew);draw(m,nullptr,shadow);}
    void setWetGlow(bool enable){wetGlow=enable;}
    void setDaylight(bool enable){daylight=enable;}
    void setFacades(bool enable){facades=enable;}
    int seaView=0; // 1: open water to the west. 2: the city is an island.
    void setSea(float t){seaTime=t;}
    void setCarGloss(bool enable){carGloss=enable;padCount=0;}
    void setGreenery(bool enable){greenery=enable;}
    void setPeople(bool enable){people=enable;}
    void setNightlife(bool enable){nightlife=enable;}
    void setWindows(bool enable){windows=enable;}
    void setRoads(bool enable){roads=enable;}
    void setHorizon(bool enable){horizon=enable;}
    void setSurfaces(bool enable){surfaces=enable;}
    void setCarFx(bool enable){carFx=enable;}
    void setDayDepth(bool enable){daydepth=enable;}
    // The six character skins are exported in a fixed order: skin, clothes, shoes, hair, eyes.
    static int fleshClass(uint32_t texture){
        for(uint32_t first:{6u,12u,18u,24u,34u,44u,52u,60u}){
            if(texture==first)return 1;
            if(texture==first+1)return 2;
            if(texture==first+2)return 3;
            if(texture==first+3)return 4;
        }
        return 0;
    }
    // Drivers share one mesh; a look changes skin, shirt and hair so they are not all the same man.
    struct Look {rw::V3d skin{1,1,1},shirt{1,1,1},hair{1,1,1};bool bald=false;};
    void drawPerson(const LitModel&m,const rw::Matrix*t,bool isShadow,const Look* look=nullptr){
        if(!people||isShadow){draw(m,t,isShadow);return;}
        cullModel=model(t);mat(shade,"model",cullModel);vec(shade,"paintTint",{1,1,1});glUniform1f(footYU,t->pos.y);
        for(auto&b:m.batches){
            const int part=fleshClass(b.texture);if(look&&look->bald&&part==4)continue;
            const rw::V3d tone=!look?rw::V3d{1,1,1}:part==1?look->skin:part==2?look->shirt:part==4?look->hair:rw::V3d{1,1,1};
            glUniform1i(fleshU,part);vec(shade,"wear",tone);submit(b,shade,false);
        }
        glUniform1i(fleshU,0);glBindVertexArray(0);
    }
    // Clumps of individual leaves on every planter shrub.
    void drawFoliage(rw::Camera* cam){
        if(!greenery||shrubTops().empty())return;
        if(!foliage)foliage=program(R"GL(#version 330 core
uniform mat4 view,projection;
uniform vec3 top;
uniform float variety;
out vec2 local;out vec3 normal,tint;out float depth;
const vec2 corners[6]=vec2[6](vec2(-1,-1),vec2(1,-1),vec2(1,1),vec2(-1,-1),vec2(1,1),vec2(-1,1));
float h(float a){return fract(sin(a*91.73+top.x*12.9+top.z*78.2)*43758.5453);}
void main(){
    int leafId=gl_VertexID/6;float k=float(leafId);
    local=corners[gl_VertexID%6];
    // Fill a low rounded mound, denser toward its skin.
    float y=h(k+.1),turn=h(k+.2)*6.2831853,skin=.55+.45*sqrt(h(k+.3));
    float round_=sqrt(max(0.,1.-y*y*.82));
    vec3 out_=vec3(cos(turn)*round_,y,sin(turn)*round_);
    vec3 at=top+vec3(0,-.60,0)+out_*vec3(.50,.58,.46)*skin;
    normal=normalize(out_+vec3(h(k+.4)-.5,h(k+.5)-.2,h(k+.6)-.5)*.9);
    vec3 a=normalize(cross(normal,abs(normal.y)>.9?vec3(1,0,0):vec3(0,1,0))),b=cross(normal,a);
    float spin=h(k+.7)*6.2831853;vec3 u=a*cos(spin)+b*sin(spin),v=cross(normal,u);
    float size=.055+.040*h(k+.8);
    at+=u*local.x*size+v*local.y*size*.58;
    vec3 leafGreen=mix(vec3(.075,.215,.055),vec3(.30,.46,.11),h(k+.9)*.72+variety*.28);
    tint=leafGreen*(.48+.62*y)*(.62+.38*skin);
    if(variety>.62&&h(k+1.3)>.93&&skin>.9)tint=variety>.82?vec3(.86,.20,.30):vec3(.93,.72,.22);
    vec4 e=view*vec4(at,1.);depth=length(e.xyz);gl_Position=projection*e;
}
)GL",R"GL(#version 330 core
//graded
in vec2 local;in vec3 normal,tint;in float depth;
uniform float dusk,overcast;uniform vec3 sun;
out vec4 pixel;
void main(){
    if(local.x*local.x+local.y*local.y/max(.12,1.-local.x*local.x*.75)>1.)discard;
    vec3 N=normalize(normal);
    float lit=abs(dot(N,sun))*(1.-overcast*.7);
    vec3 day=tint*(.62+.72*lit)*mix(vec3(1.10,1.06,.95),vec3(.84,.90,.96),overcast);
    day*=1.-.22*(1.-smoothstep(.0,.09,abs(local.y)));
    vec3 c=mix(day,tint*vec3(.34,.42,.58),dusk);
    c=mix(c,mix(vec3(.55,.60,.66),vec3(.13,.16,.24),dusk),clamp((depth-14.)/110.,0.,.62));
    pixel=vec4(c,1.);
}
)GL");
        M v,p;std::memcpy(v.data(),&cam->devView,sizeof(v));std::memcpy(p.data(),&cam->devProj,sizeof(p));
        const auto& eye=cam->getFrame()->matrix;
        GLint oldProgram=0,oldVao=0;glGetIntegerv(GL_CURRENT_PROGRAM,&oldProgram);glGetIntegerv(GL_VERTEX_ARRAY_BINDING,&oldVao);
        const GLboolean blend=glIsEnabled(GL_BLEND),depthOn=glIsEnabled(GL_DEPTH_TEST),cull=glIsEnabled(GL_CULL_FACE);
        GLboolean mask=GL_TRUE;glGetBooleanv(GL_DEPTH_WRITEMASK,&mask);
        if(!vao)glGenVertexArrays(1,&vao);
        glUseProgram(foliage);glBindVertexArray(vao);glEnable(GL_DEPTH_TEST);glDepthMask(GL_TRUE);glDisable(GL_CULL_FACE);glDisable(GL_BLEND);
        mat(foliage,"view",v);mat(foliage,"projection",p);vec(foliage,"sun",sun);
        glUniform1f(glGetUniformLocation(foliage,"dusk"),dusk);
        glUniform1f(glGetUniformLocation(foliage,"overcast"),std::max(weather.drops,weather.wet*.36f));
        const GLint top=glGetUniformLocation(foliage,"top"),variety=glGetUniformLocation(foliage,"variety");
        for(const auto&q:shrubTops()){
            const auto d=rw::sub(q,eye.pos);const float z=rw::dot(d,eye.at),r=rw::dot(d,d);
            if(z<-1.5f||r>62.f*62.f||std::abs(rw::dot(d,eye.right))>z*1.1f+2.f)continue;
            glUniform3f(top,q.x,q.y,q.z);glUniform1f(variety,float(std::abs(std::sin(double(q.x)*.73+double(q.z)*1.91))));
            glDrawArrays(GL_TRIANGLES,0,6*(r<16.f*16.f?520:r<34.f*34.f?260:130));
        }
        if(blend)glEnable(GL_BLEND);if(!depthOn)glDisable(GL_DEPTH_TEST);if(cull)glEnable(GL_CULL_FACE);
        glDepthMask(mask);glUseProgram(GLuint(oldProgram));glBindVertexArray(GLuint(oldVao));
    }
    void carShadow(const rw::Matrix&m,const float* height=nullptr,float slope=0.f){
        if(!carGloss||padCount>=6)return;
        const auto f=rw::normalize(rw::V3d{m.at.x,0.f,m.at.z});
        pads[padCount*4]=m.pos.x;pads[padCount*4+1]=m.pos.z;pads[padCount*4+2]=f.x;pads[padCount*4+3]=f.z;
        padSlopes[padCount]=slope;padHeights[padCount++]=height?*height:m.pos.y;
    }
    // Soft halos around lit lamps, depth tested so buildings and the car still cover them.
    void drawGlow(rw::Camera* cam){
        if(!(wetGlow||fx)||(bulbs<=.001f&&!headlightActive()))return;
        if(!halo)halo=program(R"GL(#version 330 core
uniform mat4 view, projection;
uniform vec3 center;
uniform float radius;
out vec2 local;
const vec2 corners[6]=vec2[6](vec2(-1,-1),vec2(1,-1),vec2(1,1),vec2(-1,-1),vec2(1,1),vec2(-1,1));
void main(){
    local=corners[gl_VertexID];
    vec4 c=view*vec4(center,1.);
    c.xyz*=max(.2,1.-.42/max(length(c.xyz),.5));
    c.xy+=local*radius;
    gl_Position=projection*c;
}
)GL",R"GL(#version 330 core
in vec2 local;
uniform vec3 tint;
out vec4 pixel;
void main(){
    float r=dot(local,local);
    float a=(exp(-r*30.)*.80+exp(-r*4.6)*.24)*(1.-smoothstep(.55,1.,r));
    pixel=vec4(tint*a,1.);
}
)GL");
        M v,p;std::memcpy(v.data(),&cam->devView,sizeof(v));std::memcpy(p.data(),&cam->devProj,sizeof(p));
        const rw::V3d eye=cam->getFrame()->matrix.pos;
        GLint oldProgram=0,oldVao=0;glGetIntegerv(GL_CURRENT_PROGRAM,&oldProgram);glGetIntegerv(GL_VERTEX_ARRAY_BINDING,&oldVao);
        const GLboolean blend=glIsEnabled(GL_BLEND),depthOn=glIsEnabled(GL_DEPTH_TEST),cull=glIsEnabled(GL_CULL_FACE);
        GLboolean mask=GL_TRUE;glGetBooleanv(GL_DEPTH_WRITEMASK,&mask);
        GLint src=0,dst=0;glGetIntegerv(GL_BLEND_SRC_RGB,&src);glGetIntegerv(GL_BLEND_DST_RGB,&dst);
        if(!vao)glGenVertexArrays(1,&vao);
        glUseProgram(halo);glBindVertexArray(vao);glEnable(GL_DEPTH_TEST);glDepthMask(GL_FALSE);glDisable(GL_CULL_FACE);
        glEnable(GL_BLEND);glBlendFunc(GL_ONE_MINUS_DST_COLOR,GL_ONE);
        mat(halo,"view",v);mat(halo,"projection",p);
        const GLint at=glGetUniformLocation(halo,"center"),size=glGetUniformLocation(halo,"radius"),tint=glGetUniformLocation(halo,"tint");
        const float storm=std::max(weather.drops,weather.wet*.36f);
        const auto one=[&](rw::V3d c,float radius,float r,float g,float b){
            glUniform3f(at,c.x,c.y,c.z);glUniform1f(size,radius);glUniform3f(tint,r,g,b);glDrawArrays(GL_TRIANGLES,0,6);
        };
        if(bulbs>.001f)for(const auto& lamp:*lamps){
            const float dx=lamp.x-eye.x,dz=lamp.z-eye.z,d=std::sqrt(dx*dx+dz*dz);
            const float k=bulbs*std::clamp((105.f-d)/35.f,0.f,1.f)*(.62f+.38f*storm);
            if(k>.005f)one(lamp,1.05f+1.25f*storm,k,.66f*k,.28f*k);
            if(fx>0&&k>.005f&&d<80.f)one(lamp,2.6f+1.2f*storm,.30f*k,.20f*k,.09f*k);
        }
        // Faint cones of lit haze under the street lamps.
        if(fx>0&&bulbs>.001f){
            if(!cone)cone=program(R"GL(#version 330 core
uniform mat4 view, projection;
uniform vec3 top, side;
out vec2 local;
const vec2 corners[6]=vec2[6](vec2(-1,0),vec2(1,0),vec2(1,1),vec2(-1,0),vec2(1,1),vec2(-1,1));
void main(){
    local=corners[gl_VertexID];
    vec3 p=top-vec3(0,local.y*4.0,0)+side*local.x*(.16+1.45*local.y);
    gl_Position=projection*view*vec4(p,1.);
}
)GL",R"GL(#version 330 core
in vec2 local;
uniform vec3 tint;
out vec4 pixel;
void main(){
    float across=1.-local.x*local.x;
    float a=across*across*smoothstep(0.,.08,local.y)*(1.-smoothstep(.35,1.,local.y));
    pixel=vec4(tint*a,1.);
}
)GL");
            glUseProgram(cone);mat(cone,"view",v);mat(cone,"projection",p);
            const GLint top=glGetUniformLocation(cone,"top"),across=glGetUniformLocation(cone,"side"),colour=glGetUniformLocation(cone,"tint");
            for(const auto& lamp:*lamps){
                const float dx=lamp.x-eye.x,dz=lamp.z-eye.z,d=std::sqrt(dx*dx+dz*dz);
                const float k=bulbs*std::clamp((65.f-d)/25.f,0.f,1.f)*std::clamp((d-2.f)/4.f,0.f,1.f);
                if(k<=.01f)continue;
                glUniform3f(top,lamp.x,lamp.y,lamp.z);glUniform3f(across,-dz/d,0.f,dx/d);glUniform3f(colour,.24f*k,.17f*k,.08f*k);
                glDrawArrays(GL_TRIANGLES,0,6);
            }
            glUseProgram(halo);
        }
        if(effects&&headlightActive())for(int i=0;i<headSourceCount;i++){
            const auto& q=headSources[i];
            const rw::V3d f=rw::normalize(rw::V3d{q.forward.x,0.f,q.forward.z}),side{f.z,0.f,-f.x};
            const rw::V3d tail=rw::sub(q.nose,rw::scale(f,4.45f));
            const bool behind=rw::dot(rw::sub(eye,tail),f)<0.f,ahead=rw::dot(rw::sub(eye,q.nose),f)>0.f;
            if(!behind&&!ahead)continue;
            if(rw::length(rw::sub(q.nose,eye))>80.f)continue;
            const float k=headlights*(.55f+.45f*storm);
            for(float s:{-.56f,.56f}){
                const rw::V3d c=rw::add(behind?tail:q.nose,rw::scale(side,s));
                if(behind)one(c,.34f+.16f*storm,.95f*k,.05f*k,.025f*k);
                else one(c,.52f+.30f*storm,.95f*k,.90f*k,.78f*k);
            }
        }
        glBlendFunc(GLenum(src),GLenum(dst));if(!blend)glDisable(GL_BLEND);if(!depthOn)glDisable(GL_DEPTH_TEST);if(cull)glEnable(GL_CULL_FACE);
        glDepthMask(mask);glUseProgram(GLuint(oldProgram));glBindVertexArray(GLuint(oldVao));
    }
    void drawDestination(rw::Camera* cam,rw::V3d target,float slopeX,float slopeZ){
        const auto& eye=cam->getFrame()->matrix;
        const float range=std::hypot(target.x-eye.pos.x,target.z-eye.pos.z);
        const float visibility=1.f-std::clamp((range-72.f)/22.f,0.f,1.f);
        if(visibility<=0.f)return;
        if(!beacon)beacon=program(R"GL(#version 330 core
uniform mat4 view, projection;
uniform vec3 target, side;
uniform vec2 grade;
out vec2 local;
flat out int floorPass;
const vec2 corners[6]=vec2[6](vec2(-1,-1),vec2(1,-1),vec2(1,1),vec2(-1,-1),vec2(1,1),vec2(-1,1));
void main(){
    local=corners[gl_VertexID%6]; floorPass=gl_VertexID/6;
    vec3 at=target;
    if(floorPass==0){
        local.y=local.y*.5+.5;
        at+=side*(local.x*.82)+vec3(0,.055+local.y*4.3,0);
    }else{
        vec2 d=local*.99;
        at+=vec3(d.x,.032+dot(d,grade),d.y);
    }
    gl_Position=projection*view*vec4(at,1.);
}
)GL",R"GL(#version 330 core
in vec2 local;flat in int floorPass;
uniform float visibility;
out vec4 pixel;
void main(){
    vec3 purple=vec3(.65,.25,.98), pale=vec3(.89,.69,1.);
    float opacity;
    vec3 color;
    if(floorPass==0){
        float h=local.y;
        float x=abs(local.x)/(1.-.62*h);
        float outer=1.-smoothstep(.15,1.,x);
        float core=1.-smoothstep(.02,.34,x);
        opacity=(.44*outer+.38*core)*(1.-smoothstep(.40,1.,h));
        color=mix(purple,pale,core*.92);
    }else{
        float r=length(local);
        float outline=1.-smoothstep(.065,.15,abs(r-.74));
        float lit=1.-smoothstep(.035,.085,abs(r-.74));
        float center=1.-smoothstep(.09,.19,abs(local.x)+abs(local.y));
        color=mix(vec3(.24,.09,.38),pale,max(lit,center));
        opacity=max(outline*.80,center*.91);
    }
    pixel=vec4(color,opacity*visibility);
}
)GL");
        M v,p;std::memcpy(v.data(),&cam->devView,sizeof(v));std::memcpy(p.data(),&cam->devProj,sizeof(p));
        const float sideLength=std::hypot(eye.right.x,eye.right.z);
        const auto side=sideLength>.01f?rw::V3d{eye.right.x/sideLength,0,eye.right.z/sideLength}:rw::V3d{1,0,0};
        glUseProgram(beacon);mat(beacon,"view",v);mat(beacon,"projection",p);vec(beacon,"target",target);vec(beacon,"side",side);
        glUniform2f(glGetUniformLocation(beacon,"grade"),slopeX,slopeZ);
        glUniform1f(glGetUniformLocation(beacon,"visibility"),visibility);
        glDepthMask(GL_FALSE);glEnable(GL_BLEND);glBlendEquation(GL_FUNC_ADD);
        glBlendFuncSeparate(GL_SRC_ALPHA,GL_ONE_MINUS_SRC_ALPHA,GL_ZERO,GL_ONE);
        glBindVertexArray(vao);glDrawArrays(GL_TRIANGLES,0,12);glBindVertexArray(0);
        glDisable(GL_BLEND);glDepthMask(GL_TRUE);glUseProgram(shade);
    }
    int drawPalms(rw::Camera* camera,double seconds,bool swaying){
        const auto& eye=camera->getFrame()->matrix;
        std::array<int,2> visible{};int count=0;
        // Envelope includes every leaf tip and the full sway range.
        for(size_t i=0;i<PalmBreeze::trees.size();i++){
            const auto d=rw::sub(rw::add(PalmBreeze::trees[i].root,{0,2.1f,0}),eye.pos);
            const float z=rw::dot(d,eye.at);
            if(z< -3.4f||rw::dot(d,d)>74.f*74.f||std::abs(rw::dot(d,eye.up))>z*.544f+3.5f||std::abs(rw::dot(d,eye.right))>z*.968f+4.4f)continue;
            visible[i]=1;++count;
        }
        if(!count)return 0;
        if(!palms){
            palms=program(R"GL(#version 330 core
layout(location=0)in vec3 rest;layout(location=1)in vec3 norm;layout(location=2)in vec3 color;
layout(location=3)in vec2 treeFlex;layout(location=4)in vec3 stem;
uniform mat4 view,projection;
uniform vec3 wind[2];uniform int visible[2];
out vec3 n,tint;out float leaf;
void main(){
  int i=int(treeFlex.x+.5); n=norm;tint=color;leaf=dot(stem,stem);
  if(visible[i]==0){gl_Position=vec4(2.,2.,2.,1.);return;}
  vec3 w=wind[i];float bias=dot(stem.xz,w.xz);
  vec3 drift=treeFlex.y*vec3(w.x,w.y*.56-bias*.41,w.z);
  n=normalize(norm+vec3(-drift.y*stem.x,bias*.31,-drift.y*stem.z));
  gl_Position=projection*view*vec4(rest+drift,1.);
})GL",R"GL(#version 330 core
//graded
in vec3 n,tint;in float leaf;out vec4 outColor;
uniform float dusk,overcast;uniform vec3 sun;
void main(){vec3 N=normalize(n);float facing=dot(N,sun);
float light=mix(.72+.28*max(facing,0.),.70+.30*abs(facing),leaf);
vec3 day=tint*light*mix(vec3(1.09,1.07,.99),vec3(.85,.89,.91),overcast*.62);
vec3 late=tint*light*vec3(.42,.49,.63);outColor=vec4(mix(day,late,dusk),1.);}
)GL");
            const char* names[]{"view","projection","wind[0]","visible[0]","dusk","overcast","sun"};
            for(size_t i=0;i<palmU.size();i++)palmU[i]=glGetUniformLocation(palms,names[i]);
            const auto data=PalmBreeze::mesh();palmVertices=static_cast<GLsizei>(data.size());
            glGenVertexArrays(1,&palmVao);glBindVertexArray(palmVao);
            glGenBuffers(1,&palmVbo);glBindBuffer(GL_ARRAY_BUFFER,palmVbo);glBufferData(GL_ARRAY_BUFFER,data.size()*sizeof(PalmBreeze::Vertex),data.data(),GL_STATIC_DRAW);
            const size_t offsets[]{offsetof(PalmBreeze::Vertex,pos),offsetof(PalmBreeze::Vertex,normal),offsetof(PalmBreeze::Vertex,color),offsetof(PalmBreeze::Vertex,tree),offsetof(PalmBreeze::Vertex,leaf)};
            for(GLuint i=0;i<5;i++){glEnableVertexAttribArray(i);glVertexAttribPointer(i,i==3?2:3,GL_FLOAT,GL_FALSE,sizeof(PalmBreeze::Vertex),(const void*)offsets[i]);}
        }
        if(greenery&&!palmLushVao){
            if(!palmsLush)palmsLush=program(R"GL(#version 330 core
layout(location=0)in vec3 rest;layout(location=1)in vec3 norm;layout(location=2)in vec3 color;
layout(location=3)in vec2 treeFlex;layout(location=4)in vec3 stem;
uniform mat4 view,projection;
uniform vec3 wind[2];uniform int visible[2];
out vec3 n,tint;out float leaf;
void main(){
  int i=int(treeFlex.x+.5); n=norm;tint=color;leaf=dot(stem,stem);
  if(visible[i]==0){gl_Position=vec4(2.,2.,2.,1.);return;}
  vec3 w=wind[i];float bias=dot(stem.xz,w.xz);
  vec3 drift=treeFlex.y*vec3(w.x,w.y*.56-bias*.41,w.z);
  n=normalize(norm+vec3(-drift.y*stem.x,bias*.31,-drift.y*stem.z));
  gl_Position=projection*view*vec4(rest+drift,1.);
})GL",R"GL(#version 330 core
//graded
in vec3 n,tint;in float leaf;out vec4 outColor;
uniform float dusk,overcast;uniform vec3 sun;
void main(){vec3 N=normalize(n);float facing=dot(N,sun);
float light=mix(.72+.28*max(facing,0.),.70+.30*abs(facing),leaf);
vec3 day=tint*light*mix(vec3(1.09,1.07,.99),vec3(.85,.89,.91),overcast*.62);
vec3 late=tint*light*vec3(.42,.49,.63);
// Leaves brighten toward the sun and glow where it comes through them.
day*=.70+.55*max(facing,0.);day+=tint*vec3(.55,.62,.12)*max(-facing,0.)*leaf*(1.-overcast*.7);
outColor=vec4(mix(day,late,dusk),1.);}
)GL");
            const auto data=PalmBreeze::lushMesh();palmLushVertices=static_cast<GLsizei>(data.size());
            glGenVertexArrays(1,&palmLushVao);glBindVertexArray(palmLushVao);
            glGenBuffers(1,&palmLushVbo);glBindBuffer(GL_ARRAY_BUFFER,palmLushVbo);glBufferData(GL_ARRAY_BUFFER,data.size()*sizeof(PalmBreeze::Vertex),data.data(),GL_STATIC_DRAW);
            const size_t offsets[]{offsetof(PalmBreeze::Vertex,pos),offsetof(PalmBreeze::Vertex,normal),offsetof(PalmBreeze::Vertex,color),offsetof(PalmBreeze::Vertex,tree),offsetof(PalmBreeze::Vertex,leaf)};
            for(GLuint i=0;i<5;i++){glEnableVertexAttribArray(i);glVertexAttribPointer(i,i==3?2:3,GL_FLOAT,GL_FALSE,sizeof(PalmBreeze::Vertex),(const void*)offsets[i]);}
        }
        M v,p;std::memcpy(v.data(),&camera->devView,sizeof(v));std::memcpy(p.data(),&camera->devProj,sizeof(p));
        std::array<float,6> wind{};
        if(swaying)for(int i=0;i<2;i++)if(visible[i]){
            const auto w=PalmBreeze::wind(i,seconds);wind[i*3]=w.x;wind[i*3+1]=w.y;wind[i*3+2]=w.z;
        }
        if(!greenery){glUseProgram(palms);glUniformMatrix4fv(palmU[0],1,GL_FALSE,v.data());glUniformMatrix4fv(palmU[1],1,GL_FALSE,p.data());
        glUniform3fv(palmU[2],2,wind.data());glUniform1iv(palmU[3],2,visible.data());
        glUniform1f(palmU[4],dusk);glUniform1f(palmU[5],weather.drops);glUniform3f(palmU[6],sun.x,sun.y,sun.z);
        glBindVertexArray(palmVao);glDrawArrays(GL_TRIANGLES,0,palmVertices);}
        else{
            glUseProgram(palmsLush);const auto at=[&](const char* name){return glGetUniformLocation(palmsLush,name);};
            glUniformMatrix4fv(at("view"),1,GL_FALSE,v.data());glUniformMatrix4fv(at("projection"),1,GL_FALSE,p.data());
            glUniform3fv(at("wind[0]"),2,wind.data());glUniform1iv(at("visible[0]"),2,visible.data());
            glUniform1f(at("dusk"),dusk);glUniform1f(at("overcast"),weather.drops);glUniform3f(at("sun"),sun.x,sun.y,sun.z);
            glBindVertexArray(palmLushVao);glDrawArrays(GL_TRIANGLES,0,palmLushVertices);
        }glBindVertexArray(0);glUseProgram(shade);
        return count;
    }
    bool nearGullsShrink=false;
    int drawGulls(rw::Camera* camera,double seconds){
        const auto& eye=camera->getFrame()->matrix;
        if(std::abs(eye.pos.x-21.6f)>56.f||std::abs(eye.pos.z+86.15f)>58.f)return 0;
        std::array<float,16*HarborGulls::count> models{};
        std::array<float,3*HarborGulls::count> motion{};
        int count=0;
        for(int i=0;i<HarborGulls::count;i++){
            const auto b=HarborGulls::at(i,seconds);
            const auto d=rw::sub(b.pos,eye.pos);
            const float z=rw::dot(d,eye.at);
            // Bounds include a full wingspan so a wing never disappears at the frame edge.
            if(z<-.8f||rw::dot(d,d)>63.f*63.f||std::abs(rw::dot(d,eye.up))>z*.544f+1.f||std::abs(rw::dot(d,eye.right))>z*.968f+1.f)continue;
            rw::Matrix pose;pose.setIdentity();pose.pos=b.pos;
            // A gull sweeping past the lens shrinks away instead of filling the screen with grey slabs.
            const float size=nearGullsShrink?b.size*std::clamp((std::sqrt(rw::dot(d,d))-1.6f)/3.2f,0.f,1.f):b.size;
            pose.right=rw::scale(b.right,size);pose.up=rw::scale(b.up,size);pose.at=rw::scale(b.front,size);
            auto m=model(&pose);std::copy(m.begin(),m.end(),models.begin()+count*16);motion[3*count++]=b.wing;
        }
        if(!count)return 0;
        if(count)drawBirdBatch(camera,0,count,models.data(),motion.data());
        return count;
    }
    int drawPigeons(rw::Camera* camera,rw::V2d viewWindow,const StreetPigeons& flock){
        using P=StreetPigeons;
        const auto& eye=camera->getFrame()->matrix;
        struct Candidate{P::Bird b;float dist;};
        std::array<Candidate,P::perSite*P::sites.size()> visible{};int count=0;
        for(size_t i=0;i<P::sites.size();++i){
            const auto& s=P::sites[i]; const float x=eye.pos.x-s.x,z=eye.pos.z-s.z;
            if(x*x+z*z>39.f*39.f)continue;
            for(int j=0;j<P::perSite;j++){
                const auto b=flock.bird(i,j);const auto q=rw::sub(b.pos,eye.pos);
                const float depth=rw::dot(q,eye.at),dist=rw::dot(q,q);
                if(depth<.18f||dist>32.f*32.f||std::abs(rw::dot(q,eye.up))>depth*viewWindow.y+.42f||std::abs(rw::dot(q,eye.right))>depth*viewWindow.x+.40f)continue;
                visible[count++]={b,dist};
            }
        }
        if(!count)return 0;
        if(count>P::budget){std::partial_sort(visible.begin(),visible.begin()+P::budget,visible.begin()+count,[](const auto& a,const auto& b){return a.dist<b.dist;});count=P::budget;}
        std::array<float,16*P::budget> models{};std::array<float,3*P::budget> motion{};
        for(int k=0;k<count;k++){
            const auto& b=visible[k].b;rw::Matrix pose;pose.setIdentity();pose.pos=b.pos;
            pose.right=rw::scale(b.right,b.size);pose.up=rw::scale(b.up,b.size);pose.at=rw::scale(b.front,b.size);
            const auto m=model(&pose);std::copy(m.begin(),m.end(),models.begin()+16*k);
            motion[3*k]=b.wing;motion[3*k+1]=b.fold;motion[3*k+2]=b.peck;
        }
        drawBirdBatch(camera,1,count,models.data(),motion.data());
        return count;
    }
    void drawBirdBatch(rw::Camera* camera,int species,int count,const float* models,const float* motion){
        if(!gulls){
            gulls=program(R"GL(#version 330 core
layout(location=0)in vec3 pos;
layout(location=1)in vec3 normal;
layout(location=2)in vec3 color;
layout(location=3)in float side;
uniform mat4 view,projection,bird[8];
uniform vec3 move[8];
uniform int species;
out vec3 tint,n;
vec3 rotateWing(vec3 v,float a){float c=cos(a),s=sin(a);return vec3(c*v.x-s*v.y,s*v.x+c*v.y,v.z);}
void main(){
    int k=gl_InstanceID;vec3 p=pos;vec3 norm=normal;
    if(side==2.){
        float a=move[k].z,c=cos(a),s=sin(a);
        vec3 pivot=vec3(0.,.126,.065);p-=pivot;
        p=pivot+vec3(p.x,c*p.y+s*p.z+min(a,0.)*.056,-s*p.y+c*p.z);
        norm=vec3(norm.x,c*norm.y+s*norm.z,-s*norm.y+c*norm.z);
    }else if(side!=0.){
        float v=move[k].x*side;
        vec3 pivot=species==0?vec3(.061*side,.012,0.):vec3(.051*side,.121,.048);
        if(species==1){
            vec3 q=p-pivot;float a=move[k].y*1.09,c=cos(a),s=sin(a)*side;
            p=pivot+vec3(c*q.x+s*q.z,q.y-.027*move[k].y,-s*q.x+c*q.z);
            norm=vec3(c*norm.x+s*norm.z,norm.y,-s*norm.x+c*norm.z);
        }
        p=pivot+rotateWing(p-pivot,v);
        norm=rotateWing(norm,v);
    }
    tint=color;n=mat3(bird[k])*norm;
    gl_Position=projection*view*bird[k]*vec4(p,1.);
}
)GL",R"GL(#version 330 core
//graded
in vec3 tint,n;
uniform float dusk,rain;
out vec4 pixel;
void main(){
    float sun=max(0.,dot(normalize(n),vec3(-.4,.78,.46)));
    vec3 lit=tint*(.85+.15*sun);
    lit=mix(lit,lit*vec3(.63,.67,.73),dusk);
    lit=mix(lit,lit*vec3(.85,.88,.92),rain);
    pixel=vec4(lit,1.);
}
)GL");
            const char* names[]{"view","projection","bird[0]","move[0]","dusk","rain","species"};
            for(size_t i=0;i<birdU.size();i++)birdU[i]=glGetUniformLocation(gulls,names[i]);
        }
        if(!birdVao[species]){
            const auto vertices=species==0?HarborGulls::mesh():StreetPigeons::mesh();
            birdVertices[species]=static_cast<GLsizei>(vertices.size());
            glGenVertexArrays(1,&birdVao[species]);glBindVertexArray(birdVao[species]);
            glGenBuffers(1,&birdVbo[species]);glBindBuffer(GL_ARRAY_BUFFER,birdVbo[species]);
            glBufferData(GL_ARRAY_BUFFER,vertices.size()*sizeof(vertices[0]),vertices.data(),GL_STATIC_DRAW);
            const size_t offsets[]{offsetof(HarborGulls::Vertex,pos),offsetof(HarborGulls::Vertex,normal),offsetof(HarborGulls::Vertex,tint),offsetof(HarborGulls::Vertex,wing)};
            for(size_t i=0;i<4;i++){
                glEnableVertexAttribArray(i);glVertexAttribPointer(i,i==3?1:3,GL_FLOAT,GL_FALSE,sizeof(vertices[0]),(const void*)offsets[i]);
            }
            glBindVertexArray(0);
        }
        M v,p;std::memcpy(v.data(),&camera->devView,sizeof(v));std::memcpy(p.data(),&camera->devProj,sizeof(p));
        glUseProgram(gulls);glUniformMatrix4fv(birdU[0],1,GL_FALSE,v.data());glUniformMatrix4fv(birdU[1],1,GL_FALSE,p.data());
        glUniformMatrix4fv(birdU[2],count,GL_FALSE,models);glUniform3fv(birdU[3],count,motion);
        glUniform1f(birdU[4],dusk);glUniform1f(birdU[5],weather.drops);glUniform1i(birdU[6],species);
        glBindVertexArray(birdVao[species]);glDrawArraysInstanced(GL_TRIANGLES,0,birdVertices[species],count);glBindVertexArray(0);glUseProgram(shade);
    }
    void drawSkidMarks(rw::Camera* camera,const SkidMarks& marks){
        if(!marks.count)return;
        if(!skids){
            skids=program(R"GL(#version 330 core
layout(location=0)in vec3 pos;
layout(location=1)in vec3 sampleData;
uniform mat4 view,projection;
out vec2 mark;
out vec2 pavement;
flat out float born;
void main(){
    mark=sampleData.xy;born=sampleData.z;pavement=pos.xz;
    gl_Position=projection*view*vec4(pos,1.);
}
)GL",R"GL(#version 330 core
uniform float tick,wet;
in vec2 mark;
in vec2 pavement;
flat in float born;
out vec4 pixel;
void main(){
    float dt=tick-born;
    float age=1.-smoothstep(77.,258.,dt);
    float edge=1.-smoothstep(.49,1.,abs(mark.x));
    vec2 cells=floor(pavement*94.);
    float grit=fract(dot(cells,vec2(.06711056,.00583715))*52.9829189);
    float texture=.81+.16*grit+.03*smoothstep(.04,.20,abs(mark.x));
    pixel=vec4(0.,0.,0.,age*edge*texture*mark.y*mix(1.,.78,wet));
}
)GL");
            const char* names[]{"view","projection","tick","wet"};
            for(size_t i=0;i<skidU.size();i++)skidU[i]=glGetUniformLocation(skids,names[i]);
            glGenVertexArrays(1,&skidVao);glBindVertexArray(skidVao);
            glGenBuffers(1,&skidVbo);glBindBuffer(GL_ARRAY_BUFFER,skidVbo);
            glBufferData(GL_ARRAY_BUFFER,SkidMarks::cap*6*6*sizeof(float),nullptr,GL_DYNAMIC_DRAW);
            for(int i=0;i<2;i++){
                glEnableVertexAttribArray(i);glVertexAttribPointer(i,3,GL_FLOAT,GL_FALSE,6*sizeof(float),(const void*)(size_t(i)*3*sizeof(float)));
            }
            glBindVertexArray(0);
        }
        if(skidRevision!=marks.revision){
            struct V {rw::V3d pos;float across,strength,when;};
            std::array<V,SkidMarks::cap*6> vertices;
            int n=0;
            for(int i=0;i<marks.count;i++){
                const auto& strip=marks.strips[(marks.head+i)%SkidMarks::cap];const float t=float(strip.born);
                const V a{strip.a.left,-1,strip.a.strength,t},b{strip.a.right,1,strip.a.strength,t};
                const V c{strip.b.right,1,strip.b.strength,t},d{strip.b.left,-1,strip.b.strength,t};
                for(auto vertex:{a,b,c,a,c,d})vertices[n++]=vertex;
            }
            skidVertices=n;skidRevision=marks.revision;glBindBuffer(GL_ARRAY_BUFFER,skidVbo);
            glBufferSubData(GL_ARRAY_BUFFER,0,n*sizeof(V),vertices.data());
        }
        M v,p;std::memcpy(v.data(),&camera->devView,sizeof(v));std::memcpy(p.data(),&camera->devProj,sizeof(p));
        glUseProgram(skids);glUniformMatrix4fv(skidU[0],1,GL_FALSE,v.data());glUniformMatrix4fv(skidU[1],1,GL_FALSE,p.data());
        glUniform1f(skidU[2],float(marks.tick));glUniform1f(skidU[3],weather.wet);
        // Darken already-lit pavement, including its existing local lights and shadows.
        glDepthMask(GL_FALSE);glEnable(GL_BLEND);glBlendEquation(GL_FUNC_ADD);
        glBlendFuncSeparate(GL_ZERO,GL_ONE_MINUS_SRC_ALPHA,GL_ZERO,GL_ONE);
        glBindVertexArray(skidVao);glDrawArrays(GL_TRIANGLES,0,skidVertices);glBindVertexArray(0);
        glDisable(GL_BLEND);glDepthMask(GL_TRUE);glUseProgram(shade);
    }
    void drawSplash(rw::Camera* camera,const Splash::State& state,float evening){
        struct V {rw::V3d pos;float u,v,a;};
        static std::vector<V> out;out.clear();
        const auto& eye=camera->getFrame()->matrix;
        for(const auto& b:state.bits){
            if(b.age>=b.life)continue;
            const float k=b.age/b.life;
            rw::V3d x,y;float a;
            if(b.foam){const float r=b.size*(.6f+1.3f*k);x={r,0,0};y={0,0,r};a=.62f*(1.f-k)*std::min(1.f,.3f+b.age*8.f);}
            else{ // a streak along its flight, seen face on
                const float sx=rw::dot(b.vel,eye.right),sy=rw::dot(b.vel,eye.up),n=std::sqrt(sx*sx+sy*sy)+1e-4f;
                const auto along=rw::add(rw::scale(eye.right,sx/n),rw::scale(eye.up,sy/n)),side=rw::add(rw::scale(eye.right,-sy/n),rw::scale(eye.up,sx/n));
                x=rw::scale(side,b.size*.55f);y=rw::scale(along,b.size*(1.f+1.1f*n));a=.70f*(1.f-k*k);}
            const auto q=[&](float u,float v){return V{rw::add(b.at,rw::add(rw::scale(x,u),rw::scale(y,v))),u,v,b.foam?a:-a};};
            for(auto vertex:{q(-1,-1),q(1,-1),q(1,1),q(-1,-1),q(1,1),q(-1,1)})out.push_back(vertex);
        }
        if(out.empty())return;
        if(!foamShade){
            foamShade=program(R"GL(#version 330 core
layout(location=0)in vec3 pos;
layout(location=1)in vec3 sampleData;
uniform mat4 view,projection;
out vec3 bit;
out vec2 spot;
void main(){bit=sampleData;spot=pos.xz;gl_Position=projection*view*vec4(pos,1.);}
)GL",R"GL(#version 330 core
uniform vec3 tone;
in vec3 bit;
in vec2 spot;
out vec4 pixel;
float grain(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);
    vec4 n=fract(sin(vec4(dot(i,vec2(12.99,78.23)),dot(i+vec2(1,0),vec2(12.99,78.23)),dot(i+vec2(0,1),vec2(12.99,78.23)),dot(i+vec2(1,1),vec2(12.99,78.23))))*437.585);
    return mix(mix(n.x,n.y,f.x),mix(n.z,n.w,f.x),f.y);}
void main(){
    float edge=1.-smoothstep(.15,1.,length(bit.xy));
    // Foam (positive) is broken into lace; spray (negative) stays a soft streak.
    if(bit.z>0.)edge*=smoothstep(.30,.72,grain(spot*17.)*.65+grain(spot*41.)*.35);
    pixel=vec4(tone,abs(bit.z)*edge*(bit.z>0.?1.25:1.));
}
)GL");
            glGenVertexArrays(1,&foamVao);glBindVertexArray(foamVao);glGenBuffers(1,&foamVbo);glBindBuffer(GL_ARRAY_BUFFER,foamVbo);
            for(int i=0;i<2;i++){glEnableVertexAttribArray(i);glVertexAttribPointer(i,3,GL_FLOAT,GL_FALSE,sizeof(V),(const void*)(size_t(i)*3*sizeof(float)));}
            glBindVertexArray(0);
        }
        glBindBuffer(GL_ARRAY_BUFFER,foamVbo);glBufferData(GL_ARRAY_BUFFER,out.size()*sizeof(V),out.data(),GL_STREAM_DRAW);
        M v,p;std::memcpy(v.data(),&camera->devView,sizeof(v));std::memcpy(p.data(),&camera->devProj,sizeof(p));
        glUseProgram(foamShade);
        glUniformMatrix4fv(glGetUniformLocation(foamShade,"view"),1,GL_FALSE,v.data());glUniformMatrix4fv(glGetUniformLocation(foamShade,"projection"),1,GL_FALSE,p.data());
        const float night=std::clamp((evening-.3f)/.6f,0.f,1.f);
        glUniform3f(glGetUniformLocation(foamShade,"tone"),.82f-.50f*night,.90f-.52f*night,.93f-.48f*night);
        const GLboolean cull=glIsEnabled(GL_CULL_FACE);
        glDepthMask(GL_FALSE);glDisable(GL_CULL_FACE);glEnable(GL_BLEND);glBlendEquation(GL_FUNC_ADD);
        glBlendFuncSeparate(GL_SRC_ALPHA,GL_ONE_MINUS_SRC_ALPHA,GL_ZERO,GL_ONE);
        glBindVertexArray(foamVao);glDrawArrays(GL_TRIANGLES,0,GLsizei(out.size()));glBindVertexArray(0);
        if(cull)glEnable(GL_CULL_FACE);glDisable(GL_BLEND);glDepthMask(GL_TRUE);glUseProgram(shade);
    }
    int drawChimneySmoke(rw::Camera* camera,double seconds){
        const auto& eye=camera->getFrame()->matrix;
        const auto far=rw::sub(rw::V3d{145.5f,9.4f,36.0f},eye.pos);
        if(rw::dot(far,far)>110.f*110.f)return 0;
        struct Layer{ChimneySmoke::Puff puff;float depth;};
        std::array<Layer,ChimneySmoke::limit> layers;int count=0;
        const float fog=1.f-ChimneySmoke::smooth((std::sqrt(rw::dot(far,far))-67.f)/37.f);
        for(int k=0;k<int(ChimneySmoke::stacks.size());k++)for(int j=0;j<ChimneySmoke::slots;j++){
            auto p=ChimneySmoke::at(k,j,seconds);
            const auto d=rw::sub(p.center,eye.pos);const float z=rw::dot(d,eye.at),r=p.radius;
            if(z<.24f||z>110.f||std::abs(rw::dot(d,eye.up))>z*.544f+r*1.51f||std::abs(rw::dot(d,eye.right))>z*.968f+r*1.6f)continue;
            p.alpha*=fog*ChimneySmoke::smooth((z-.24f)*.5f);
            if(p.alpha<.003f)continue;
            layers[count++]={p,z};
        }
        if(!count)return 0;
        std::sort(layers.begin(),layers.begin()+count,[](const Layer& a,const Layer& b){return a.depth>b.depth;});
        if(!chimney){
            chimney=program(R"GL(#version 330 core
uniform mat4 view,projection;
uniform vec3 side,up;
uniform vec4 place[16];uniform vec4 style[16];
out vec2 cloud;
flat out vec2 opacitySeed;
const vec2 corners[6]=vec2[6](vec2(-1,-1),vec2(1,-1),vec2(1,1),vec2(-1,-1),vec2(1,1),vec2(-1,1));
void main(){
  int k=gl_VertexID/6;vec2 q=corners[gl_VertexID%6];vec4 p=place[k],s=style[k];
  cloud=mat2(s.y,-s.z,s.z,s.y)*q;opacitySeed=vec2(s.x,s.w);
  gl_Position=projection*view*vec4(p.xyz+p.w*(side*q.x+up*q.y*1.37),1.);
})GL",R"GL(#version 330 core
in vec2 cloud;flat in vec2 opacitySeed;out vec4 color;
uniform float dusk,overcast;
float haze(vec2 d){float x=max(0.,1.-dot(d,d));return x*x*(.55+.45*x);}
void main(){
  vec2 q=cloud;float s=opacitySeed.y;
  float a=.57*haze((q+vec2(.02,-.06))*1.18)
        +.29*haze((q+vec2(.36,-.13+s*.16))*1.89)
        +.30*haze((q+vec2(-.28,.23-s*.12))*1.96)
        +.18*haze((q+vec2(-.09,-.39))*2.40);
  a*=1.-smoothstep(.58,.96,length(q));
  vec3 day=mix(vec3(.43,.441,.449),vec3(.49,.512,.528),overcast*.38);
  vec3 shade=mix(day,vec3(.392,.420,.459),dusk);
  color=vec4(shade*(1.+.075*q.y+.063*s),a*opacitySeed.x);
})GL");
            const char* names[]{"view","projection","side","up","place[0]","style[0]","dusk","overcast"};
            for(size_t i=0;i<chimneyU.size();i++)chimneyU[i]=glGetUniformLocation(chimney,names[i]);
        }
        std::array<float,4*ChimneySmoke::limit> place{},style{};
        for(int i=0;i<count;i++){
            const auto& b=layers[i].puff;
            place[4*i]=b.center.x;place[4*i+1]=b.center.y;place[4*i+2]=b.center.z;place[4*i+3]=b.radius;
            style[4*i]=b.alpha;style[4*i+1]=std::cos(b.spin);style[4*i+2]=std::sin(b.spin);style[4*i+3]=b.seed;
        }
        M v,p;std::memcpy(v.data(),&camera->devView,sizeof(v));std::memcpy(p.data(),&camera->devProj,sizeof(p));
        glUseProgram(chimney);glUniformMatrix4fv(chimneyU[0],1,GL_FALSE,v.data());glUniformMatrix4fv(chimneyU[1],1,GL_FALSE,p.data());
        glUniform3f(chimneyU[2],eye.right.x,eye.right.y,eye.right.z);glUniform3f(chimneyU[3],eye.up.x,eye.up.y,eye.up.z);
        glUniform4fv(chimneyU[4],count,place.data());glUniform4fv(chimneyU[5],count,style.data());glUniform1f(chimneyU[6],dusk);glUniform1f(chimneyU[7],weather.drops);
        glDepthMask(GL_FALSE);glEnable(GL_BLEND);glBlendEquation(GL_FUNC_ADD);glBlendFuncSeparate(GL_SRC_ALPHA,GL_ONE_MINUS_SRC_ALPHA,GL_ZERO,GL_ONE);
        glBindVertexArray(vao);glDrawArrays(GL_TRIANGLES,0,count*6);glBindVertexArray(0);
        glDisable(GL_BLEND);glDepthMask(GL_TRUE);glUseProgram(shade);
        return count;
    }
    int drawExhaust(rw::Camera* camera,const SedanExhaust* plume,const EngineSmoke* hood,const TireBlowout* tire,int& dustVisible){
        constexpr int capacity=SedanExhaust::limit+EngineSmoke::limit+TireBlowout::limit;
        static_assert(capacity==30,"Billboard uniform capacity");
        const auto& eye=camera->getFrame()->matrix;
        struct Layer {const SedanExhaust::Puff* puff;float depth;int kind;};
        std::array<Layer,capacity> layers{};int count=0,hoodVisible=0;
        auto collect=[&](const auto& effect,int kind){for(const auto& puff:effect.particles)if(puff.life>0.f){
            const auto rel=rw::sub(puff.p,eye.pos);const float d=rw::dot(rel,eye.at);
            if(d<=.20f||d>=36.f)continue;
            if(kind&&(rw::dot(rel,rel)>34.f*34.f||std::abs(rw::dot(rel,eye.right))>d*camera->viewWindow.x+.75f||std::abs(rw::dot(rel,eye.up))>d*camera->viewWindow.y+.75f))continue;
            layers[count++]={&puff,d,kind};if(kind==1)++hoodVisible;else if(kind==2)++dustVisible;
        }};
        if(plume)collect(*plume,0);
        if(hood)collect(*hood,1);
        if(tire)collect(*tire,2);
        if(!count)return 0;
        std::sort(layers.begin(),layers.begin()+count,[](const Layer& a,const Layer& b){return a.depth>b.depth;});
        if(!exhaust){
            exhaust=program(R"GL(#version 330 core
uniform mat4 view,projection;
uniform vec3 side,up;
uniform vec4 centerSize[30];
uniform vec3 opacitySeed[30];
out vec2 local;
flat out vec3 style;
const vec2 corners[6]=vec2[6](vec2(-1,-1),vec2(1,-1),vec2(1,1),vec2(-1,-1),vec2(1,1),vec2(-1,1));
void main(){
    int k=gl_VertexID/6;
    local=corners[gl_VertexID%6];style=opacitySeed[k];
    vec4 puff=centerSize[k];
    vec3 p=puff.xyz+puff.w*(side*local.x+up*local.y);
    gl_Position=projection*view*vec4(p,1.);
}
)GL",R"GL(#version 330 core
in vec2 local;
flat in vec3 style;
uniform float dusk;
out vec4 pixel;
float haze(vec2 q,float invSize){return 1.-smoothstep(.02,1.,dot(q,q)*invSize);}
void main(){
    vec2 q=local*vec2(.97,1.32);
    float wiggle=style.y*2.-1.;
    float a=.63*haze(q*vec2(1.54,1.12)+vec2(-.15,-.02),1.)
           +.25*haze(q+vec2(.31,.22*wiggle),3.2)
           +.19*haze(q+vec2(-.38,-.19),4.2);
    vec3 tint=mix(vec3(.70,.72,.73),vec3(.54,.56,.59),dusk);
    if(style.z>.5){
        vec2 r=local*vec2(1.08,.98);
        r.x+=.35*wiggle*r.y;
        r.y+=.11*wiggle*r.x;
        a=.50*haze(r*vec2(1.35,1.08)+vec2(.21,-.05),1.)
          +.33*haze(r+vec2(-.37,.22*wiggle),2.85)
          +.24*haze(r+vec2(.12,.43),3.75)
          +.16*haze(r+vec2(.41,-.38),4.8);
        tint=mix(vec3(.715,.725,.737),vec3(.56,.59,.63),dusk);
    }
    if(style.z>1.5){
        vec2 p=local*vec2(1.02,1.62);
        a=.61*haze(p+vec2(.23,.21*wiggle),1.55)+.43*haze(p-vec2(.36,.10),3.1)+.26*haze(p+vec2(-.21,.27),5.1);
        tint=mix(vec3(.71,.64,.53),vec3(.51,.47,.43),dusk);
    }
    pixel=vec4(tint,a*style.x);
}
)GL");
            const char* names[]{"view","projection","side","up","centerSize[0]","opacitySeed[0]","dusk"};
            for(size_t i=0;i<exhaustU.size();i++)exhaustU[i]=glGetUniformLocation(exhaust,names[i]);
        }
        std::array<float,4*capacity> positions{};
        std::array<float,3*capacity> styles{};
        for(int i=0;i<count;i++){
            const auto& layer=layers[i];const auto& q=*layer.puff;
            const float u=q.age/q.life,fade=1.f-u;
            positions[i*4]=q.p.x;positions[i*4+1]=q.p.y;positions[i*4+2]=q.p.z;
            const float edge=std::clamp((layer.depth-.20f)*2.f,0.f,1.f);
            if(layer.kind==2){
                positions[i*4+3]=.126f+(.33f+.14f*q.load)*u;
                styles[i*3]=.83f*std::pow(fade,1.34f)*std::min(1.f,.56f+q.age*19.f)*edge;
            }else if(layer.kind==1){
                positions[i*4+3]=.113f+(.42f+.26f*q.load)*u;
                styles[i*3]=(.44f+.22f*q.load)*std::pow(fade,.87f)*std::min(1.f,q.age*11.5f)*edge;
            }else{
                positions[i*4+3]=.080f+(.23f+.20f*q.load)*u;
                styles[i*3]=(.28f+.16f*q.load)*fade*(.38f+.62f*fade)*std::min(1.f,q.age*38.f)*edge;
            }
            styles[i*3+1]=q.seed;styles[i*3+2]=float(layer.kind);
        }
        M v,p;std::memcpy(v.data(),&camera->devView,sizeof(v));std::memcpy(p.data(),&camera->devProj,sizeof(p));
        glUseProgram(exhaust);
        glUniformMatrix4fv(exhaustU[0],1,GL_FALSE,v.data());glUniformMatrix4fv(exhaustU[1],1,GL_FALSE,p.data());
        glUniform3f(exhaustU[2],eye.right.x,eye.right.y,eye.right.z);glUniform3f(exhaustU[3],eye.up.x,eye.up.y,eye.up.z);
        glUniform4fv(exhaustU[4],count,positions.data());glUniform3fv(exhaustU[5],count,styles.data());glUniform1f(exhaustU[6],dusk);
        // Blend against the opaque scene with depth testing, after car glass and before weather and HUD.
        glDepthMask(GL_FALSE);glEnable(GL_BLEND);glBlendEquation(GL_FUNC_ADD);
        glBlendFuncSeparate(GL_SRC_ALPHA,GL_ONE_MINUS_SRC_ALPHA,GL_ZERO,GL_ONE);
        glBindVertexArray(vao);glDrawArrays(GL_TRIANGLES,0,count*6);glBindVertexArray(0);
        glDisable(GL_BLEND);glDepthMask(GL_TRUE);glUseProgram(shade);
        return hoodVisible;
    }
    void setWeather(RainState state){weather=state;}
    struct WaterJet{rw::V3d at{};float age=0.f;};
    bool boldRain=false; // play: the drops have to read on a small screen
    int drawRain(rw::Camera* camera,int width,int height,bool drops,const std::array<WaterJet,2>& jets,int count,
                 const std::array<StreetSteam::Sample,StreetSteam::maxSources>& plumes,int numSteam,float clock,
                 const std::array<WindLitter::Sheet,WindLitter::budget>& papers,int numPaper){
        const bool wet=drops&&weather.drops>.002f;
        if(!wet&&!count&&!numSteam&&!numPaper)return 0;
        if(!rain)rain=program(rainVS,rainFS);
        M v,p;std::memcpy(v.data(),&camera->devView,sizeof(v));std::memcpy(p.data(),&camera->devProj,sizeof(p));
        glUseProgram(rain);mat(rain,"view",v);mat(rain,"projection",p);
        vec(rain,"eye",camera->getFrame()->matrix.pos);
        glUniform2f(glGetUniformLocation(rain,"pixels"),float(width),float(height));
        glUniform1f(glGetUniformLocation(rain,"intensity"),wet?weather.drops:0.f);
        glUniform1i(glGetUniformLocation(rain,"jetCount"),count);
        glUniform1i(glGetUniformLocation(rain,"steamCount"),numSteam);
        glUniform1i(glGetUniformLocation(rain,"paperCount"),numPaper);
        if(numPaper){
            std::array<float,4*WindLitter::budget> origin{},a{},b{};
            for(int i=0;i<numPaper;i++){
                const auto& k=papers[i];const int j=i*4;
                origin[j]=k.pos.x;origin[j+1]=k.pos.y;origin[j+2]=k.pos.z;origin[j+3]=k.opacity;
                a[j]=k.a.x;a[j+1]=k.a.y;a[j+2]=k.a.z;a[j+3]=k.style;
                b[j]=k.b.x;b[j+1]=k.b.y;b[j+2]=k.b.z;b[j+3]=k.light;
            }
            glUniform4fv(glGetUniformLocation(rain,"papers[0]"),numPaper,origin.data());
            glUniform4fv(glGetUniformLocation(rain,"paperA[0]"),numPaper,a.data());
            glUniform4fv(glGetUniformLocation(rain,"paperB[0]"),numPaper,b.data());
        }
        if(numSteam){
            std::array<float,4*StreetSteam::maxSources> packed{};
            for(int i=0;i<numSteam;++i){const auto& q=plumes[i];packed[4*i]=q.root.x;packed[4*i+1]=q.root.y;packed[4*i+2]=q.root.z;packed[4*i+3]=q.strength;}
            glUniform4fv(glGetUniformLocation(rain,"steam[0]"),numSteam,packed.data());
            glUniform1f(glGetUniformLocation(rain,"steamTime"),clock);glUniform1f(glGetUniformLocation(rain,"steamLight"),dusk);
            glUniform1f(glGetUniformLocation(rain,"steamWet"),weather.wet);
        }
        if(count){
            std::array<float,8> packed{};
            for(int i=0;i<count;++i){const auto& j=jets[i];packed[i*4]=j.at.x;packed[i*4+1]=j.at.y;packed[i*4+2]=j.at.z;packed[i*4+3]=j.age;}
            glUniform4fv(glGetUniformLocation(rain,"jets[0]"),count,packed.data());
        }
        glUniform1f(glGetUniformLocation(rain,"dusk"),dusk);
        glUniform1f(glGetUniformLocation(rain,"t"),weather.t);glUniform1f(glGetUniformLocation(rain,"bold"),boldRain?1.f:0.f);
        glDepthMask(GL_FALSE);glEnable(GL_BLEND);glBlendEquation(GL_FUNC_ADD);
        glBlendFuncSeparate(GL_SRC_ALPHA,GL_ONE_MINUS_SRC_ALPHA,GL_ZERO,GL_ONE);
        glBindVertexArray(vao);glDrawArrays(GL_TRIANGLES,0,(wet?19*19*(boldRain?8:2):count*88+numSteam*StreetSteam::slots+numPaper)*6);glBindVertexArray(0);
        glDisable(GL_BLEND);glDepthMask(GL_TRUE);glUseProgram(shade);
        return count*88;
    }
    struct GlassPart {const LitModel* model;const rw::Matrix* pose;};
    void drawGlass(const std::vector<GlassPart>&parts,const rw::Matrix&view,bool reflections=true){
        struct Layer {const LitBatch* batch;const rw::Matrix* pose;float depth;};
        std::vector<Layer> sorted;
        for(auto part:parts)for(const auto&b:part.model->panes){
            auto&t=*part.pose;
            auto world=rw::add(t.pos,rw::add(rw::scale(t.right,b.center.x),rw::add(rw::scale(t.up,b.center.y),rw::scale(t.at,b.center.z))));
            sorted.push_back({&b,part.pose,rw::dot(world,view.at)});
        }
        std::stable_sort(sorted.begin(),sorted.end(),[](auto a,auto b){return a.depth>b.depth;});
        glDepthMask(GL_FALSE);glEnable(GL_BLEND);glBlendEquation(GL_FUNC_ADD);glBlendFuncSeparate(GL_ONE,GL_ONE_MINUS_SRC_ALPHA,GL_ZERO,GL_ONE);
        slot(shade,"glassMode",reflections?1:2);
        for(auto b:sorted){cullModel=model(b.pose);mat(shade,"model",cullModel);submit(*b.batch,shade,false);}
        glBindVertexArray(0);slot(shade,"glassMode",0);glDisable(GL_BLEND);glDepthMask(GL_TRUE);
    }
};
