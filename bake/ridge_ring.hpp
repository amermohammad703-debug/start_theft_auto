#pragma once
// The one-way ring two cars drive on Terrace Ridge: the loop's centre line, closed, with a lane offset.
namespace RidgeRing {
struct Path {std::vector<std::array<float,2>> p;std::vector<float> at;float length=0.f;};
inline const Path& path(){
    static const Path ring=[]{
        static constexpr float k[][2]{{4.94f,111.9f},{12,105},{21,102},{31,105},{39,112},{43,121},{41,131},{34,139},{24,143},{14,141},{7,135},{3.6f,128},{.55f,121.1f},{.53f,115.5f}};
        constexpr int n=int(sizeof k/sizeof k[0]);Path out;
        for(int i=0;i<n;++i)for(int j=0;j<16;++j){
            const float t=j/16.f;std::array<float,2> q{};
            for(int c=0;c<2;++c){const float a=k[(i+n-1)%n][c],b=k[i][c],d=k[(i+1)%n][c],e=k[(i+2)%n][c];
                q[c]=.5f*(2*b+(d-a)*t+(2*a-5*b+4*d-e)*t*t+(3*b-a-3*d+e)*t*t*t);}
            out.p.push_back(q);
        }
        for(size_t i=0;i<out.p.size();++i){const auto a=out.p[i],b=out.p[(i+1)%out.p.size()];out.at.push_back(out.length);out.length+=std::hypot(b[0]-a[0],b[1]-a[1]);}
        return out;
    }();
    return ring;
}
// Position and heading at a distance round the ring. The lane sits on the same side as the shore road's traffic.
inline TrafficPose sample(float along,float lane=1.6f){
    const auto& r=path();float u=std::fmod(along,r.length);if(u<0)u+=r.length;
    const size_t n=r.p.size(),i=size_t(std::upper_bound(r.at.begin(),r.at.end(),u)-r.at.begin())-1;
    const float end=i+1<n?r.at[i+1]:r.length,t=(u-r.at[i])/std::max(.001f,end-r.at[i]);
    const auto tangent=[&](size_t j){const auto a=r.p[(j+n-1)%n],b=r.p[(j+1)%n];const float x=b[0]-a[0],z=b[1]-a[1],l=std::hypot(x,z);return std::array<float,2>{x/l,z/l};};
    const auto a=tangent(i),b=tangent((i+1)%n);
    float dx=a[0]+(b[0]-a[0])*t,dz=a[1]+(b[1]-a[1])*t;const float l=std::hypot(dx,dz);dx/=l;dz/=l;
    const auto p=r.p[i],q=r.p[(i+1)%n];
    return {{p[0]+(q[0]-p[0])*t+dz*lane,0.f,p[1]+(q[1]-p[1])*t-dx*lane},{dx,0.f,dz},std::atan2(dx,dz)};
}
}
