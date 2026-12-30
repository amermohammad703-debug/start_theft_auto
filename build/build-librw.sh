set -e
cd /tmp/salt-android
B=$PWD/android-ndk-r26d/toolchains/llvm/prebuilt/linux-x86_64/bin
for f in $(cd app/librw/src && find . -name '*.cpp' -o -name '*.c'); do
  o=obj/librw/$(echo ${f#./} | tr / _).o
  [ -f $o ] && [ $o -nt app/librw/src/$f ] && continue
  case $f in *.c) C="$B/aarch64-linux-android24-clang";; *) C="$B/aarch64-linux-android24-clang++ -std=c++17";; esac
  $C -c -O2 -fPIC -DNDEBUG -DRW_GL3 -DLIBRW_SDL2 -w -Iapp/librw -ISDL2-2.30.9/include app/librw/src/$f -o $o
done
$B/llvm-ar rcs obj/librw.a obj/librw/*.o
