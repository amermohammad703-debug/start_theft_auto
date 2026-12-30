#pragma once
#include <memory>
// The women of the back lots: they stroll in pairs, talk, wave at his car, and size up his wallet.
// A detailed model up close, a light one further off.
struct Women{
    struct One{
        float x,z;std::vector<std::unique_ptr<LitModel>> near,far;
        float facing=0,arm=1,wave=0,talk=0,head=0;int friendOf=-1;
        float homeX=0,homeZ=0,yaw=0,reach=0,dirX=0,dirZ=0,walked=0,stride=0,phase=0,speaks=0,rest=0;
        bool warm=false;int box=-1;
    };
    struct Bundle{float x,z,back;}; // cash lying about; back>0 while it is gone
    std::vector<One> all;std::vector<Bundle> bundles;std::unique_ptr<LitModel> note;
    int cash=0;std::string saved;
    static constexpr int rich=100,bundle=25;
    std::string line;float lineTime=0,quiet=0,last=-1.f,clock=0;
    int spoken=-1;float loudness=0; // a line to be voiced this frame: 0..2 friendly, 3..5 not
    void load(const std::string& path){
        std::ifstream f(path,std::ios::binary);uint32_t n=0;
        if(!f.read((char*)&n,4)||n>64)return;
        for(uint32_t i=0;i<n;++i){
            One w{};if(!f.read((char*)&w.x,4)||!f.read((char*)&w.z,4))return;
            for(auto* lod:{&w.near,&w.far}){
                uint32_t parts=0;if(!f.read((char*)&parts,4)||parts>16)return;
                for(uint32_t k=0;k<parts;++k){
                    uint32_t h[2];if(!f.read((char*)h,8)||h[1]>90000||h[1]%3)return;
                    std::vector<LitVertex> v(h[1]);if(!f.read((char*)v.data(),std::streamsize(h[1]*sizeof(LitVertex))))return;
                    lod->push_back(std::make_unique<LitModel>());lod->back()->batches.push_back(LitModel::upload(h[0],v));
                }
            }
            all.push_back(std::move(w));
        }
        std::ifstream a(path.substr(0,path.size()-3)+"anim",std::ios::binary);uint32_t m=0;
        if(a.read((char*)&m,4)&&m==all.size())for(auto& w:all){a.read((char*)&w.facing,4);a.read((char*)&w.arm,4);}
        // Whoever stands next to her is who she talks to.
        for(size_t i=0;i<all.size();++i){float best=2.6f;
            for(size_t j=0;j<all.size();++j){const float d=std::hypot(all[j].x-all[i].x,all[j].z-all[i].z);if(j!=i&&d<best){best=d;all[i].friendOf=int(j);}}}
        for(auto& w:all){w.homeX=w.x;w.homeZ=w.z;w.yaw=w.facing;}
    }
    void wallet(const std::string& file){
        saved=file;std::ifstream in(file);int kept=0;if(in>>kept&&kept>=0&&kept<=99999)cash=kept;
    }
    // Once, on the real streets: find each one's collision box, a clear stroll, and places for the money.
    bool ready=false;
    template<class Game> void settle(Game& game){
        ready=true;
        for(auto& w:all){
            for(size_t k=0;k<game.boxes.size();++k){const auto& b=game.boxes[k];
                if(std::abs(b.lo.x-(w.homeX-.2f))<.006f&&std::abs(b.lo.z-(w.homeZ-.2f))<.006f&&b.hi.x-b.lo.x<.5f){w.box=int(k);game.movers.push_back(k);break;}}
            // The baked walking mask has a hole where she used to stand; she moves now.
            if(game.opened)game.opened->fill(w.homeX,w.homeZ,.55f);
        }
        const auto park=[&](One& w,bool away){if(w.box<0)return;auto& b=game.boxes[size_t(w.box)];const float x=away?-900.f:w.x;b.lo.x=x-.2f;b.hi.x=x+.2f;b.lo.z=w.z-.2f;b.hi.z=w.z+.2f;};
        for(auto& w:all)park(w,true);
        const auto run=[&](const One& w,float dx,float dz){
            const float floor=game.surface(w.homeX,w.homeZ);float far=0;
            for(float l=.25f;l<=6.f;l+=.25f){const V3d q{w.homeX+dx*l,0,w.homeZ+dz*l};
                if(!game.clearStatic(q,.29f)||std::abs(game.surface(q.x,q.z)-floor)>.12f)break;far=l;}
            return far;
        };
        std::vector<bool> done(all.size());
        for(size_t i=0;i<all.size();++i){
            if(done[i])continue;auto& w=all[i];const int j=w.friendOf>=0&&!done[size_t(w.friendOf)]?w.friendOf:-1;
            float best=0,bx=0,bz=0;
            for(int k=0;k<16;++k){const float a=float(k)*.3927f,dx=std::sin(a),dz=std::cos(a);
                float l=run(w,dx,dz);if(j>=0)l=std::min(l,run(all[size_t(j)],dx,dz));
                if(l>best+.01f){best=l;bx=dx;bz=dz;}}
            const float l=std::max(0.f,best-.25f);
            w.reach=l;w.dirX=bx;w.dirZ=bz;done[i]=true;
            if(j>=0){auto& o=all[size_t(j)];o.reach=l;o.dirX=bx;o.dirZ=bz;done[size_t(j)]=true;}
        }
        for(auto& w:all)park(w,false);
        constexpr std::array<std::array<float,2>,8> spots{{{22.f,-99.f},{31.f,-106.f},{12.f,-101.5f},{38.f,-97.f},{19.f,-119.f},{33.f,-139.f},{49.f,-108.f},{13.f,-128.f}}};
        for(const auto& s:spots){
            bool placed=false;
            for(float r=0;r<3.f&&!placed;r+=.5f)for(int k=0;k<8&&!placed;++k){
                const V3d q{s[0]+r*std::sin(float(k)*.785f),0,s[1]+r*std::cos(float(k)*.785f)};
                if(game.clearStatic(q,.29f)){bundles.push_back({q.x,q.z,0.f});placed=true;}
            }
        }
        // A wrapped stack of green notes, built here so it needs no asset.
        std::vector<LitVertex> v;
        const auto slab=[&](float hx,float y0,float y1,float hz,float r,float g,float b){
            const float c[8][3]={{-hx,y0,-hz},{hx,y0,-hz},{hx,y1,-hz},{-hx,y1,-hz},{-hx,y0,hz},{hx,y0,hz},{hx,y1,hz},{-hx,y1,hz}};
            const int q[6][4]={{0,1,2,3},{5,4,7,6},{4,0,3,7},{1,5,6,2},{3,2,6,7},{4,5,1,0}};
            const float n[6][3]={{0,0,-1},{0,0,1},{-1,0,0},{1,0,0},{0,1,0},{0,-1,0}};
            for(int f=0;f<6;++f)for(int k:{0,1,2,0,2,3}){const float* p=c[q[f][k]];v.push_back({p[0],p[1],p[2],0,0,r,g,b,n[f][0],n[f][1],n[f][2],2.f});}
        };
        slab(.20f,0.f,.09f,.11f,.30f,.62f,.28f);slab(.045f,-.004f,.096f,.114f,.93f,.90f,.78f);slab(.06f,.09f,.101f,.05f,.62f,.84f,.52f);
        note=std::make_unique<LitModel>();note->batches.push_back(LitModel::upload(0,v));
    }
    template<class Game> void step(float t,Game& game){
        if(!ready){if(!game.opened)return;settle(game);}
        const float dt=last<0.f?0.f:std::min(.1f,std::max(0.f,t-last));const bool snap=last<0.f;last=t;clock+=dt;
        const bool driving=game.driving,onFoot=!game.driving&&!game.transfer;
        const V3d person=driving?game.car:game.person;
        spoken=-1;lineTime=std::max(0.f,lineTime-dt);quiet=std::max(0.f,quiet-dt);if(lineTime<=0.f)line.clear();
        for(auto& b:bundles){
            if(b.back>0.f){b.back-=dt;continue;}
            if(onFoot&&std::hypot(person.x-b.x,person.z-b.z)<.8f){
                b.back=150.f;cash=std::min(99999,cash+bundle);line="+$"+std::to_string(bundle);lineTime=1.6f;
                if(!saved.empty())std::ofstream(saved)<<cash;
            }
        }
        for(size_t i=0;i<all.size();++i){
            auto& w=all[i];const float ph=float(i)*2.399f;
            const float dx=person.x-w.x,dz=person.z-w.z,dist=std::hypot(dx,dz);
            const bool meet=onFoot&&dist<3.2f,car=driving&&dist<18.f;
            w.speaks=std::max(0.f,w.speaks-dt);w.rest=std::max(0.f,w.rest-dt);
            if(meet&&w.rest<=0.f&&quiet<=0.f){
                w.warm=cash>rich;w.speaks=2.8f;w.rest=14.f;quiet=3.f;
                line.clear();lineTime=0.f; // voice only, no written dialogue
                spoken=(w.warm?0:3)+int(i%3);loudness=clamp(1.2f-dist/5.f,.35f,1.f);
            }
            // Out and back along her stretch, stopping at each end; friends share the clock.
            const int lead=w.friendOf>=0?std::min<int>(int(i),w.friendOf):int(i);
            const float speed=.72f,leg=w.reach/speed,pause=7.f,cycle=2.f*(leg+pause);
            float want=0.f;
            if(w.reach>.6f){const float u=std::fmod(clock+float(lead)*5.3f,cycle);
                want=u<pause?0.f:u<pause+leg?(u-pause)*speed:u<2.f*pause+leg?w.reach:w.reach-(u-2.f*pause-leg)*speed;}
            float go=0.f;
            const float ahead=want>w.walked?1.f:-1.f;
            if(!meet&&!car&&w.speaks<=0.f&&std::abs(want-w.walked)>.02f&&dt>0.f){
                // Catch up at an easy pace after stopping for him.
                go=std::min(std::abs(want-w.walked),speed*1.15f*dt);
                const float nx=w.homeX+w.dirX*(w.walked+ahead*go),nz=w.homeZ+w.dirZ*(w.walked+ahead*go);
                if(std::hypot(person.x-nx,person.z-nz)<(driving?3.f:1.f))go=0.f;
                else{w.walked+=ahead*go;w.x=nx;w.z=nz;}
            }
            if(w.box>=0){auto& b=game.boxes[size_t(w.box)];b.lo.x=w.x-.2f;b.hi.x=w.x+.2f;b.lo.z=w.z-.2f;b.hi.z=w.z+.2f;}
            const float moving=go>.001f?1.f:0.f;
            w.stride+=(moving-w.stride)*std::min(1.f,dt*6.f);w.phase+=go*4.3f;
            float face=w.facing,wave=0.f,talk=0.f,head=.22f*std::sin(t*.31f+ph)+.12f*std::sin(t*.83f+ph*2.f);
            const float period=19.f+float(i%5)*2.3f;
            if(car||std::fmod(t+ph*3.f,period)<3.2f)wave=1.f;
            if(moving>0.f){face=std::atan2(w.dirX*ahead,w.dirZ*ahead);head*=.5f;}
            const auto bearing=[&](float x,float z){const float c=std::cos(w.yaw),s=std::sin(w.yaw);return std::atan2(x*c-z*s,x*s+z*c);};
            if(w.friendOf>=0){
                const auto& o=all[size_t(w.friendOf)];
                const bool mine=(std::fmod(t+float(lead)*3.1f,8.f)<4.f)==(int(i)<w.friendOf);
                talk=mine?.65f+.35f*std::sin(t*1.9f+ph):0.f;
                if(std::fmod(t+ph,11.f)<8.f)head=clamp(bearing(o.x-w.x,o.z-w.z),-.95f,.95f)+(mine?.06f*std::sin(t*4.f):.0f);
            }
            if(car)head=clamp(bearing(dx,dz),-1.f,1.f);
            if(meet){
                face=std::atan2(dx,dz);head=clamp(bearing(dx,dz),-.9f,.9f);wave=0.f;talk=0.f;
                if(w.speaks>0.f){if(w.warm){wave=w.speaks>1.4f?.75f:0.f;talk=.5f;}
                    else{talk=.9f;head=w.speaks<1.3f?.95f:head;}}
            }
            if(moving>0.f){wave=car?wave:0.f;talk*=.35f;}
            if(wave>0.f&&!meet)talk=0.f;
            const float k=snap?1.f:std::min(1.f,dt*4.5f);
            float turn=std::remainder(face-w.yaw,6.2831853f);w.yaw+=turn*(snap?1.f:std::min(1.f,dt*5.f));
            w.wave+=(wave-w.wave)*k;w.talk+=(talk-w.talk)*k;w.head+=(head-w.head)*k;
        }
    }
    template<class Light,class Game> void draw(Light& light,const rw::V3d eye,bool shadow,const Game& game){
        rw::Matrix pose;
        if(note)for(const auto& b:bundles){
            const float dx=b.x-eye.x,dz=b.z-eye.z;if(b.back>0.f||dx*dx+dz*dz>40.f*40.f||shadow)continue;
            const float a=last*1.6f+b.x;pose.setIdentity();
            pose.right={std::cos(a),0,-std::sin(a)};pose.at={std::sin(a),0,std::cos(a)};
            pose.pos={b.x,game.surface(b.x,b.z)+.28f+.06f*std::sin(last*2.4f+b.z),b.z};pose.update();
            light.draw(*note,&pose,false);
        }
        for(size_t i=0;i<all.size();++i){
            auto& w=all[i];
            const float dx=w.x-eye.x,dz=w.z-eye.z,d=dx*dx+dz*dz;if(d>75.f*75.f||(shadow&&d>30.f*30.f))continue;
            // The mesh was baked standing at home; carry it to where she is and turn it the way she faces.
            const float turn=w.yaw-w.facing,c=std::cos(turn),s=std::sin(turn);
            pose.setIdentity();pose.right={c,0,-s};pose.at={s,0,c};
            pose.pos={w.x-(w.homeX*c+w.homeZ*s),ready?game.surface(w.x,w.z)-game.surface(w.homeX,w.homeZ):0.f,w.z-(-w.homeX*s+w.homeZ*c)};
            pose.update();
            const float ph=float(i)*2.399f;
            if(!shadow)light.poseWoman({w.x,w.z,std::cos(w.yaw),std::sin(w.yaw),
                w.wave,w.head,w.talk,(1.f-w.stride)*(.030f*std::sin(last*.55f+ph)+.009f*std::sin(last*1.3f+ph*2.f)),
                w.arm,last+ph,w.phase,1.f},w.stride);
            for(auto& m:d<6.f*6.f?w.near:w.far)light.draw(*m,&pose,shadow);
            if(!shadow)light.poseWoman({},0.f);
        }
    }
};
