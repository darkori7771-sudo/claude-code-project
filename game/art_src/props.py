"""Original props for the fortress map. Every function draws at the current transform of g, base at z=0."""
import math, random
from geo import *
R = random.Random(7); SUNW = Vector((-.47, -.60, .643)).normalized()
def crate(g, s=1.0, tint=(1, 1, 1), h=None): g.bbox(-s / 2, -s / 2, 0, s / 2, s / 2, h or s, 'crate', .022 * s, True, tint)
def crates(g, layout, base=1.0):
    """layout: list of (x, y, level, size, rot)"""
    for x, y, z, s, r in layout: g.push(x, y, z, r); k = R.uniform(.82, 1.08); crate(g, s, (k, k * R.uniform(.96, 1.0), k * R.uniform(.92, 1.0))); g.pop()
def ammobox(g, tint=(.33, .38, .24)):
    g.bbox(-.45, -.22, 0, .45, .22, .30, 'metal', .015, False, tint); g.nocol = True; g.bbox(-.46, -.23, .30, .46, .23, .36, 'metal', .012, False, tuple(c * .9 for c in tint))
    for x in (-.3, .3): g.box(x - .03, -.245, .22, x + .03, -.22, .36, 'metal', tint=(.5, .5, .48))
    g.nocol = False
def barrel(g, tint=(.55, .16, .10)):
    p = [(.262, 0), (.29, .02), (.283, .05), (.283, .28), (.297, .295), (.297, .305), (.283, .32), (.283, .57), (.297, .585), (.297, .595), (.283, .61), (.283, .84), (.29, .87), (.27, .885), (.262, .86), (0.001, .858)]
    g.revolve(p, 'metal', 18, tint=tint, urep=2, col=(.29, 0, .88))
def jar(g, s=1.0, tint=(1.05, .72, .50)):
    p = [(.10, 0), (.16, .04), (.235, .20), (.25, .34), (.20, .50), (.115, .59), (.105, .64), (.14, .68), (.12, .68), (.09, .63), (.085, .55)]; g.revolve([(r * s, z * s) for r, z in p], 'clay', 14, tint=tint, col=(.22 * s, 0, .6 * s) if s > .8 else None)
def sack(g, fill=(.8, .45, .1), s=1.0):
    p = [(.20, 0), (.27, .06), (.285, .22), (.25, .40), (.27, .47), (.285, .50), (.25, .50), (.23, .43)]; g.revolve([(r * s, z * s) for r, z in p], 'burlap', 12, tint=(1, .97, .9)); g.revolve([(.24 * s, .43 * s), (.14 * s, .50 * s), (.001, .54 * s)], 'plain', 12, tint=fill)
def ball(g, r, tint, mat='plain', seg=8, rings=5, sz=1.0): g.revolve([(max(.001, r * math.cos(a)), r * sz * (1 + math.sin(a))) for a in [-pi / 2 + pi * i / rings for i in range(rings + 1)]], mat, seg, tint=tint, urep=1)
def fruitbox(g, tint, r=.055):
    g.box(-.28, -.19, 0, .28, .19, .16, 'wood', skip='t', grain='x', tint=(1.5, 1.35, 1.1), col=False); g.box(-.26, -.17, .10, .26, .17, .11, 'plain', tint=tuple(c * .5 for c in tint), col=False)
    nx, ny = int(.50 / (2 * r)), int(.33 / (2 * r))
    for i in range(nx):
        for j in range(ny): g.push(-.25 + r + i * 2 * r * 1.02 + R.uniform(-.01, .01), -.165 + r + j * 2 * r * 1.02, .10 + R.uniform(0, .02)); k = R.uniform(.8, 1.1); ball(g, r, tuple(c * k for c in tint), seg=6, rings=4); g.pop()
def sandbag(g, tint=(1, 1, 1)):
    L, W, H = .30, .165, .085; seg, V, F, U = 10, [], [], []
    rings = [(-1, .25), (-.7, .85), (0, 1), (.7, .85), (1, .25)]
    for z, k in rings:
        for i in range(seg):
            a = 2 * pi * i / seg; c, n = math.cos(a), math.sin(a); e = .62; V.append((L * k ** .5 * abs(c) ** e * (1 if c >= 0 else -1), W * k ** .7 * abs(n) ** e * (1 if n >= 0 else -1), H + z * H))
    for j in range(len(rings) - 1):
        for i in range(seg): F.append((j * seg + i, j * seg + (i + 1) % seg, (j + 1) * seg + (i + 1) % seg, (j + 1) * seg + i))
    n = len(rings); F.append(tuple(range((n - 1) * seg, n * seg))); g.add('burlap', V, F, None, True, tint)
def sandbags(g, L, rows=4, curve=0):
    n = int(L / .58)
    for r in range(rows):
        for i in range(n - (r % 2)):
            x = -L / 2 + .29 + (i + (r % 2) * .5) * .58; g.push(x, curve * x * x + R.uniform(-.015, .015), r * .155, R.uniform(-5, 5) + math.degrees(math.atan(2 * curve * x))); k = R.uniform(.85, 1.1); sandbag(g, (k, k, k * .97)); g.pop()
    g.cbox(-L / 2, -.17 + (curve * L * L / 4 if curve < 0 else 0), 0, L / 2, .17 + (curve * L * L / 4 if curve > 0 else 0), rows * .155 + .02)
def barrier(g, L=2.0, tint=(1, 1, 1)):
    p = [(-.30, 0), (.30, 0), (.30, .08), (.15, .34), (.10, .86), (-.10, .86), (-.15, .34), (-.30, .08)]
    g.push(-L / 2, 0, 0, 90, 90); g.poly([(x, z) for x, z in p], 'concrete', L, tint=tint); g.pop(); g.cbox(-L / 2, -.2, 0, L / 2, .2, .86)
def beam(g, p0, p1, w=.16, h=None, tint=(1, 1, 1)):
    a, b = Vector(p0), Vector(p1); d = b - a; L = d.length; g.st.append(g.m.copy()); g.m = g.m @ Matrix.Translation(a) @ d.to_track_quat('X', 'Z').to_matrix().to_4x4(); h = h or w
    g.box(0, -w / 2, -h / 2, L, w / 2, h / 2, 'wood', grain='x', col=False, tint=tint); g.pop()
def column(g, h=4.0, r=.16):
    """carved Tajik aivan column: stone foot, bulb, tapering shaft, stepped capital"""
    g.bbox(-.24, -.24, 0, .24, .24, .22, 'concrete', .03, tint=(1.05, 1, .92)); k = r
    p = [(k * .75, .22), (k * .95, .30), (k * .62, .36), (k * 1.35, .50), (k * 1.75, .66), (k * 1.50, .84), (k * .80, .98), (k * .72, 1.03), (k * 1.0, 1.08), (k * 1.0, 1.14), (k * .92, 1.2), (k * .66, h - .62), (k * .85, h - .56), (k * .6, h - .5), (k * 1.0, h - .38), (k * 1.7, h - .20)]
    g.revolve(p, 'carved', 14, urep=2, col=(.2, 0, h)); g.bbox(-.30, -.30, h - .20, .30, .30, h, 'carved', .02, col=False)
def lantern(g, hang=.6):
    g.tube((0, 0, 0), (0, 0, -hang), .012, 'metal', 5, tint=(.12, .11, .1)); g.push(0, 0, -hang); g.revolve([(.02, 0), (.12, -.06), (.125, -.08)], 'metal', 6, tint=(.2, .16, .10), smooth=False, inward=True); g.revolve([(.095, -.08), (.075, -.34)], 'emit', 6, tint=(1.0, .72, .38), smooth=False, inward=True)
    g.revolve([(.10, -.34), (.10, -.37), (.02, -.42)], 'metal', 6, tint=(.2, .16, .10), smooth=False, inward=True); g.pop()
def awning(g, w, d, z0, z1, mat='ikat1', sag=.12, n=6, tint=(1, 1, 1), fringe=.22):
    """cloth from back edge (y=0,z0) to the front edge (y=-d,z1)"""
    V, F, U = [], [], []; T = 1.5
    for j in range(n + 1):
        t = j / n
        for i in range(n + 1): u = i / n; V.append((-w / 2 + w * u, -d * t, z0 + (z1 - z0) * t - sag * math.sin(pi * t) * (.6 + .4 * math.sin(pi * u)) + .02 * math.sin(u * 19))); 
    for j in range(n):
        for i in range(n): a = j * (n + 1) + i; F.append((a, a + n + 1, a + n + 2, a + 1)); U.append([((V[q][0]) / T, (j + dj) / n * d / T) for q, dj in ((a, 0), (a + n + 1, 1), (a + n + 2, 1), (a + 1, 0))])
    g.add(mat, V, F, U, True, tint); g.add(mat, V, [f[::-1] for f in F], [u[::-1] for u in U], True, tuple(c * .8 for c in tint))
    m = 10; V, F, U = [], [], []
    for i in range(m + 1):
        x = -w / 2 + w * i / m; V += [(x, -d, z1 + .02 * math.sin(i / m * 19)), (x, -d - .02, z1 - fringe * (1 if i % 2 else .55))]
    for i in range(m): F.append((2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2)); U.append([(V[q][0] / T, d / T + (0 if q % 2 == 0 else fringe / T)) for q in F[-1]])
    g.add(mat, V, F, U, False, tint); g.add(mat, V, [f[::-1] for f in F], [u[::-1] for u in U], False, tint)
def hangcloth(g, L, w, mat, sag=.5, n=10):
    """sheet hung across a street along x"""
    V, F, U = [], [], []; T = 1.5
    for i in range(n + 1):
        t = i / n; z = -sag * 4 * t * (1 - t)
        for j in range(4): V.append((L * t, (j / 3 - .5) * w, z + .05 * math.sin(j * 2.1 + i * .9)))
    for i in range(n):
        for j in range(3): a = i * 4 + j; f = (a, a + 4, a + 5, a + 1); F.append(f); U.append([(V[q][1] / T, V[q][0] / T) for q in f])
    g.add(mat, V, F, U, True); g.add(mat, V, [f[::-1] for f in F], [u[::-1] for u in U], True)
def carpet(g, w=1.6, h=2.4, flat=False, tint=(1, 1, 1)):
    if flat: g.quad((-w / 2, -h / 2, .012), (w / 2, -h / 2, .012), (w / 2, h / 2, .012), (-w / 2, h / 2, .012), 'carpet', [(0, 0), (1, 0), (1, 1), (0, 1)], tint)
    else: g.quad((-w / 2, -.03, 0), (w / 2, -.03, 0), (w / 2, -.02, h), (-w / 2, -.02, h), 'carpet', [(0, 0), (1, 0), (1, 1), (0, 1)], tint); g.tube((-w / 2 - .1, -.03, h), (w / 2 + .1, -.03, h), .025, 'wood', 6)
def stall(g, w=3.0, d=1.5, cloth='ikat1', goods='fruit', aw=2.4):
    g.box(-w / 2, -d, 0, w / 2, -.35, .82, 'wood', grain='x', tint=(1.1, 1.05, 1)); g.quad((-w / 2 - .02, -d - .015, .10), (w / 2 + .02, -d - .015, .10), (w / 2 + .02, -d - .015, .86), (-w / 2 - .02, -d - .015, .86), cloth, [(0, 0), (w / 1.5, 0), (w / 1.5, .5), (0, .5)])
    for x in (-w / 2 + .06, w / 2 - .06):
        beam(g, (x, -d - .1, 0), (x, -d - .1, 2.35), .09); beam(g, (x, -.1, 0), (x, -.1, 2.95), .09); beam(g, (x, -.05, 2.9), (x, -d - .15, 2.33), .07)
    g.push(0, 0, 2.98); awning(g, w + .3, aw, 0, -.78, cloth); g.pop(); n = int(w / .62)
    cs = [(.85, .28, .10), (.86, .62, .10), (.35, .50, .12), (.62, .10, .12), (.80, .72, .22), (.45, .16, .30)]
    for i in range(n):
        x = -w / 2 + .32 + i * .62
        if goods == 'fruit': g.push(x, -d + .30, .83, 0, 14); fruitbox(g, cs[i % 6], .055 if i % 2 else .07); g.pop(); g.push(x, -d + .75, .90, 0, 14); fruitbox(g, cs[(i + 3) % 6], .06); g.pop()
        elif goods == 'spice': g.push(x, -d + .35, .82, 0, 0, 0, .78); sack(g, [(.80, .36, .06), (.62, .10, .05), (.70, .56, .12), (.36, .22, .10), (.86, .70, .30)][i % 5]); g.pop()
        elif goods == 'cloth':
            for k in range(3): g.tube((x - .22, -d + .28 + k * .24, .92 + (.0 if k % 2 else .02)), (x + .30, -d + .28 + k * .24, .92), .10, ['ikat1', 'ikat2', 'carpet'][(i + k) % 3], 10)
        else: g.push(x, -d + .35, .83); jar(g, .62 + .1 * (i % 3)); g.pop(); g.push(x + .28, -d + .72, .83); jar(g, .45, (.35, .75, .82)); g.pop()
def cart(g, load='melon'):
    g.box(-1.1, -.6, .62, 1.1, .6, .70, 'wood', grain='x'); 
    for y in (-.6, .56): g.box(-1.1, y, .70, 1.1, y + .04, 1.0, 'wood', grain='x', col=False)
    for x in (-1.1, 1.06): g.box(x, -.6, .70, x + .04, .6, 1.0, 'wood', grain='y', col=False)
    for y in (-.36, .36): beam(g, (1.0, y, .66), (2.4, y * .8, .52), .08)
    for y in (-.72, .72):
        g.push(0, y, .55, 0, 90); g.revolve([(.55, -.04), (.55, .04), (.47, .04), (.47, -.04), (.55, -.04)], 'wood', 18, smooth=False, urep=4); g.cyl(.10, -.09, .09, 'wood', 8)
        for k in range(8): a = k * pi / 4; beam(g, (.08 * math.cos(a), .08 * math.sin(a), 0), (.49 * math.cos(a), .49 * math.sin(a), 0), .05)
        g.pop()
    g.cbox(-1.1, -.76, 0, 1.1, .76, 1.05)
    for i in range(26 if load == 'melon' else 0):
        lv = 0 if i < 16 else 1; x, y = R.uniform(-.88, .88) * (1 if lv == 0 else .7), R.uniform(-.40, .40) * (1 if lv == 0 else .6); g.push(x, y, .70 + lv * .22, R.uniform(0, 180), 0, 90 if 0 else 0); c = R.choice([(.78, .66, .22), (.70, .62, .26), (.22, .38, .14), (.16, .30, .12)]); ball(g, R.uniform(.13, .17), c, seg=9, rings=6, sz=.92); g.pop()
def tandoor(g):
    g.revolve([(.62, 0), (.64, .3), (.58, .62), (.42, .86), (.30, .92), (.27, .90), (.30, .7), (.34, .4)], 'clay', 16, tint=(.9, .8, .72), col=(.60, 0, .9)); g.revolve([(.31, .5), (.001, .5)], 'plain', 10, tint=(.03, .02, .02))
def well(g):
    g.revolve([(.85, 0), (.85, .75), (.62, .75), (.62, .1)], 'brick', 16, smooth=False, col=(.85, 0, .75)); g.revolve([(.62, .3), (.001, .3)], 'plain', 12, tint=(.02, .03, .035))
    for x in (-.95, .95): beam(g, (x, 0, 0), (x, 0, 2.0), .12)
    beam(g, (-1.15, 0, 1.95), (1.15, 0, 1.95), .12); g.tube((0, 0, 1.9), (0, 0, 1.05), .012, 'burlap', 5); g.push(0, 0, .85); g.revolve([(.11, 0), (.14, .22), (.12, .22)], 'wood', 10); g.pop()
def bench(g, w=1.8):
    g.box(-w / 2, -.22, .42, w / 2, .22, .48, 'wood', grain='x', col=False)
    for x in (-w / 2 + .15, w / 2 - .15): g.box(x - .05, -.18, 0, x + .05, .18, .42, 'wood', grain='z', col=False)
    g.cbox(-w / 2, -.22, 0, w / 2, .22, .48)
def door(g, w=1.3, h=2.4, two=True, tint=(1, 1, 1)):
    """closed carved door on a wall, facing -y"""
    f = .14; g.nocol = True; g.box(-w / 2 - f, -.10, 0, -w / 2, .02, h + f, 'wood', grain='z'); g.box(w / 2, -.10, 0, w / 2 + f, .02, h + f, 'wood', grain='z'); g.box(-w / 2, -.10, h, w / 2, .02, h + f, 'wood', grain='x')
    for (a, b) in ([(-w / 2, -.01), (.01, w / 2)] if two else [(-w / 2, w / 2)]): g.box(a, -.045, .03, b, .0, h, 'carved', tint=tint)
    g.push(.09, -.05, 1.1, 0, 90); g.revolve([(.055, 0), (.055, .012), (.035, .012), (.035, 0)], 'metal', 10, tint=(.55, .42, .2)); g.pop(); g.nocol = False
def window(g, w=1.1, h=1.4, shut=True, tint=(1, 1, 1)):
    f = .09; g.nocol = True; g.quad((-w / 2, -.012, 0), (w / 2, -.012, 0), (w / 2, -.012, h), (-w / 2, -.012, h), 'plain', tint=(.03, .035, .045))
    for a in (-w / 2 - f, w / 2): g.box(a, -.09, -f, a + f, .02, h + f, 'wood', grain='z')
    for z in (-f, h): g.box(-w / 2, -.09, z, w / 2, .02, z + f, 'wood', grain='x')
    n = 5
    for i in range(1, n): x = -w / 2 + w * i / n; g.box(x - .014, -.05, 0, x + .014, -.02, h, 'wood', skip='tb', grain='z')
    for i in range(1, 6): z = h * i / 6; g.box(-w / 2, -.05, z - .014, w / 2, -.02, z + .014, 'wood', skip='we', grain='x')
    if shut:
        for sgn in (-1, 1): g.push(sgn * (w / 2 + f), -.09, 0, -sgn * 8); g.box(0 if sgn > 0 else -w / 2, -.045, 0, w / 2 if sgn > 0 else 0, 0, h, 'carved', tint=tint); g.pop()
    g.nocol = False
def merlons(g, L, mat='wallmix', w=.72, h=.95, t=.45, gap=.42, tint=(1, 1, 1)):
    n = int((L + gap) / (w + gap)); st = (L - n * (w + gap) + gap) / 2; pts = [(0, 0), (w, 0), (w, h * .62), (w * .84, h * .84), (w * .5, h), (w * .16, h * .84), (0, h * .62)]
    for i in range(n): g.push(st + i * (w + gap), t / 2, 0, 0, 90); g.poly(pts, mat, t, tint=tint); g.pop()
def tower(g, r=3.3, h=10.5, tiles=True, mat='brick', seg=28, a0=0, a1=2 * pi):
    g.revolve([(r * 1.10, 0), (r * 1.04, h * .35), (r, h - 2.6)], mat, seg, a0, a1); full = a1 - a0 > 6.2
    if tiles:
        g.revolve([(r, h - 2.6), (r + .09, h - 2.55), (r + .09, h - 2.45)], 'brick', seg, a0, a1, smooth=False); g.revolve([(r + .05, h - 2.45), (r + .05, h - 1.0)], 'tile', seg, a0, a1); g.revolve([(r + .09, h - 1.0), (r + .13, h - .9), (r + .13, h - .75), (r, h - .75)], 'brick', seg, a0, a1, smooth=False)
        g.revolve([(r, h - .75), (r + .22, h - .25), (r + .22, h)], mat, seg, a0, a1)
    else: g.revolve([(r, h - 2.6), (r, h - .6), (r + .2, h - .2), (r + .2, h)], mat, seg, a0, a1)
    g.revolve([(r + .22, h), (r - .45, h)], mat, seg, a0, a1, smooth=False); n = int((a1 - a0) * (r + .1) / 1.12)
    for i in range(n): a = a0 + (a1 - a0) * (i + .5) / n; g.push((r - .02) * math.cos(a), (r - .02) * math.sin(a), h, math.degrees(a) + 90); g.push(-.36, .2, 0, 0, 90); w = .70; g.poly([(0, 0), (w, 0), (w, .58), (w * .5, .92), (0, .58)], mat, .4); g.pop(); g.pop()
    k = 12; Rr = r * 1.06; V = [(Rr * math.cos(2 * pi * i / k), Rr * math.sin(2 * pi * i / k), z) for z in (0, h) for i in range(k)]
    if not g.nocol: g.cols.append(([tuple(g.m @ Vector(v)) for v in V], [(i, (i + 1) % k, k + (i + 1) % k, k + i) for i in range(k)] + [tuple(range(k, 2 * k))]))
def dome(g, r, h, mat='dome', seg=24, drum=0, rib=0):
    if drum: g.revolve([(r * .98, 0), (r * .98, drum)], 'tile', seg)
    p = [(r * math.cos(a) ** .92 * (1 + .10 * math.sin(2 * a)), drum + h * math.sin(a) ** 1.12) for a in [pi / 2 * i / 9 for i in range(9)]] + [(.02, drum + h * 1.10)]; g.revolve(p, mat, seg)
    g.push(0, 0, drum + h * 1.08); g.revolve([(.03, 0), (.10, .12), (.03, .22), (.07, .32), (.02, .42), (.003, .75)], 'metal', 8, tint=(.95, .72, .30)); g.pop()
def leafcards(g, n, rx, ry, rz, size, cells=(0, 1, 2, 3), tint=(1, 1, 1), shell=.55):
    for i in range(n):
        a, b = R.uniform(0, 2 * pi), math.asin(R.uniform(-.75, 1)); k = R.uniform(shell, 1); x, y, z = rx * k * math.cos(a) * math.cos(b), ry * k * math.sin(a) * math.cos(b), rz * k * math.sin(b); s = size * R.uniform(.75, 1.25)
        g.push(x, y, z, R.uniform(0, 360), R.uniform(35, 145), R.uniform(-40, 40)); c = R.choice(cells); u, v = (c % 2) * .5, (c // 2) * .5; e = .01; t = R.uniform(.82, 1.12); dd = Vector((x / rx, y / ry, z / rz)); dd = (g.m.to_3x3().inverted().transposed() @ Vector((0, 0, 0))) if 0 else dd; li = max(0.0, min(1.0, (dd.dot(SUNW) + .25) / 1.05)); li = li * li * (3 - 2 * li); up = .5 + .5 * z / rz; lt = (.30 + .30 * up + 1.42 * li, .34 + .34 * up + 1.24 * li, .34 + .34 * up + .92 * li); q = [(-s / 2, -s / 2, 0), (s / 2, -s / 2, 0), (s / 2, s / 2, 0), (-s / 2, s / 2, 0)]
        g.quad(*q, 'leaves', [(u + e, v + e), (u + .5 - e, v + e), (u + .5 - e, v + .5 - e), (u + e, v + .5 - e)], tuple(t * c * l for c, l in zip(tint, lt))); g.pop()
def tree(g, h=6.0, crown=2.4, n=110, tint=(1, 1, 1)):
    p = Vector((0, 0, 0)); r = .20 * h / 6; q = p
    for i in range(4): q = p + Vector((R.uniform(-.16, .16), R.uniform(-.16, .16), h * .14)); g.tube(tuple(p), tuple(q), r, 'wood', 9, r * .86, (.95, .9, .82), False); p = q; r *= .86
    for i in range(6): a = i * pi / 3 + R.uniform(-.3, .3); e = p + Vector((math.cos(a) * crown * .6, math.sin(a) * crown * .6, h * R.uniform(.14, .32))); g.tube(tuple(p - Vector((0, 0, .1 * i * .5))), tuple(e), r * .6, 'wood', 6, r * .2, (.95, .9, .82), False)
    g.push(0, 0, h * .80); leafcards(g, n, crown, crown, crown * .78, 1.35 * crown / 2.4, tint=tint); g.pop(); g.cbox(-.2, -.2, 0, .2, .2, h * .6)
def poplar(g, h=10, n=80):
    g.tube((0, 0, 0), (0, 0, h * .85), .16, 'wood', 7, .05, (1.1, 1.05, 1.0), False); g.push(0, 0, h * .57); leafcards(g, n, .95, .95, h * .43, 1.15, tint=(.9, 1.05, .8), shell=.3); g.pop(); g.cbox(-.18, -.18, 0, .18, .18, h * .6)
def bush(g, s=.7, n=16, tint=(.85, 1, .8), roses=0):
    g.push(0, 0, s * .55); leafcards(g, n, s * .6, s * .6, s * .5, s * .8, tint=tint)
    for i in range(roses): a, b = R.uniform(0, 6.28), R.uniform(.1, 1.3); g.push(s * .62 * math.cos(a) * math.cos(b), s * .62 * math.sin(a) * math.cos(b), s * .55 * math.sin(b)); ball(g, .055, R.choice([(.72, .04, .08), (.85, .12, .20), (.92, .55, .55)]), seg=6, rings=4); g.pop()
    g.pop()
def banner(g, letter, w=1.1, h=2.2):
    g.quad((-w / 2, -.02, 0), (w / 2, -.02, 0), (w / 2, -.02, h), (-w / 2, -.02, h), 'ban' + letter, [(0, 0), (1, 0), (1, 1), (0, 1)], two=False); g.tube((-w / 2 - .1, -.02, h), (w / 2 + .1, -.02, h), .03, 'wood', 6)
