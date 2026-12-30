#pragma once
// One original low-poly batch per junction. The three colors are lenses, not light sources.
static std::vector<LitVertex> makeSignalMesh(const WorldLayout& world,const JunctionSignal& junction,bool backplates=false,bool servicePlates=false){
    std::vector<LitVertex> out,plates,access;
    const V3d steel{.29f,.33f,.32f},cap{.36f,.38f,.35f},casePaint{.11f,.13f,.125f},hood{.075f,.092f,.09f},foot{.31f,.30f,.28f};
    auto vertex=[&](V3d p,V3d n,V3d c,int mat){out.push_back({p.x,p.y,p.z,0,0,c.x,c.y,c.z,n.x,n.y,n.z,float(mat)});};
    auto tri=[&](V3d a,V3d b,V3d c,V3d tint,int mat){
        const auto normal=rw::normalize(rw::cross(rw::sub(b,a),rw::sub(c,a)));
        vertex(a,normal,tint,mat);vertex(b,normal,tint,mat);vertex(c,normal,tint,mat);
    };
    for(auto a:junction.entries){
        // Where traffic keeps right, the post and head stand on the other side of the same road.
        if(world.keepRight){const float sum=a.low+a.high;
            if(a.eastWest()){a.poleZ=sum-a.poleZ;a.headZ=sum-a.headZ;}else{a.poleX=sum-a.poleX;a.headX=sum-a.headX;}}
        const auto inward=a.along(),outward=rw::scale(inward,-1.f),across=rw::cross(V3d{0,1,0},outward);
        const auto ground=[&](float x,float z){return world.surface(x,z);};
        const V3d pole{a.poleX,ground(a.poleX,a.poleZ),a.poleZ};
        const V3d head{a.headX,pole.y+4.05f,a.headZ};
        const auto pt=[&](V3d o,float x,float y,float z){return rw::add(o,rw::add(rw::scale(across,x),rw::add({0,y,0},rw::scale(outward,z))));};
        auto quad=[&](V3d p,V3d q,V3d r,V3d s,V3d tint,int mat=8){tri(p,q,r,tint,mat);tri(r,s,p,tint,mat);};
        auto box=[&](V3d o,float x,float y,float z,V3d tint){
            const auto k=[&](float i,float j,float l){return pt(o,i*x,j*y,l*z);};
            quad(k(-1,-1,1),k(1,-1,1),k(1,1,1),k(-1,1,1),tint);
            quad(k(1,-1,-1),k(-1,-1,-1),k(-1,1,-1),k(1,1,-1),tint);
            quad(k(-1,1,1),k(1,1,1),k(1,1,-1),k(-1,1,-1),tint);
            quad(k(-1,-1,-1),k(1,-1,-1),k(1,-1,1),k(-1,-1,1),tint);
            quad(k(-1,-1,-1),k(-1,-1,1),k(-1,1,1),k(-1,1,-1),tint);
            quad(k(1,-1,1),k(1,-1,-1),k(1,1,-1),k(1,1,1),tint);
        };
        auto beam=[&](V3d start,V3d end,float r0,float r1,V3d tint){
            const auto dir=rw::normalize(rw::sub(end,start));
            const auto side=rw::normalize(rw::cross(std::abs(dir.y)>.9f?V3d{0,0,1}:V3d{0,1,0},dir));
            const auto up=rw::cross(dir,side);
            const auto ring=[&](V3d o,float t,float r){return rw::add(o,rw::add(rw::scale(side,r*std::cos(t)),rw::scale(up,r*std::sin(t))));};
            for(int i=0;i<8;i++){
                const float x=i*pi*.25f,y=(i+1)*pi*.25f;
                quad(ring(start,x,r0),ring(start,y,r0),ring(end,y,r1),ring(end,x,r1),tint);
            }
        };
        box(rw::add(pole,{0,.075f,0}),.23f,.075f,.23f,foot);
        beam(pole,rw::add(pole,{0,4.80f,0}),.115f,.079f,steel);
        const auto hi=rw::add(pole,{0,4.64f,0}),far=rw::add(head,{0,.61f,0});
        beam(hi,far,.076f,.062f,steel);
        beam(rw::add(pole,{0,4.29f,0}),rw::add(hi,rw::scale(rw::sub(far,hi),.26f)),.038f,.035f,steel);
        box(rw::add(head,{0,.55f,0}),.075f,.10f,.08f,cap);
        box(head,.255f,.51f,.135f,casePaint);
        for(int k=0;k<3;k++){
            const float y=.323f-k*.323f;
            const V3d lensCenter=pt(head,0.f,y,.151f);
            const V3d lensTint=k==0?V3d{.31f,.048f,.038f}:k==1?V3d{.26f,.15f,.036f}:V3d{.025f,.24f,.145f};
            const int material=18+3*int(a.eastWest())+k;
            const auto ring=[&](float t,float r,float z){return pt(lensCenter,std::cos(t)*r,std::sin(t)*r,z);};
            for(int i=0;i<12;i++){
                const float u=i*pi/6.f,v=(i+1)*pi/6.f;
                tri(pt(lensCenter,0,0,.022f),ring(u,.135f,.005f),ring(v,.135f,.005f),lensTint,material);
                quad(ring(u,.135f,.004f),ring(u,.164f,.002f),ring(v,.164f,.002f),ring(v,.135f,.004f),hood);
                if(i<6)quad(ring(u,.164f,.002f),ring(u,.166f,.167f),ring(v,.166f,.167f),ring(v,.164f,.002f),hood);
            }
        }
        if(backplates){
            // Matte steel behind the existing case; an ochre edge stays separate from the lamps.
            const auto start=out.size();
            box(pt(head,0,0,.082f),.352f,.586f,.019f,{.081f,.096f,.085f});
            const V3d edge{.50f,.349f,.112f};
            auto band=[&](float x0,float y0,float x1,float y1){
                quad(pt(head,x0,y0,.103f),pt(head,x1,y0,.103f),pt(head,x1,y1,.103f),pt(head,x0,y1,.103f),edge);
            };
            band(-.346f,-.577f,.346f,-.551f);band(-.346f,.551f,.346f,.577f);
            band(-.346f,-.551f,-.321f,.551f);band(.321f,-.551f,.346f,.551f);
            plates.insert(plates.end(),out.begin()+start,out.end());out.resize(start);
        }
        if(servicePlates){
            // Maintenance door faces the street. Its face and two captive fasteners do not emit light.
            const auto start=out.size();
            box(pt(pole,0,1.18f,.105f),.079f,.151f,.019f,{.19f,.218f,.204f});
            box(pt(pole,0,1.18f,.125f),.063f,.133f,.008f,{.36f,.378f,.34f});
            for(float y:{1.079f,1.281f}){
                quad(pt(pole,-.012f,y-.012f,.134f),pt(pole,.012f,y-.012f,.134f),
                     pt(pole,.012f,y+.012f,.134f),pt(pole,-.012f,y+.012f,.134f),{.09f,.111f,.10f});
            }
            access.insert(access.end(),out.begin()+start,out.end());out.resize(start);
        }
        // White line in the inbound lane, retaining a gap at the road center.
        const bool paintedHigh=a.inbound==2||a.inbound==(world.keepRight?1:3);
        const float mid=(a.low+a.high)*.5f;
        const float lo=paintedHigh?mid+.20f:a.low+.18f, hiEdge=paintedHigh?a.high-.18f:mid-.20f;
        const auto paint=[&](float edge,float along){const float x=a.eastWest()?along:edge,z=a.eastWest()?edge:along;return V3d{x,ground(x,z)+.026f,z};};
        const float loLine=a.line-.19f,hiLine=a.line+.19f;
        if(a.eastWest())quad(paint(lo,loLine),paint(hiEdge,loLine),paint(hiEdge,hiLine),paint(lo,hiLine),{.66f,.64f,.54f});
        else quad(paint(lo,loLine),paint(lo,hiLine),paint(hiEdge,hiLine),paint(hiEdge,loLine),{.66f,.64f,.54f});
    }
    out.insert(out.end(),plates.begin(),plates.end());
    out.insert(out.end(),access.begin(),access.end());
    return out;
}
