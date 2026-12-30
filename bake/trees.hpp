#pragma once
// The trees: a few shapes of each kind, stood where the world file says. Close by, each is drawn in full;
// further off, a light copy; and a whole far block of them goes to the screen in one draw.
#include <cstdint>
#include <cmath>
#include <fstream>
#include <map>
#include <memory>
#include <string>
#include <vector>
#include <algorithm>
struct Trees{
    static constexpr float nearReach=28.f,farReach=190.f,cell=48.f;
    struct One{rw::Matrix at;float x=0,z=0;int shape=0;};
    struct Block{std::vector<One> trees;std::unique_ptr<LitModel> merged;float x0=1e9f,z0=1e9f,x1=-1e9f,z1=-1e9f;};
    std::vector<std::unique_ptr<LitModel>> full,light;std::vector<Block> blocks;
    size_t count=0;
    void load(const std::string& world){
        std::ifstream mesh(world+"/trees.bin",std::ios::binary),list(world+"/trees.txt");
        int32_t shapes=0;if(!mesh.read(reinterpret_cast<char*>(&shapes),4)||shapes<1||shapes>64)return;
        std::vector<std::vector<LitVertex>> low;
        for(int i=0;i<shapes;++i)for(int far=0;far<2;++far){
            int32_t n=0;mesh.read(reinterpret_cast<char*>(&n),4);if(!mesh||n<3||n>60000){full.clear();light.clear();return;}
            std::vector<LitVertex> v(static_cast<size_t>(n));mesh.read(reinterpret_cast<char*>(v.data()),std::streamsize(v.size()*sizeof(LitVertex)));
            (far?light:full).push_back(std::make_unique<LitModel>(v));if(far)low.push_back(std::move(v));}
        std::map<std::pair<int,int>,std::pair<Block,std::vector<LitVertex>>> grid;
        float x,y,z,yaw;int shape;
        while(list>>x>>y>>z>>shape>>yaw){
            if(shape<0||shape>=shapes)continue;
            auto& g=grid[{int(std::floor(x/cell)),int(std::floor(z/cell))}];
            One o;o.at=place({x,y,z},yaw);o.x=x;o.z=z;o.shape=shape;
            // The same turn applied by hand to the light copy, so it can be joined with its neighbours.
            const auto& m=o.at;
            for(auto v:low[size_t(shape)]){const float px=v.x,py=v.y,pz=v.z,nx=v.nx,ny=v.ny,nz=v.nz;
                v.x=m.right.x*px+m.up.x*py+m.at.x*pz+m.pos.x;v.y=m.right.y*px+m.up.y*py+m.at.y*pz+m.pos.y;v.z=m.right.z*px+m.up.z*py+m.at.z*pz+m.pos.z;
                v.nx=m.right.x*nx+m.up.x*ny+m.at.x*nz;v.ny=m.right.y*nx+m.up.y*ny+m.at.y*nz;v.nz=m.right.z*nx+m.up.z*ny+m.at.z*nz;
                g.second.push_back(v);}
            g.first.trees.push_back(o);g.first.x0=std::min(g.first.x0,x);g.first.x1=std::max(g.first.x1,x);g.first.z0=std::min(g.first.z0,z);g.first.z1=std::max(g.first.z1,z);++count;
        }
        for(auto& kv:grid){kv.second.first.merged=std::make_unique<LitModel>(kv.second.second);blocks.push_back(std::move(kv.second.first));}
    }
    template<class Light> void draw(Light& lighting,float ex,float ez,bool shadow){
        rw::Matrix still;still.setIdentity();still.update();
        if(!shadow)lighting.beginLeaves();
        for(auto& b:blocks){
            const float dx=std::max({b.x0-ex,ex-b.x1,0.f}),dz=std::max({b.z0-ez,ez-b.z1,0.f}),d2=dx*dx+dz*dz;
            if(!shadow&&d2>farReach*farReach)continue;
            if(shadow||d2>nearReach*nearReach){lighting.draw(*b.merged,&still,shadow);continue;}
            for(auto& t:b.trees){const float x=t.x-ex,z=t.z-ez;
                lighting.draw(*(x*x+z*z<nearReach*nearReach?full:light)[size_t(t.shape)],&t.at,false);}
        }
        if(!shadow)lighting.endLeaves();
    }
};
