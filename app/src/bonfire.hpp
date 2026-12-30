#pragma once
#include <vector>
#include <cmath>
#include <fstream>
#include <string>
// Flames in the back-lot barrels: a few additive tongues and a warm pool on the ground, cheap enough for any level.
struct Bonfires{
    struct Point{float x,y,z,r,g,b,a;};
    std::vector<rw::V3d> at;GLuint program=0,vao=0,vbo=0;std::vector<Point> v;
    void load(const std::string& path){std::ifstream f(path);rw::V3d p{};while(at.size()<32&&f>>p.x>>p.y>>p.z)at.push_back(p);}
    static GLuint part(GLenum type,const char* source){GLuint s=glCreateShader(type);sourceShader(s,source);glCompileShader(s);return s;}
    void draw(rw::Camera* camera,float t,float night){
        if(at.empty())return;
        const auto eye=camera->getFrame()->matrix.pos,right=camera->getFrame()->matrix.right;v.clear();
        const auto put=[&](float x,float y,float z,float r,float g,float b,float a){v.push_back({x,y,z,r,g,b,a});};
        int n=0;
        for(const auto& p:at){
            ++n;const float dx=p.x-eye.x,dz=p.z-eye.z;if(dx*dx+dz*dz>70.f*70.f)continue;
            const float beat=.82f+.10f*std::sin(t*11.f+n)+.08f*std::sin(t*17.3f+n*2.f);
            for(int i=0;i<7;++i){
                const float ph=t*(5.f+i*.7f)+i*2.1f+n,h=(.30f+.22f*(.5f+.5f*std::sin(ph)))*(i<3?1.35f:1.f),off=(i-3)*.065f,sway=.07f*std::sin(ph*1.7f),w=.10f;
                const float bx=p.x+right.x*off,bz=p.z+right.z*off,g=i%2?.62f:.34f;
                put(bx-right.x*w,p.y-.06f,bz-right.z*w,1.f,g,.06f,.85f);put(bx+right.x*w,p.y-.06f,bz+right.z*w,1.f,g,.06f,.85f);put(bx+right.x*sway,p.y+h,bz+right.z*sway,1.f,.25f,.02f,.05f);
            }
            // the light it throws: a soft disc on the ground and a small one round the flames
            const float glow=(.07f+.38f*night)*beat;
            for(int i=0;i<16;++i){const float a=i*.3927f,b=(i+1)*.3927f,R=3.1f;
                put(p.x,.125f,p.z,1.f,.48f,.12f,glow);put(p.x+R*std::cos(a),.125f,p.z+R*std::sin(a),1.f,.3f,.05f,0.f);put(p.x+R*std::cos(b),.125f,p.z+R*std::sin(b),1.f,.3f,.05f,0.f);
                const float h=.75f;
                put(p.x,p.y+.15f,p.z,1.f,.5f,.1f,glow*.8f);put(p.x+right.x*h*std::cos(a),p.y+.15f+h*std::sin(a),p.z+right.z*h*std::cos(a),1.f,.3f,.05f,0.f);put(p.x+right.x*h*std::cos(b),p.y+.15f+h*std::sin(b),p.z+right.z*h*std::cos(b),1.f,.3f,.05f,0.f);
            }
        }
        if(v.empty())return;
        GLint oldProgram,oldVao,oldBuffer;glGetIntegerv(GL_CURRENT_PROGRAM,&oldProgram);glGetIntegerv(GL_VERTEX_ARRAY_BINDING,&oldVao);glGetIntegerv(GL_ARRAY_BUFFER_BINDING,&oldBuffer);
        const GLboolean blend=glIsEnabled(GL_BLEND),cull=glIsEnabled(GL_CULL_FACE),depth=glIsEnabled(GL_DEPTH_TEST);
        if(!program){
            const GLuint vs=part(GL_VERTEX_SHADER,"#version 330 core\nlayout(location=0) in vec3 p;layout(location=1) in vec4 c;uniform mat4 view,projection;out vec4 tone;void main(){tone=c;gl_Position=projection*view*vec4(p,1.);}");
            const GLuint fs=part(GL_FRAGMENT_SHADER,"#version 330 core\nin vec4 tone;out vec4 pixel;void main(){pixel=tone;}");
            program=glCreateProgram();glAttachShader(program,vs);glAttachShader(program,fs);glLinkProgram(program);glDeleteShader(vs);glDeleteShader(fs);
            glGenVertexArrays(1,&vao);glGenBuffers(1,&vbo);glBindVertexArray(vao);glBindBuffer(GL_ARRAY_BUFFER,vbo);
            glEnableVertexAttribArray(0);glVertexAttribPointer(0,3,GL_FLOAT,GL_FALSE,sizeof(Point),nullptr);
            glEnableVertexAttribArray(1);glVertexAttribPointer(1,4,GL_FLOAT,GL_FALSE,sizeof(Point),(void*)12);
        }
        glUseProgram(program);
        glUniformMatrix4fv(glGetUniformLocation(program,"view"),1,GL_FALSE,(const float*)&camera->devView);
        glUniformMatrix4fv(glGetUniformLocation(program,"projection"),1,GL_FALSE,(const float*)&camera->devProj);
        glBindVertexArray(vao);glBindBuffer(GL_ARRAY_BUFFER,vbo);glBufferData(GL_ARRAY_BUFFER,v.size()*sizeof(Point),v.data(),GL_STREAM_DRAW);
        glEnable(GL_BLEND);glBlendFunc(GL_SRC_ALPHA,GL_ONE);glDisable(GL_CULL_FACE);glEnable(GL_DEPTH_TEST);glDepthMask(GL_FALSE);
        glDrawArrays(GL_TRIANGLES,0,GLsizei(v.size()));
        glDepthMask(GL_TRUE);glBlendFunc(GL_SRC_ALPHA,GL_ONE_MINUS_SRC_ALPHA);
        if(!blend)glDisable(GL_BLEND);if(cull)glEnable(GL_CULL_FACE);if(!depth)glDisable(GL_DEPTH_TEST);
        glBindBuffer(GL_ARRAY_BUFFER,oldBuffer);glBindVertexArray(oldVao);glUseProgram(oldProgram);
    }
};
