set -e
cd /tmp/salt-android
mkdir -p obj/host
for f in $(cd app/librw/src && find . -name '*.cpp' -o -name '*.c'); do
  o=obj/host/$(echo ${f#./} | tr / _).o
  [ -f $o ] && [ $o -nt app/librw/src/$f ] && continue
  case $f in *.c) C=gcc;; *) C="g++ -std=c++17";; esac
  $C -c -O2 -DNDEBUG -DRW_GL3 -DLIBRW_SDL2 -w -Iapp/librw -isystem /tmp/renderware-license-test/sdl-headers/include app/librw/src/$f -o $o
done
ar rcs obj/librw-host.a obj/host/*.o
r=/tmp/renderware-license-test
g++ -std=c++17 -O1 -DNDEBUG -DLIBRW_SDL2 -DRW_GL3 -Iapp/librw -isystem "$r/sdl-headers/include" app/src/main.cpp -o market.desktop obj/librw-host.a -lm /usr/lib/x86_64-linux-gnu/libSDL2-2.0.so.0 /usr/lib/x86_64-linux-gnu/libGL.so.1
