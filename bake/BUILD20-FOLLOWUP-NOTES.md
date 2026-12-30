Source-only batch after build 20 (no APK yet).
- Camera: on foot the eye height follows Peter and the swipe pitch only; obstructions shorten the arm (main.cpp).
- bake_infill.py ASSETS: removes leftover floor plates (flat brown lots, HARBOR road patch), adds two houses,
  writes world/backlot_infill.rwg and its mesh/block rows. Run after any backlots or corniche re-bake.
- rig_women.py ASSETS: marks arm vertices in world/women.bin and writes world/women.anim. Run after any
  women re-bake. Motion is in women.hpp and the mesh vertex shader (market_light.hpp).
- Next APK: bump versionCode, shown build number and patch marker; women.anim is already in the patch list.
- Women walk and react (women.hpp): pairs stroll, stop for Peter, speak voice_{hi,off}{1,2,3}.wav (Gemini TTS, 24 kHz mono).
  Cash starts at 0, +25 per bundle, over 100 gets the greeting. Saved in cash.txt next to clock.txt.
- HUD (city_map.hpp): health 100, armour 250 (display only, no damage system), 7-digit money.

## HUD restyle and fonts (source only, Dec 29, not in any APK)
- city_map.hpp: counters have no panel. Red heart/number with white edge, blue shield/number with white edge, black $ money with green edge, seven-segment (digital clock) figures.
- All other HUD/map text uses hud_font.hpp, baked by gen_font.py from Liberation Sans Bold (SIL Open Font License 1.1, Arial-metric equivalent). ui_sans.ttf is a subset of the same font for Android button/readout text; build-apk.sh patch list includes it.
- Painted signs on world props (police cruiser, newspaper box, bin stencil) keep block lettering.
- Checked: desktop 37 PASS, Android C++ syntax check and Java compile pass. Phone rendering not run.
- Weapon icon (Dec 29): square plate at 50% opacity left of the counters, as tall as both rows, with a fist (punches and kicks) until weapons exist. Drawn through CityMap::glass with constant-alpha blending.
- Later Dec 29: weapon plate moved to the RIGHT of the counters. Six wanted stars under the money (black, white edge; dark gold when lit, from the right). The existing one-level police chase lights one star and replaces the old radar badge when the counters are shown (test fixtures keep the badge). Android district banner moved to y=206 and radio text lowered to clear the block.
- Weapon plate is now upright (72x96 at 960x540), spanning both counter rows and the stars, with a larger fist.

## Island one grows: East Hills (source only, Dec 29, not in any APK)
- bake_east.py ASSETS (after the seafront bakes) writes world/east.rwg + east.txt: hill district south of Foundry East (ramps 0 to 9 m), winding road that forks and loops, poor alleys, ~150 houses, 8 walking people loops, plus coast walls and open sea round the whole city. build-apk.sh ships both files.
- maxWalkers 54 -> 66. lighting.seaView 2 = sea horizon all round.
- No parked or moving cars in East Hills yet.
- bake_islands.py is a held draft (bridge + beach island). NOT run and NOT loaded: island layout is not approved. bake_east.py borrows its helper functions.
- Checked: desktop 37 PASS, walk audit reaches the district, Android C++ syntax. Phone frame rate unrun.

## North Docks (source only, Dec 29)
- bake_port.py ASSETS (after bake_east.py) writes world/port.rwg + port.txt: service road loop north of Foundry East, 4 warehouses, containers, a gantry crane, fish stalls, 2 timber piers with boats, 3 parked cars, 8 people.
- East Hills has 1 parked car. No moving traffic in either new district (traffic loops are rectangles only).
- Limits: maxWalkers 70, maxParking 32, road links 384. walkerMeet is a bitset: without it main's stack overflowed on desktop with 70 walkers.
- Android SDL_main frame 2.28 MB (baseline 2.33 MB).

## Dense fill of island one (Dec 29)
- bake_dense.py (run after bake_east.py and bake_port.py, then bake_east.py again so scrub clears the lanes): world/dense.rwg, dense.txt, dense_paths.inc.
- Road rule from Amer (Dec 29 4:35 PM): highway 3+3 lanes (very wide), main road 2+2, street 1+1 (most common), in the plan and in the builds, island one included.
  The dense lanes are 2.3 to 3.2 m wide, so they do NOT meet this yet: widen streets and add the wide roads next.

## Road hierarchy, approved by Amer Dec 29 ("موافق"), no raised divider on the highway
- Stage 1 done: the shore road is the 3+3 highway (z -182..56), bake_highway.py ASSETS, run after every other seafront bake.
  It keeps untouched seafront.rwg/txt in world/pre_highway/. Two moving lanes each way carry traffic, kerb lanes hold parked cars.
- To do: main roads 2+2, streets 1+1, north end of the shore road (z>56 still narrow). Island one's cross highway from the plan too.
- Alley treatment (widen or footpaths) waits for Amer's answer.
- Stage 2 done: highway carries on up Harbor Hill (commit c0bc5bd), desktop 37 PASS.
- Waiting (asked Dec 29 4:50 PM via parent): cross highway route, A across the middle (cuts South Hill and East Hills) or B along the south shore.
  Preview /tmp/isl/routes.jpg. Main roads 2+2 follow that choice.

## Road plan stage 3: route B (approved "ممتاز" / "نفذ", Dec 29 5:45 PM)
- bake_south.py: 3+3 highway turns the south end of the shore road and runs the south shore (z=-200, x -24..196)
  on new land; one 2+2 main road at x=109.4 from z -189 to z -14, barrier near Foundry East (not yet joined).
  Older sheds/buildings in the main road removed; three waiting women moved to the cafe side. Pristine copies
  in assets world/pre_south/. No raised median. Alley treatment still unanswered, untouched.
- main.cpp: all four beach cars now use both lanes each way (shoreSpec(i)); two more cars on the south highway.
- city_map.hpp: docks rescaled so the map no longer crops a drivable edge.
- Desktop --test 37 PASS, walk audit reaches all points. Not Android-compiled, not run on a phone.
- Order: bake_east, bake_dense, bake_east, bake_highway, bake_south.

## Island on Amer's sketch (Dec 29 evening), stage 1
- Approved: his blue coast (about 1 km x 540 m), highway on his red line, 2+2 roads; city cuts + houses rebuilt,
  bridge at docks, old beach road becomes an ordinary street. Shore mix approved («تمام»): sand x3, quay at the
  inlet, cliffs, rocks. No ring highway, no south-shore highway.
- bake_island.py + island_geom.json: new land, shore dressing, highway and 2+2 roads OUTSIDE today's city box.
  Run after bake_east, bake_dense, bake_east, bake_highway, bake_south. world_layout loads island.txt first.
- bake_south.py now only lays the 2+2 main road; bake_east.py no longer draws the old city coast.
- city_map.hpp fits the whole island; the two south-highway cars are off (no traffic on the new roads yet).
- Stage 2: cuts through East Hills / north-east edge / docks bridge, restripe old beach road and remove the old
  beach strip, hills and houses on the new land, traffic on the highway.
- Desktop --test 37 PASS. Not Android-compiled, not run on a phone.

## Island stage 2: the cuts (source only)
bake_cut.py runs after bake_island.py (originals kept in world/pre_cut, safe to re-run). Highway through East Hills,
Harbor Hill and over the docks with retaining walls; 54 structures cleared; new ramp up Harbor Hill; old beach road
repainted 1+1 and inland sand removed; 17 houses. New "cut" record in world_layout.hpp. Desktop --test 37 PASS
(the test fixtures do not load the seafront files). Not Android-compiled or run on a phone.

## Island stage 3: land layout, towers, old beach road removed (source only)
bake_land.py (run from inside bake_cut.py): three hills (hfield records), 10 side streets that each join two roads,
625 houses, 420 trees, four towers as tower_a..d.rwg. main.cpp draws towers beyond 110 m shrunk toward the eye.
The straight beach road is gone; a narrow winding street passes the shops. Its four cars plus the two south cars
now drive the highway (highway_ring.hpp). Env-gated shore-road proofs in main.cpp describe the removed road and are
obsolete. Desktop --test 37 PASS. Not Android-compiled or run on a phone. Not yet: traffic on 2+2 and side streets.

## Build 21 (Dec 29, delivered)
- Small update https://gofile.io/d/IHT8B80B, 36,142,297 bytes, sha256 30278dc70346590ef76c33b897d0093e391cbb0912df86bf8522712d616108d8, versionCode 21, marker patched-21. Upload response in ../build21/ (holds the guest token). Build 20 link deleted.
- Added cargo port (bake_harbor.py, run by bake_land.py), red-line 2+2 roads, cut copies of foundry meshes in world/right, `drop` layout op, lamps removed by a road are skipped.
- Patch list must include every world file changed since the last build (compare mtimes before building).
- Desktop 37 PASS. Not run on a phone. New roads not test-driven, port quays not walked. Ramp A steep.
