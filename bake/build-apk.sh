set -e
cd /tmp/salt-android
B=$PWD/android-ndk-r26d/toolchains/llvm/prebuilt/linux-x86_64/bin
T=$PWD/build-tools; [ -x $T/aapt2 ] || T=$(dirname $(find $PWD/build-tools -name aapt2 | head -1))
J=$PWD/android-33-ext5/android.jar; [ -f $J ] || J=$(find $PWD -maxdepth 3 -name android.jar | head -1)
bash build-librw.sh
rm -rf pkg; mkdir -p pkg/lib/arm64-v8a pkg/classes pkg/gen pkg/assets
$B/aarch64-linux-android24-clang++ -std=c++17 -O3 -DNDEBUG -DLIBRW_SDL2 -DRW_GL3 -shared -fPIC -Iapp/librw -ISDL2-2.30.9/include app/src/main.cpp -o pkg/lib/arm64-v8a/libmain.so obj/librw.a -Lbuild-sdl -lSDL2 -lGLESv3 -llog -landroid -static-libstdc++ -Wl,--no-undefined -Wl,-z,max-page-size=16384
cp build-sdl/libSDL2.so pkg/lib/arm64-v8a/
$B/llvm-strip pkg/lib/arm64-v8a/*.so
java -jar ecj.jar -source 1.8 -target 1.8 -bootclasspath $J:build-tools/core-lambda-stubs.jar -nowarn -d pkg/classes $(find app/java -name "*.java")
$T/d8 --release --min-api 24 --lib $J --output pkg $(find pkg/classes -name '*.class')
$T/aapt2 compile --dir app/res -o pkg/res.zip
$T/aapt2 link -o pkg/base.apk --manifest app/AndroidManifest.xml -I $J pkg/res.zip
cp -rL assets-next pkg/assets/game
# The radio songs travel in every package, stored uncompressed so the player can read them from it.
cp -r radio pkg/assets/radio
# Data changed since build 15; build 16 changed nothing since, so this covers updates over 15 or 16.
for f in world/trees.bin world/trees.txt world/occluders.txt world/hills.rwg world/hills.txt world/market_open_sea.rwg world/right/lantern_lane.rwg world/right/lantern_return.rwg world/right/foundry_east.rwg world/right/foundry_street.rwg world/right/foundry_life.rwg world/seafront.rwg world/seafront.txt world/terrace_ridge.rwg world/terrace_ridge.txt world/open.bin world/east.rwg world/east.txt world/port.rwg world/port.txt world/dense.rwg world/dense.txt world/south.rwg world/south.txt world/alleys.rwg world/alleys.txt world/foundry_east.rwg world/freight_road.rwg world/layout.txt world/southhill.rwg world/southhill.txt world/island.rwg world/island.txt world/tower_a.rwg world/tower_b.rwg world/tower_c.rwg world/tower_d.rwg world/backlots.rwg world/backlot_infill.rwg world/backlots.fire world/rappers.bin world/women.anim ui_sans.ttf voice_hi1.wav voice_hi2.wav voice_hi3.wav voice_off1.wav voice_off2.wav voice_off3.wav tex_71.png tex_6.png tex_12.png tex_18.png tex_24.png tex_34.png tex_44.png tex_52.png tex_60.png world/women.bin tex_72.png tex_73.png tex_74.png; do
  mkdir -p "$(dirname pkg/assets/patch/$f)"; cp assets-next/$f pkg/assets/patch/$f; echo $f >> pkg/assets/patch/files.txt
done
(cd pkg/assets/game && find . -type f | sed 's|^\./||' | sort) > pkg/assets/files.txt
# Info-ZIP's explicit -9 overrides -n. Store audio in a separate pass so AssetManager.openFd works.
(cd pkg && zip -q -9 -r base.apk classes.dex lib assets -x 'assets/radio/*.m4a' && zip -q -0 base.apk assets/radio/*.m4a)
$T/zipalign -f -p 4 pkg/base.apk pkg/aligned.apk
[ -f keys.jks ] || keytool -genkeypair -keystore keys.jks -storepass "${KEYSTORE_PASS:?set KEYSTORE_PASS}" -keypass "$KEYSTORE_PASS" -alias app -keyalg RSA -keysize 2048 -validity 10000 -dname CN=StartTheftAuto
$T/apksigner sign --ks keys.jks --ks-pass pass:"${KEYSTORE_PASS:?set KEYSTORE_PASS}" --out Start-theft-auto-0.1-librw.apk pkg/aligned.apk
(cd pkg && cp base.apk small.apk && zip -q -d small.apk 'assets/game/*' 'assets/files.txt')
$T/zipalign -f -p 4 pkg/small.apk pkg/small-aligned.apk
$T/apksigner sign --ks keys.jks --ks-pass pass:"${KEYSTORE_PASS:?set KEYSTORE_PASS}" --out Start-theft-auto-0.1-update-small.apk pkg/small-aligned.apk
$T/apksigner verify --print-certs Start-theft-auto-0.1-librw.apk | head -3
