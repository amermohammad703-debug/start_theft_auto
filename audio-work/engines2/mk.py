import json,subprocess,os,shutil
seg={o['id']:o for o in json.load(open('seg.json'))}
pick=[('113205','Lotus-Elise-idle-and-revs'),('505321','Mercedes-S63-AMG-V8-revs'),('438069','V8-Bullitt-style-revs'),('437997','V8-steady-idle'),('432508','Open-exhaust-V8s'),('873856','Cadillac-1978-idle-and-revs'),('213977','Hot-rod-V8-pull-and-pass'),('651534','Short-V8-rev'),('273334','Subaru-WRX-exhaust'),('478756','Supercar-rev'),
('840305','Porsche-Cayenne-slow-revs'),('472610','Vintage-race-car'),('200973','Car-idle-and-revs'),('815853','Peugeot-3008-idle-revs'),('865222','Peugeot-3008-GT-revs'),('818293','Engine-rev'),('18620','Car-revving'),('379914','4x4-engine-revs'),('433866','Truck-idle-and-revs'),('669623','Mini-Cooper-S-from-under-the-hood')]
os.makedirs('send',exist_ok=True);L=["Engine audition clips 21-40: all CC0 1.0 (public domain), no credit required; https://creativecommons.org/publicdomain/zero/1.0/",
"Licence read on each uploader's own Freesound page on Dec 26. Changes: excerpt, mono, low rumble filter, loudness, short fades, re-encoded AAC.",""]
for n,(i,name) in enumerate(pick,21):
    o=seg[i];f=f'send/{n}-{name}.m4a';d=o['len']
    subprocess.run(['ffmpeg','-v','error','-y','-ss',str(o['start']),'-t',str(d),'-i',f'raw/{i}.mp3','-ac','1','-af',f'highpass=f=40,loudnorm=I=-18:TP=-2,afade=t=in:d=0.05,afade=t=out:st={d-.3}:d=0.3','-ar','32000','-b:a','64k',f],check=True)
    L.append(f"{n}. \"{o['title']}\" by {o['user']} | {o['url']} | from {o['start']:g} s")
open('CREDITS-21-40.txt','w').write('\n'.join(L)+'\n')
