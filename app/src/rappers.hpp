#pragma once
#include <memory>
#include <unordered_map>
#include "gait.hpp"
// The young men at the graffiti walls, rapping: nod, bounce and hand moves on a 90 BPM beat.
struct Rappers{
    static constexpr float bpm=90.f;
    struct Part{uint32_t part=0;std::vector<LitVertex> rest,now;std::vector<Gait::Weight> weights;std::unique_ptr<LitModel> model;};
    struct Man{float x,z,yaw,scale,phase,amp,tall;std::vector<Part> parts,far;};
    std::vector<Man> men;
    void load(const std::string& path){
        std::ifstream f(path,std::ios::binary);uint32_t n=0;
        if(!f.read((char*)&n,4)||n>64)return;
        for(uint32_t i=0;i<n;++i){
            Man m{};float head[6];uint32_t parts=0;
            if(!f.read((char*)head,24)||!f.read((char*)&parts,4)||parts>16)return;
            m.x=head[0];m.z=head[1];m.yaw=head[2];m.scale=head[3];m.phase=head[4];m.amp=head[5];
            for(uint32_t k=0;k<parts;++k){
                uint32_t h[3];if(!f.read((char*)h,12)||h[2]>60000||h[2]%3)return;
                Part p;p.part=h[1];p.rest.resize(h[2]);if(!f.read((char*)p.rest.data(),std::streamsize(h[2]*sizeof(LitVertex))))return;
                p.now=p.rest;p.model=std::make_unique<LitModel>();p.model->batches.push_back(LitModel::upload(h[0],p.rest));m.parts.push_back(std::move(p));
            }
            for(const auto& p:m.parts)for(const auto& v:p.rest)m.tall=std::max(m.tall,v.y);
            // The same jointing as Peter's, so sleeves and hands stay one arm.
            for(auto& p:m.parts){
                for(const auto& v:p.rest)p.weights.push_back(Gait::weigh(v.x,v.y,m.tall,p.part==0));
                // These thinned meshes join jacket to trousers, so sleeves are told apart by the clear gap beside the body.
                if(p.part==1)for(size_t i=0;i<p.rest.size();++i){
                    auto& w=p.weights[i];const float h=p.rest[i].y/m.tall,ax=std::abs(p.rest[i].x)/m.tall,edge=h>.75f?.105f:.116f;
                    w.arm=h>.45f?Gait::smooth((ax-edge)/.008f)*Gait::smooth((.825f-h)/.065f):0.f;
                    w.leg=(1.f-w.arm)*Gait::smooth((.550f-h)/.090f);w.upper=std::max(Gait::smooth((h-.49f)/.085f),w.arm);
                    w.runArm=w.arm;w.runLeg=w.leg;
                }
            }
            // Beyond a few metres a far simpler man does: corners closer than 6 cm become one.
            for(const auto& p:m.parts){
                Part q;q.part=p.part;std::unordered_map<uint64_t,size_t> seen;
                const auto key=[](const LitVertex&v){return (uint64_t(int(v.x/.06f)+512)<<40)|(uint64_t(int(v.y/.06f)+512)<<20)|uint64_t(int(v.z/.06f)+512);};
                for(size_t i=0;i+2<p.rest.size();i+=3){
                    size_t c[3];for(int k=0;k<3;++k)c[k]=seen.emplace(key(p.rest[i+k]),i+k).first->second;
                    const uint64_t a=key(p.rest[c[0]]),b=key(p.rest[c[1]]),d=key(p.rest[c[2]]);if(a==b||b==d||a==d)continue;
                    for(size_t j:c){q.rest.push_back(p.rest[j]);q.weights.push_back(p.weights[j]);}
                }
                if(q.rest.empty())continue;
                q.now=q.rest;q.model=std::make_unique<LitModel>();q.model->batches.push_back(LitModel::upload(p.model->batches[0].texture,q.rest));m.far.push_back(std::move(q));
            }
            men.push_back(std::move(m));
        }
    }
    static void pose(const Man& m,const Part& p,float t,std::vector<LitVertex>& out){
        const float beat=t*bpm/60.f*6.2831853f+m.phase,hit=std::max(0.f,std::sin(beat)),c=std::cos(m.yaw),s=std::sin(m.yaw);
        const auto turn=[](float& y,float& z,float pivot,float angle){const float dy=y-pivot,ca=std::cos(angle),sa=std::sin(angle),nz=z*ca+dy*sa;y=pivot+dy*ca-z*sa;z=nz;};
        Gait::Frame f;
        for(int k=0;k<2;++k){
            f.limb[k].shoulder=m.amp*(.40f+.40f*std::sin(beat*.5f+k*3.14159f));
            f.limb[k].elbow=m.amp*(1.15f+.55f*std::sin(beat+k*2.2f));
            f.flare[k]=.14f+.10f*m.amp*std::sin(beat*.5f+k*2.f);
        }
        f.twist=.10f*std::sin(beat*.5f);
        Gait::bend(p.rest.data(),p.weights.data(),out.data(),p.rest.size(),f,m.tall);
        const float nod=.26f*hit,bounce=.045f*std::abs(std::sin(beat*.5f)),neck=m.tall*.855f;
        for(size_t i=0;i<out.size();++i){
            auto v=out[i];
            if(p.rest[i].y>neck){turn(v.y,v.z,neck,nod);turn(v.ny,v.nz,0.f,nod);}
            if(v.y>.5f)v.y-=bounce*std::min(1.f,(v.y-.5f)*2.f);
            const float lx=v.x*m.scale,lz=v.z*m.scale,nx=v.nx,nz=v.nz;
            v.x=m.x+lx*c+lz*s;v.z=m.z-lx*s+lz*c;v.y=v.y*m.scale+.09f;v.nx=nx*c+nz*s;v.nz=-nx*s+nz*c;
            out[i]=v;
        }
    }
    template<class Light> void draw(Light& light,const rw::V3d eye,float t){
        rw::Matrix still;still.setIdentity();still.update();
        for(auto& m:men){
            const float dx=m.x-eye.x,dz=m.z-eye.z;if(dx*dx+dz*dz>48.f*48.f)continue;
            for(auto& p:dx*dx+dz*dz<7.f*7.f?m.parts:m.far){
                pose(m,p,t,p.now);auto& b=p.model->batches[0];b.segs.clear();b.proxyCount=0;b.count=int(p.now.size());
                glBindBuffer(GL_ARRAY_BUFFER,b.vbo);glBufferData(GL_ARRAY_BUFFER,p.now.size()*sizeof(LitVertex),p.now.data(),GL_STREAM_DRAW);
                light.draw(*p.model,&still,false);
            }
        }
    }
    // How near the closest group is, 0 far to 1 beside them.
    float near(float x,float z)const{float best=0;for(const auto& m:men){const float d=std::hypot(m.x-x,m.z-z);best=std::max(best,std::clamp((24.f-d)/20.f,0.f,1.f));}return best;}
};
