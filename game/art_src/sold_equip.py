"""Equipment of both teams. b: plate carrier, high-cut helmet, headset, ballistic glasses. a: chest rig, boonie hat, keffiyeh, rucksack."""
import bpy, math
import numpy as np
from mathutils import Vector, Matrix, noise
from mathutils.bvhtree import BVHTree
import cloth as cl
from cloth import sm
from sold_cloth import rest
from gearkit import *
line = lambda d, w=.0012: np.exp(-(d / w) ** 2)
def at(S, a, b, t=0.0, up=(0, 0, 1), dz=0.0, rot=0.0):
    """frame on a surface: x to the side, y outwards, z up"""
    P, N = S(np.array([a], float), np.array([b], float)); P, N = P[0], N[0]; u = np.array(up, float); u = nz(u - N * (u @ N)); r = np.cross(N, u); m = Matrix(np.c_[r, N, u]).to_4x4(); m.translation = Vector(P + N * t + u * dz); return m @ Matrix.Rotation(math.radians(rot), 4, 'Y')
def put(M_, hi, lo): [xf(o, M_) for o in hi + (lo if isinstance(lo, list) else [lo])]; return hi, lo
class Sub:
    """rectangle cut out of a bigger surface"""
    def __init__(s, S, a0, a1, b0, b1): s.S, s.r = S, (a0, a1, b0, b1); s.wrap = False
    def __call__(s, a, b): q = s.r; return s.S(q[0] + (np.asarray(a) + 1) / 2 * (q[1] - q[0]), q[2] + np.asarray(b) * (q[3] - q[2]))
def ring(tr, c, u, e1, hs, n=72, grow=.0, far=.35, smooth=2, back=None):
    """taut band around a body: convex outline of the hits in every plane c + u*h; a = angle/pi from e1"""
    c, u, e1 = (np.array(q, float) for q in (c, u, e1)); u = nz(u); e1 = nz(e1 - u * (e1 @ u)); e2 = np.cross(e1, u) * 1.0; T = []; th = np.pi * np.linspace(-1, 1, n + 1)[:-1]; U = np.cos(th)[:, None] * e1 + np.sin(th)[:, None] * e2; last = None; R = []
    for h in hs:
        q = []
        for d in U: r = tr.ray_cast(Vector(c + u * h + d * far), Vector(-d), far); q.append((np.array(r[0]) - c - u * h) @ np.stack([e1, e2], 1) if r[0] is not None else None)
        q = np.array([x for x in q if x is not None])
        if len(q) < 8: R.append(R[-1] if R else np.full(n, .1)); continue
        hu = ConvexHull(q); eq = hu.equations; d2 = np.stack([np.cos(th), np.sin(th)], 1); dn = d2 @ eq[:, :2].T; with_ = np.where(dn > 1e-6, -eq[:, 2] / np.maximum(dn, 1e-6), 9); R.append(with_.min(1))
    R = np.array(R)
    for _ in range(smooth): R = (R + np.roll(R, 1, 1) + np.roll(R, -1, 1)) / 3
    if len(hs) > 2: R = .5 * R + .5 * R.mean(0) + np.linspace(-1, 1, len(hs))[:, None] * (R[-1] - R[0]) / 4
    T = [[c + u * h + d * (R[i, j] + grow) for j, d in enumerate(U)] for i, h in enumerate(hs)]; out = lambda P: nz((P - c) - ((P - c) @ u)[..., None] * u); return Tab(T, out, True)
def star(x, z, r=.022):
    """eight pointed star, the badge of the game"""
    a = np.arctan2(z, x); q = np.hypot(x, z); s = lambda o: np.maximum(np.abs(q * np.cos(a + o)), np.abs(q * np.sin(a + o))); return sm(r * .74 + .0008, r * .74 - .0008, np.minimum(s(0), s(math.pi / 4)))
def snap(tr, P, off=.003, it=3):
    """drops a guessed path on a surface"""
    Q, N = [], []
    for p in P: h = tr.find_nearest(Vector(p)); Q.append(np.array(h[0])); N.append(np.array(h[1]))
    Q, N = np.array(Q), np.array(N)
    for _ in range(it): N[1:-1] = nz(N[:-2] + 2 * N[1:-1] + N[2:]); Q[1:-1] = (Q[:-2] + 2 * Q[1:-1] + Q[2:]) / 4
    return Q + N * off, N
# ---------------------------------------------------------------------------- pouches
def magpouch(s, n, w=.074, d=.030, h=.100):
    m = s.m; H, L = soft(f'mp{n}', w, d, h, .006, .0035, .0010, .0028, n, m['pouch']); H += [xf(rbox(f'mpw{n}', -w / 2 + .004, w / 2 - .004, d + .0025, d + .0052, h * .30, h * .30 + .025, .001, 2, m['vest'])), ] if 0 else []
    a = [(-w / 2 + .007, w / 2 - .007, .004, d - .004, h - .02, h + .044), (-w / 2 + .0045, w / 2 - .0045, .0025, d - .0025, h + .044, h + .054)]; hh, ll = boxes(f'mg{n}', a, m['mag'], .0028, 3); H += hh; H += [rbox(f'mr{n}{i}', -w / 2 + .012, w / 2 - .012, d - .0045, d - .0030, h + .006 + i * .0075, h + .0095 + i * .0075, .0006, 1, m['mag']) for i in range(5)]
    P = dense([(-.022, d + .004, h * .80), (-.018, d + .003, h + .02), (-.012, d - .002, h + .050), (0, d * .5, h + .058), (.012, d - .002, h + .050), (.018, d + .003, h + .02), (.022, d + .004, h * .80)], .006); t = tube(f'bg{n}', P, .0019, m['rubber'], 6); H.append(t[0]); bpy.data.objects.remove(t[1]); H.append(rbox(f'tb{n}', -.0075, .0075, d - .002, d + .0045, h + .028, h + .052, .0015, 2, m['vest'])); wb = strip(f'wb{n}', w - .008, .024, .0022, m['pouch']); H.append(xf(wb, mat4((0, d + .0025, h * .42)))); return H, [L] + ll
def strip(name, w, h, t, mat, tacks=True):
    S = Tab([[(x, 0, z) for x in np.linspace(-w / 2, w / 2, 5)] for z in np.linspace(0, h, 5)], (0, 1, 0)); f = lambda x, z: (-.0010 * line(np.minimum(z - .0028, h - .0028 - z), .0008) - (.0013 * line(((x / .0381 + .5) % 1 - .5) * .0381, .0016) if tacks else 0), np.ones_like(x)); H, L = sheet(name, S, w, h, t, .0012, f, mat=mat, res=.0014); bpy.data.objects.remove(L); return H
def flap(s, n, w, d, h, fl=.05, mat='pouch', r=.007, bulge=.004, buck=True, seed=0, wr=.0014, vox=.003, strap=.025):
    m = s.m; H, L = soft(f'fp{n}', w, d, h, r, bulge, wr, vox, n + seed, m[mat]); H2, L2 = soft(f'ff{n}', w + .005, d + .006, fl, r * .8, bulge * .9, wr * .8, vox, n + seed + 5, m[mat]); q = mat4((0, 0, h - fl + .005)); [xf(o, q) for o in H2 + [L2]]; H += H2
    if strap: a = xf(strip(f'fs{n}', strap, fl + .028, .0024, m['vest'], False), mat4((0, d + .0085, h - fl - .026))); H.append(a)
    if buck: H += [xf(o, mat4((0, d + .0090, h - fl - .004))) for o in buckle(m['poly'], strap / .025 * .9 if strap else .8)]
    return H, [L, L2]
def radio(s):
    m = s.m; H, L = soft('rp', .068, .040, .105, .006, .003, .001, .003, 3, m['pouch']); h, l = boxes('rd', [(-.029, .029, .005, .036, .08, .148)], m['poly'], .004, 3); H += h; H += [rbox('rk', -.020, -.008, .012, .024, .146, .160, .003, 3, m['poly']), rbox('rs', -.018, .020, .035, .0375, .112, .136, .001, 1, m['rubber'])]; P = dense([(.018, .020, .146), (.018, .020, .20), (.020, .012, .27), (.026, -.004, .345)], .01); r = np.r_[.0062, .0062, np.linspace(.0052, .0026, len(P) - 2)]; t = tube('ant', P, r, m['rubber'], 8, 4, 7); c = xf(strip('rst', .02, .08, .002, m['vest'], False), mat4((0, .042, .06))); return H + [t[0], c], [L] + l + [t[1]]
def grenade(s, n):
    m = s.m; H, L = soft(f'gp{n}', .056, .050, .070, .014, .003, .001, .003, n, m['pouch']); a = np.linspace(0, math.pi, 9); P = [(0, .025, .055 + i * .004) for i in range(9)]; r = [.0235, .0238, .0232, .0220, .0200, .0165, .0120, .0110, .0110]; t = tube(f'gb{n}', P, r, m['metal'] if s.k == 'b' else m['pack'], 16, 8, 3, (0, 1, 0)); c = rbox(f'gl{n}', -.005, .005, .030, .047, .058, .092, .002, 2, m['metal']); return H + [t[0], c, xf(strip(f'gs{n}', .02, .05, .002, m['vest'], False), mat4((0, .053, .045)))], [L, t[1]]
def strap_over(s, x0, w, t, z0, mat, name, ends=(12, 166), detail=None):
    """padded shoulder strap from the chest over the shoulder to the back"""
    T = s.T['chest']; c = np.array((x0, .015, z0 - .075)); rows = []; ph = np.radians(np.linspace(*ends, 34))
    for dx in np.linspace(-w / 2, w / 2, 5):
        q = []
        for p in ph: d = np.array((0, math.cos(p), math.sin(p))); h = T.ray_cast(Vector(c + (dx, 0, 0) + d * .32), Vector(-d), .32); q.append((np.array(h[0]) - c - (dx, 0, 0))[1:] if h[0] else None)
        g = np.array([v for v in q if v is not None]); eq = ConvexHull(np.r_[g, [[0, -.02]]]).equations; dv = np.stack([np.cos(ph), np.sin(ph)], 1); dn = dv @ eq[:, :2].T; R = np.where(dn > 1e-6, -eq[:, 2] / np.maximum(dn, 1e-6), 9).min(1)
        for _ in range(3): R[1:-1] = (R[:-2] + 2 * R[1:-1] + R[2:]) / 4
        rows.append([c + (dx, 0, 0) + np.array((0, *(v * (r + .003)))) for v, r in zip(dv, R)])
    rows = np.array(rows).transpose(1, 0, 2); S = Tab(rows, lambda P: nz(P - c)); L = np.linalg.norm(np.diff(rows[:, 2], axis=0), axis=1).sum(); return S, L, sheet(name, S, w, L, t, .006, detail, mat=mat, res=.0030, na=4, nb=11, ends=False)
def dress(s): (dress_b if s.k == 'b' else dress_a)(s); common(s)
def common(s):
    B, m, J = s.B, s.m, s.B.R.J
    # belt
    hz = J['pelvis'][0][2] + .046; T = s.T['hips']; S = ring(T, (0, .005, hz), (0, 0, 1), (0, 1, 0), [-.024, -.008, .008, .024], grow=.004); H, L = sheet('belt', S, .95, .046, .0055, .0025, lambda x, z: (-.0008 * line(np.minimum(np.abs(z - .004), np.abs(z - .042)), .0009) - .0011 * line(((x / .0381 + .5) % 1 - .5) * .0381, .0015) * (np.abs(z - .023) < .012), (np.abs(z - .023) < .0125) * 1.0), mat=m['vest'], res=.0034, aa=np.linspace(-1, 1, 25)[:-1], bb=np.array([0, .06, .94, 1])); q = at(S, 0, .5, .006); bk = [xf(o, q) for o in boxes('cb', [(-.030, .030, 0, .009, -.021, .021), (-.044, -.028, 0, .007, -.017, .017), (.028, .044, 0, .007, -.017, .017), (-.018, .018, .008, .0105, -.012, .012)], m['metal'], .003, 3)[0]]; [bpy.data.objects.remove(o) for o in list(bpy.data.objects) if o.name.startswith('cb_l')]; lb = xf(rbox('cbl', -.040, .040, 0, .009, -.020, .020, 0, 1), q); HH, LL = [H] + bk, [L, lb]
    for i, (a, w, d, h, f) in enumerate([(-.62, .085, .050, .125, .055), (.80, .135, .062, .115, .050), (-.86, .100, .050, .110, .045)] if s.k == 'b' else [(-.60, .095, .058, .130, .055), (.62, .080, .050, .120, .050), (.95, .110, .055, .100, .045)]): hh, ll = flap(s, 40 + i, w, d, h, f, 'pouch' if i % 2 else 'pack', .010, .005, True, 7, .0018, .0036); put(at(S, a, .5, .004, dz=-h * .66), hh, ll); HH += hh; LL += ll
    s.add('belt', HH, LL, 'hips', .9)
    # cargo pockets
    for S_, q in (('r', 1), ('l', -1)):
        T = s.T['thigh_' + S_]; kx, zk = J['calf_' + S_][0][0], J['calf_' + S_][0][2]; tx = (J['thigh_' + S_][0][0] + kx) / 2; zc = zk + .205; W, Hh = .155, .185; P = patch(T, (tx + q * .35, .015, zc), (-q, 0, 0), (0, 0, 1), W, Hh, lift=.001, q=.62)
        def pk(x, z): fl = sm(.128, .1255, z); fold = .0022 * np.sin(x * 95 + 2) * sm(.12, .06, z) * sm(.0, .05, z); return (1 - fl) * .0045 + fold - .0011 * line(z - .1265, .0014) - .0009 * (line(np.abs(x) - .070) * fl + line(z - .006)) + .0014 * line(np.abs(x) - .036, .007) * fl, np.zeros_like(x)
        H, L = sheet('cargo_' + S_, P, W, Hh, .013, .010, pk, mat=m['camo'], na=5, nb=5); bt = [xf(o, at(P, a, .73, .0175)) for a in (-.62, .62) for o in [rbox(f'bt{S_}{a}', -.0055, .0055, 0, .003, -.0055, .0055, .0026, 3, m['poly'])]]; s.add('cargo_' + S_, [H] + bt, L, 'thigh_' + S_, .85)
        # knee pad
        T = s.T['shin_' + S_]
        if s.k == 'b' or S_ == 'l':
            W, Hh = .122, .165; P = patch(T, (kx, .40, zk - .012), (0, -1, 0), (0, 0, 1), W, Hh, 13, .0, .70, 3); ol = lambda b: 1 - .30 * np.abs(2 * b - 1) ** 2.6
            def kp(x, z): c = np.hypot(x / .040, (z - .088) / .050); g = -.0022 * line(c - 1, .055) - .0022 * line(c - 1.45, .055); return .006 * np.maximum(0, 1 - c ** 2) + g + .0016 * (np.abs((z - .088) % .016 - .008) < .0022) * (c < .82), sm(1.10, .95, c)
            H, L = sheet('knee_' + S_, P, W, Hh, .015, .013, kp, ol, m['poly'] if s.k == 'b' else m['pouch'], na=5, nb=5); HH, LL = [H], [L]
            for i, z in enumerate((zk + .050, zk - .066)): R = ring(T, (kx, J['calf_' + S_][0][1] - .012, z), (0, 0, 1), (0, 1, 0), [-.014, 0, .014], 48, -.004, .25); h, l = sheet(f'ks{S_}{i}', R, .42, .030, .0026, .0012, lambda x, z: (-.0007 * line(np.minimum(np.abs(z - .004), np.abs(z - .026)), .0009), np.ones_like(x)), mat=m['vest'], res=.0036, aa=np.linspace(-1, 1, 15)[:-1], bb=np.array([0, 1.0]), ends=False); HH.append(h); LL.append(l)
            s.add('knee_' + S_, HH, LL, 'shin_' + S_, .9)
        # team band
        a, b = (np.array(v) for v in B.R.BD['uarm_' + S_][2:4]); u = nz(b - a); R = ring(s.T['uarm_' + S_], a + (b - a) * .50, u, (q, 0, 0), [-.024, -.008, .008, .024], 40, .0010, .2); H, L = sheet('band_' + S_, R, .40, .048, .0022, .0010, lambda x, z: (-.0007 * line(np.minimum(np.abs(z - .004), np.abs(z - .044)), .0009) + .0012 * nq(x, z), np.zeros_like(x)), mat=m['band'], res=.0032, aa=np.linspace(-1, 1, 13)[:-1], bb=np.array([0, .5, 1.0]), ends=False); s.add('band_' + S_, H, L, 'uarm_' + S_, .8)
def nq(x, z): return np.sin(x * 140 + 3 * np.sin(z * 90)) * .5
def dress_b(s):
    B, m, J = s.B, s.m, s.B.R.J; T = s.T['chest']; top = J['neck_01'][0][2] - .118; Hp = .325; zc = top - Hp / 2; ol = lambda b: (1 - .30 * sm(.62, .97, b)) * (1 - .10 * np.clip(1 - b / .08, 0, 1) ** 2)
    def idp(x, z): d = np.maximum(np.abs(x) - .062, np.abs(z - .262) - .024); return .0018 * sm(.0006, -.0006, d), sm(.0006, -.0006, d) * .9
    F = patch(T, (0, .55, zc), (0, -1, 0), (0, 0, 1), .27, Hp, 13, .004, .86); H, L = sheet('plate_f', F, .280, Hp, .029, .013, molle(.030, 5, extra=idp), ol, m['vest'], na=6, nb=7); HH, LL = [H], [L]
    for i, x in enumerate((-.60, 0, .60)): h, l = magpouch(s, i); put(at(F, x, .060, .0285), h, l); HH += h; LL += l
    h, l = flap(s, 11, .140, .024, .078, .032, 'pouch', .005, .003, False, 1, .0010, .0028, 0); put(at(F, 0, .665, .0285), h, l); HH += h; LL += l; b, bl = sheet('badge', Tab([[(x, 0, z) for x in (-.03, -.01, .01, .03)] for z in (0, .02, .04, .055)], (0, 1, 0)), .06, .055, .0022, .002, lambda x, z: (.0006 * star(x, z - .0275), star(x, z - .0275)), mat=m['band_star'] if 'band_star' in m else badge(s), res=.0011, na=3, nb=3); xf(b, at(F, 0, .705, .0610)); bpy.data.objects.remove(bl); HH.append(b); s.add('vest_f', HH, LL, 'chest', 1.0)
    K = patch(T, (0, -.55, zc), (0, 1, 0), (0, 0, 1), .27, Hp, 13, .004, .86); H, L = sheet('plate_b', K, .285, Hp, .027, .013, molle(.030, 7), ol, m['vest'], na=6, nb=7); HH, LL = [H], [L]; h, l = soft('hyd', .185, .046, .255, .016, .009, .0022, .0038, 9, m['pack']); put(at(K, 0, .20, .026), h, l); HH += h; LL.append(l)
    for i, x in enumerate((-.055, .055)): q = xf(strip(f'hs{i}', .024, .235, .0026, m['vest'], False), at(K, x / .14, .22, .080)); HH.append(q)
    h, l = soft('hyp', .150, .028, .100, .010, .005, .0014, .0032, 12, m['pouch']); put(at(K, 0, .24, .072), h, l); HH += h; LL.append(l); h, l = radio(s); put(at(K, -.62, .44, .020), h, l); HH += h; LL += l; s.add('vest_b', HH, LL, 'chest', .95)
    C = ring(T, (0, .010, zc - .070), (0, 0, 1), (0, 1, 0), [-.075, -.04, 0, .04, .075], 72, .006); H, L = sheet('cummer', C, 1.02, .150, .009, .006, molle(.036, 3), mat=m['vest'], res=.0032, aa=np.linspace(-1, 1, 25)[:-1], bb=np.array([0, .05, .95, 1])); HH, LL = [H], [L]
    for i, (a, kd) in enumerate(((.50, 'g'), (-.47, 'n1'), (-.56, 'n2'))):
        h, l = flap(s, 20, .110, .056, .140, .050, 'pouch', .010, .006, True, 3, .0018, .0036) if kd == 'g' else grenade(s, 21 + i); put(at(C, a if i < 2 else a - .06, .5, .008, dz=-.075 if kd == 'g' else -.04), h, l); HH += h; LL += l
    s.add('cummer', HH, LL, 'spine' if 0 else 'chest', .95); HH, LL = [], []
    for q in (-1, 1): S_, ln, (h, l) = strap_over(s, q * .094, .062, .015, top, m['vest'], f'strap{q}', detail=lambda x, z: (.0020 * sm(.0135, .0122, np.abs(x)) - .0009 * line(np.abs(np.abs(x) - .026), .0010) - .0012 * line(((z / .0381) % 1 - .5) * .0381, .0016) * (np.abs(x) < .012), sm(.0135, .0122, np.abs(x)))); HH.append(h); LL.append(l)
    P, N = snap(T, dense([(-.10, .16, top - .02), (-.108, .10, top + .05), (-.10, .0, top + .075), (-.09, -.08, top + .03)], .01), .020); h, l = tube('cable', P, .0032, m['rubber'], 7, 4, 4); HH.append(h); LL.append(l); s.add('straps', HH, LL, 'chest', .8)
    # drop leg holster
    Tt = s.T['thigh_r']; tx, zk = J['thigh_r'][0][0], J['calf_r'][0][2]; P = patch(Tt, (tx + .36, .000, zk + .335), (-1, 0, 0), (0, 0, 1), .10, .15, lift=.002, q=.75); H, L = sheet('hol', P, .105, .150, .006, .004, None, lambda b: 1 - .25 * sm(.5, 0, b), m['poly'], na=3, nb=3); HH, LL = [H], [L]; q = at(P, 0, .5, .006, rot=-6); a = [(-.017, .017, 0, .038, -.105, .045), (-.020, .020, -.001, .040, -.110, -.095)]; h, l = boxes('hb', a[:1], m['poly'], .006, 3); put(q, h, l); HH += h; LL += l; h, l = boxes('ps', [(-.014, .016, .008, .032, .040, .066), (.012, .050, .009, .031, -.018, .058)], m['metal'], .004, 3); xf(h[1], Matrix.Rotation(math.radians(0), 4, 'Y')); put(q, h, l); HH += h; LL += l; HH += [xf(rbox(f'gr{i}', .016, .048, .0312, .0326, -.012 + i * .010, -.006 + i * .010, .0008, 1, m['rubber']), q) for i in range(6)]
    for i, z in enumerate((zk + .300, zk + .385)): R = ring(Tt, (tx + .012, 0.0, z), (0, 0, 1), (1, 0, 0), [-.016, 0, .016], 48, -.003, .25); h, l = sheet(f'hl{i}', R, .55, .034, .0026, .0012, lambda x, z: (-.0007 * line(np.minimum(np.abs(z - .004), np.abs(z - .030)), .0009), np.ones_like(x)), mat=m['vest'], res=.0036, aa=np.linspace(-1, 1, 17)[:-1], bb=np.array([0, 1.0]), ends=False); HH.append(h); LL.append(l)
    s.add('holster', HH, LL, 'thigh_r', .9); helmet(s)
def badge(s): import matlib as M; c = (.62, .40, .10) if s.k == 'b' else (.60, .16, .03); s.m['band_star'] = M.nylon(s.k, (.014, .016, .020) if s.k == 'b' else (.055, .042, .026), c, 'badge_' + s.k, .4); return s.m['band_star']
def helmet(s):
    m, T, ez = s.m, s.T['head'], s.ez; hp = s.hP; q = hp[(hp[:, 2] > ez + .03) & (np.abs(hp[:, 0]) < .08)]; yc = (q[:, 1].max() + q[:, 1].min()) / 2; C = np.array((0, yc, ez + .012)); rx, ry, rz = .1080, (q[:, 1].max() - q[:, 1].min()) / 2 + .0305, hp[:, 2].max() - C[2] + .0300; n = 84; th = np.pi * np.linspace(-1, 1, n + 1)[:-1]; ta = np.degrees(np.abs(th)); rim = ez + np.interp(ta, [0, 30, 52, 68, 100, 118, 140, 180], [.046, .045, .041, .034, .031, .012, -.024, -.034]); rim = np.convolve(np.r_[rim[-6:], rim, rim[:6]], np.ones(7) / 7, 'same')[6:-6]; rows = []
    for b in np.linspace(0, 1, 26):
        r = []
        for t, z in zip(th, rim): f0 = math.asin(max(-.95, min(.95, (z - C[2]) / rz))); f = f0 + (math.radians(89.2) - f0) * b; k = 1 + .018 * math.cos(2 * t) * math.cos(f) ** 2 + .012 * max(0, math.cos(t)) * math.exp(-((f - .35) / .25) ** 2); r.append(C + np.array((rx * math.sin(t) * math.cos(f) * k, ry * math.cos(t) * math.cos(f) * k, rz * math.sin(f))))
        rows.append(r)
    S = Tab(rows, lambda P: nz(P - C), True); seam = lambda x, z: (.00035 * np.sin(x * 210) * np.sin(z * 190) * .3, np.zeros_like(x)); H, L = sheet('shell', S, .70, .235, 0, .004, seam, mat=m['helm'], res=.0045, aa=np.linspace(-1, 1, 27)[:-1], bb=np.r_[0, .06, np.linspace(.18, .86, 5), 1], ends=False); rp = np.array(rows[0]); inn = [(C + (np.array(r) - C) * .915) for r in rows[:9]]; I = Tab(inn, lambda P: nz(C - P), True); h2, l2 = sheet('liner', I, .66, .07, 0, .004, None, mat=m['rubber'], res=.006, aa=np.linspace(-1, 1, 27)[:-1], bb=np.array([0, 1.0]), ends=False); e = tube('edge', (rp + (C + (rp - C) * .925)) / 2, .0052, m['rubber'], 10, 4, 3, (0, 0, 1), True); HH, LL = [H, h2, e[0]], [L, l2, e[1]]
    def pad(nm, a0, a1, b0, b1, W, Hh, t, det, mt, na=4, nb=3, o=None): h, l = sheet(nm, Sub(S, a0, a1, b0, b1), W, Hh, t, .0022, det, o, m[mt], res=.0022, na=na, nb=nb); HH.append(h); LL.append(l) if t > .004 else bpy.data.objects.remove(l)
    vel = lambda x, z: (.0004 * np.sin(x * 2100) * np.sin(z * 1900), np.ones_like(x))
    pad('vt', -.16, .16, .62, .90, .060, .060, .0016, vel, 'vest'); [pad(f'vs{q}', q * .56 - .15, q * .56 + .15, .28, .58, .085, .062, .0016, vel, 'vest') for q in (-1, 1)]; pad('vb', .87, 1.13, .22, .62, .085, .085, .0016, vel, 'vest')
    pad('shr', -.088, .088, .115, .335, .058, .050, .0065, lambda x, z: (-.0042 * sm(.0135, .0120, np.maximum(np.abs(x), np.abs(z - .024) * .85)) + .0016 * sm(.0045, .0035, np.hypot(np.abs(x) - .021, z - .041)) + .0016 * sm(.0045, .0035, np.hypot(np.abs(x) - .021, z - .008)), np.zeros_like(x)), 'poly', 5, 5)
    for q in (-1, 1): pad(f'rail{q}', *(sorted((q * .34, q * .79))), .030, .165, .150, .026, .0085, lambda x, z: (-.0050 * sm(.0060, .0045, np.abs(z - .013)) * (np.abs(((x / .024) % 1) - .5) < .36) , np.zeros_like(x)), 'poly', 6, 3); [HH.append(xf(rbox(f'sc{q}{a}', -.0042, .0042, 0, .0035, -.0042, .0042, .0018, 2, m['metal']), at(S, q * a, .10, .0085))) for a in (.365, .76)]
    h, l = soft('cw', .070, .024, .046, .007, .003, .0008, .0026, 4, m['pouch']); put(at(S, 1.0, .10, .002, dz=-.005), h, l); HH += h; LL.append(l); xs = [xf(strip(f'bn{i}', .19, .016, .002, m['vest'], False), Matrix.Identity(4)) for i in range(0)]
    # headset
    ear = hp[(np.abs(hp[:, 0]) > np.abs(hp[:, 0]).max() - .010) & (np.abs(hp[:, 2] - ez) < .05)]; ec = np.array((0, ear[:, 1].mean() + .004, ear[:, 2].mean() - .006))
    for q in (-1, 1):
        M_ = Matrix(np.c_[(0, -q, 0), (q, 0, 0), (0, 0, 1)]).to_4x4(); M_.translation = Vector((q * .0735, ec[1], ec[2] - .041)); c1 = rbox(f'cu{q}', -.0315, .0315, 0, .016, 0, .082, .0078, 4, m['rubber']); c2 = rbox(f'cv{q}', -.0285, .0285, .014, .040, .004, .078, .0125, 6, m['poly']); c3 = rbox(f'cw{q}', -.0175, .0175, .038, .0425, .014, .052, .0021, 3, m['rubber']); gr = [rbox(f'cg{q}{i}', -.013, .013, .0415, .0435, .019 + i * .0075, .0222 + i * .0075, .0008, 1, m['poly']) for i in range(4)]; arm = rbox(f'ca{q}', -.0075, .0075, .020, .033, .070, .112, .003, 3, m['metal']); lo = [rbox(f'cl{q}', -.0300, .0300, 0, .041, .001, .081, .0110, 2), rbox(f'cm{q}', -.0075, .0075, .020, .033, .076, .112, 0, 1)]; put(M_, [c1, c2, c3, arm] + gr, lo); HH += [c1, c2, c3, arm] + gr; LL += lo
    P, N = snap(T, dense([(-.088, ec[1] + .02, ec[2] - .030), (-.080, .100, s.mz + .012), (-.060, .138, s.mz - .004), (-.034, .160, s.mz - .006)], .006), .012, 2); P[:4] = np.linspace((-.100, ec[1] + .015, ec[2] - .030), P[4], 5)[:4]; b = tube('boom', P, .0021, m['poly'], 7, 4, 4); f = tube('foam', P[-1] + np.linspace(-.5, .5, 7)[:, None] * nz(P[-1] - P[-3]) * .024, [.0035, .0066, .0082, .0086, .0082, .0066, .0035], m['rubber'], 12, 6, 2); HH += [b[0], f[0]]; LL += [b[1], f[1]]; s.add('helmet', HH, LL, 'head', 1.35, .010)
    # chin strap
    HH, LL = [], []; mz = s.mz
    for q in (-1, 1):
        for i, g in enumerate(([(q * .080, .085, ez + .038), (q * .078, .078, ez + .005), (q * .074, .076, ez - .035), (q * .066, .084, mz - .012), (q * .046, .112, mz - .043), (q * .020, .138, mz - .050), (0, .143, mz - .051)], [(q * .070, -.028, ez - .010), (q * .072, .010, ez - .050), (q * .070, .050, mz - .004), (q * .064, .086, mz - .016)])): P, N = snap(T, dense(g, .007), .0022, 4); h, l = ribbon(f'cs{q}{i}', P, N, .0165, .0020, m['vest'], 4); HH.append(h); LL.append(l)
        P, N = snap(T, dense([(q * .073, .076, ez - .030), (q * .068, .082, mz - .004)], .006), .0040); b = [xf(o, Matrix(np.c_[nz(np.cross(N[2], (0, 0, 1))), N[2], np.cross(nz(np.cross(N[2], (0, 0, 1))), N[2])]).to_4x4()) for o in buckle(m['poly'], .62)]; [xf(o, Matrix.Translation(Vector(P[2]))) for o in b]; HH += b
    s.add('chin', HH, LL, 'head', 1.1, .008); glasses(s)
def glasses(s):
    m, T, ez = s.m, s.T['head'], s.ez; hp = s.hP; yb = hp[(np.abs(hp[:, 0]) < .008) & (np.abs(hp[:, 2] - ez - .004) < .008)][:, 1].max() + .0085; W = .0725; f = lambda a: (W * math.sin(a * 1.12) / math.sin(1.12), yb - .0400 * (1 - math.cos(a * 1.25)) / (1 - math.cos(1.25))); rows = []
    for b in np.linspace(0, 1, 9): rows.append([(f(a)[0], f(a)[1] + .004 * (b - .5) + .0015 * math.sin(math.pi * b), (ez - .0235 + .0215 * math.exp(-(f(a)[0] / .0125) ** 2) + .010 * abs(a) ** 4) * (1 - b) + (ez + .0215 - .0060 * abs(a) ** 3) * b) for a in np.linspace(-1, 1, 25)])
    S = Tab(rows, (0, 1, 0)); S.out = lambda P: nz(P - np.array((0, .05, ez))); H, L = sheet('lens', S, .155, .043, .0020, .0012, None, mat=m['glass'], res=.0016, na=8, nb=2, aa=np.linspace(-1, 1, 11), bb=np.array([0, .5, 1.0])); a = np.linspace(-1, 1, 41); P, N = S(a, np.full(41, .97)); t = tube('fr', P + N * .0016, .0026, m['poly'], 8, 4, 5, (0, 1, 0)); HH, LL = [H, t[0]], [L, t[1]]
    for q in (-1, 1): e, _ = S(np.array([q * 1.0]), np.array([.62])); P, N = snap(T, dense([e[0], (q * .0775, .085, ez + .012), (q * .080, .060, ez + .012), (q * .082, .044, ez + .010)], .006), .0022, 1); P[0] = e[0]; h, l = ribbon(f'tm{q}', P, N, .0085, .0030, m['poly'], 4); HH.append(h); LL.append(l)
    s.add('glasses', HH, LL, 'head', 1.5, .006)
def dress_a(s):
    B, m, J = s.B, s.m, s.B.R.J; T = s.T['chest']; top = J['neck_01'][0][2] - .118; zc = top - .215; F = patch(T, (0, .55, zc), (0, -1, 0), (0, 0, 1), .30, .14, 13, .004, .84); H, L = sheet('rig', F, .325, .150, .012, .007, molle(.036, 3), mat=m['vest'], na=6, nb=4); HH, LL = [H], [L]
    for i, x in enumerate((-.70, -.235, .235, .70)): h, l = flap(s, i, .070, .042, .150, .052, 'pouch', .009, .0055, True, i * 2, .0018, .0032, .020); put(at(F, x, .5, .0115, dz=-.082, rot=(-x * 3)), h, l); HH += h; LL += l
    h, l = flap(s, 12, .115, .022, .080, .030, 'pack', .006, .004, False, 3, .0012, .0028, 0); up = patch(T, (.0, .55, top - .080), (0, -1, 0), (0, 0, 1), .16, .10, lift=.006, q=.8); put(at(up, -.1, .10, .0), h, l); HH += h; LL += l; b, bl = sheet('badge', Tab([[(x, 0, z) for x in (-.03, -.01, .01, .03)] for z in (0, .02, .04, .055)], (0, 1, 0)), .06, .055, .0022, .002, lambda x, z: (.0006 * star(x, z - .0275), star(x, z - .0275)), mat=badge(s), res=.0011, na=3, nb=3); xf(b, at(up, -.1, .10, .0305, dz=.006)); bpy.data.objects.remove(bl); HH.append(b); s.add('rig', HH, LL, 'chest', 1.0)
    C = ring(T, (0, .010, zc - .004), (0, 0, 1), (0, 1, 0), [-.045, -.02, 0, .02, .045], 72, .004); H, L = sheet('rigb', C, 1.0, .085, .006, .004, molle(.024, 2), mat=m['vest'], res=.0034, aa=np.linspace(-1, 1, 25)[:-1], bb=np.array([0, .06, .94, 1])); HH, LL = [H], [L]
    for i, a in enumerate((.42, -.42)): h, l = flap(s, 30 + i, .085, .050, .120, .045, 'pack', .010, .006, True, 9, .0018, .0034); put(at(C, a, .5, .005, dz=-.065), h, l); HH += h; LL += l
    s.add('rig_b', HH, LL, 'chest', .9); HH, LL = [], []
    for q in (-1, 1): S_, ln, (h, l) = strap_over(s, q * .098, .058, .013, top, m['pack'], f'strap{q}', (4, 172), lambda x, z: (.0016 * sm(.0135, .0122, np.abs(x)) - .0009 * line(np.abs(np.abs(x) - .024), .0010), sm(.0135, .0122, np.abs(x)))); HH.append(h); LL.append(l); P, N = snap(T, dense([(q * .100, .16, top - .035), (q * .118, .15, top - .11), (q * .148, .11, top - .19), (q * .165, .02, top - .25)], .009), .010); h, l = ribbon(f'pst{q}', P, N, .030, .0035, m['vest'], 5); HH.append(h); LL.append(l)
    h, l = grenade(s, 51); put(at(up, .92, .42, .012), h, l); HH += h; LL += l; s.add('straps', HH, LL, 'chest', .8)
    # rucksack
    K = patch(T, (0, -.55, top - .165), (0, 1, 0), (0, 0, 1), .26, .34, 13, .004, .86); q0 = at(K, 0, .02, .0); HH, LL = [], []
    def g(hl, p, r=(0, 0, 0)): h, l = hl; l = l if isinstance(l, list) else [l]; put(q0 @ mat4(p, r), h, l); HH.extend(h); LL.extend(l)
    g(soft('pk', .290, .135, .385, .032, .016, .0036, .0052, 21, m['pack'], True, .0, .95), (0, 0, 0)); g(soft('pp', .215, .050, .185, .018, .009, .0028, .0042, 23, m['pack']), (0, .137, .020)); g(soft('pf', .220, .055, .070, .012, .006, .0022, .0040, 25, m['pack']), (0, .137, .150)); g(soft('pl', .300, .152, .078, .026, .010, .0030, .0050, 26, m['pack']), (0, -.004, .328)); [g(soft(f'ps{q}', .100, .052, .200, .018, .009, .0026, .0042, 27 + q, m['pouch']), (q * .150, .070, .030), (0, 0, -q * 90)) for q in (-1, 1)]
    for q in (-1, 1): HH.append(xf(strip(f'pv{q}', .024, .330, .0026, m['vest'], False), q0 @ mat4((q * .088, .1525, .045)))); HH += [xf(o, q0 @ mat4((q * .088, .1535, .262))) for o in buckle(m['poly'])]
    P = np.stack([np.linspace(-.185, .185, 25), np.full(25, .075), np.full(25, .452)], 1); r = .056 + .0022 * np.sin(np.arange(25) * 1.9); h, l = tube('mat', P, r, m['scarf_mat'] if 'scarf_mat' in m else m['pouch'], 22, 10, 6, (0, 1, 0)); q = [xf(o, q0) for o in (h, l)]; HH.append(h); LL.append(l)
    for q in (-1, 1): a = np.linspace(0, 2 * math.pi, 29); P = np.stack([np.full(29, q * .10), .075 + .0585 * np.cos(a), .452 + .0585 * np.sin(a)], 1); h, l = ribbon(f'ms{q}', P, P - np.array((q * .10, .075, .452)), .024, .0026, m['vest'], 4); xf(h, q0); bpy.data.objects.remove(l); HH.append(h)
    s.add('pack', HH, LL, 'chest', .8, .016); boonie(s)
def boonie(s):
    m, T, ez = s.m, s.T['head'], s.ez; hp = s.hP; z0 = ez + .043; q = hp[(np.abs(hp[:, 2] - z0 - .01) < .012)]; yc = (q[:, 1].max() + q[:, 1].min()) / 2; rx, ry = np.abs(q[:, 0]).max() + .0075, (q[:, 1].max() - q[:, 1].min()) / 2 + .0085; n = 72; th = np.pi * np.linspace(-1, 1, n + 1)[:-1]; ht = hp[:, 2].max() - z0 + .020; C = np.array((0, yc, z0 + .03)); prof = [(1, 0), (1.004, .18), (1.004, .38), (.992, .56), (.965, .72), (.90, .86), (.77, .95), (.55, .985), (.28, 1), (.004, 1.0)]; rows = []
    for i, (r, h) in enumerate(prof): rows.append([(rx * r * math.sin(t) * (1 + .010 * math.sin(3 * t + i)), yc + ry * r * math.cos(t), z0 + ht * h * (1 + (.030 * math.sin(2 * t + 1) + .02 * math.sin(5 * t)) * sm(.5, .9, h))) for t in th])
    S = Tab(rows, lambda P: nz(P - C), True); fn = lambda x, z: (.0042 * np.array([noise.noise(Vector((math.sin(a / .095) * 2.2, math.cos(a / .095) * 2.2, b * 26))) for a, b in zip(x.ravel(), z.ravel())]).reshape(x.shape) * sm(.0, .03, z) - .0010 * line(z - ht * 1.04, .0012), np.zeros_like(x)); H, L = sheet('crown', S, .60, .19, 0, .004, fn, mat=m['helm'], res=.0042, aa=np.linspace(-1, 1, 21)[:-1], bb=np.array([0, .32, .55, .72, .88, 1]), ends=False); HH, LL = [H], [L]
    def brim(dn):
        R = []
        for o in np.linspace(0, 1, 8): R.append([((rx + .002 + .064 * o) * math.sin(t), yc + (ry + .002 + .066 * o) * math.cos(t), z0 + .003 - dn - .020 * o ** 1.3 + .017 * o ** 1.6 * math.sin(t) ** 2 + .0055 * o * math.sin(3 * t + .8) + .0035 * o * math.sin(5 * t + 2.1)) for t in th])
        return R
    for nm, dn, sg in (('brt', 0, 1), ('brb', .0042, -1)): S2 = Tab(brim(dn), (0, 0, sg), True); h, l = sheet(nm, S2, .75, .064, 0, .004, lambda x, z: (-.0009 * line((z % .0085) - .00425, .0009) + .0012 * np.sin(x * 60 + z * 90) * z / .064, np.zeros_like(x)), mat=m['helm'], res=.0030, aa=np.linspace(-1, 1, 25)[:-1], bb=np.array([0, .5, 1.0]), ends=False); HH.append(h); LL.append(l)
    e = np.array(brim(.0021)[-1]); t = tube('bre', e, .0033, m['helm'], 8, 3, 3, (0, 0, 1), True); HH.append(t[0]); LL.append(t[1]); a = np.linspace(0, 2 * math.pi, 73); P = np.stack([(rx + .0010) * np.sin(a), yc + (ry + .0010) * np.cos(a), np.full(73, z0 + .0185)], 1); h, l = ribbon('hb', P, P - np.array((0, yc, z0 + .0185)), .021, .0026, m['pouch'], 4); HH.append(h); bpy.data.objects.remove(l); HH += [xf(rbox(f'hl{i}', -.0016, .0016, .002, .0042, -.0105, .0105, .0007, 1, m['vest']), Matrix.Translation(Vector((rx * math.sin(b), yc + ry * math.cos(b), z0 + .0185))) @ Matrix.Rotation(-b, 4, 'Z')) for i, b in enumerate(np.linspace(0, 2 * math.pi, 23)[:-1])]; s.add('hat', HH, LL, 'head', 1.2, .012)
# ---------------------------------------------------------------------------- cloth
def cloth_parts(s):
    B = s.B; inv = lambda b: np.array(B.D[b].inverted())
    for o, n, k in ((s.shirt, 2500, 'shirt'), (s.pants, 2700, 'pants')):
        cl.smooth(o, 2, .5); lo = cl.decimate(o, n, k + '_l'); wrinkle(s, o, k); o.data.materials.clear(); o.data.materials.append(s.m['camo'])
        if k == 'shirt':                                                        # what the vest hides is not needed
            P = co(lo); Q = (np.c_[P, np.ones(len(P))] @ inv('chest').T)[:, :3]; aw = s.vg(lo, [f'{p}_{S}' for p in ('uarm', 'farm', 'hand') for S in 'rl']); top = B.R.J['neck_01'][0][2] - .118; bm = bmesh.new(); bm.from_mesh(lo.data); bm.verts.ensure_lookup_table(); hid = (np.abs(Q[:, 0]) < .105) & (Q[:, 2] > top - .31) & (Q[:, 2] < top - .035) & (aw < .3) if s.k == 'b' else (np.abs(Q[:, 0]) < .110) & (Q[:, 2] > top - .28) & (Q[:, 2] < top - .150) & (Q[:, 1] > .02) & (aw < .3); bmesh.ops.delete(bm, geom=[f for f in bm.faces if all(hid[v.index] for v in f.verts)], context='FACES'); bm.to_mesh(lo.data); bm.free()
        s.parts.append(Part(k, [o], lo, None, 1.0, .010))
    scarf(s) if s.k == 'a' else gaiter(s)
def wrinkle(s, o, k):
    """small creases that the simulation is too coarse for: puffy cloth between sharp valleys, across the limb near joints, along it elsewhere"""
    cl.subdivide(o, 1, False); a = np.empty(len(o.data.vertices) * 3, np.float32); o.data.attributes['rest'].data.foreach_get('vector', a); R = a.reshape(-1, 3).astype(float); P = co(o); N = nors(o); h = np.zeros(len(P)); J = s.B.R.BD; wt = np.zeros(len(P)); L = [('uarm', 'farm'), ('farm', 'hand')] if k == 'shirt' else [('thigh', 'shin'), ('shin', 'foot')]
    for S in 'rl':
        for i, (b, _) in enumerate(L):
            w = s.vg(o, [f'{b}_{S}']); p0, p1 = (np.array(q) for q in J[f'{b}_{S}'][2:4]); u = nz(p1 - p0); t = (R - p0) @ u; ln = np.linalg.norm(p1 - p0); q = R - p0 - t[:, None] * u; jd = (ln - t) if i == 0 else t; near = np.exp(-(np.maximum(jd, 0) / .085) ** 2); end = np.exp(-(((ln - .035) - t) / .06) ** 2) if i == 1 else np.exp(-(t / .11) ** 2) * .8; jn = np.clip(near + end * .8, 0, 1); I = np.where(w > .02)[0]; e = np.cross(u, (0, 1, 0)); e = nz(e); g = np.cross(u, e)
            for v in I:
                x, y, z = q[v] @ e, q[v] @ g, t[v]; sd = 7.0 * (i + 1) + (S == 'l') * 3.1; wp = noise.noise(Vector((x * 14 + sd, y * 14, z * 12))) * .022; ac = noise.noise(Vector((x * 9 + sd, y * 9 - sd, (z + wp + .35 * x) * 34))); al = noise.noise(Vector((x * 30 + sd, y * 30, (z + wp) * 7 + sd))); fi = noise.noise(Vector((x * 46, y * 46 + sd, (z + wp * .6) * 52))); f = jn[v]
                h[v] += w[v] * (f * (min(abs(ac) * 3.2, 1) ** .7 - .55) * .0060 + (1 - f) * (min(abs(al) * 3.0, 1) ** .7 - .55) * .0036 + (min(abs(fi) * 3, 1) ** .8 - .5) * .0013); wt[v] += w[v]
    I = np.where(wt < .98)[0]; h[I] += (1 - np.clip(wt[I], 0, 1)) * np.array([(min(abs(noise.noise(Vector((p[0] * 24 + 4, p[1] * 24, p[2] * 15)))) * 3, 1) ** .7 - .55) * .0034 for p in R[I]]); setco(o, P + N * h[:, None])
def gaiter(s):
    B = s.B; P0 = B.P0; z = P0[:, 2]; ns = B.R.J['neck_01'][0][2]; hd = B.bw('neck', 'head', 'chest'); keep = B.body & (z > ns - .052) & (z < s.mz - .030) & (hd > .8) & (np.abs(P0[:, 0]) < .085); I, F = cl.region(B.H, keep); Q = cl.lap(B.PP[I].copy(), F, 10); N = cl.normals(Q, F); zz = z[I]; Q = Q + N * .0065; o = cl.obj('gaiter', Q, F, B.groups(I)); rest(o, P0[I]); lo = cl.decimate(o, 420, 'gaiter_l'); setco(lo, co(lo) + nors(lo) * .002); cl.subdivide(o, 3, False); P = co(o); N = nors(o); a = np.empty(len(P) * 3, np.float32); o.data.attributes['rest'].data.foreach_get('vector', a); R = a.reshape(-1, 3); th = np.arctan2(R[:, 0], R[:, 1] - .05); f = np.array([math.sin(p[2] * 250 + 2.2 * math.sin(t * 2 + p[2] * 40) + 5 * noise.noise(Vector(p) * 22)) for p, t in zip(R, th)]); setco(o, P + N * (.0030 * f + .0012)[:, None]); o.data.materials.append(s.m['gaiter']); mk = o.data.attributes.new('mask', 'FLOAT', 'POINT'); s.parts.append(Part('gaiter', [o], lo, None, .9, .010))
def scarf(s):
    """keffiyeh: a long loose collar falls on the shoulders"""
    B = s.B; J = B.R.J; X = B.D['neck']; nb = np.array(J['neck_01'][0]); hd = np.array(J['head'][0]); nu, nv_ = 112, 36; V, UV, RE = [], [], []; jaw = s.mz - .030
    for j in range(nv_ + 1):
        v = j / nv_
        for i in range(nu):
            t = 2 * math.pi * i / nu; fr = max(0, math.cos(t)); zig = math.sin(v * 3.0 * 2 * math.pi + 1.4 * math.sin(t + .6) + .7 * math.sin(2 * t)); r = .074 + .062 * v ** 1.2 + .015 * zig * (1 - .3 * v); z = jaw - .004 - .098 * v - .100 * v ** 2 * fr ** 2 + .012 * math.sin(t * 2 + 1) * v; V.append((r * .96 * math.sin(t), nb[1] + .040 - .030 * v + r * (1.02 + .15 * fr * v) * math.cos(t), z)); UV.append((t * .115, v * .42, 0)); RE.append(V[-1])
    F = [(j * nu + i, j * nu + (i + 1) % nu, (j + 1) * nu + (i + 1) % nu, (j + 1) * nu + i) for j in range(nv_) for i in range(nu)]; P = (np.c_[np.array(V), np.ones(len(V))] @ np.array(X).T)[:, :3]; o = mesh('scarf', P, F); rest(o, np.array(RE)); a = o.data.attributes.new('wv', 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set('vector', np.array(UV, np.float32).ravel()); g = o.vertex_groups.new(name='pin'); [g.add([i], .35, 'REPLACE') for i in range(nu)]; body = [f for f, q in zip(B.H['F'], B.H['G']) if q == 'body']
    near_ = B.P0[:, 2] > 1.26; body = [f for f in body if all(near_[i] for i in f)]; c1 = cl.collider('cb', B.PP + cl.normals(B.PP, body) * .002, body, .004); L = [p.lo for p in s.parts if p.name in ('straps', 'rig', 'rig_b', 'pack')] + [cl.decimate(s.shirt, 2600, 'cs')]; U = [];
    for q in L: d = q.copy(); d.data = q.data.copy(); cl.link(d); d.modifiers.new('c', 'COLLISION'); d.collision.thickness_outer = .004; d.collision.cloth_friction = 15; U.append(d)
    cl.simulate(o, 36, .03, .06, .22, 9, 5, 1.0, self_col=True, grow_max=None, cq=2); [bpy.data.objects.remove(q) for q in U + [c1, L[-1]]]; cl.smooth(o, 1, .5); lo = cl.decimate(o, 1100, 'scarf_l'); so = o.modifiers.new('t', 'SOLIDIFY'); so.thickness = .0022; so.offset = 0; cl.active(o); bpy.ops.object.modifier_apply(modifier='t'); cl.subdivide(o, 1, False); o.data.materials.clear(); o.data.materials.append(s.m['scarf'])
    Q = (np.c_[co(lo), np.ones(len(lo.data.vertices))] @ np.array(X.inverted()).T)[:, :3]; w = sm(nb[2] - .020, nb[2] + .055, Q[:, 2])                              # upper folds follow the neck, the rest the chest
    for b, ww in (('neck', w), ('chest', 1 - w)): g = lo.vertex_groups.get(b) or lo.vertex_groups.new(name=b); [g.add([int(i)], float(ww[i]), 'REPLACE') for i in np.where(ww > .01)[0]]
    s.parts.append(Part('scarf', [o], lo, None, 1.1, .014))
