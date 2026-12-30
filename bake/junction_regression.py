#!/usr/bin/env python3
"""Run focused junction images/timing and the active world regressions in X11."""
import os,sys,subprocess as sp,shutil
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
source=Path(__file__).resolve().parents[1];root=Path(sys.argv[1]).resolve();root.mkdir(parents=True,exist_ok=True);mode=sys.argv[2]
common={'LP_NUM_THREADS':'1','SDL_AUDIODRIVER':'dummy','SDL_VIDEODRIVER':'x11','MARKET_SERVICE_DELAY':'330'}
focus={'MARKET_JUNCTION_PROOF':'1','MARKET_JUNCTION_ONLY':'1'}
visuals='MARKET_TAILLIGHT_PROOF MARKET_HEADLIGHT_PROOF MARKET_DUSK_PROOF MARKET_SIGNAL_PROOF'.split()
maps='MARKET_CITY_MAP_PROOF MARKET_MINIMAP_PROOF MARKET_DESTINATION_PROOF MARKET_DOCK_RETURN_PROOF MARKET_HARBOR_WALKWAY_PROOF MARKET_ARRIVAL_PROOF MARKET_FREIGHT_PROOF MARKET_COOPER_PROOF MARKET_BEACON_PROOF'.split()
delays=(0,135,260,330,400,540,720,1080,1530)
if mode=='proof': tasks=[('proof',focus,True)]
elif mode in ('east-walk','east-walk-bench'):
    tasks=[(mode,{'MARKET_EAST_WALK_PROOF':'1','MARKET_EAST_WALK_ONLY':'1',**({'MARKET_EAST_WALK_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('rain-proof','rain-bench'):
    tasks=[(mode,{'MARKET_RAIN_PROOF':'1','MARKET_RAIN_ONLY':'1',**({'MARKET_RAIN_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('utility-proof','utility-bench'):
    tasks=[(mode,{'MARKET_REVERSE_HAZARD_PROOF':'1','MARKET_REVERSE_HAZARD_ONLY':'1',**({'MARKET_REVERSE_HAZARD_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('cruiser-reverse-proof','cruiser-reverse-bench'):
    tasks=[(mode,{'MARKET_CRUISER_REVERSE_PROOF':'1',**({'MARKET_CRUISER_REVERSE_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('blip-proof','blip-bench'):
    tasks=[(mode,{'MARKET_BLIP_PROOF':'1',**({'MARKET_BLIP_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('wanted-proof','wanted-bench'):
    tasks=[(mode,{'MARKET_WANTED_PROOF':'1',**({'MARKET_WANTED_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('pursuit-proof','pursuit-bench'):
    tasks=[(mode,{'MARKET_PURSUIT_PROOF':'1',**({'MARKET_PURSUIT_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('cruiser-proof','cruiser-bench'):
    tasks=[(mode,{'MARKET_CRUISER_PROOF':'1',**({'MARKET_CRUISER_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('tire-proof','tire-bench'):
    tasks=[(mode,{'MARKET_TIRE_PROOF':'1',**({'MARKET_TIRE_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('smoke-proof','smoke-bench'):
    tasks=[(mode,{'MARKET_ENGINE_SMOKE_PROOF':'1',**({'MARKET_ENGINE_SMOKE_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('damage-proof','damage-bench'):
    tasks=[(mode,{'MARKET_DAMAGE_PROOF':'1',**({'MARKET_DAMAGE_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('hubcap-proof','hubcap-bench'):
    tasks=[(mode,{'MARKET_HUBCAP_PROOF':'1',**({'MARKET_HUBCAP_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('alarm-proof','alarm-bench'):
    tasks=[(mode,{'MARKET_PARK_ALARM_PROOF':'1',**({'MARKET_PARK_ALARM_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('flinch-proof','flinch-bench'):
    tasks=[(mode,{'MARKET_FLINCH_PROOF':'1',**({'MARKET_FLINCH_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('litter-proof','litter-bench'):
    tasks=[(mode,{'MARKET_LITTER_PROOF':'1',**({'MARKET_LITTER_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('pigeon-proof','pigeon-bench'):
    tasks=[(mode,{'MARKET_PIGEON_PROOF':'1',**({'MARKET_PIGEON_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('steam-proof','steam-bench'):
    tasks=[(mode,{'MARKET_STEAM_PROOF':'1',**({'MARKET_STEAM_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('hydrant-proof','hydrant-bench'):
    tasks=[(mode,{'MARKET_HYDRANT_PROOF':'1',**({'MARKET_HYDRANT_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('fence-proof','fence-bench'):
    tasks=[(mode,{'MARKET_FENCE_PROOF':'1',**({'MARKET_FENCE_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('pole-proof','pole-bench'):
    tasks=[(mode,{'MARKET_POLE_PROOF':'1',**({'MARKET_POLE_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('impact-proof','impact-bench'):
    tasks=[(mode,{'MARKET_IMPACT_PROOF':'1',**({'MARKET_IMPACT_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('billboard-proof','billboard-bench'):
    tasks=[(mode,{'MARKET_BILLBOARD_PROOF':'1',**({'MARKET_BILLBOARD_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('alley-proof','alley-bench'):
    tasks=[(mode,{'MARKET_ALLEY_PROOF':'1',**({'MARKET_ALLEY_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('refuse-stencil-proof','refuse-stencil-bench'):
    tasks=[(mode,{'MARKET_REFUSE_STENCIL_PROOF':'1',**({'MARKET_REFUSE_STENCIL_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('reverse-readout-proof','reverse-readout-bench'):
    tasks=[(mode,{'MARKET_REVERSE_READOUT_PROOF':'1',**({'MARKET_REVERSE_READOUT_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('speed-hud-proof','speed-hud-bench'):
    tasks=[(mode,{'MARKET_SPEED_HUD_PROOF':'1',**({'MARKET_SPEED_HUD_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('district-title-proof','district-title-bench'):
    tasks=[(mode,{'MARKET_DISTRICT_TITLE_PROOF':'1',**({'MARKET_DISTRICT_TITLE_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('billboard-braces-proof','billboard-braces-bench'):
    tasks=[(mode,{'MARKET_BILLBOARD_BRACES_PROOF':'1',**({'MARKET_BILLBOARD_BRACES_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('billboard-anchors-proof','billboard-anchors-bench'):
    tasks=[(mode,{'MARKET_BILLBOARD_ANCHORS_PROOF':'1',**({'MARKET_BILLBOARD_ANCHORS_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('carton-labels-proof','carton-labels-bench'):
    tasks=[(mode,{'MARKET_CARTON_LABELS_PROOF':'1',**({'MARKET_CARTON_LABELS_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('city-air-proof','city-air-bench'):
    tasks=[(mode,{'MARKET_CITY_AIR_PROOF':'1',**({'MARKET_CITY_AIR_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode=='sea-proof':
    tasks=[(mode,{'MARKET_SEA_PROOF':'1'},True)]
elif mode=='thud-proof':
    tasks=[(mode,{'MARKET_IMPACT_PROOF':'1'},True)]
elif mode=='gait-proof':
    tasks=[(mode,{'MARKET_GAIT_PROOF':'1'},True)]
elif mode=='chase-proof':
    tasks=[(mode,{'MARKET_CHASE_PROOF':'1'},True)]
elif mode=='susp-proof':
    tasks=[(mode,{'MARKET_SUSP_PROOF':'1'},True)]
elif mode=='motion-proof':
    tasks=[(mode,{'MARKET_MOTION_PROOF':'1'},True)]
elif mode in ('cars-proof','cars-bench'):
    tasks=[(mode,{'MARKET_CARS_PROOF':'1',**({'MARKET_CARS_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('surfaces-proof','surfaces-bench'):
    tasks=[(mode,{'MARKET_SURFACES_PROOF':'1',**({'MARKET_SURFACES_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('horizon-proof','horizon-bench'):
    tasks=[(mode,{'MARKET_HORIZON_PROOF':'1',**({'MARKET_HORIZON_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('roads-proof','roads-bench'):
    tasks=[(mode,{'MARKET_ROADS_PROOF':'1',**({'MARKET_ROADS_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('windows-proof','windows-bench'):
    tasks=[(mode,{'MARKET_WINDOWS_PROOF':'1',**({'MARKET_WINDOWS_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('daydepth-proof','daydepth-bench'):
    tasks=[(mode,{'MARKET_DAYDEPTH_PROOF':'1',**({'MARKET_DAYDEPTH_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('nightlife-proof','nightlife-bench'):
    tasks=[(mode,{'MARKET_NIGHTLIFE_PROOF':'1',**({'MARKET_NIGHTLIFE_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('people-proof','people-bench'):
    tasks=[(mode,{'MARKET_PEOPLE_PROOF':'1',**({'MARKET_PEOPLE_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('greenery-proof','greenery-bench'):
    tasks=[(mode,{'MARKET_GREENERY_PROOF':'1',**({'MARKET_GREENERY_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('vehicles-proof','vehicles-bench'):
    tasks=[(mode,{'MARKET_VEHICLES_PROOF':'1',**({'MARKET_VEHICLES_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('facades-proof','facades-bench'):
    tasks=[(mode,{'MARKET_FACADES_PROOF':'1',**({'MARKET_FACADES_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('daylight-proof','daylight-bench'):
    tasks=[(mode,{'MARKET_DAYLIGHT_PROOF':'1',**({'MARKET_DAYLIGHT_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('wet-glow-proof','wet-glow-bench'):
    tasks=[(mode,{'MARKET_WET_GLOW_PROOF':'1',**({'MARKET_WET_GLOW_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('street-materials-proof','street-materials-bench'):
    tasks=[(mode,{'MARKET_STREET_MATERIALS_PROOF':'1',**({'MARKET_STREET_MATERIALS_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('planter-soil-proof','planter-soil-bench'):
    tasks=[(mode,{'MARKET_PLANTER_SOIL_PROOF':'1',**({'MARKET_PLANTER_SOIL_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('foundry-paint-proof','foundry-paint-bench'):
    tasks=[(mode,{'MARKET_FOUNDRY_PAINT_PROOF':'1',**({'MARKET_FOUNDRY_PAINT_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('yard-patch-proof','yard-patch-bench'):
    tasks=[(mode,{'MARKET_YARD_PATCH_PROOF':'1',**({'MARKET_YARD_PATCH_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('radar-driver-proof','radar-driver-bench'):
    tasks=[(mode,{'MARKET_RADAR_DRIVER_PROOF':'1',**({'MARKET_RADAR_DRIVER_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('sign-rivets-proof','sign-rivets-bench'):
    tasks=[(mode,{'MARKET_SIGN_RIVETS_PROOF':'1',**({'MARKET_SIGN_RIVETS_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('bollard-wear-proof','bollard-wear-bench'):
    tasks=[(mode,{'MARKET_BOLLARD_WEAR_PROOF':'1',**({'MARKET_BOLLARD_WEAR_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('crate-nails-proof','crate-nails-bench'):
    tasks=[(mode,{'MARKET_CRATE_NAILS_PROOF':'1',**({'MARKET_CRATE_NAILS_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('crate-straps-proof','crate-straps-bench'):
    tasks=[(mode,{'MARKET_CRATE_STRAPS_PROOF':'1',**({'MARKET_CRATE_STRAPS_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('dumpster-forks-proof','dumpster-forks-bench'):
    tasks=[(mode,{'MARKET_DUMPSTER_FORKS_PROOF':'1',**({'MARKET_DUMPSTER_FORKS_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('dumpster-grips-proof','dumpster-grips-bench'):
    tasks=[(mode,{'MARKET_DUMPSTER_GRIPS_PROOF':'1',**({'MARKET_DUMPSTER_GRIPS_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('grate-rim-proof','grate-rim-bench'):
    tasks=[(mode,{'MARKET_GRATE_RIM_PROOF':'1',**({'MARKET_GRATE_RIM_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('district-seam-proof','district-seam-bench'):
    tasks=[(mode,{'MARKET_DISTRICT_SEAM_PROOF':'1',**({'MARKET_DISTRICT_SEAM_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('dock-callout-proof','dock-callout-bench'):
    tasks=[(mode,{'MARKET_DOCK_CALLOUT_PROOF':'1',**({'MARKET_DOCK_CALLOUT_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('map-edge-proof','map-edge-bench'):
    tasks=[(mode,{'MARKET_MAP_EDGE_PROOF':'1',**({'MARKET_MAP_EDGE_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('map-position-proof','map-position-bench'):
    tasks=[(mode,{'MARKET_MAP_POSITION_PROOF':'1',**({'MARKET_MAP_POSITION_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('hydrant-lugs-proof','hydrant-lugs-bench'):
    tasks=[(mode,{'MARKET_HYDRANT_LUGS_PROOF':'1',**({'MARKET_HYDRANT_LUGS_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('signal-service-proof','signal-service-bench'):
    tasks=[(mode,{'MARKET_SIGNAL_SERVICE_PROOF':'1',**({'MARKET_SIGNAL_SERVICE_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('signal-backplates-proof','signal-backplates-bench'):
    tasks=[(mode,{'MARKET_SIGNAL_BACKPLATES_PROOF':'1',**({'MARKET_SIGNAL_BACKPLATES_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('map-pin-area-proof','map-pin-area-bench'):
    tasks=[(mode,{'MARKET_MAP_PIN_AREA_PROOF':'1',**({'MARKET_MAP_PIN_AREA_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('boarding-hint-proof','boarding-hint-bench'):
    tasks=[(mode,{'MARKET_BOARDING_HINT_PROOF':'1',**({'MARKET_BOARDING_HINT_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('full-map-distance-proof','full-map-distance-bench'):
    tasks=[(mode,{'MARKET_FULL_MAP_DISTANCE_PROOF':'1',**({'MARKET_FULL_MAP_DISTANCE_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('pin-range-proof','pin-range-bench'):
    tasks=[(mode,{'MARKET_PIN_RANGE_PROOF':'1',**({'MARKET_PIN_RANGE_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('tank-seams-proof','tank-seams-bench'):
    tasks=[(mode,{'MARKET_TANK_SEAMS_PROOF':'1',**({'MARKET_TANK_SEAMS_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('tank-ladder-proof','tank-ladder-bench'):
    tasks=[(mode,{'MARKET_TANK_LADDER_PROOF':'1',**({'MARKET_TANK_LADDER_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('paper-coin-proof','paper-coin-bench'):
    tasks=[(mode,{'MARKET_PAPER_COIN_PROOF':'1',**({'MARKET_PAPER_COIN_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('paper-bezel-proof','paper-bezel-bench'):
    tasks=[(mode,{'MARKET_PAPER_BEZEL_PROOF':'1',**({'MARKET_PAPER_BEZEL_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('paper-masthead-proof','paper-masthead-bench'):
    tasks=[(mode,{'MARKET_PAPER_MASTHEAD_PROOF':'1',**({'MARKET_PAPER_MASTHEAD_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('bench-armrests-proof','bench-armrests-bench'):
    tasks=[(mode,{'MARKET_BENCH_ARMRESTS_PROOF':'1',**({'MARKET_BENCH_ARMRESTS_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('bench-fasteners-proof','bench-fasteners-bench'):
    tasks=[(mode,{'MARKET_BENCH_FASTENERS_PROOF':'1',**({'MARKET_BENCH_FASTENERS_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('props-proof','props-bench'):
    tasks=[(mode,{'MARKET_SIDEWALK_PROP_PROOF':'1',**({'MARKET_SIDEWALK_PROP_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('rear-glance-proof','rear-glance-bench'):
    tasks=[(mode,{'MARKET_REAR_GLANCE_PROOF':'1',**({'MARKET_REAR_GLANCE_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('chimney-soot-proof','chimney-soot-bench'):
    tasks=[(mode,{'MARKET_CHIMNEY_SOOT_PROOF':'1',**({'MARKET_CHIMNEY_SOOT_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('radar-spacing-proof','radar-spacing-bench'):
    tasks=[(mode,{'MARKET_RADAR_SPACING_PROOF':'1',**({'MARKET_RADAR_SPACING_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('escape-kickplates-proof','escape-kickplates-bench'):
    tasks=[(mode,{'MARKET_ESCAPE_KICKPLATES_PROOF':'1',**({'MARKET_ESCAPE_KICKPLATES_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('escape-hinges-proof','escape-hinges-bench'):
    tasks=[(mode,{'MARKET_ESCAPE_HINGE_PROOF':'1',**({'MARKET_ESCAPE_HINGE_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('escape-mounts-proof','escape-mounts-bench'):
    tasks=[(mode,{'MARKET_ESCAPE_MOUNT_PROOF':'1',**({'MARKET_ESCAPE_MOUNT_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('escapes-proof','escapes-bench'):
    tasks=[(mode,{'MARKET_FIRE_ESCAPE_PROOF':'1','MARKET_FIRE_ESCAPE_ONLY':'1',**({'MARKET_FIRE_ESCAPE_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('tank-pipe-proof','tank-pipe-bench'):
    tasks=[(mode,{'MARKET_TANK_PIPE_PROOF':'1',**({'MARKET_TANK_PIPE_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('towers-proof','towers-bench'):
    tasks=[(mode,{'MARKET_ROOF_TANK_PROOF':'1',**({'MARKET_ROOF_TANK_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('shops-proof','shops-bench'):
    tasks=[(mode,{'MARKET_SHOP_SIGNS_PROOF':'1','MARKET_SHOP_SIGNS_ONLY':'1',**({'MARKET_SHOP_SIGNS_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('sky-proof','sky-bench'):
    tasks=[(mode,{'MARKET_SKY_PROOF':'1','MARKET_SKY_ONLY':'1',**({'MARKET_SKY_TIMING':'1'} if mode.endswith('bench') else {})},not mode.endswith('bench'))]
elif mode in ('chimney-proof','chimney-bench'):
    tasks=[(mode,{'MARKET_CHIMNEY_PROOF':'1','MARKET_CHIMNEY_ONLY':'1',**({'MARKET_CHIMNEY_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('palm-proof','palm-bench'):
    tasks=[(mode,{'MARKET_PALM_PROOF':'1','MARKET_PALM_ONLY':'1',**({'MARKET_PALM_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('gull-proof','gull-bench'):
    tasks=[(mode,{'MARKET_GULL_PROOF':'1','MARKET_GULL_ONLY':'1',**({'MARKET_GULL_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('skid-proof','skid-bench'):
    tasks=[(mode,{'MARKET_SKID_PROOF':'1','MARKET_SKID_ONLY':'1',**({'MARKET_SKID_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('exhaust-proof','exhaust-bench'):
    tasks=[(mode,{'MARKET_EXHAUST_PROOF':'1','MARKET_EXHAUST_ONLY':'1',**({'MARKET_EXHAUST_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode in ('wiper-proof','wiper-bench'):
    tasks=[(mode,{'MARKET_WIPER_PROOF':'1','MARKET_WIPER_ONLY':'1',**({'MARKET_WIPER_TIMING':'1'} if mode.endswith('bench') else {})},True)]
elif mode=='east-proof': tasks=[('east-proof',{'MARKET_EAST_WING_PROOF':'1','MARKET_REQUIRE_ZEBRA_HOLD':'1'},True)]
elif mode=='bench': tasks=[('bench',{**focus,'MARKET_JUNCTION_TIMING':'1'},False)]
elif mode=='visuals': tasks=[('inherited-visuals',{k:'1' for k in visuals},True)]
elif mode=='maps': tasks=[('inherited-'+state,{**{k:'1' for k in maps},**({'MARKET_DUSK_FULL':'1'} if state=='dusk' else {})},False) for state in ('day','dusk')]
else:
    ids=delays[:5] if mode=='routes-a' else delays[5:] if mode=='routes-b' else (330,) if mode=='routes-330' else ()
    tasks=[(f'timing-{d}',{'MARKET_DUSK_FULL':'1','MARKET_SERVICE_DELAY':str(d),**({'MARKET_REQUIRE_ZEBRA_HOLD':'1'} if d==330 else {})},False) for d in ids]
    if not tasks:raise ValueError(mode)
r,w=os.pipe();xf=(root/(mode+'-xvfb.log')).open('w');x=sp.Popen(['Xvfb','-displayfd',str(w),'-screen','0','1100x720x24','-nolisten','tcp'],pass_fds=(w,),stdout=xf,stderr=xf);os.close(w)
with os.fdopen(r) as pipe:common['DISPLAY']=':'+pipe.readline().strip();assert len(common['DISPLAY'])>1

def run(task):
    name,env,frames=task;dest=root/name;dest.mkdir(exist_ok=True)
    with (root/(name+'.log')).open('w') as f:
        rc=sp.run([source/'bin/market',source/'assets','--test'],cwd=dest,env={**os.environ,**common,**env},stdout=f,stderr=sp.STDOUT).returncode
    data=(root/(name+'.log')).read_text()
    if not frames:shutil.rmtree(dest)
    if rc:print(name,'FAIL:',rc,(data.splitlines() or ['no output'])[-1],flush=True);return False
    expected=('PASS sea:',) if mode=='sea-proof' else ('PASS impact:',) if mode=='thud-proof' else ('PASS gait:',) if mode.startswith('gait-') else ('PASS chase:',) if mode.startswith('chase-') else ('PASS susp:',) if mode.startswith('susp-') else ('PASS motion:',) if mode.startswith('motion-') else ('PASS cars:',) if mode.startswith('cars-') else ('PASS surfaces:',) if mode.startswith('surfaces-') else ('PASS horizon:',) if mode.startswith('horizon-') else ('PASS roads:',) if mode.startswith('roads-') else ('PASS windows:',) if mode.startswith('windows-') else ('PASS daydepth:',) if mode.startswith('daydepth-') else ('PASS nightlife:',) if mode.startswith('nightlife-') else ('PASS people:',) if mode.startswith('people-') else ('PASS greenery:',) if mode.startswith('greenery-') else ('PASS vehicles:',) if mode.startswith('vehicles-') else ('PASS facades:',) if mode.startswith('facades-') else ('PASS daylight:',) if mode.startswith('daylight-') else ('PASS wet glow:',) if mode.startswith('wet-glow-') else ('PASS street materials:',) if mode.startswith('street-materials-') else ('PASS city air:',) if mode.startswith('city-air-') else ('PASS Planter soil:',) if mode.startswith('planter-soil-') else ('PASS Foundry paint:',) if mode.startswith('foundry-paint-') else ('PASS yard patch:',) if mode.startswith('yard-patch-') else ('PASS radar driver:',) if mode.startswith('radar-driver-') else ('PASS sign rivets:',) if mode.startswith('sign-rivets-') else ('PASS bollard wear:',) if mode.startswith('bollard-wear-') else ('PASS crate nails:',) if mode.startswith('crate-nails-') else ('PASS dumpster forks:',) if mode.startswith('dumpster-forks-') else ('PASS paper coin:',) if mode.startswith('paper-coin-') else ('PASS billboard braces:',) if mode.startswith('billboard-braces-') else ('PASS escape kickplates:',) if mode.startswith('escape-kickplates-') else ('PASS tank seams:',) if mode.startswith('tank-seams-') else ('PASS signal service:',) if mode.startswith('signal-service-') else ('PASS bench armrests:',) if mode.startswith('bench-armrests-') else ('PASS chimney soot:',) if mode.startswith('chimney-soot-') else ('PASS radar spacing:',) if mode.startswith('radar-spacing-') else ('PASS carton labels:',) if mode.startswith('carton-labels-') else ('PASS escape hinges:',) if mode.startswith('escape-hinges-') else ('PASS map edge:',) if mode.startswith('map-edge-') else ('PASS tank ladder:',) if mode.startswith('tank-ladder-') else ('PASS billboard anchors:',) if mode.startswith('billboard-anchors-') else ('PASS crate straps:',) if mode.startswith('crate-straps-') else ('PASS dumpster grips:',) if mode.startswith('dumpster-grips-') else ('PASS grate rim:',) if mode.startswith('grate-rim-') else ('PASS district seam:',) if mode.startswith('district-seam-') else ('PASS Dock Link callout:',) if mode.startswith('dock-callout-') else ('PASS map position:',) if mode.startswith('map-position-') else ('PASS hydrant lugs:',) if mode.startswith('hydrant-lugs-') else ('PASS signal backplates:',) if mode.startswith('signal-backplates-') else ('PASS map pin area:',) if mode.startswith('map-pin-area-') else ('PASS boarding hint:',) if mode.startswith('boarding-hint-') else ('PASS full map distance:',) if mode.startswith('full-map-distance-') else ('PASS rear glance:',) if mode.startswith('rear-glance-') else ('PASS escape mounts:',) if mode.startswith('escape-mounts-') else ('PASS reverse readout:',) if mode.startswith('reverse-readout-') else ('PASS bench fasteners:',) if mode.startswith('bench-fasteners-') else ('PASS tank pipe:',) if mode.startswith('tank-pipe-') else ('PASS speed HUD:',) if mode.startswith('speed-hud-') else ('PASS refuse stencil:',) if mode.startswith('refuse-stencil-') else ('PASS district title:',) if mode.startswith('district-title-') else ('PASS pin range:',) if mode.startswith('pin-range-') else ('PASS paper bezel:',) if mode.startswith('paper-bezel-') else ('PASS paper masthead draw:',) if mode.startswith('paper-masthead-') else ('PASS cruiser reverse:',) if mode.startswith('cruiser-reverse-') else ('PASS police blip:',) if mode.startswith('blip-') else ('PASS wanted state:', 'PASS wanted draw:') if mode.startswith('wanted-') else ('PASS pursuit contact:', 'PASS pursuit follow:', 'PASS pursuit limits:', 'PASS pursuit draw:') if mode.startswith('pursuit-') else ('PASS cruiser cadence:', 'PASS cruiser patrol:', 'PASS cruiser contact:', 'PASS cruiser draw:') if mode.startswith('cruiser-') else ('PASS tire gates:', 'PASS tire stock:', 'PASS tire handling:', 'PASS tire draw:') if mode.startswith('tire-') else ('PASS smoke gates:', 'PASS smoke stock:', 'PASS smoke draw:') if mode.startswith('smoke-') else ('PASS damage stock:', 'PASS damage grades:', 'PASS damage traffic:', 'PASS damage draw:') if mode.startswith('damage-') else ('PASS stock curb:', 'PASS wall box fixture:', 'PASS stock parked strike:', 'PASS hubcap flight:', 'PASS hubcap draw:') if mode.startswith('hubcap-') else ('PASS parked alarm gates:', 'PASS parked alarm stock impact:', 'PASS parked alarm slow and timeout:', 'PASS parked alarm draw:') if mode.startswith('alarm-') else ('PASS pedestrian presentation gate:', 'PASS stock approach:', 'PASS visual retreat:') if mode.startswith('flinch-') else ('PASS litter corridor 5:', 'PASS litter wake:', 'PASS litter stock drive:', 'PASS litter draw:') if mode.startswith('litter-') else ('PASS pigeon patch 3:', 'PASS pigeon stock walk:', 'PASS pigeon stock drive:', 'PASS pigeon draw:') if mode.startswith('pigeon-') else ('PASS steam effects:', 'PASS steam seat 6', 'STEAM stock:') if mode.startswith('steam-') else ('PASS hydrant contact 0:', 'PASS hydrant contact 1:', 'PASS hydrant stock drive:', 'PASS hydrant draw:') if mode.startswith('hydrant-') else ('PASS fence coverage:','PASS fence stock drive:','PASS fence light allocation') if mode.startswith('fence-') else ('PASS pole coverage:','PASS pole stock drive:','PASS pole light allocation') if mode.startswith('pole-') else ('PASS market-steel:','PASS yard-steel:','PASS dock-wood:','PASS impact render:') if mode.startswith('impact-') else ('PASS billboard mesh and LOD:','PASS billboard draw:') if mode.startswith('billboard-') else ('PASS alley prop layout:','PASS alley prop draw:') if mode.startswith('alley-') else ('PASS sidewalk prop layout:','PASS sidewalk prop draw:') if mode.startswith('props-') else ('PASS fire escape LOD:','PASS fire escape draw:') if mode.startswith('escapes-') else ('PASS roof tank LOD:','PASS roof tank draw:') if mode.startswith('towers-') else ('PASS shop signs clock:','PASS shop signs draw:') if mode.startswith('shops-') else ('PASS sky clock:','PASS sky draw:') if mode.startswith('sky-') else ('PASS chimney clock:','PASS chimney draw:') if mode.startswith('chimney-') else ('PASS palm clock:','PASS palm draw:') if mode.startswith('palm-') else ('PASS gull clock:','PASS gull draw:') if mode.startswith('gull-') else ('PASS skid clock:','PASS skid draw:') if mode.startswith('skid-') else ('PASS exhaust clock:','PASS exhaust draw:') if mode.startswith('exhaust-') else ('PASS wiper clock:','PASS wiper draw:') if mode.startswith('wiper-') else ('PASS player lamps:','PASS player lamps draw:') if mode.startswith('utility-') else ('PASS rain presentation clock','PASS rain draw') if mode.startswith('rain-') else ('PASS Foundry East pedestrian 3','PASS Foundry East Peter yield','PASS Foundry East peers') if mode.startswith('east-walk') else ('PASS Foundry East route','PASS Foundry East local sedan','PASS Foundry East shared approach offset 224') if mode=='east-proof' else ('PASS timed traffic lights',) if mode in ('proof','bench') else ('PASS amber indicators','PASS tail and brake lights','PASS headlights:','PASS presentation clock','PASS Freight Road') if mode=='visuals' else ('PASS harbor walkway','PASS destination controls','PASS beacon walk','PASS beacon drive','PASS Freight Road') if mode=='maps' else ('PASS east city block','PASS city block','PASS Freight Road','PASS Cooper Row','PASS Cooper traffic','PASS Cooper sidewalk Hardware','PASS Cooper sidewalk Textiles')
    assert all(s in data for s in expected),(name,expected)
    print(name,'PASS',flush=True);return True
try:
    with ThreadPoolExecutor(max_workers=int(os.getenv('MARKET_QA_WORKERS','1'))) as pool:ok=all(list(pool.map(run,tasks)))
finally:
    x.terminate();x.wait(timeout=5);xf.close()
sys.exit(not ok)
