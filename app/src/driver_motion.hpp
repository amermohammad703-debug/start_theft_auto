#pragma once
#include <map>
#include <string>
#include <unordered_map>
#include "gait.hpp"
// Motion that is identical between actors is loaded once and shared; each actor owns only its posed buffers.
// Far actors pose and draw a thinned copy of the same figure: corners within a cell, in both the standing
// and a mid-motion pose, become one, so limbs that move apart are never welded together.
template<size_t Frames> struct MorphMesh {
    struct Thin {
        std::vector<std::vector<uint32_t>> corner; // per batch: which full vertex each corner copies
        std::vector<std::vector<uint32_t>> used;   // per batch: the vertices that have to be posed
    };
    struct Data {
        std::vector<std::vector<LitVertex>> neutral;
        std::array<std::vector<int16_t>,Frames> poses;
        std::array<std::vector<int16_t>,2> guard;
        std::vector<size_t> first;
        std::array<Thin,2> thin; // middle distance, far and shadows
        std::vector<std::vector<uint32_t>> index; // once compacted: per batch, which vertex each corner is
    };
    static std::map<std::string,std::shared_ptr<Data>>& cache(){static std::map<std::string,std::shared_ptr<Data>> c;return c;}
    LitModel model;
    std::array<LitModel,2> light;
    std::shared_ptr<Data> data;
    std::string key;
    int lastA=-2,lastB=-2,lastLevel=0;float lastT=-1,lastIdle=0,lastGuard=0,lastStep=0;
    static std::vector<std::vector<LitVertex>>& scratch(){static std::vector<std::vector<LitVertex>> w;return w;}
    void loadGuard(const std::string& file){
        if(!data->guard[0].empty())return;
        const size_t count=data->poses[0].size()/6;
        std::ifstream anim(file,std::ios::binary);uint32_t h[3]={};anim.read((char*)h,sizeof h);
        if(!anim||h[0]!=0x314f4d50||h[1]!=data->guard.size()||h[2]!=count)throw std::runtime_error("Invalid guard motion header: "+file);
        for(auto& v:data->guard){v.resize(count*6);anim.read((char*)v.data(),v.size()*sizeof(int16_t));}
        if(!anim||anim.peek()!=EOF)throw std::runtime_error("Invalid guard motion payload: "+file);
    }
    MorphMesh(const std::string&path,const std::string&asset,const std::string&motion):model(path+"/"+asset),key(path+"/"+asset+"|"+motion){
        for(auto& b:model.batches)b.proxyCount=0;
        auto found=cache().find(key);if(found!=cache().end()){data=found->second;return;}
        data=std::make_shared<Data>();
        std::ifstream f(path+"/"+asset,std::ios::binary);
        f.seekg(8);size_t count=0;
        for(const auto&b:model.batches){
            uint32_t tex,n;f.read((char*)&tex,4);f.read((char*)&n,4);
            if(!f||tex!=b.texture||n!=uint32_t(b.count))throw std::runtime_error("Unexpected base pose topology");
            data->neutral.emplace_back(n);f.read((char*)data->neutral.back().data(),n*sizeof(LitVertex));data->first.push_back(count);count+=n;
        }
        std::ifstream anim(path+"/"+motion,std::ios::binary);uint32_t h[3]={};anim.read((char*)h,sizeof h);
        if(!f||!anim||h[0]!=0x314f4d50||h[1]!=data->poses.size()||h[2]!=count)throw std::runtime_error("Invalid actor motion asset");
        for(auto&v:data->poses){v.resize(count*6);anim.read((char*)v.data(),v.size()*sizeof(int16_t));}
        if(!anim||anim.peek()!=EOF)throw std::runtime_error("Invalid actor motion payload size");
        // One hair style hangs a lock across her whole face. Fold those triangles away so eyes and mouth show;
        // the vertex count stays, so every pose still lines up.
        if(asset=="market_walker.rwg")for(size_t b=0;b<model.batches.size();++b){
            if(model.batches[b].texture!=15)continue;
            auto& n=data->neutral[b];
            for(size_t i=0;i+2<n.size();i+=3){
                if((n[i].z+n[i+1].z+n[i+2].z)/3.f>=-.055f||(n[i].y+n[i+1].y+n[i+2].y)/3.f>=1.632f)continue;
                for(size_t k=1;k<3;++k){n[i+k]=n[i];for(auto& p:data->poses)std::copy_n(&p[(data->first[b]+i)*6],6,&p[(data->first[b]+i+k)*6]);}
            }
        }
        cache()[key]=data;
    }
    static float blend(float a,float b,float t){return a+(b-a)*t;}
    void restride(float reach){
        const std::string wide=key+"|"+std::to_string(reach);
        auto found=cache().find(wide);if(found!=cache().end()){data=found->second;lastA=-2;return;}
        data=std::make_shared<Data>(*data);data->thin={};cache()[wide]=data;
        auto& poses=data->poses;auto& neutral=data->neutral;
        const std::vector<int16_t>& idle=poses[Frames-1];const size_t count=idle.size()/6;
        std::vector<LitVertex> rest(count),out(count);std::vector<Gait::Weight> w(count);float top=0;
        for(size_t i=0;i<count;i++){const int16_t*p=&idle[i*6];auto&v=rest[i];v.x=p[0]*.0001f;v.y=p[1]*.0001f;v.z=p[2]*.0001f;v.nx=p[3]/32760.f;v.ny=p[4]/32760.f;v.nz=p[5]/32760.f;top=std::max(top,v.y);}
        const size_t skin=neutral.empty()?0:neutral[0].size();
        for(size_t i=0;i<count;i++)w[i]=Gait::weigh(rest[i].x,rest[i].y,top,i<skin);
        if(neutral.size()>1)Gait::keepArmsOffTrousers(rest.data()+skin,w.data()+skin,neutral[1].size(),top);
        const auto pack=[](float v,float k){return int16_t(std::lround(std::max(-32760.f,std::min(32760.f,v*k))));};
        for(size_t k=0;k+1<Frames;k++){
            const float low=Gait::bend(rest.data(),w.data(),out.data(),count,Gait::frame(float(k)/(Frames-1),0.f,reach,1.f),top);
            for(size_t i=0;i<count;i++){const auto&v=out[i];int16_t*p=&poses[k][i*6];p[0]=pack(v.x,10000);p[1]=pack(v.y-(low<1e8f?low:0.f),10000);p[2]=pack(v.z,10000);p[3]=pack(v.nx,32760);p[4]=pack(v.ny,32760);p[5]=pack(v.nz,32760);}
        }
        lastA=-2;
    }
    // The figures repeat every corner of every triangle. Keep each distinct one once: same pixels, a fifth
    // of the motion to hold and to animate. Call only after restride; nothing reshapes it afterwards.
    void compact(){
        if(!data->index.empty())return;
        const bool guarded=!data->guard[0].empty();
        std::vector<std::vector<LitVertex>> neutral;std::array<std::vector<int16_t>,Frames> poses;std::array<std::vector<int16_t>,2> guard;std::vector<size_t> first;
        size_t total=0;
        for(size_t b=0;b<data->neutral.size();++b){
            std::unordered_map<std::string,uint32_t> seen;neutral.emplace_back();first.push_back(total);data->index.emplace_back();
            std::string k;
            for(size_t i=0;i<data->neutral[b].size();++i){
                const size_t v=data->first[b]+i;
                k.assign(reinterpret_cast<const char*>(&data->neutral[b][i]),sizeof(LitVertex));
                for(const auto& p:data->poses)k.append(reinterpret_cast<const char*>(&p[v*6]),12);
                if(guarded)for(const auto& p:data->guard)k.append(reinterpret_cast<const char*>(&p[v*6]),12);
                const auto put=seen.emplace(k,uint32_t(neutral.back().size()));
                if(put.second){
                    neutral.back().push_back(data->neutral[b][i]);
                    for(size_t f=0;f<Frames;++f)poses[f].insert(poses[f].end(),&data->poses[f][v*6],&data->poses[f][v*6]+6);
                    if(guarded)for(size_t f=0;f<2;++f)guard[f].insert(guard[f].end(),&data->guard[f][v*6],&data->guard[f][v*6]+6);
                }
                data->index[b].push_back(put.first->second);
            }
            total+=neutral.back().size();
        }
        for(auto& v:poses)v.shrink_to_fit();
        data->neutral.swap(neutral);data->poses.swap(poses);data->guard.swap(guard);data->first.swap(first);
    }
    // Only figures being drawn close up hold a full-detail buffer on the graphics chip.
    bool full=true;
    void release(){
        if(!full)return;
        for(auto& b:model.batches){glBindBuffer(GL_ARRAY_BUFFER,b.vbo);glBufferData(GL_ARRAY_BUFFER,0,nullptr,GL_STREAM_DRAW);}
        full=false;lastA=-2;lastLevel=2;
    }
    // Builds the two thinned copies on first use, after any restride.
    void thin(){
        if(!light[0].batches.empty())return;
        compact();
        const bool fresh=data->thin[0].corner.empty();
        const auto& idle=data->poses[Frames-1];const auto& moving=data->poses[3];
        constexpr float cells[]{.035f,.08f}; // close-up only shows the full figure; these take over from 4.5 m and 14 m
        for(int level=0;level<2;++level){
            auto& t=data->thin[level];
            for(size_t b=0;b<data->neutral.size();++b){
                if(fresh){
                    const size_t n=data->neutral[b].size(),base=data->first[b];const int size=int(cells[level]*10000.f);
                    std::unordered_map<uint64_t,uint32_t> seen;std::vector<uint32_t> rep(n);
                    for(size_t i=0;i<n;++i){
                        uint64_t h=1469598103934665603ull;
                        for(const auto* pose:{&idle,&moving})for(int k=0;k<3;++k){const int v=(*pose)[(base+i)*6+k]+40000;h=(h^uint64_t(v/size))*1099511628211ull;}
                        rep[i]=seen.emplace(h,uint32_t(i)).first->second;
                    }
                    // The far copy is made from corners the middle copy already keeps, so posing one poses both.
                    if(level==1){const auto& fine=data->thin[0].corner[b];std::unordered_map<uint32_t,uint32_t> map_;
                        std::vector<uint32_t> firstOf(n,UINT32_MAX);
                        {const size_t size0=int(cells[0]*10000.f);std::unordered_map<uint64_t,uint32_t> mid;for(size_t i=0;i<n;++i){uint64_t h=1469598103934665603ull;for(const auto* pose:{&idle,&moving})for(int k=0;k<3;++k){const int v=(*pose)[(base+i)*6+k]+40000;h=(h^uint64_t(v/int(size0)))*1099511628211ull;}firstOf[i]=mid.emplace(h,uint32_t(i)).first->second;}}
                        for(auto& r:rep)r=firstOf[r];
                    }
                    t.corner.emplace_back();t.used.emplace_back();std::vector<char> mark(n,0);
                    const auto& ix=data->index[b];
                    for(size_t i=0;i+2<ix.size();i+=3){
                        const uint32_t a=rep[ix[i]],c=rep[ix[i+1]],d=rep[ix[i+2]];if(a==c||c==d||a==d)continue;
                        for(uint32_t v:{a,c,d}){t.corner.back().push_back(v);if(!mark[v]){mark[v]=1;t.used.back().push_back(v);}}
                    }
                }
                std::vector<LitVertex> verts;verts.reserve(t.corner[b].size());
                for(uint32_t v:t.corner[b])verts.push_back(data->neutral[b][v]);
                light[level].batches.push_back(LitModel::upload(model.batches[b].texture,verts));
                light[level].batches.back().proxyCount=0;
            }
        }
    }
    // level 0 poses the full figure, 1 the middle copy, 2 only the far one. Each also poses everything coarser.
    void select(int a,int b,float t,float idleMix=0,float guardMix=0,float stepMix=0,int level=0){
        if(a==lastA&&b==lastB&&t==lastT&&idleMix==lastIdle&&guardMix==lastGuard&&stepMix==lastStep&&level>=lastLevel)return;
        thin();
        lastA=a;lastB=b;lastT=t;lastIdle=idleMix;lastGuard=guardMix;lastStep=stepMix;lastLevel=level;
        const auto& neutral=data->neutral;const auto& poses=data->poses;const auto& guard=data->guard;
        full=full||level==0;
        auto& work=scratch();if(work.size()<neutral.size())work.resize(neutral.size());
        const bool plain=a>=0&&b>=0&&guardMix<=0;
        const float m=idleMix>0?idleMix:0.f,wa=(1.f-t)*(1.f-m),wb=t*(1.f-m);constexpr float ps=.0001f,ns=1.f/32760.f;
        for(size_t i=0;i<neutral.size();i++){
            work[i].resize(neutral[i].size());
            auto pose=[&](size_t j){
                const size_t v=data->first[i]+j;auto&q=work[i][j];const auto&p=neutral[i][j];
                if(plain){
                    const int16_t*l=&poses[a][v*6],*r=&poses[b][v*6],*idle=&poses[Frames-1][v*6];
                    q=p;
                    q.x=(l[0]*wa+r[0]*wb+idle[0]*m)*ps;q.y=(l[1]*wa+r[1]*wb+idle[1]*m)*ps;q.z=(l[2]*wa+r[2]*wb+idle[2]*m)*ps;
                    q.nx=(l[3]*wa+r[3]*wb+idle[3]*m)*ns;q.ny=(l[4]*wa+r[4]*wb+idle[4]*m)*ns;q.nz=(l[5]*wa+r[5]*wb+idle[5]*m)*ns;
                    return;
                }
                q=p;const int16_t*l=a<0?nullptr:&poses[a][v*6],*r=b<0?nullptr:&poses[b][v*6];
                auto get=[&](int k,float ref){const float step=k<3?.0001f:1.f/32760.f;float animated=blend(l?l[k]*step:ref,r?r[k]*step:ref,t);if(idleMix>0)animated=blend(animated,poses[Frames-1][v*6+k]*step,idleMix);
                    if(guardMix>0)animated=blend(animated,blend(guard[0][v*6+k]*step,guard[1][v*6+k]*step,stepMix),guardMix);
                    return animated;};
                q.x=get(0,p.x);q.y=get(1,p.y);q.z=get(2,p.z);q.nx=get(3,p.nx);q.ny=get(4,p.ny);q.nz=get(5,p.nz);
            };
            if(level==0){
                for(size_t j=0;j<neutral[i].size();++j)pose(j);
                const auto& ix=data->index[i];static std::vector<LitVertex> spread;spread.resize(ix.size());
                for(size_t j=0;j<ix.size();++j)spread[j]=work[i][ix[j]];
                glBindBuffer(GL_ARRAY_BUFFER,model.batches[i].vbo);
                glBufferData(GL_ARRAY_BUFFER,spread.size()*sizeof(LitVertex),spread.data(),GL_STREAM_DRAW);
            }else for(uint32_t j:data->thin[level-1].used[i])pose(j);
            static std::vector<LitVertex> out;
            for(int k=level<2?0:1;k<2;++k){
                const auto& corner=data->thin[k].corner[i];out.resize(corner.size());
                for(size_t j=0;j<corner.size();++j)out[j]=work[i][corner[j]];
                glBindBuffer(GL_ARRAY_BUFFER,light[k].batches[i].vbo);
                glBufferData(GL_ARRAY_BUFFER,out.size()*sizeof(LitVertex),out.data(),GL_STREAM_DRAW);
            }
        }
    }
    const LitModel& at(int level)const{return level<=0||light[0].batches.empty()?model:light[level-1];}
};
struct DriverMesh : MorphMesh<16> {
    explicit DriverMesh(const std::string& base):MorphMesh(base,"peter_driver.rwg","driver.motion"){}
    void steer(float angle){
        const int refs[]={0,1,2,3,4};float x=clamp(angle,-.565f,.565f)/.2825f+2.f;
        int i=std::min(int(x),3);select(refs[i],refs[i+1],x-i);
    }
    void doorway(float side,float progress){
        const int left[]={5,6,7,8,9,2},right[]={10,11,12,13,14,15,2};
        const float tl[]={0,.20f,.40f,.60f,.77f,.90f},tr[]={0,.20f,.37f,.52f,.65f,.79f,.94f};
        int n=side<0?6:7;auto refs=side<0?left:right;auto time=side<0?tl:tr;
        int j=0;while(j<n-2&&time[j+1]<progress)j++;
        float t=clamp((progress-time[j])/(time[j+1]-time[j]),0,1);
        select(refs[j],refs[j+1],t*t*(3-2*t));
    }
};
// Peter on foot: the standing figure bent at its joints for whatever pace he is going.
struct PeterGait {
    LitModel model;
    std::vector<std::vector<LitVertex>> rest,work;std::vector<std::vector<Gait::Weight>> weights;
    float lastPhase=-1,lastWeight=1,lastSpeed=-1,tall=1.83f;
    static std::vector<std::vector<LitVertex>> read(const std::string&file){
        std::ifstream f(file,std::ios::binary);uint32_t magic=0,n=0;f.read((char*)&magic,4);f.read((char*)&n,4);
        if(!f||magic!=0x32574752||n>128)throw std::runtime_error("Unsupported pose "+file);
        std::vector<std::vector<LitVertex>> out(n);
        for(auto&b:out){uint32_t tex=0,count=0;f.read((char*)&tex,4);f.read((char*)&count,4);if(!f||count>3000000)throw std::runtime_error("Invalid pose "+file);b.resize(count);f.read((char*)b.data(),count*sizeof(LitVertex));}
        if(!f)throw std::runtime_error("Truncated pose "+file);
        return out;
    }
    explicit PeterGait(const std::string&base,const std::string&asset="peter_idle.rwg"):model(base+"/"+asset){
        rest=read(base+"/"+asset);
        if(rest.size()!=model.batches.size())throw std::runtime_error("Pose topology differs");
        float top=0;for(const auto&b:rest)for(const auto&v:b)top=std::max(top,v.y);tall=top;
        for(const auto&b:rest){const bool skin=weights.empty();weights.emplace_back();for(const auto&v:b)weights.back().push_back(Gait::weigh(v.x,v.y,tall,skin));
            if(!skin){Gait::keepArmsOffTrousers(b.data(),weights.back().data(),b.size(),tall);
                if(weights.size()==2)Gait::splitSleeves(b.data(),weights.back().data(),b.size(),tall);}}
        work=rest;
        for(size_t i=0;i<model.batches.size();++i)lightShadow(i);
    }
    // His shadow is cast by a lighter copy: corners closer than about a shadow texel are joined once,
    // from the standing pose, and the same choice follows every step.
    std::vector<std::vector<uint32_t>> shadowIx;std::vector<LitVertex> shadowOut;
    void lightShadow(size_t i){
        auto& b=model.batches[i];b.proxyCount=0;shadowIx.resize(model.batches.size());
        std::unordered_map<uint64_t,uint32_t> cells;const auto cell=[](float v){return uint64_t(int64_t(std::floor(v/.045f))&0x1fffff);};
        const auto pick=[&](uint32_t k){const auto& v=rest[i][k];return cells.emplace((cell(v.x)<<42)|(cell(v.y)<<21)|cell(v.z),k).first->second;};
        auto& ix=shadowIx[i];ix.clear();
        for(uint32_t k=0;k+2<rest[i].size();k+=3){const uint32_t a=pick(k),c=pick(k+1),d=pick(k+2);if(a!=c&&c!=d&&a!=d)ix.insert(ix.end(),{a,c,d});}
        if(ix.empty()||ix.size()>=rest[i].size()*7/10){ix.clear();return;}
        glGenVertexArrays(1,&b.proxyVao);glBindVertexArray(b.proxyVao);
        glGenBuffers(1,&b.proxyVbo);glBindBuffer(GL_ARRAY_BUFFER,b.proxyVbo);
        const GLint sizes[]{3,2,3,3,1};const size_t offsets[]{0,3,5,8,11};
        for(GLuint j=0;j<5;j++){glEnableVertexAttribArray(j);glVertexAttribPointer(j,sizes[j],GL_FLOAT,GL_FALSE,sizeof(LitVertex),(const void*)(offsets[j]*sizeof(float)));}
        glBindVertexArray(0);b.proxyCount=GLsizei(ix.size());castShadow(i);
    }
    void castShadow(size_t i){
        if(i>=shadowIx.size()||shadowIx[i].empty())return;
        const auto& ix=shadowIx[i];shadowOut.resize(ix.size());for(size_t k=0;k<ix.size();++k)shadowOut[k]=work[i][ix[k]];
        glBindBuffer(GL_ARRAY_BUFFER,model.batches[i].proxyVbo);
        glBufferData(GL_ARRAY_BUFFER,shadowOut.size()*sizeof(LitVertex),shadowOut.data(),GL_STREAM_DRAW);
    }
    void addWristwatch(){
        // Strap and face share the left hand's rigid forearm weights.
        std::vector<LitVertex> watch;
        auto quad=[&](V3d a,V3d b,V3d c,V3d d,V3d rgb){
            const auto n=rw::normalize(rw::cross(rw::sub(b,a),rw::sub(c,a)));
            for(const auto& p:{a,b,c,a,c,d})watch.push_back({p.x,p.y,p.z,0,0,rgb.x,rgb.y,rgb.z,n.x,n.y,n.z,0});
        };
        const auto strap=[](int k,float y){const float a=k*2.f*pi/12.f;return V3d{-.239f+.028f*std::cos(a),y,-.073f+.039f*std::sin(a)};};
        for(int k=0;k<12;++k)quad(strap(k,.900f),strap(k+1,.900f),strap(k+1,.914f),strap(k,.914f),{.13f,.13f,.14f});
        const auto face=[&](float x,float halfY,float halfZ,V3d c){
            quad({x,.907f-halfY,-.073f-halfZ},{x,.907f-halfY,-.073f+halfZ},{x,.907f+halfY,-.073f+halfZ},{x,.907f+halfY,-.073f-halfZ},c);
        };
        face(-.270f,.020f,.021f,{.58f,.60f,.64f});
        face(-.271f,.016f,.017f,{.049f,.09f,.11f});
        quad({-.272f,.906f,-.080f},{-.272f,.906f,-.071f},{-.272f,.912f,-.071f},{-.272f,.912f,-.073f},{.70f,.79f,.82f});
        model.batches.push_back(LitModel::upload(0,watch));
        auto& b=model.batches.back();b.proxyCount=0;b.segs.clear();
        rest.push_back(watch);work.push_back(watch);weights.emplace_back();
        const auto w=Gait::weigh(-.239f,.907f,tall,true);
        weights.back().assign(watch.size(),w);
    }
    void action(const Gait::Frame& pose,bool plant){
        // Reaching and hands-behind-the-back move the arm far: only the sleeve may follow, or the
        // jacket's side is dragged out into a sheet between arm and body.
        Gait::Frame f=pose;f.split=1.f;
        float low=1e9f;
        for(size_t i=0;i<work.size();++i)if(!work[i].empty())low=std::min(low,Gait::bend(rest[i].data(),weights[i].data(),work[i].data(),work[i].size(),f,tall));
        for(size_t i=0;i<work.size();++i){
            if(plant&&low<1e8f)for(auto& v:work[i])v.y-=low;
            glBindBuffer(GL_ARRAY_BUFFER,model.batches[i].vbo);
            glBufferData(GL_ARRAY_BUFFER,work[i].size()*sizeof(LitVertex),work[i].data(),GL_STREAM_DRAW);
            castShadow(i);
        }
        lastPhase=-2.f;lastWeight=1.f;lastSpeed=-2.f;
    }
    // phase counts eighths of a stride; weight 0 is standing, 1 is moving; speed picks walk or run.
    void select(float phase,float weight,float speed){
        phase=std::fmod(phase/8.f,1.f);
        if(phase==lastPhase&&weight==lastWeight&&speed==lastSpeed)return;
        if(weight<=0&&lastWeight<=0)return;
        lastPhase=phase;lastWeight=weight;lastSpeed=speed;
        const float run=Gait::smooth((speed-2.4f)/1.6f),size=run>.5f?std::clamp(.62f+speed*.075f,.85f,1.08f):std::clamp(.55f+speed*.22f,.7f,1.05f);
        auto f=Gait::frame(phase,run,size,weight);
        // His arms hang a little clear of his sides, standing, walking and running; only the sleeves move.
        for(int s=0;s<2;++s)f.flare[s]=7.f*Gait::deg+f.flare[s]*.6f;
        float low=1e9f;
        for(size_t i=0;i<work.size();i++)if(!work[i].empty())low=std::min(low,Gait::bend(rest[i].data(),weights[i].data(),work[i].data(),work[i].size(),f,tall)+0.f);
        // Stand the lower sole on the ground, which also gives the rise and fall of each step.
        // Walking stands on the lower sole; running carries the hips level.
        const float planted=(low<1e8f?-std::min(low,.2f):0.f)*std::min(1.f,weight*4.f);
        const float lift=planted*(1.f-run*weight)+f.drop*run*weight;
        for(size_t i=0;i<work.size();i++){
            for(auto&v:work[i])v.y+=lift;
            glBindBuffer(GL_ARRAY_BUFFER,model.batches[i].vbo);
            glBufferData(GL_ARRAY_BUFFER,work[i].size()*sizeof(LitVertex),work[i].data(),GL_STREAM_DRAW);
            castShadow(i);
        }
    }
};
static rw::Matrix attach(const rw::Matrix& parent,V3d pivot,float radians,V3d axis,V3d shift={}){
    rw::Matrix r;r.setIdentity();auto neg=rw::scale(pivot,-1);r.translate(&neg);
    if(std::abs(radians)>.00001f)r.rotate(&axis,radians*180.f/pi);
    auto p=rw::add(pivot,shift);r.translate(&p);
    rw::V3d basis[]={r.right,r.up,r.at},out[3];rw::V3d::transformVectors(out,basis,3,&parent);
    rw::V3d pt;rw::V3d::transformPoints(&pt,&r.pos,1,&parent);
    r.right=out[0];r.up=out[1];r.at=out[2];r.pos=pt;return r;
}
