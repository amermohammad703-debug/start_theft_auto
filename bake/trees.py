"""Natural tree shapes. make(style, x, y, z, rng) returns vertex rows [x,y,z,u,v,r,g,b,nx,ny,nz,kind].
Soft crowns (smooth corner normals, darker underneath) plus loose leaf flecks so no edge is a straight line."""
import math

KIND = 6.
_T = (1 + 5 ** .5) / 2
def _unit(v):
    l = math.sqrt(sum(q * q for q in v)) or 1
    return tuple(q / l for q in v)
_ICO = [_unit(v) for v in [(-1,_T,0),(1,_T,0),(-1,-_T,0),(1,-_T,0),(0,-1,_T),(0,1,_T),(0,-1,-_T),(0,1,-_T),(_T,0,-1),(_T,0,1),(-_T,0,-1),(-_T,0,1)]]
_F = [(0,11,5),(0,5,1),(0,1,7),(0,7,10),(0,10,11),(1,5,9),(5,11,4),(11,10,2),(10,7,6),(7,1,8),(3,9,4),(3,4,2),(3,2,6),(3,6,8),(3,8,9),(4,9,5),(2,4,11),(6,2,10),(8,6,7),(9,8,1)]
def _sphere():
    pts = list(_ICO); mid = {}; faces = []
    def m(a, b):
        k = (min(a,b), max(a,b))
        if k not in mid:
            mid[k] = len(pts); pts.append(_unit(tuple((pts[a][i] + pts[b][i]) / 2 for i in range(3))))
        return mid[k]
    for a, b, c in _F:
        ab, bc, ca = m(a,b), m(b,c), m(c,a)
        faces += [(a,ab,ca), (b,bc,ab), (c,ca,bc), (ab,bc,ca)]
    return pts, faces
_SP, _SF = _sphere()

_LOW = (list(_ICO), list(_F))

class _Mesh:
    def __init__(self, far=False): self.rows = []; self.far = far; self.clumps = 0
    def tri(self, pts, cols, nrm):
        for p, c, n in zip(pts, cols, nrm):
            self.rows.append([*p, 0, 0, *c, *n, KIND])

def _shade(col, s): return tuple(min(1., q * s) for q in col)

def _limb(m, a, b, r0, r1, col, sides=6):
    if m.far:
        if sides < 6: return
        sides = 4
    d = _unit(tuple(b[i] - a[i] for i in range(3)))
    side = _unit((d[2], 0, -d[0])) if abs(d[1]) < .99 else (1, 0, 0)
    up = (d[1]*side[2]-d[2]*side[1], d[2]*side[0]-d[0]*side[2], d[0]*side[1]-d[1]*side[0])
    def ring(c, r, i):
        q = i * math.tau / sides
        n = tuple(side[k]*math.cos(q) + up[k]*math.sin(q) for k in range(3))
        return tuple(c[k] + n[k]*r for k in range(3)), n
    for i in range(sides):
        p, n = ring(a, r0, i); q, o = ring(a, r0, i+1); s, t = ring(b, r1, i); u, v = ring(b, r1, i+1)
        ca, cb = _shade(col, .85 + .2*(i % 2)), _shade(col, 1.0 + .2*(i % 2))
        m.tri((p,s,u), (ca,cb,cb), (n,t,v)); m.tri((p,u,q), (ca,cb,ca), (n,v,o))

def _clump(m, c, rx, ry, col, rng, centre, low, high, lumps=.16):
    SP, SF = _LOW if m.far else (_SP, _SF)
    if m.far: rx, ry = rx*1.18, ry*1.18
    pts = [tuple(c[k] + p[k]*(rx, ry, rx)[k]*(1 - lumps + 2*lumps*rng.random()) for k in range(3)) for p in SP]
    nrm = []; cols = []
    for p, q in zip(pts, SP):
        out = _unit(tuple(p[k] - centre[k] for k in range(3)))
        n = _unit(tuple(out[k]*.55 + q[k]*.45 for k in range(3)))
        nrm.append(n)
        h = max(0., min(1., (p[1] - low) / max(.1, high - low)))
        cols.append(_shade(col, (.58 + .62*h) * (.9 + .2*rng.random())))
    m.clumps += 1
    if m.far and m.clumps in (3, 5): return
    for f in SF:
        m.tri([pts[i] for i in f], [cols[i] for i in f], [nrm[i] for i in f])

def _leaves(m, clumps, count, size, col, rng, centre, low, high, droop=0.):
    if m.far: return
    total = sum(rx*ry for _, rx, ry in clumps)
    for c, rx, ry in clumps:
        for _ in range(max(1, round(count * rx*ry / total))):
            d = _unit((rng.gauss(0,1), rng.gauss(0,1), rng.gauss(0,1)))
            r = .96 + .26*rng.random()
            p = (c[0] + d[0]*rx*r, c[1] + d[1]*ry*r - droop*rng.random(), c[2] + d[2]*rx*r)
            a = _unit((rng.gauss(0,1), rng.gauss(0,1)*.6, rng.gauss(0,1)))
            b = _unit((d[1]*a[2]-d[2]*a[1], d[2]*a[0]-d[0]*a[2], d[0]*a[1]-d[1]*a[0]))
            s = size * (.7 + .6*rng.random())
            tri = (tuple(p[k] + a[k]*s for k in range(3)),
                   tuple(p[k] - a[k]*s*.5 + b[k]*s*.55 for k in range(3)),
                   tuple(p[k] - a[k]*s*.5 - b[k]*s*.55 for k in range(3)))
            n = _unit(tuple((p[k] - centre[k]) + (0, .6, 0)[k] for k in range(3)))
            h = max(0., min(1., (p[1] - low) / max(.1, high - low)))
            cc = _shade(col, (.66 + .66*h) * (.82 + .36*rng.random()))
            m.tri(tri, (cc,)*3, (n,)*3)
            m.tri((tri[0], tri[2], tri[1]), (cc,)*3, (n,)*3)

BARK = (.30, .22, .15)

def _sprigs(m, clumps, count, size, col, rng, centre, low, high):
    """Pointed two-sided leaves as real geometry, for shrubs (they are part of the world mesh, which cuts nothing)."""
    c, rx, ry = clumps[0]
    for _ in range(count):
        d = _unit((rng.gauss(0,1), abs(rng.gauss(0,1))*.8, rng.gauss(0,1)))
        r = .92 + .3*rng.random()
        p = (c[0] + d[0]*rx*r, c[1] + d[1]*ry*r, c[2] + d[2]*rx*r)
        a = _unit(tuple(d[k] + rng.gauss(0,.7) for k in range(3)))
        b = _unit((d[1]*a[2]-d[2]*a[1], d[2]*a[0]-d[0]*a[2], d[0]*a[1]-d[1]*a[0]))
        s = size * (.75 + .5*rng.random())
        q = [tuple(p[k] - a[k]*s for k in range(3)), tuple(p[k] + b[k]*s*.48 for k in range(3)),
             tuple(p[k] + a[k]*s for k in range(3)), tuple(p[k] - b[k]*s*.48 for k in range(3))]
        n = _unit(tuple((p[k] - centre[k]) + (0, .6, 0)[k] for k in range(3)))
        cc = _shade(col, (.85 + .5*max(0., min(1., (p[1] - low) / max(.1, high - low)))) * (.82 + .36*rng.random()))
        for i, j, k in ((0,1,2), (0,2,3), (0,2,1), (0,3,2)):
            m.tri((q[i], q[j], q[k]), (cc,)*3, (n,)*3)

def _cards(m, clumps, count, half, col, rng, centre, low, high, droop=0.):
    """Leaf sprays: small square cards just off the crown's surface; the game cuts each into separate leaves
    (kind 6 with u of 2 or more, see MarketLight::makeLeaves)."""
    total = sum(rx*ry for _, rx, ry in clumps)
    for c, rx, ry in clumps:
        for _ in range(max(1, round(count * rx*ry / total))):
            d = _unit((rng.gauss(0,1), rng.gauss(0,1), rng.gauss(0,1)))
            r = .82 + .34*rng.random()
            p = (c[0] + d[0]*rx*r, c[1] + d[1]*ry*r - droop*rng.random(), c[2] + d[2]*rx*r)
            face = _unit(tuple(d[k] + rng.gauss(0,.55) for k in range(3)))
            a = _unit((rng.gauss(0,1), rng.gauss(0,1), rng.gauss(0,1)))
            a = _unit((face[1]*a[2]-face[2]*a[1], face[2]*a[0]-face[0]*a[2], face[0]*a[1]-face[1]*a[0]))
            b = (face[1]*a[2]-face[2]*a[1], face[2]*a[0]-face[0]*a[2], face[0]*a[1]-face[1]*a[0])
            s = half * (.8 + .4*rng.random())
            q = [tuple(p[k] + a[k]*s*i + b[k]*s*j for k in range(3)) for i, j in ((-1,-1),(1,-1),(1,1),(-1,1))]
            n = _unit(tuple((p[k] - centre[k]) + (0, .8, 0)[k] for k in range(3)))
            h = max(0., min(1., (p[1] - low) / max(.1, high - low)))
            cc = _shade(col, (.72 + .62*h) * (.84 + .34*rng.random()))
            card = 2 + 2*rng.randrange(1, 16)
            uv = ((card, 0), (card+1, 0), (card+1, 1), (card, 1))
            for tri in ((0,1,2), (0,2,3), (0,2,1), (0,3,2)):
                for i in tri: m.rows.append([*q[i], *uv[i], *cc, *n, KIND])

def _crown(m, clumps, col, rng, centre, low, high, near, half, core=.5, droop=0., lumps=.3):
    """A dim inner mass so the crown is not see-through, wrapped in leaf sprays. The far copy has fewer, bigger ones."""
    far = m.far; m.far = True; m.clumps = 0
    for c, rx, ry in clumps: _clump(m, c, rx*core/1.18, ry*core/1.18, _shade(col,.92), rng, centre, low, high, lumps)
    m.far = far
    _cards(m, clumps, 20 if far else near, half*(2.2 if far else 1.), col, rng, centre, low, high, droop)

def _broadleaf(m, x, y, z, rng):
    s = .85 + .4*rng.random()
    col = rng.choice([(.22,.36,.13), (.27,.39,.14), (.19,.32,.15), (.31,.40,.13)])
    top = (x + rng.uniform(-.2,.2)*s, y + 2.0*s, z + rng.uniform(-.2,.2)*s)
    _limb(m, (x, y-.15, z), top, .19*s, .12*s, BARK)
    centre = (x, y + 3.35*s, z)
    clumps = [(centre, 1.25*s, 1.05*s)]
    turn = rng.random()*6.28
    for i in range(5):
        a = turn + i*math.tau/5 + rng.uniform(-.3,.3); r = rng.uniform(.85,1.15)*s
        c = (x + r*math.cos(a), y + (2.85 + rng.uniform(-.2,.75))*s, z + r*math.sin(a))
        clumps.append((c, rng.uniform(.72,.92)*s, rng.uniform(.6,.78)*s))
        if i % 2 == 0: _limb(m, top, c, .085*s, .03*s, BARK, 4)
    clumps.append(((x + rng.uniform(-.3,.3)*s, y + 4.35*s, z + rng.uniform(-.3,.3)*s), .8*s, .66*s))
    low, high = y + 2.3*s, y + 5.0*s
    _crown(m, clumps, col, rng, centre, low, high, 120, .34*s)

def _stonepine(m, x, y, z, rng):
    s = .85 + .35*rng.random()
    col = rng.choice([(.17,.30,.17), (.20,.33,.16), (.15,.27,.18)])
    lx, lz = rng.uniform(-.5,.5)*s, rng.uniform(-.5,.5)*s
    mid = (x + lx*.35, y + 2.0*s, z + lz*.35); top = (x + lx, y + 3.9*s, z + lz)
    bark = (.34, .21, .14)
    _limb(m, (x, y-.15, z), mid, .20*s, .15*s, bark); _limb(m, mid, top, .15*s, .10*s, bark)
    centre = (top[0], top[1] - .3*s, top[2])
    clumps = [((top[0], top[1]+.55*s, top[2]), 1.35*s, .62*s)]
    turn = rng.random()*6.28
    for i in range(5):
        a = turn + i*math.tau/5 + rng.uniform(-.25,.25); r = rng.uniform(1.15,1.55)*s
        c = (top[0] + r*math.cos(a), top[1] + rng.uniform(0,.4)*s, top[2] + r*math.sin(a))
        clumps.append((c, rng.uniform(.8,1.0)*s, rng.uniform(.38,.48)*s))
        _limb(m, (top[0], top[1]-.6*s, top[2]), c, .07*s, .03*s, bark, 4)
    low, high = y + 3.6*s, y + 5.1*s
    _crown(m, clumps, col, rng, centre, low, high, 120, .30*s)

def _cypress(m, x, y, z, rng):
    h = rng.uniform(4.8, 6.6); w = h * rng.uniform(.115, .14)
    col = rng.choice([(.12,.25,.14), (.14,.28,.14), (.11,.22,.16)])
    _limb(m, (x, y-.15, z), (x, y+.9, z), .15, .12, BARK)
    sides, levels = (6, 4) if m.far else (10, 10)
    prof = [.30,1.0,.92,.55,.02] if m.far else [.30,.78,.96,1.0,.95,.86,.73,.57,.40,.21,.02]
    jit = [[.82 + .34*rng.random() for _ in range(sides)] for _ in range(levels+1)]
    def point(j, i):
        i %= sides; a = i*math.tau/sides + j*.31
        r = w*.74*prof[j]*jit[j][i]; yy = y + .55 + (h-.55)*j/levels + (jit[j][i]-1)*.25
        n = _unit((math.cos(a), .28, math.sin(a)))
        c = _shade(col, (.62 + .6*j/levels) * (.72 + .55*(jit[j][i]-.82)/.34*.8))
        return (x + r*math.cos(a), yy, z + r*math.sin(a)), c, n
    for j in range(levels):
        for i in range(sides):
            a, b, c, d = point(j,i), point(j+1,i), point(j+1,i+1), point(j,i+1)
            for t in ((a,b,c), (a,c,d)):
                m.tri([q[0] for q in t], [q[1] for q in t], [q[2] for q in t])
    clumps = [((x, y + .55 + (h-.55)*f, z), w*pr, h*.11) for f, pr in ((.2,.98),(.42,.98),(.64,.8),(.84,.45))]
    _cards(m, clumps + [((x, y + .55 + (h-.55)*f, z), w*pr, h*.09) for f, pr in ((.08,.7),(.53,.95),(.94,.22))], 16 if m.far else 110, .40 if m.far else .22, col, rng, (x, y+h*.45, z), y+.5, y+h)

def _olive(m, x, y, z, rng):
    s = .85 + .35*rng.random()
    col = rng.choice([(.33,.41,.26), (.29,.38,.24), (.37,.43,.28)])
    bark = (.34, .28, .21)
    fork = (x + rng.uniform(-.2,.2), y + .95*s, z + rng.uniform(-.2,.2))
    _limb(m, (x, y-.15, z), fork, .27*s, .18*s, bark)
    centre = (x, y + 2.25*s, z); clumps = []
    turn = rng.random()*6.28
    for i in range(3):
        a = turn + i*math.tau/3 + rng.uniform(-.35,.35); r = rng.uniform(.8,1.15)*s
        end = (x + r*math.cos(a), y + rng.uniform(1.9,2.3)*s, z + r*math.sin(a))
        bend = (fork[0] + (end[0]-fork[0])*.35 + rng.uniform(-.25,.25), y + 1.55*s, fork[2] + (end[2]-fork[2])*.35 + rng.uniform(-.25,.25))
        _limb(m, fork, bend, .13*s, .09*s, bark, 5); _limb(m, bend, end, .09*s, .04*s, bark, 4)
        clumps.append(((end[0], end[1]+.25*s, end[2]), .9*s, .66*s))
    clumps.append(((x, y + 2.85*s, z), .95*s, .7*s))
    low, high = y + 1.7*s, y + 3.6*s
    _crown(m, clumps, _shade(col,1.08), rng, centre, low, high, 165, .29*s, .38, .18, .3)

STYLES = {'broadleaf': _broadleaf, 'stonepine': _stonepine, 'cypress': _cypress, 'olive': _olive}

def make(style, x, y, z, rng, far=False):
    m = _Mesh(far); STYLES[style](m, x, y, z, rng)
    return m.rows

# Three shapes of each kind; the world only stores where each tree stands and which shape it is.
MIX = (('broadleaf', .45), ('olive', .35), ('stonepine', .10), ('cypress', .10))
PER = 3

def pick(rng):
    """variant index for one tree, in the proportions of MIX"""
    r, k = rng.random(), 0
    for i, (_, share) in enumerate(MIX):
        k = i
        if r < share: break
        r -= share
    return k*PER + rng.randrange(PER)

def write(world, places):
    """trees.bin: the shapes (near, far). trees.txt: one 'x y z variant yaw' per tree."""
    import random, struct
    from pathlib import Path
    with open(Path(world)/'trees.bin', 'wb') as f:
        f.write(struct.pack('<i', len(MIX)*PER))
        for i, (style, _) in enumerate(MIX):
            for v in range(PER):
                for far in (False, True):
                    rows = make(style, 0., 0., 0., random.Random(1000 + i*10 + v), far)
                    f.write(struct.pack('<i', len(rows)))
                    f.write(struct.pack('<%df' % (12*len(rows)), *[q for r in rows for q in r]))
    Path(world, 'trees.txt').write_text(''.join('%.2f %.2f %.2f %d %.3f\n' % p for p in places))
