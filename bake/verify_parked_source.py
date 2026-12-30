#!/usr/bin/env python3
"""Exercise JSON-only move, rotate and removal on the same binary in temporary variants."""
import json, os, shutil, subprocess, sys
from pathlib import Path
from bake_world import bake
root=Path(sys.argv[1]).resolve(); dst=Path(sys.argv[2]).resolve()
assert not dst.exists(), 'Choose a fresh scratch directory'
for case in ('relocated','none'):
    d=dst/case;s=d/'source';a=d/'assets'
    shutil.copytree(root/'world-src',s)
    shutil.copytree(root/'assets',a,ignore=shutil.ignore_patterns('world'))
    p=s/'south_loading.json';j=json.loads(p.read_text())
    j['vehicles']=[{'model':'sedan','at':[24.35,-86.4],'heading':90,'paint':'original'}] if case=='relocated' else []
    p.write_text(json.dumps(j));bake(s,a,'salt_harbor.json')
    subprocess.run([str(root/'bin'/'market'),str(a),'--test'],cwd=d,env={**os.environ,'MARKET_PARKED_QA':case,'SDL_AUDIODRIVER':'dummy'},check=True)
