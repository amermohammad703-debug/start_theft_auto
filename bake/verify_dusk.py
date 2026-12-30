#!/usr/bin/env python3
"""Check matching light states and prove the bake changed only fixture tags and locations."""
import sys
from pathlib import Path
from PIL import Image,ImageStat,ImageChops
from rebuild_geometry import read

old,new,shots,baseline=map(Path,sys.argv[1:5])
a=(old/'world/layout.txt').read_text().splitlines(); b=(new/'world/layout.txt').read_text().splitlines()
lights=[row for row in b if row.startswith('lamp ')];assert len(lights)==len(set(lights))==36
assert [row for row in b if not row.startswith('lamp ')]==a
oldmeshes=sorted((old/'world').glob('*.rwg'));assert [p.name for p in oldmeshes]==[p.name for p in sorted((new/'world').glob('*.rwg'))]
counts={12:0,13:0}
for mesh in oldmeshes:
 a=read(mesh);b=read(new/'world'/mesh.name);assert tuple(a)==tuple(b)
 for key,vs in b.items():
  for i in range(11,len(vs),12):
   if vs[i] in counts:
    counts[vs[i]]+=1;vs[i]=2.0 if vs[i]==12 else 10.0
  assert vs==a[key],mesh.name
assert counts=={12:30,13:31*36},counts
print('PASS 36 real lamps: 5 existing Market Street fixtures and 31 authored street lamps; normalized meshes and layout identical')
m={n:Image.open(shots/f'dusk-{n}.ppm').convert('RGB') for n in ('day','transition','evening','evening-no-lamps')}
def mean(name,box):return ImageStat.Stat(m[name].crop(box)).mean
sky=(195,21,420,81); facade=(435,105,553,216); lens=(700,176,750,185); path=(754,460,885,537); road=(285,385,570,525)
for area in (sky,facade,road):
 d,t,e=(sum(mean(n,area))/3 for n in ('day','transition','evening'))
 assert d>t+7 and t>e+6,(area,d,t,e)
for area,threshold in ((lens,26),(path,40)):
 on,off=(mean(n,area) for n in ('evening','evening-no-lamps'))
 assert on[0]>off[0]+threshold and on[0]-off[0]>on[2]-off[2]+18,(area,on,off)
for box in (sky,facade):assert not ImageChops.difference(m['evening'].crop(box),m['evening-no-lamps'].crop(box)).getbbox()
print('PASS matched day, transition and dusk: luminance falls on sky, facade and center lane; warm light raises the fixture lens and adjacent sidewalk without touching the sky or distant facade')
for p in sorted(baseline.glob('cooper*.ppm')):
 current=shots/p.name
 if not current.exists():continue
 delta=ImageChops.difference(Image.open(p).convert('RGB'), Image.open(current).convert('RGB'))
 assert all(hi<=1 for lo,hi in delta.getextrema()),p.name
 assert sum(pixel!=(0,0,0) for pixel in delta.get_flattened_data())<=4,p.name
 print('PASS previous daylight match within one color level in at most four pixels:',p.name)
