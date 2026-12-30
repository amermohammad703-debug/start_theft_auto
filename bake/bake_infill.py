#!/usr/bin/env python3
"""Put houses back on the empty Old Quarter lots, and remove stray floor plates and the road mask.
Run with the game assets directory as the argument. Re-running is safe.
"""
from pathlib import Path
import struct
import sys

world=Path(sys.argv[1])/'world'
# The original shop at the Sea Street opening was removed above y=.1. Its downward-facing
# foundation at y=.09 survived, visibly covering the road AND both flagstone verges.
p=world/'market_open_sea.rwg'
backup=Path(__file__).with_name('market-open-before.rwg')
d=backup.read_bytes() if backup.exists() else p.read_bytes(); magic,nb=struct.unpack_from('<II',d,0);o=8;output=bytearray(struct.pack('<II',magic,nb));removed=0;orphan=0;tower=[]
for _ in range(nb):
    tex,n=struct.unpack_from('<II',d,o);o+=8
    v=[]
    for k in range(0,n,3):
        q=struct.unpack_from('<36f',d,o+k*48);a,b,c=[q[i:i+12] for i in (0,12,24)]
        if tex==0 and all(.788<x[0]<5.472 and abs(x[1]-.09)<.001 and -9.301<x[2]<3.501 and x[9]<-.99 and abs(x[5]-.607843)<.002 for x in (a,b,c)):
            removed+=1;continue
        # Floor plates left behind by removed buildings: they drew as flat brown empty lots.
        key=(round(min(a[0],b[0],c[0]),1),round(min(a[2],b[2],c[2]),1))
        flat=all(abs(x[1])<.001 and x[9]<-.99 for x in (a,b,c))
        if flat and key in ((-6.6,-109.1),(4.4,-100.8),(15.4,-97.6),(26.4,-103.0),(37.4,-111.2)):
            orphan+=1;continue
        if tex==0 and all(36.8<x[0]<47.6 and -127.3<x[2]<-115.0 for x in (a,b,c)) and not flat:
            tower.extend((a,b,c))
        v.append(d[o+k*48:o+(k+3)*48])
    output+=struct.pack('<II',tex,len(v)*3)+b''.join(v);o+=n*48
assert o==len(d) and removed in(0,2) and orphan in(0,10) and len(tower)==1542,(removed,orphan,len(tower))
p.write_bytes(output)

# Two of the removed townhouses go back, copied from the matching house one row north (same
# footprint), turned to face the lane, with their backs sealed into the South Loading buildings.
CX,CZ=42.2,-121.17
homes=[(42.2,-105.67,1.0,(1.0,1.0,1.0)),(31.2,-98.53,.80,(.88,.98,1.10))]
verts=[];rows=['mesh backlot_infill.rwg']
for x,z,depth,tint in homes:
    mine=[]
    for q in tower:
        v=list(q)
        v[0]=x-(q[0]-CX);v[2]=z-(q[2]-CZ)*depth
        v[8],v[10]=-q[8],-q[10]
        for i in range(3):v[5+i]=min(1.,q[5+i]*tint[i])
        mine.append(v)
    verts+=mine
    xs=[v[0] for v in mine];zs=[v[2] for v in mine]
    # Collide at the walls; the window sills stand a little proud of them.
    rows.append(f'block {x-4.8:.3f} 0 {max(min(zs),z-5.5*depth):.3f} {x+4.8:.3f} 9.6 {min(max(zs),z+5.58*depth):.3f}')
    print('house',round(min(xs),2),round(min(zs),2),round(max(xs),2),round(max(zs),2))

(world/'backlot_infill.rwg').write_bytes(struct.pack('<IIII',magic,1,0,len(verts))+b''.join(struct.pack('<12f',*v) for v in verts))
p=world/'seafront.txt';previous=p.read_text().split('\n# attached back-lot buildings\n',1)[0].rstrip()
p.write_text(previous+'\n# attached back-lot buildings\n'+'\n'.join(rows)+'\n')
print(f'Removed {removed} road mask and {orphan} orphan floor triangles; {len(homes)} houses, {len(verts)//3} triangles.')
