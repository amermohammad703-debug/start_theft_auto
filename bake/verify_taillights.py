#!/usr/bin/env python3
"""Matched images: new emission is confined to the red vehicle lenses."""
import sys
from pathlib import Path
from PIL import Image,ImageChops,ImageStat
root=Path(sys.argv[1]); q=root/'proof'
def read(name):return Image.open(q/f'rear-{name}.ppm').convert('RGB')
def delta(a,b):return ImageChops.difference(a,b)
def values(im):return im.get_flattened_data() if hasattr(im,'get_flattened_data') else im.getdata()
left=(414,266,456,287);right=(509,266,549,287);rear=(414,266,549,287)
for car in ('player','service','civilian','grid','cooper'):
 off,tail,brake=[read(car+'-'+name) for name in ('brake-off','tail','brake')]
 d=delta(tail,brake)
 assert d.getbbox() and sum(r>28 for r,g,b in values(d.crop(rear)))>300,car
 a,b,c,e=d.getbbox();assert rear[0]<=a<c<=rear[2] and rear[1]<=b<e<=rear[3],(car,d.getbbox())
 for box in (left,right):
  means=[ImageStat.Stat(im.crop(box)).mean[0] for im in (off,tail,brake)]
  assert means[1]>means[0]+7 and means[2]>means[1]+12,(car,means)
 print('PASS fitted left and right lens levels off < dusk tail < brake with no spill on car or street:',car)
assert delta(read('player-empty'),read('player-empty-off')).crop(rear).getbbox() is None
assert delta(read('player-day'),read('player-brake-day')).getbbox()==delta(read('player-tail'),read('player-brake')).getbbox()
assert ImageStat.Stat(read('player-brake-day').crop(left)).mean[0]>ImageStat.Stat(read('player-day').crop(left)).mean[0]+16
print('PASS daytime brake light without running lights; the empty car is unlit')
count=exact=changed=0
for pattern in ('headlight-*.ppm','dusk-*.ppm'):
 for f in sorted((root/'previous-proof').glob(pattern)):
  count+=1;d=delta(Image.open(f).convert('RGB'),Image.open(q/f.name).convert('RGB'))
  if not d.getbbox():exact+=1;continue
  assert max(hi for lo,hi in d.getextrema())<=1,f.name
  changed+=sum(pixel!=(0,0,0) for pixel in values(d))
assert count>=25
print(f'PASS inherited lighting: {exact}/{count} exact; {changed} total pixels differed by no more than one channel level')
