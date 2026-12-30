# Start theft auto

Android game (librw engine). Snapshot of the current source and game files.

- app/ : game source (app/src), Android Java and manifest, librw engine
- assets/ : game data the app loads, including the pre-bake originals
- bake/ : scripts that generate the map and models (run bake_cut.py, then bake_junctions.py, on assets/)
- build/ : build scripts (Android SDK/NDK paths are expected under /tmp/salt-android)
- audio-work/ : sound and radio working files and their credits

Not included: the APK signing key, passwords, tokens, built APKs and old experiment folders.
Signing needs your own keystore as keys.jks and KEYSTORE_PASS set in the environment.
