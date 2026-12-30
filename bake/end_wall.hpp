#pragma once
#include <string_view>

// The south end of the apartment block by the start of Market Street: the big flat wall ahead of spawn.
// Drawn only in normal play, flush on the existing wall; nothing here collides.
namespace EndWall {
inline constexpr float left=.51f,right=5.47f,face=-9.8f,top=6.91f;
inline std::array<unsigned char,7> font(char c){
    switch(c){
        case 'H':return {17,17,17,31,17,17,17}; case 'A':return {14,17,17,31,17,17,17};
        case 'R':return {30,17,17,30,20,18,17}; case 'B':return {30,17,17,30,17,17,30};
        case 'O':return {14,17,17,17,17,17,14}; case 'T':return {31,4,4,4,4,4,4};
        case 'E':return {31,16,16,30,16,16,31}; case 'L':return {16,16,16,16,16,16,31};
        case 'S':return {15,16,16,14,1,1,30};
        default:return {};
    }
}
inline std::vector<LitVertex> mesh(){
    std::vector<LitVertex> out;out.reserve(2400);
    auto tri=[&](V3d a,V3d b,V3d c,V3d col,float mat){
        const auto n=rw::normalize(rw::cross(rw::sub(b,a),rw::sub(c,a)));
        for(auto p:{a,b,c})out.push_back({p.x,p.y,p.z,0,0,col.x,col.y,col.z,n.x,n.y,n.z,mat});
    };
    auto quad=[&](V3d a,V3d b,V3d c,V3d d,V3d col,float mat){tri(a,b,c,col,mat);tri(c,b,d,col,mat);};
    // z is how far the piece stands out from the wall.
    auto sheet=[&](float l,float b,float r,float t,float z,V3d col){z+=face;quad({l,b,z},{r,b,z},{l,t,z},{r,t,z},col,8);};
    auto box=[&](float l,float b,float r,float t,float d,V3d col){
        const float z=face,f=face+d;
        quad({l,b,f},{r,b,f},{l,t,f},{r,t,f},col,2);quad({l,b,z},{l,b,f},{l,t,z},{l,t,f},col,2);
        quad({r,b,f},{r,b,z},{r,t,f},{r,t,z},col,2);quad({l,t,f},{r,t,f},{l,t,z},{r,t,z},col,2);
        quad({l,b,z},{r,b,z},{l,b,f},{r,b,f},col,2);
    };
    const V3d stone{.66f,.56f,.43f},trim{.83f,.75f,.60f},iron{.17f,.19f,.20f},glass{.16f,.25f,.31f},sky{.33f,.47f,.56f};
    const V3d green{.10f,.30f,.27f},cream{.95f,.88f,.70f},red{.66f,.22f,.15f},warm{.78f,.58f,.30f},zinc{.52f,.54f,.52f};
    box(left,0,right,.62f,.07f,stone); box(left,.62f,right,.70f,.11f,trim);
    box(left,top-.24f,right,top-.04f,.16f,trim); box(left,top-.34f,right,top-.24f,.09f,stone);
    box(left,3.02f,right,3.14f,.08f,trim);
    // Two floors of sash windows with sills and lintels; a few curtains differ.
    int n=0;
    for(float y:{3.55f,5.05f})for(float x:{1.05f,2.45f,3.85f}){
        const float w=.82f,h=1.02f;
        box(x-.07f,y-.02f,x+w+.07f,y+h+.07f,.035f,trim);
        sheet(x,y+.05f,x+w,y+h,.042f,glass);
        sheet(x,y+h*.55f,x+w,y+h,.044f,sky);
        if(n%3==1)sheet(x+.03f,y+.08f,x+w*.42f,y+h-.03f,.046f,warm);
        if(n%4==2)sheet(x+.03f,y+h*.56f,x+w-.03f,y+h-.03f,.047f,cream);
        sheet(x+w*.48f,y+.05f,x+w*.52f,y+h,.050f,trim); sheet(x,y+h*.52f,x+w,y+h*.57f,.052f,trim);
        box(x-.13f,y-.10f,x+w+.13f,y,.14f,stone); box(x-.10f,y+h+.07f,x+w+.10f,y+h+.17f,.09f,stone);
        if(n==1||n==3){ // window air conditioner
            box(x+.14f,y+.02f,x+.68f,y+.36f,.30f,zinc);
            for(int i=0;i<4;++i)sheet(x+.19f,y+.08f+i*.065f,x+.63f,y+.105f+i*.065f,.302f,iron);
        }
        ++n;
    }
    // Painted ground-floor advertisement.
    sheet(.86f,.98f,5.10f,2.74f,.012f,cream); sheet(.94f,1.06f,5.02f,2.66f,.016f,green);
    sheet(.94f,1.06f,5.02f,1.56f,.018f,red);
    auto text=[&](std::string_view word,float cx,float b,float dx,float dy,V3d col){
        float l=cx-(word.size()*6.f-1.f)*dx*.5f;
        for(const char c:word){const auto f=font(c);for(int row=0;row<7;++row){
            int j=0;while(j<5){if((f[row]&(16>>j))==0){++j;continue;}
                const int k=j;while(j<5&&(f[row]&(16>>j)))++j;
                sheet(l+k*dx,b+(6-row)*dy,l+j*dx,b+(7-row)*dy,.022f,col);
            }
        }l+=dx*6.f;}
    };
    text("HARBOR",2.98f,1.80f,.104f,.106f,cream);
    text("BOAT STORES",2.98f,1.14f,.052f,.048f,cream);
    // Downpipe, brackets and a rooftop vent break up the right edge.
    box(5.22f,.02f,5.34f,top-.30f,.13f,iron);
    for(float y:{.9f,2.3f,3.9f,5.4f})box(5.19f,y,5.37f,y+.05f,.15f,zinc);
    box(5.16f,top-.46f,5.40f,top-.28f,.19f,iron);
    return out;
}
}
