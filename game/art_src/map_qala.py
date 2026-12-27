"""Map 'Qala' (fortress): original layout. x east, y north, z up. Attackers start south, defenders north."""
import sys, os, json, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from geo import *
from props import *
g = Geo(3); RR = random.Random(11)
sand = (1.0, .97, .92)

def under(L, y0, y1, z, x0=0, tint=(.46, .36, .27)):
    """closes the open underside of a ledge; vertex lit, so the light atlas stays valid"""
    n = max(1, int(L / 3))
    for i in range(n): a, b = x0 + L * i / n, x0 + L * (i + 1) / n; g.quad((a, y0, z), (a, y1, z), (b, y1, z), (b, y0, z), 'plain', tint=tint)
def facade(x0, y0, x1, y1, h, mat, doors=(), wins=(), tint=(1, 1, 1), ops=(), band=True, t=.8, corn=True):
    """house front seen from the RIGHT side of the direction p0->p1"""
    g.awall(x0, y0, x1, y1, 0, h, t, mat, ops, 'brick', tint=tint, sides='fb' if ops else 'b', ends=True); L = math.hypot(x1 - x0, y1 - y0); a = math.degrees(math.atan2(y1 - y0, x1 - x0)); g.push(x0, y0, 0, a); g.push(0, -t / 2, 0); g.nocol = True
    if band: g.box(0, -.10, 0, L, 0, .55, 'brick', skip='nb', tint=(.86, .84, .82)) if not ops else None
    if corn: under(L + .04, -.22, .02, h - .02, -.02, (.40, .27, .17)); g.box(-.02, -.22, h - .02, L + .02, .3, h + .16, 'brick', skip='b'); g.box(-.02, -.12, h - .22, L + .02, 0, h - .02, 'wood', grain='x', skip='n'); [g.box(xx, -.42, h - .20, xx + .12, 0, h - .06, 'wood', grain='y', skip='n') for xx in [.4 + i * .9 for i in range(int((L - .5) / .9))]]
    g.nocol = False
    for d in doors: g.push(d[0], 0, 0); door(g, *(d[1:3] if len(d) > 2 else (1.3, 2.4)), tint=d[3] if len(d) > 3 else (1, 1, 1)); g.box(-1.0, -.45, 0, 1.0, -.10, .16, 'concrete', skip='b'); g.pop()
    for w in wins: g.push(w[0], 0, w[1]); window(g, *(w[2:4] if len(w) > 3 else (1.0, 1.3)), shut=(w[4] if len(w) > 4 else True)); g.pop()
    g.pop(); g.pop()
def lamp(x, y, z, hang=.6, e=40): g.push(x, y, z); lantern(g, hang); g.pop(); LIGHTS.append((x, y, z - hang - .62, e))
def lamp2(x, y, z, hang=.35, e=30): g.push(x, y, z); lantern(g, hang); g.pop(); LIGHTS2.append((x, y, z - hang - .62, e))
LIGHTS = []; LIGHTS2 = []

# ------------------------------------------------------------------ ground
for (x0, y0, x1, y1, m) in [(-31, -33, 29.5, -18, 'dirt'), (-30.5, -18, -23.6, 4.4, 'dirt'), (-24.4, -7, -9.7, -4, 'paving'), (9.7, -6, 15.6, -3, 'paving'), (-9.7, -18.4, 9.7, 4.4, 'paving'), (-11.2, 4.4, 11.4, 13, 'paving'), (15.6, -18.4, 29.6, 3.5, 'paving'), (-31, 3.6, -11.2, 29.6, 'paving'), (11.4, 3.5, 29.6, 29.6, 'paving'), (-11.2, 13, 11.4, 29.6, 'dirt')]:
    nx, ny = max(1, round((x1 - x0) / 7)), max(1, round((y1 - y0) / 7))
    for i in range(nx):
        for j in range(ny): a, b, c, d = x0 + (x1 - x0) * i / nx, x0 + (x1 - x0) * (i + 1) / nx, y0 + (y1 - y0) * j / ny, y0 + (y1 - y0) * (j + 1) / ny; z = .0 if m == 'paving' else -.006; g.quad((a, c, z), (b, c, z), (b, d, z), (a, d, z), m)
g.cbox(-34, -36, -1, 33, 33, 0)

# ------------------------------------------------------------------ outer fortress wall (inner faces, battered), merlons, corner towers
def curtain(x0, y0, x1, y1, h=7.2):
    L = math.hypot(x1 - x0, y1 - y0); a = math.degrees(math.atan2(y1 - y0, x1 - x0)); g.push(x0, y0, 0, a)       # inside is on the right (-y)
    n = max(1, round(L / 7))
    for i in range(n):
        p, q = L * i / n, L * (i + 1) / n; g.add('brick', [(p, -.55, 0), (q, -.55, 0), (q, -.30, 1.6), (p, -.30, 1.6)], [(0, 1, 2, 3)], tint=(.88, .86, .84)); g.add('wallmix', [(p, -.30, 1.6), (q, -.30, 1.6), (q, 0, h), (p, 0, h)], [(0, 1, 2, 3)], tint=sand)
    under(L, -.12, .02, h); g.box(0, -.12, h, L, .9, h + .2, 'brick', skip='b', col=False); g.push(0, .15, h + .2); merlons(g, L); g.pop(); g.cbox(0, -.45, 0, L, 1.2, h + 6, False); g.occ(0, .05, 0, L, 1.2, h - .2)
    k = int(L / 7)
    for i in range(1, k):                                                       # half-round buttresses
        if BUT(x0 + (x1 - x0) * i / k, y0 + (y1 - y0) * i / k): g.push(L * i / k, .1, 0); g.revolve([(1.25, 0), (1.05, h * .7), (1.0, h + .1)], 'wallmix', 10, pi, 2 * pi, tint=sand); g.revolve([(1.0, h + .1), (0, h + .1)], 'brick', 10, pi, 2 * pi, smooth=False); g.cbox(-1.0, -1.1, 0, 1.0, 0, h, False); g.pop()
    g.pop()
BUT = lambda x, y: not (13 < y < 29 and x < -20) and not (x > 20 and y > 3) and not (y > 28 and -9 < x < 9) and not (x > 25 and -18 < y < 4)
curtain(-31, -33, -31, 29.5); curtain(-31, 29.5, 29.5, 29.5); curtain(29.5, 29.5, 29.5, -33); curtain(29.5, -33, -31, -33)
for x, y in [(-30.2, -32.2), (28.7, -32.2)]: g.push(x, y); tower(g, 3.0, 9.5, False, 'wallmix', 24); g.pop()
for x, y in [(-30.8, 29.3), (29.3, 29.3)]: g.push(x, y); g.nocol = True; tower(g, 2.6, 11.5, True, 'brick', 24); g.nocol = False; g.pop()

# ------------------------------------------------------------------ the great gate
GH = 9.0; g.awall(-9.4, -17.6, 9.4, -17.6, 0, GH, 1.6, 'brick', [(9.4, 4.8, 3.0, 5.2)], tint=(1, .98, .95), ends=False); g.awall(-9.4, -10.4, 9.4, -10.4, 0, 7.4, 1.2, 'wallmix', [(9.4, 4.8, 3.0, 5.2)], 'brick', tint=sand, ends=False)
g.box(-9.4, -16.8, 7.2, 9.4, -11.0, 7.4, 'dirt', skip='bnsew', col=False)
for sx in (-1, 1):                                                              # tunnel sides with guard niches
    g.awall(sx * 2.8, -16.8 if sx < 0 else -11.0, sx * 2.8, -11.0 if sx < 0 else -16.8, 0, 6.2, .8, 'brick', [(2.9, 2.0, 1.7, 2.7)], tint=(.95, .92, .9), sides='b', ends=False, top=False)
    g.box(min(sx * 3.2, sx * 4.4), -15.0, 0, max(sx * 3.2, sx * 4.4), -12.8, 2.9, 'clay', skip='b' + ('e' if sx < 0 else 'w'), col=False, inv=True); g.quad((min(sx * 3.2, sx * 4.4), -15, 0.004), (max(sx * 3.2, sx * 4.4), -15, .004), (max(sx * 3.2, sx * 4.4), -12.8, .004), (min(sx * 3.2, sx * 4.4), -12.8, .004), 'paving'); g.cbox(min(sx * 4.4, sx * 4.8), -15.2, 0, max(sx * 4.4, sx * 4.8), -12.6, 3)
    g.push(sx * 2.42, -16.75, 0, 90 if sx < 0 else -90); g.push(0, 0, 0, -8 * sx); g.nocol = True; x0 = 0.05 if sx < 0 else -2.25; g.box(x0, -.16 if 1 else 0, .05, x0 + 2.2, -.02, 4.4, 'carved', tint=(.9, .88, .86)); 
    for z in (.5, 2.2, 3.9): g.box(x0, -.19, z, x0 + 2.2, -.16, z + .12, 'metal', tint=(.24, .20, .16))
    g.nocol = False; g.pop(); g.pop()
n = 10; c = archcurve(4.8, 3.0, 5.2, 14)                                         # barrel vault
V = [(x, -16.8, z) for x, z in c] + [(x, -11.0, z) for x, z in c]; m = len(c); g.add('brick', V, [(m + i, m + i + 1, i + 1, i) for i in range(m - 1)], None, True, (.95, .92, .9))
for sx in (-1, 1): g.push(sx * 6.4, -18.6, 0); tower(g, 3.15, 11.6, True); g.pop()
g.push(0, -18.42, 0)                                                            # pishtaq frame with tiles over the arch
g.nocol = True
for sx in (-1, 1): g.box(sx * 3.0 - .22, -.16, 0, sx * 3.0 + .22, .1, 7.3, 'brick', skip='bn'); g.box(sx * 2.62 - .16, -.07, 0.6, sx * 2.62 + .16, .1, 5.45, 'tile', skip='bn')
g.box(-3.22, -.18, 7.0, 3.22, .1, 7.5, 'brick', skip='n'); g.box(-2.78, -.06, 5.45, 2.78, .1, 6.95, 'tile', skip='n'); g.nocol = False; g.pop()
g.push(-3.6, -17.4, GH); merlons(g, 7.2, 'brick'); g.pop(); g.push(-9.3, -10.6, 7.4); merlons(g, 18.6); g.pop()
lamp(0, -14.0, 5.0, .7, 60)

# ------------------------------------------------------------------ west block (houses between alley and mid)
W1, W2 = (1.0, .95, .86), (.96, .98, 1.0); H1 = 6.4
P = (-7.0, -4.0)                                                                # covered passage y range
facade(-24.0, 4.0, -24.0, -18.0, H1, 'wallmix', [(4.2, 1.2, 2.3), (17.4, 1.3, 2.4, (.55, .85, .95))], [(2.0, 3.9), (6.6, 3.9), (13.2, 3.9), (15.6, 1.2, 1.0, 1.1), (19.6, 3.9)], W1, [(9.5, 2.6, 2.2, 3.1)], band=False)
facade(-24.0, -18.0, -9.2, -18.0, H1, 'clay', [(4.0, 1.4, 2.5, (.6, .9, 1.0)), (10.4, 1.2, 2.3)], [(1.6, 1.1), (7.2, 1.1), (2.4, 4.1), (5.6, 4.1), (8.8, 4.1), (12.0, 4.1)], sand)
facade(-9.4, -10.0, -9.4, 4.4, H1, 'clay', [(11.6, 1.3, 2.4, (.7, .95, .8))], [(1.6, 3.8), (8.6, 3.9), (10.4, 3.9), (13.0, 3.9), (1.8, 1.0, 1.1, 1.2)], sand, [(4.5, 2.6, 2.2, 3.1)], band=False)
facade(-9.0, 4.0, -24.0, 4.0, H1, 'wallmix', [(5.0, 1.4, 2.5)], [(2.2, 1.1), (8.4, 1.1), (3.4, 4.0), (6.8, 4.0), (10.2, 4.0), (12.8, 4.0)], W1)
facade(9.4, 4.4, 9.4, -10.0, 5.6, 'wallmix', [(3.0, 1.3, 2.4)], [(1.2, 3.4), (5.2, 3.4), (12.6, 3.4), (12.9, 1.0, 1.0, 1.1)], W2, [(8.9, 2.6, 2.2, 3.1)], band=False)
facade(16.0, -18.0, 16.0, 4.0, 5.6, 'clay', [(4.0, 1.3, 2.4, (.6, .85, 1.0)), (18.6, 1.3, 2.4)], [(2.0, 3.4), (6.4, 3.4), (9.6, 3.4), (16.8, 3.4), (20.4, 3.4)], sand, [(13.5, 2.6, 2.2, 3.1)], band=False)
facade(9.2, -18.0, 16.0, -18.0, 5.6, 'wallmix', [(3.4, 1.3, 2.4, (.75, .9, .8))], [(1.2, 3.5), (5.6, 3.5), (5.6, 1.0, 1.0, 1.1)], W2)
facade(16.2, 3.9, 9.4, 3.9, 5.6, 'clay', [], [(1.4, 3.4), (4.4, 3.4), (3.0, 1.1)], sand)
for (x0, x1, y0, y1) in [(-23.6, -9.8, -6.8, -4.2), (9.8, 15.6, -5.8, -3.2)]:      # passages: walls, beams ceiling
    g.awall(x0 - .05, y0 - .15, x1 + .05, y0 - .15, 0, 3.2, .3, 'clay', sides='f', ends=False, top=False, tint=(.95, .92, .88)); g.awall(x0 - .05, y1 + .15, x1 + .05, y1 + .15, 0, 3.2, .3, 'clay', sides='b', ends=False, top=False, tint=(.95, .92, .88)); g.box(x0, y0, 3.2, x1, y1, 3.4, 'wood', skip='tnsew', grain='y', col=False)
    k = x0 + .6
    while k < x1 - .3: g.box(k, y0, 3.02, k + .16, y1, 3.2, 'wood', grain='y', skip='tns', col=False); k += 1.15
lamp(-16.6, -5.5, 3.1, .35, 26); lamp(12.7, -4.5, 3.1, .35, 22); lamp2(-11.6, -5.5, 3.1, .35, 34); lamp2(-21.4, -5.5, 3.1, .35, 34); lamp2(10.7, -4.5, 3.1, .35, 16); lamp2(14.7, -4.5, 3.1, .35, 16); g.push(-13.2, -6.62, .9, 180); carpet(g, 1.5, 2.0); g.pop(); g.push(-20.2, -4.36, .9, 0); carpet(g, 1.5, 2.0); g.pop(); g.push(-19.0, -6.35, 0); crate(g, .8); g.pop()
def balcony(x, y, rz, w=3.4, z=3.3, d=1.1):
    g.push(x, y, z, rz); g.nocol = True; g.box(-w / 2, -d, -.12, w / 2, 0, 0, 'wood', grain='x')
    for i in range(int(w / .8) + 1): xx = -w / 2 + .05 + i * (w - .1) / int(w / .8); beam(g, (xx, 0, -.18), (xx, -d - .12, -.18), .10); beam(g, (xx, -d * .8, -.16), (xx, 0, -.85), .07)
    for xx in (-w / 2 + .06, 0, w / 2 - .06): beam(g, (xx, -d + .06, 0), (xx, -d + .06, 2.3), .10)
    g.box(-w / 2, -d + .02, .92, w / 2, -d + .10, 1.0, 'wood', grain='x'); [g.box(-w / 2 + .06 + i * .2, -d + .04, 0, -w / 2 + .10 + i * .2, -d + .08, .92, 'wood', grain='z', skip='tb') for i in range(int(w / .2))]
    g.box(-w / 2 - .1, -d - .15, 2.3, w / 2 + .1, 0, 2.42, 'wood', grain='y'); g.nocol = False; g.pop()
balcony(-8.98, -1.2, 90, 3.4, 3.25); balcony(-23.55, -12.6, 90 , 3.0, 3.25); balcony(-16.6, -18.42, 0, 3.6, 3.4)

# ------------------------------------------------------------------ alley dressing
facade(-27.4, -9.4, -27.4, -6.0, 4.6, 'clay', [], [(1.7, 2.4, .9, 1.0)], (.98, .93, .86), corn=False, t=.4) if 0 else None
g.box(-30.6, -10.0, 0, -27.5, -6.2, 4.4, 'clay', skip='bw', tint=(1, .95, .88)); g.box(-30.7, -10.1, 4.4, -27.4, -6.1, 4.6, 'brick', skip='bw', col=False); g.push(-27.5, -8.1, 0, 90); door(g, 1.1, 2.2, tint=(.55, .85, 1.0)); g.pop(); g.push(-29.0, -10.0, 1.3); window(g, .9, 1.1); g.pop()
g.awall(-30.6, -18.0, -23.6, -18.0, 0, 4.4, .9, 'wallmix', [(3.4, 3.6, 2.4, 3.6)], 'brick', tint=sand); g.awall(-30.6, 4.0, -23.8, 4.0, 0, 4.6, .9, 'brick', [(3.5, 3.6, 2.4, 3.6)]); 
for y in (-15.2, -13.6, 1.0): beam(g, (-30.6, y, 4.3), (-24.2, y, 4.5), .18)
g.push(-30.4, -3.6, 4.2, 4); hangcloth(g, 6.2, 1.6, 'ikat2', .45); g.pop(); g.push(-30.4, 1.6, 4.0, -5); hangcloth(g, 6.2, 1.5, 'ikat1', .5); g.pop()
crates(g, [(-24.95, -1.4, 0, 1.05, 4), (-24.95, -2.5, 0, .85, -8), (-24.95, -1.4, 1.05, .75, 24), (-29.7, 1.5, 0, 1.0, 9)]); g.push(-29.6, -12.6); tandoor(g); g.pop(); g.push(-29.3, -3.2, 0, 90); bench(g); g.pop(); g.push(-24.9, -15.8); barrel(g, (.12, .30, .40)); g.pop(); g.push(-25.0, -15.1); barrel(g); g.pop()
for x, y, s in [(-29.8, -1.2, 1), (-29.3, -.9, .75), (-29.9, -.5, .8), (-24.8, -10.6, .9)]: g.push(x, y); jar(g, s); g.pop()
lamp(-24.9, -8.6, 3.6, .3, 20)

# ------------------------------------------------------------------ mid yard: pool, tree, cover, tiled portal
g.push(0, 1.6)
g.revolve([(3.0, 0), (3.0, .18), (2.75, .18)], 'concrete', 8, pi / 8, 2 * pi + pi / 8, smooth=False, tint=(1.05, 1, .92)); g.revolve([(2.72, .18), (2.72, .56), (2.32, .56), (2.32, .1)], 'tile', 8, pi / 8, 2 * pi + pi / 8, smooth=False)
g.add('water', [(2.33 * math.cos(pi / 8 + i * pi / 4), 2.33 * math.sin(pi / 8 + i * pi / 4), .40) for i in range(8)], [tuple(range(8))]); V = [(2.8 * math.cos(pi / 8 + i * pi / 4), 2.8 * math.sin(pi / 8 + i * pi / 4), z) for z in (0, .56) for i in range(8)]; g.cols.append(([tuple(g.m @ Vector(v)) for v in V], [(i, (i + 1) % 8, 8 + (i + 1) % 8, 8 + i) for i in range(8)] + [tuple(range(8, 16))]))
g.revolve([(.30, .1), (.26, .5), (.14, .7), (.12, 1.05), (.52, 1.25), (.56, 1.32), (.48, 1.30), (.10, 1.18), (.07, 1.45), (.001, 1.5)], 'concrete', 14, tint=(1.1, 1.05, .98), col=(.3, 0, 1.4)); g.pop()
g.push(5.7, 6.6); tree(g, 6.6, 2.9, 150, (1, 1.02, .92)); g.revolve([(1.1, 0), (1.1, .45), (.9, .45), (.9, .30), (.001, .30)], 'brick', 12, smooth=False, col=(1.1, 0, .45)); g.pop()
crates(g, [(-6.6, -4.6, 0, 1.1, 6), (-5.4, -4.4, 0, 1.0, -10), (-6.1, -4.5, 1.1, .85, 20), (-8.3, 6.0 - 1.5, 0, .9, 0), (7.9, -7.6, 0, 1.0, 12)]); g.push(5.2, -5.6, 0, 8); sandbags(g, 3.0, 5); g.pop(); g.push(-4.6, 8.0, 0, 20); cart(g); g.pop(); g.push(7.9, -.6); barrel(g, (.14, .34, .42)); g.pop(); g.push(7.8, .2); barrel(g, (.62, .44, .12)); g.pop()
g.push(-8.75, 9.6 - 3.4, 1.0, 90); g.pop()
Y = 13.0                                                                          # portal wall between mid and garden
g.awall(-9.6, Y, -3.0, Y, 0, 5.6, 1.4, 'wallmix', [(3.9, 2.6, 2.3, 3.4)], 'brick', tint=sand, ends=True); g.awall(3.0, Y, 9.6, Y, 0, 5.6, 1.4, 'wallmix', [(2.7, 2.6, 2.3, 3.4)], 'brick', tint=sand, ends=True)
g.awall(-3.2, Y - .3, 3.2, Y - .3, 0, 8.6, 1.4, 'brick', tint=(1, .98, .95)); g.push(0, Y - 1.0, 0); g.nocol = True
for sx in (-1, 1): g.box(sx * 2.9 - .25, -.22, 0, sx * 2.9 + .25, .05, 8.6, 'brick', skip='bn'); g.box(sx * 2.42 - .24, -.10, .8, sx * 2.42 + .24, .05, 7.5, 'tile', skip='bn')
g.box(-2.18, -.10, 6.3, 2.18, .05, 7.5, 'tile', skip='n'); g.box(-3.2, -.24, 7.5, 3.2, .05, 8.0, 'brick', skip='n'); c = archcurve(4.2, 3.6, 6.0, 14); pts = [(-2.1, 0)] + c + [(2.1, 0)]
g.add('dome', [(x, -.02, z) for x, z in pts], [tuple(range(len(pts)))[::-1]], None, False, (.85, .95, 1.0)); n = len(pts); g.add('brick', [(x, -.20, z) for x, z in pts] + [(x * .93, -.20, z * .975) for x, z in pts] + [(x * .93, -.02, z * .975) for x, z in pts] + [(x, .02, z) for x, z in pts], [(i, i + 1, n + i + 1, n + i)[::-1] for i in range(n - 1)] + [(n + i, n + i + 1, 2 * n + i + 1, 2 * n + i)[::-1] for i in range(n - 1)] + [(i, i + 1, 3 * n + i + 1, 3 * n + i) for i in range(n - 1)], None, False)
g.push(0, -.06, 0); door(g, 1.7, 2.9); g.pop(); g.nocol = False; g.pop(); g.push(-3.2, Y - .4, 8.6); merlons(g, 6.4, 'brick'); g.pop()
for sx in (-1, 1): g.push(sx * 3.35, Y - .9); g.nocol = True; g.revolve([(.34, 0), (.30, .3), (.28, 7.6), (.36, 7.8), (.36, 8.1)], 'tile', 12, urep=1); g.push(0, 0, 8.1); dome(g, .40, .62, seg=12); g.pop(); g.nocol = False; g.pop()
for x0 in (-9.5, 3.5): g.push(x0, Y - .2, 5.6); merlons(g, 6.0); g.pop()

# ------------------------------------------------------------------ dividers with connector arches (mid<->A, mid<->B, garden<->A, garden<->B)
g.awall(-10.3, 4.2, -10.3, 29.6, 0, 5.2, 1.5, 'wallmix', [(3.8, 3.0, 2.4, 3.5), (15.4, 3.0, 2.4, 3.5)], 'brick', tint=sand, ends=False); g.awall(10.4, 29.6, 10.4, 4.0, 0, 5.2, 1.7, 'wallmix', [(10.1, 3.0, 2.4, 3.5), (21.6, 3.0, 2.4, 3.5)], 'brick', tint=W2, ends=False)
g.push(-10.1, 4.4, 5.2, 90); merlons(g, 24.8); g.pop(); g.push(10.6, 4.2, 5.2, 90); merlons(g, 25.0); g.pop()

# ------------------------------------------------------------------ site A: courtyard with carved aivan on a platform
g.box(-30.6, 17.2, 0, -21.4, 26.0, .95, 'brick', skip='bw', tint=(.95, .92, .88)); g.box(-30.6, 17.0, .95, -21.2, 26.0, 1.05, 'paving', skip='bw')
for i in range(4): z = 1.05 - .21 * (i + 1); g.box(-28.0, 17.0 - .34 * (i + 1), 0, -24.4, 17.0 - .34 * i, z, 'concrete', skip='bn', col=False, tint=(1, .97, .9)); g.box(-21.2 + .34 * i, 20.2, 0, -21.2 + .34 * (i + 1), 23.4, z, 'concrete', skip='bw', col=False, tint=(1, .97, .9))
for V in ([(-28.0, 15.55, 0), (-24.4, 15.55, 0), (-24.4, 17.0, 1.05), (-28.0, 17.0, 1.05), (-28.0, 17.0, 0), (-24.4, 17.0, 0)],): g.cols.append((V, [(0, 1, 2, 3), (0, 3, 4), (1, 5, 2), (0, 4, 5, 1)]))
g.cols.append(([(-19.75, 20.2, 0), (-19.75, 23.4, 0), (-21.2, 23.4, 1.05), (-21.2, 20.2, 1.05), (-21.2, 20.2, 0), (-21.2, 23.4, 0)], [(0, 1, 2, 3), (0, 3, 4), (1, 5, 2), (0, 4, 5, 1)]))
for x in (-29.6, -25.9, -22.0):
    for y in (17.6, 25.4): 
        if y < 20 or x > -30: g.push(x, y, 1.05); column(g, 3.9, .15); g.pop()
g.box(-30.6, 17.1, 4.95, -21.3, 26.2, 5.15, 'wood', skip='', grain='y', col=False); g.box(-30.6, 16.7, 5.15, -20.9, 26.6, 5.32, 'carved', col=False); g.box(-30.6, 16.9, 5.32, -21.1, 26.4, 5.50, 'clay', skip='b', col=False); g.cbox(-30.6, 16.9, 4.95, -21.1, 26.4, 5.5)
for i in range(11): x = -30.2 + i * .86; g.box(x, 17.1, 4.78, x + .14, 26.0, 4.95, 'wood', skip='t', grain='y', col=False)
for y in (17.6, 25.4): g.box(-30.4, y - .15, 4.62, -21.6, y + .15, 4.80, 'carved', col=False)
g.quad((-27.6, 19.2, 1.062), (-23.4, 19.2, 1.062), (-23.4, 23.4, 1.062), (-27.6, 23.4, 1.062), 'decalA', [(0, 0), (1, 0), (1, 1), (0, 1)]); SITE_A = [-25.5, 21.3, 1.05]
g.push(-29.4, 22.6, 1.05, 90); carpet(g, 2.0, 3.0, True); g.pop(); g.push(-30.45, 21.4, 2.0, 90); carpet(g, 1.9, 2.4); g.pop()
crates(g, [(-22.6, 18.4, 1.05, 1.0, 5), (-22.5, 24.4, 1.05, 1.1, -8), (-23.6, 24.6, 1.05, .9, 14), (-22.55, 24.4, 2.15, .8, 30), (-29.6, 18.6, 1.05, .9, 0), (-15.6, 13.0, 0, 1.15, 8), (-14.4, 13.2, 0, 1.0, -12), (-15.2, 13.1, 1.15, .9, 30), (-11.8, 24.8, 0, 1.1, 3), (-11.8, 26.0, 0, 1.0, -7), (-28.8, 8.6, 0, 1.1, 10), (-28.8, 9.8, 0, .9, -4)])
g.push(-20.6, 9.4, 0, -24); cart(g); g.pop(); g.box(-26.0, 12.2, 0, -21.6, 12.75, 1.05, 'brick', skip='b'); g.box(-26.1, 12.12, 1.05, -21.5, 12.83, 1.17, 'concrete', col=False, tint=(1.05, 1, .92)); g.push(-14.6, 21.4); well(g); g.pop(); g.push(-16.6, 6.0, 0); tandoor(g); g.pop()
g.push(-17.4, 26.4); tree(g, 6.0, 2.5, 110, (1.02, 1, .88)); g.revolve([(1.0, 0), (1.0, .4), (.8, .4), (.8, .28), (.001, .28)], 'brick', 12, smooth=False, col=(1.0, 0, .4)); g.pop()
for x, y, s in [(-12.0, 5.4, 1), (-12.6, 5.2, .8), (-29.9, 13.2, 1.05), (-29.5, 13.9, .8), (-29.95, 14.6, .9), (-19.6, 24.6, .8)]: g.push(x, y); jar(g, s); g.pop()
g.push(-11.08, 12.4, 2.2, -90); banner(g, 'A'); g.pop(); g.push(-23.0, 3.55 + .05, 0); g.pop(); g.push(-27.2, 4.5, 2.0 + 1.7, 180); g.pop(); g.push(-21.9, 4.42, 2.1, 180); banner(g, 'A'); g.pop(); lamp(-25.6, 21.4, 4.8, .5, 40)

# ------------------------------------------------------------------ site B: caravanserai yard, arcades, domed kiosk
for i in range(6):
    y = 6.2 + i * 3.5; g.bbox(25.35, y - .38, 0, 26.1, y + .38, 2.5, 'brick', .03); g.box(25.27, y - .46, 0, 26.18, y + .46, .35, 'concrete', skip='b', col=False)
for i in range(5):
    x = 12.6 + i * 3.18; g.bbox(x - .38, 23.35, 0, x + .38, 24.1, 2.5, 'brick', .03) if x < 25 else None
g.awall(25.72, 23.7, 25.72, 6.2, 2.5, 4.6, .7, 'brick', ends=False, col=False) if 0 else None
def arcade(x0, y0, x1, y1, n, H=4.5):
    L = math.hypot(x1 - x0, y1 - y0); st = L / n; g.awall(x0, y0, x1, y1, 2.45, H, .72, 'wallmix', [(st * (i + .5), st - .76, .02, 1.45) for i in range(n)], 'brick', tint=(1, .97, .92), ends=True, col=False)
arcade(25.72, 23.7, 25.72, 6.2, 5); arcade(12.6, 23.72, 25.32, 23.72, 4); g.box(25.3, 5.6, 4.5, 29.6, 29.6, 4.7, 'dirt', skip='', col=True); g.box(11.2, 23.3, 4.5, 25.3, 29.6, 4.7, 'dirt', col=True); g.push(25.55, 23.0, 4.7, -90); merlons(g, 17.2, 'brick', .6, .7, .3, .4); g.pop(); g.push(11.4, 23.55, 4.7); merlons(g, 14.0, 'brick', .6, .7, .3, .4); g.pop()
g.box(25.36, 5.3, 0, 29.6, 5.9, 4.5, 'clay', skip='bt', tint=sand)
for i, y in enumerate((9.7, 13.2, 16.7, 20.2)): g.push(29.0, y, 0, -90); door(g, 1.3, 2.3, tint=[(.6, .85, 1), (1, 1, 1), (.8, 1, .85)][i % 3]); g.pop()
for x in (15.8, 19.0, 22.2): g.push(x, 29.0, 0); door(g, 1.3, 2.3, tint=(.7, .9, 1)); g.pop()
g.push(18.6, 14.6, 0)                                                            # kiosk with the blue dome = bomb site
g.box(-2.9, -2.9, 0, 2.9, 2.9, .12, 'concrete', skip='b', tint=(1.02, 1, .93))
for sx in (-1, 1):
    for sy in (-1, 1): g.bbox(sx * 2.35 - .36, sy * 2.35 - .36, .12, sx * 2.35 + .36, sy * 2.35 + .36, 2.9, 'brick', .03); g.box(sx * 2.35 - .42, sy * 2.35 - .42, .12, sx * 2.35 + .42, sy * 2.35 + .42, .62, 'tile', skip='b', col=False)
for k in range(4): g.push(0, 0, 0, 90 * k); g.awall(-2.69, -2.35, 2.69, -2.35, 2.35, 4.3, .66, 'brick', [(2.69, 3.96, .10, 1.5)], ends=True, col=False); g.nocol = True; g.box(-1.9, -2.76, 3.92, 1.9, -2.66, 4.22, 'tile', skip='n'); g.box(-2.76, -2.80, 4.3, 2.76, -2.3, 4.5, 'brick', skip=''); g.nocol = False; g.pop()
g.revolve([(3.0, 4.46), (.001, 4.47)], 'brick', 20, smooth=False, inward=True); g.push(0, 0, 4.5); dome(g, 2.35, 2.5, drum=.7); g.pop(); g.cbox(-2.76, -2.76, 4.3, 2.76, 2.76, 5.2)
g.quad((-1.7, -1.7, .132), (1.7, -1.7, .132), (1.7, 1.7, .132), (-1.7, 1.7, .132), 'decalB', [(0, 0), (1, 0), (1, 1), (0, 1)]); g.pop(); SITE_B = [18.6, 14.6, .12]; lamp(18.6, 14.6, 4.4, .55, 45)
crates(g, [(14.0, 10.6, 0, 1.15, 6), (14.0, 11.8, 0, 1.0, -9), (14.0, 11.0, 1.15, .9, 22), (22.9, 18.6, 0, 1.1, 12), (22.8, 19.8, 0, 1.0, -5), (23.0, 18.9, 1.1, .85, 32), (24.6, 9.0, 0, 1.0, 4), (12.2, 21.6, 0, .9, 0), (27.9, 7.0, 0, 1.1, 0), (27.6, 22.6, 0, 1.0, 14), (28.6, 22.4, 0, 1.0, -4), (28.0, 22.5, 1.0, .85, 10), (17.4, 27.6, 0, 1.0, 5)])
g.push(22.8, 11.3, 0, 40); sandbags(g, 2.4, 4); g.pop(); g.push(15.0, 19.4, 0, 100); cart(g, 'none'); g.nocol = True; g.push(.2, 0, .72); [(g.push(0, -.36 + i * .24, .12), g.tube((-.7, 0, 0), (.7, 0, 0), .12, ['carpet', 'ikat1', 'ikat2', 'carpet'][i], 10), g.pop()) for i in range(4)]; g.pop(); g.nocol = False; g.pop()
for x, y, f in [(12.4, 13.6, (.80, .36, .06)), (12.35, 14.3, (.62, .10, .05)), (12.45, 15.0, (.86, .70, .30)), (24.7, 21.9, (.36, .22, .10)), (28.6, 11.4, (.70, .56, .12)), (28.6, 12.1, (.62, .10, .05))]: g.push(x, y); sack(g, f, 1.15); g.pop()
for x, y, s in [(24.6, 6.5, 1), (12.1, 5.2, 1), (12.7, 4.9, .8), (28.8, 18.4, 1.05), (28.4, 18.9, .8)]: g.push(x, y); jar(g, s); g.pop()
g.push(11.28, 12.4, 2.2, 90); banner(g, 'B'); g.pop(); g.push(24.3, 3.42 + 1.0, 2.0, 180); banner(g, 'B'); g.pop()

# ------------------------------------------------------------------ bazaar street
g.awall(15.6, 3.9, 29.6, 3.9, 0, 5.2, .9, 'wallmix', [(5.9, 4.0, 2.6, 4.0)], 'brick', tint=sand); g.push(15.8, 4.1, 5.2); merlons(g, 13.6); g.pop()
g.awall(15.6, -18.0, 29.6, -18.0, 0, 5.0, .9, 'brick', [(6.6, 5.0, 2.7, 4.2)]); g.push(15.8, -17.8, 5.0); merlons(g, 13.6, 'brick'); g.pop()
for i, (y, cl, gd) in enumerate([(-15.4, 'ikat1', 'fruit'), (-11.9, 'ikat2', 'spice'), (-8.4, 'ikat1', 'cloth'), (-4.9, 'ikat2', 'jar'), (-1.4, 'ikat1', 'fruit')]): g.push(28.95, y, 0, -90); stall(g, 3.0, 1.5, cl, gd); g.pop()
for i, (y, cl, gd) in enumerate([(-10.8, 'ikat2', 'cloth'), (-.4, 'ikat2', 'spice')]): g.push(16.45, y, 0, 90); stall(g, 2.8, 1.4, cl, gd, 2.0); g.pop()
for y, c, z in [(-14.2, 'ikat2', 5.0), (-9.0, 'ikat1', 4.9), (-3.2, 'ikat2', 5.0)]: g.push(16.3, y, z, RR.uniform(-4, 4)); hangcloth(g, 12.9, 1.9, c, .7, 14); g.pop()
crates(g, [(22.2, -11.6, 0, 1.15, 10), (22.1, -10.4, 0, 1.0, -8), (22.2, -11.2, 1.15, .85, 34), (19.0, -6.6, 0, 1.0, 5), (25.0, -5.2, 0, 1.1, -14), (17.0, -15.8, 0, 1.0, 0), (17.0, -14.7, 0, .85, 8), (24.4, 2.4, 0, 1.0, 6)]); g.push(21.2, -2.6, 0, 62); cart(g); g.pop()
g.push(22.3, -17.4, 0, 0); g.pop(); g.push(16.4, -13.2, 1.0, 90); carpet(g, 1.6, 2.4); g.pop(); g.push(16.42, 1.9, 1.1, 90); carpet(g, 1.3, 2.0, tint=(.7, .85, 1.15)); g.pop()
for x, y, f in [(26.4, -13.6, (.7, .56, .12)), (26.3, -10.1, (.8, .36, .06)), (17.0, -8.6, (.36, .22, .1)), (17.6, -8.3, (.62, .1, .05))]: g.push(x, y); sack(g, f, 1.2); g.pop()
lamp(22.4, -8.2, 4.6, .5, 24)

# ------------------------------------------------------------------ attackers' square
for x, y, r in [(-9.6, -24.0, 10), (10.4, -23.6, -12)]: g.push(x, y, 0, r); sandbags(g, 4.2, 5, .05); g.pop()
for x, y, r in [(-19.6, -22.4, 0), (-17.4, -22.4, 0), (18.4, -23.6, 90), (-26.8, -24.6, 90)]: g.push(x, y, 0, r); barrier(g); g.pop()
crates(g, [(-4.9, -23.6, 0, 1.1, 5), (-4.8, -22.4, 0, 1.0, -9), (13.8, -20.0, 0, 1.0, 5), (14.9, -20.1, 0, 1.0, -7), (14.3, -20.0, 1.0, .85, 22), (-22.0, -29.6, 0, 1.1, 12), (24.6, -28.0, 0, 1.15, 8), (24.4, -26.8, 0, 1.0, -6)])
for x, y, r in [(4.6, -30.6, 15), (5.7, -30.4, -10), (-4.8, -30.8, 80)]: g.push(x, y, 0, r); ammobox(g); g.pop()
for x, y, t in [(-12.6, -19.3, (.55, .16, .1)), (-12.0, -19.2, (.12, .3, .4)), (20.0, -31.4, (.62, .44, .12)), (20.7, -31.2, (.55, .16, .1))]: g.push(x, y); barrel(g, t); g.pop()
for x, y, h in [(-15.0, -31.2, 11), (-18.4, -31.4, 12.4), (14.2, -31.3, 11.8), (10.8, -31.4, 10.4)]: g.push(x, y); poplar(g, h); g.pop()
g.push(-21.4, -20.6, 0, 200); cart(g); g.pop(); g.push(26.2, -21.2, 0, 160); cart(g, 'none'); g.pop()

# ------------------------------------------------------------------ defenders' garden
for sx in (-1, 1):
    g.box(sx * 5.6 - 1.7, 16.6, 0, sx * 5.6 + 1.7, 21.2, .42, 'brick', skip='b'); g.quad((sx * 5.6 - 1.5, 16.8, .43), (sx * 5.6 + 1.5, 16.8, .43), (sx * 5.6 + 1.5, 21.0, .43), (sx * 5.6 - 1.5, 21.0, .43), 'dirt', tint=(.52, .42, .34))
    for k in range(7): g.push(sx * 5.6 + RR.uniform(-1.1, 1.1), 17.2 + k * .55, .4); g.nocol = True; bush(g, RR.uniform(.55, .85), 12, roses=5); g.nocol = False; g.pop()
    g.push(sx * 6.6, 25.6); tree(g, 5.6, 2.2, 90, (.96, 1.02, .85)); g.pop(); g.push(sx * 8.9, 23.2, 0, 90); bench(g); g.pop()
for i in range(4): g.quad((-1.6, 13.7 + i * 4, .002), (1.6, 13.7 + i * 4, .002), (1.6, 17.7 + i * 4, .002), (-1.6, 17.7 + i * 4, .002), 'paving', tint=(1.05, 1.03, 1))
g.push(0, 29.2, 0); g.nocol = True; g.awall(-3.4, 0, 3.4, 0, 0, 6.8, .7, 'brick', ends=True); g.box(-2.9, -.42, 5.0, 2.9, -.30, 6.4, 'tile', skip='n'); [g.box(sx * 2.7 - .25, -.42, .6, sx * 2.7 + .25, -.30, 5.0, 'tile', skip='nb') for sx in (-1, 1)]; g.push(0, -.36, 0); door(g, 1.9, 3.0); g.pop(); g.push(0, 1.2, 6.8); dome(g, 2.9, 3.4, drum=1.0); g.pop(); g.nocol = False; g.pop(); g.cbox(-3.4, 28.75, 0, 3.4, 29.6, 7, False)
for x, y, r in [(-3.6, 27.6, 5), (3.5, 27.5, -8)]: g.push(x, y, 0, r); ammobox(g); g.pop()
crates(g, [(8.4, 15.0, 0, 1.0, 4), (-8.4, 15.0, 0, 1.0, -6)])

# ================================================================== to Blender
if __name__ == '__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; TX = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'tex')
    mats = {}
    for name in g.parts:
        m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = .85; vc = nt.nodes.new('ShaderNodeVertexColor'); vc.layer_name = 'Col'; mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1; nt.links.new(vc.outputs[0], mx.inputs[7]); p = f'{TX}/{name}_a.webp'
        if os.path.exists(p):
            t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(p); t.image.alpha_mode = 'STRAIGHT' if name in ('leaves', 'decalA', 'decalB') else 'CHANNEL_PACKED'; u = nt.nodes.new('ShaderNodeUVMap'); u.uv_map = 'UVMap'; nt.links.new(u.outputs[0], t.inputs[0]); nt.links.new(t.outputs[0], mx.inputs[6])
            if name in ('leaves', 'decalA', 'decalB'): nt.links.new(t.outputs[1], b.inputs['Alpha'])
        else: mx.inputs[6].default_value = (1, 1, 1, 1)
        nt.links.new(mx.outputs[2], b.inputs['Base Color'])
        if name in ('ikat1', 'ikat2', 'leaves'):
            tr = nt.nodes.new('ShaderNodeBsdfTranslucent'); ms = nt.nodes.new('ShaderNodeMixShader'); ms.inputs[0].default_value = .45; out = nt.nodes['Material Output']; nt.links.new(mx.outputs[2], tr.inputs[0]); nt.links.new(b.outputs[0], ms.inputs[1]); nt.links.new(tr.outputs[0], ms.inputs[2]); src = ms
            if name == 'leaves': tp = nt.nodes.new('ShaderNodeBsdfTransparent'); m2 = nt.nodes.new('ShaderNodeMixShader'); nt.links.new(t.outputs[1], m2.inputs[0]); nt.links.new(tp.outputs[0], m2.inputs[1]); nt.links.new(ms.outputs[0], m2.inputs[2]); src = m2
            nt.links.new(src.outputs[0], out.inputs[0])
        if name == 'emit': b.inputs['Emission Color'].default_value = (1, .62, .28, 1); b.inputs['Emission Strength'].default_value = 6
        if name == 'water': b.inputs['Base Color'].default_value = (.02, .10, .11, 1); nt.links.remove(b.inputs['Base Color'].links[0]); b.inputs['Roughness'].default_value = .05
        mats[name] = m
    tot = 0
    for name, P in g.parts.items():
        me = bpy.data.meshes.new(name); me.from_pydata(P['v'], [], P['f']); uv = me.uv_layers.new(name='UVMap'); ca = me.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER'); k = 0; uu = []; cc = []
        for f, u, c in zip(P['f'], P['uv'], P['c']): uu += [x for q in u for x in q]; cc += [*c, 1.0] * len(f)
        uv.data.foreach_set('uv', uu); ca.data.foreach_set('color', cc); me.polygons.foreach_set('use_smooth', P['sm']); me.materials.append(mats[name]); me.validate(); me.update(); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
        if any(P['sm']): me.set_sharp_from_angle(angle=math.radians(48))
        t = sum(len(f) - 2 for f in P['f']); tot += t; print(f'{name:9s} {t:7d} tris')
    V, F = [], []
    for v, f in g.cols: b = len(V); V += v; F += [tuple(b + i for i in q) for q in f]
    me = bpy.data.meshes.new('col'); me.from_pydata(V, [], F); o = bpy.data.objects.new('world-colonly', me); sc.collection.objects.link(o); o.hide_render = True; print('TOTAL', tot, 'collision tris', sum(len(f) - 2 for f in F), 'pieces', len(g.cols))
    V, F = [], []
    for v, f in g.occs: b = len(V); V += v; F += [tuple(b + i for i in q) for q in f]
    me = bpy.data.meshes.new('occ'); me.from_pydata(V, [], F); o = bpy.data.objects.new('occ', me); sc.collection.objects.link(o); o.hide_render = True; print('occluders', len(g.occs))
    me = bpy.data.meshes.new('probe'); me.from_pydata([(-32, -34, 1.2), (32, -34, 1.2), (32, 30, 1.2), (-32, 30, 1.2)], [], [(0, 1, 2, 3)]); uv = me.uv_layers.new(name='LM'); uv.data.foreach_set('uv', [0, 0, 1, 0, 1, 1, 0, 1]); mt = bpy.data.materials.new('probe'); mt.use_nodes = True; mt.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (1, 1, 1, 1); mt.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = 0; me.materials.append(mt); o = bpy.data.objects.new('probe', me); sc.collection.objects.link(o); o.visible_diffuse = o.visible_glossy = o.visible_shadow = o.visible_transmission = o.visible_volume_scatter = False
    for i, (x, y, z, e) in enumerate(LIGHTS): l = bpy.data.lights.new(f'lamp{i}', 'POINT'); l.energy = e; l.color = (1, .60, .28); l.shadow_soft_size = .08; o = bpy.data.objects.new(f'lamp{i}', l); o.location = (x, y, z); sc.collection.objects.link(o)
    for i, (x, y, z, e) in enumerate(LIGHTS2): l = bpy.data.lights.new(f'xlamp{i}', 'POINT'); l.energy = e; l.color = (1, .60, .28); l.shadow_soft_size = .08; o = bpy.data.objects.new(f'xlamp{i}', l); o.location = (x, y, z); sc.collection.objects.link(o)
    json.dump(dict(site_a=SITE_A, site_b=SITE_B, lamps=LIGHTS), open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'qala_meta.json'), 'w'))
    s = bpy.data.lights.new('sun', 'SUN'); s.energy = 4.2; s.angle = math.radians(1.2); s.color = (1, .86, .68); o = bpy.data.objects.new('sun', s); o.rotation_euler = (math.radians(50), 0, math.radians(-38)); sc.collection.objects.link(o)
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.42, .60, .95, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .9
    bpy.ops.wm.save_as_mainfile(filepath='/tmp/claude-0/s/327318189982/scratchpad/work/qala.blend')
