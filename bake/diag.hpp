#pragma once
// Breadcrumbs for a phone with no debugger: the next launch shows them if this one never got running.
#include <string>
#ifdef __ANDROID__
#include <SDL.h>
#include <dlfcn.h>
#include <fcntl.h>
#include <signal.h>
#include <string.h>
#include <ucontext.h>
#include <unistd.h>
namespace diag{
inline int fd=-1;
inline struct sigaction old[32];
inline void note(const char*s){if(fd>=0){(void)!write(fd,s,strlen(s));(void)!write(fd,"\n",1);}SDL_Log("%s",s);}
inline void hex(char*&p,unsigned long v){*p++='0';*p++='x';for(int s=60;s>=0;s-=4)*p++="0123456789abcdef"[(v>>s)&15];}
inline void crash(int sig,siginfo_t*info,void*context){
    char line[160],*p=line;const char*head="CRASH signal ";while(*head)*p++=*head++;
    *p++=char('0'+sig/10);*p++=char('0'+sig%10);
    const unsigned long pc=((ucontext_t*)context)->uc_mcontext.pc;Dl_info where{};
    *p++=' ';hex(p,pc);
    if(dladdr((void*)pc,&where)&&where.dli_fname){const char*n=strrchr(where.dli_fname,'/');n=n?n+1:where.dli_fname;*p++=' ';while(*n&&p<line+120)*p++=*n++;*p++='+';hex(p,pc-(unsigned long)where.dli_fbase);}
    *p=0;if(fd>=0){(void)!write(fd,line,strlen(line));(void)!write(fd,"\n",1);}
    sigaction(sig,&old[sig],nullptr); // the fault repeats into Android's own handler
}
inline void start(const std::string&assets){
    fd=open((assets+"/../last-start.txt").c_str(),O_WRONLY|O_APPEND|O_CREAT,0600);
    static char spare[1<<16];stack_t st{};st.ss_sp=spare;st.ss_size=sizeof spare;sigaltstack(&st,nullptr);
    struct sigaction a{};a.sa_sigaction=crash;a.sa_flags=SA_SIGINFO|SA_ONSTACK;
    for(int sig:{SIGSEGV,SIGABRT,SIGBUS,SIGFPE,SIGILL})sigaction(sig,&a,&old[sig]);
}
}
#else
namespace diag{inline void note(const char*){}inline void start(const std::string&){}}
#endif
