#pragma once
#include <cmath>
#include <algorithm>
#include <vector>
// The sea in bad weather: the surface rises and rolls around the swimmer. Calm water stays the flat baked sea
// (he only bobs gently in it); rough is the rain strength, 0..1.
namespace Swell {
constexpr float level=-.40f,shore=-70.f;
// Height above the flat sea at a point, t in seconds.
inline float height(float x,float z,float t,float rough){
    const float beach=std::clamp((shore-x)/6.f,0.f,1.f);
    const float roll=std::sin(x*.78f+z*.26f+t*2.0f)*.24f+std::sin(x*-.36f+z*.95f+t*2.7f)*.15f+std::sin(x*1.9f+z*1.5f+t*4.1f)*.055f;
    return beach*rough*(.16f+roll*.34f); // crests stay below the land at every weather
}
// What his body follows: the swell, or a small lazy bob in calm water.
inline float bob(float x,float z,float t,float rough){return height(x,z,t,rough)+(1.f-rough)*std::sin(t*2.1f+x*.4f)*.028f;}
// A grid of water round (cx,cz), easing back into the flat sea at its edges. Only where there is sea:
// cells touching land are left out and the waves die away towards every coast, not just the western line.
template<class Vertex,class Wet> void patch(std::vector<Vertex>& out,float cx,float cz,float t,float rough,Wet wet){
    constexpr int n=48;constexpr float step=1.5f,half=n*step*.5f;
    const float x0=std::floor(cx/step)*step-half,z0=std::floor(cz/step)*step-half;
    // How far each grid point is from land, 0 at the coast to 1 in open water. Worked out only when the grid moves.
    static float open[n+1][n+1];static float atx=1e9f,atz=1e9f;
    if(atx!=x0||atz!=z0){atx=x0;atz=z0;
        for(int i=0;i<=n;++i)for(int j=0;j<=n;++j){
            const float x=x0+i*step,z=z0+j*step;float v=wet(x,z)?1.f:0.f;
            for(const float r:{2.f,4.5f,8.f}){if(v<=0.f)break;
                for(int k=0;k<8;++k)if(!wet(x+r*std::cos(k*.785398f),z+r*std::sin(k*.785398f))){v=std::min(v,r<3.f?0.f:r<5.f?.35f:.7f);break;}}
            open[i][j]=v;}}
    float h[n+1][n+1];
    for(int i=0;i<=n;++i)for(int j=0;j<=n;++j){
        const float x=x0+i*step,z=z0+j*step;
        const float edge=std::clamp((half-std::max(std::abs(x-cx),std::abs(z-cz))-1.5f)/9.f,0.f,1.f);
        h[i][j]=level+.004f+height(x,z,t,rough)*edge*open[i][j];}
    out.clear();out.reserve(n*n*6);
    for(int i=0;i<n;++i)for(int j=0;j<n;++j){
        if(x0+(i+1)*step>shore)continue;
        if(open[i][j]+open[i+1][j]+open[i][j+1]+open[i+1][j+1]<=0.f)continue; // flat sea or land here already
        if(!wet(x0+i*step,z0+j*step)||!wet(x0+(i+1)*step,z0+j*step)||!wet(x0+i*step,z0+(j+1)*step)||!wet(x0+(i+1)*step,z0+(j+1)*step))continue;
        const auto v=[&](int a,int b){
            const float dx=(h[std::min(a+1,n)][b]-h[std::max(a-1,0)][b])/(2*step),dz=(h[a][std::min(b+1,n)]-h[a][std::max(b-1,0)])/(2*step),l=std::sqrt(dx*dx+1.f+dz*dz);
            return Vertex{x0+a*step,h[a][b],z0+b*step,0,0,.10f,.33f,.40f,-dx/l,1.f/l,-dz/l,30.f};};
        for(auto q:{v(i,j),v(i,j+1),v(i+1,j),v(i+1,j),v(i,j+1),v(i+1,j+1)})out.push_back(q);
    }
}
}
