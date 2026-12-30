#pragma once
#include <cstdint>
#include <fstream>
#include <string>
#include <vector>
#include <cmath>
// Where his feet may go beyond the authored paving: wherever the meshes show ground and nothing stands on it.
// Baked from the visible geometry by bake_open.py (world/open.bin), with boxes pulled back to the walls they stand for.
struct OpenGround{
    int nx=0,nz=0;float x0=0,z0=0,cell=1;
    struct Trim{float from[6],to[6];};
    std::vector<Trim> trims;mutable std::vector<uint8_t> bits;
    bool load(const std::string& path){
        std::ifstream f(path,std::ios::binary);char magic[4]{};int head[3]{};float org[3]{};
        if(!f.read(magic,4)||std::string(magic,4)!="OPN1"||!f.read((char*)head,sizeof head)||!f.read((char*)org,sizeof org))return false;
        if(head[0]<=0||head[1]<=0||head[0]>8000||head[1]>8000||head[2]<0||head[2]>4000||!(org[2]>0))return false;
        trims.resize(size_t(head[2]));bits.resize((size_t(head[0])*head[1]+7)/8);
        if(!f.read((char*)trims.data(),std::streamsize(trims.size()*sizeof(Trim)))||!f.read((char*)bits.data(),std::streamsize(bits.size()))){trims.clear();bits.clear();return false;}
        nx=head[0];nz=head[1];x0=org[0];z0=org[1];cell=org[2];return true;
    }
    void fill(float x,float z,float r)const{
        for(float dx=-r;dx<=r;dx+=cell*.5f)for(float dz=-r;dz<=r;dz+=cell*.5f){
            const int i=int(std::floor((x+dx-x0)/cell)),j=int(std::floor((z+dz-z0)/cell));
            if(i<0||j<0||i>=nx||j>=nz||dx*dx+dz*dz>r*r)continue;
            const size_t k=size_t(j)*nx+i;bits[k/8]|=uint8_t(1u<<(k%8));
        }
    }
    bool at(float x,float z)const{
        const int i=int(std::floor((x-x0)/cell)),j=int(std::floor((z-z0)/cell));
        if(i<0||j<0||i>=nx||j>=nz)return false;
        const size_t k=size_t(j)*nx+i;return bits[k/8]>>(k%8)&1;
    }
};
