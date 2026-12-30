#pragma once

// Two synchronized blades. Fixed game ticks keep the sweep independent of rendering.
struct WindshieldWipers {
    static constexpr int top=27, atRest=59, cycle=87;
    bool enabled=true;
    int tick=0;
    void step(bool toggle,bool inSedan,float drops){
        if(toggle&&inSedan)enabled=!enabled;
        if(!inSedan){tick=0;return;}
        if(!enabled||drops<.10f){
            // Finish the current sweep at the cowl; do not snap mid-stroke or start another.
            tick=tick>0&&tick<atRest-1?tick+1:0;
            return;
        }
        tick=(tick+1)%cycle;
    }
    float angle()const{
        const float u=tick<=top?float(tick)/top:tick<atRest?float(atRest-tick)/(atRest-top):0.f;
        // Smooth reversal at full extension and a short dwell at the base.
        return .037f+1.20f*(u*u*(3.f-2.f*u));
    }
};

// Plane follows the front glass from lower sill to upper edge. The strip is a solid
// three-dimensional silhouette, rubber under a slightly lighter pressed arm.
static constexpr rw::V3d wipeUp{0,.5625f,-.8268f},wipeNormal{0,.8268f,.5625f};
static constexpr std::array<float,2> wipePivots{-.635f,.065f};
static LitModel makeWindshieldBlade(){
    std::vector<LitVertex> verts;
    auto strip=[&](const std::array<rw::V3d,4>& p,rw::V3d n,rw::V3d shade){
        for(int k:{0,1,2,0,2,3})verts.push_back({p[k].x,p[k].y,p[k].z,0,0,shade.x,shade.y,shade.z,n.x,n.y,n.z,6.f});
    };
    auto piece=[&](float lo,float hi,float center,float w,float h,rw::V3d shade){
        const float l=center-w*.5f,r=center+w*.5f;
        strip({{{lo,l,h},{hi,l,h},{hi,r,h},{lo,r,h}}},{0,0,1},shade);
        strip({{{lo,l,0},{hi,l,0},{hi,l,h},{lo,l,h}}},{0,-1,0},rw::scale(shade,.66f));
        strip({{{lo,r,0},{lo,r,h},{hi,r,h},{hi,r,0}}},{0,1,0},rw::scale(shade,.74f));
        strip({{{hi,l,0},{hi,r,0},{hi,r,h},{hi,l,h}}},{1,0,0},rw::scale(shade,.62f));
    };
    piece(0,.417f,-.004f,.024f,.026f,{.24f,.26f,.27f});
    piece(.229f,.578f,.003f,.044f,.013f,{.095f,.106f,.110f});
    piece(.349f,.474f,.003f,.021f,.019f,{.18f,.20f,.22f});
    return LitModel(verts);
}
static rw::Matrix windshieldBladePose(const rw::Matrix& car,float x,float angle){
    const auto transform=[&](rw::V3d v){return rw::add(rw::scale(car.right,v.x),rw::add(rw::scale(car.up,v.y),rw::scale(car.at,v.z)));};
    const float c=std::cos(angle),s=std::sin(angle);
    rw::Matrix m;m.setIdentity();
    m.right=transform({c,wipeUp.y*s,wipeUp.z*s});
    m.up=transform({-s,wipeUp.y*c,wipeUp.z*c});
    m.at=transform(wipeNormal);
    m.pos=rw::add(car.pos,transform({x,1.041f,.925f}));
    m.flags=rw::Matrix::TYPEORTHONORMAL;
    return m;
}
