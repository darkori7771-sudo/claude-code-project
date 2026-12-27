"""Living hands: anatomical mesh in a natural grip, skin folds at every joint, tendons, veins, nails, and a sewn half-finger glove."""
import bpy, bmesh, math
import numpy as np
from mathutils import Matrix, Vector
import human, grasp, cloth as cl
from cloth import sm
from gearkit import mesh, co, setco, nors, nz, join, tris, ribbon
_p = np.random.RandomState(7).permutation(256); _p = np.r_[_p, _p]; _g = np.random.RandomState(3).normal(size=(256, 3)); _g /= np.linalg.norm(_g, axis=1, keepdims=True)
def perlin(P, sc, seed=0.0):
    """gradient noise for many points at once, about -0.6..0.6"""
    P = np.asarray(P) * sc + seed; I = np.floor(P).astype(int); f = P - I; I &= 255; u = f * f * f * (f * (f * 6 - 15) + 10); r = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1): h = _p[_p[_p[(I[:, 0] + dx) & 255] + ((I[:, 1] + dy) & 255)] + ((I[:, 2] + dz) & 255)]; w = (u[:, 0] if dx else 1 - u[:, 0]) * (u[:, 1] if dy else 1 - u[:, 1]) * (u[:, 2] if dz else 1 - u[:, 2]); r = r + w * (_g[h] * (f - (dx, dy, dz))).sum(1)
    return r
fbm = lambda P, sc, seed=0.0, o=3: sum(perlin(P, sc * 2 ** i, seed + i * 7.3) * .5 ** i for i in range(o))
crease = lambda d, w: -np.exp(-np.abs(d / w) ** 1.6)
class Local:
    """rest-space coordinates of points around every finger joint"""
    def __init__(s, h, R): s.h, s.R = h, R
    def __call__(s, f, k): j = s.h.k(f, k); d = nz(s.h.tail[j] - s.h.head[j]); up = s.h.ab[f, k]; q = s.R - s.h.head[j]; return q @ d, q @ up, q @ np.cross(d, up), np.linalg.norm(s.h.tail[j] - s.h.head[j]), s.h.rad[f, k]
def owner(h, R):
    """which finger a point belongs to: index into FING + thumb, -1 for the hand; and how far along the finger it lies"""
    F = grasp.FING + ('thumb',); best = np.full(len(R), 9.0); own = np.full(len(R), -1); t1 = np.zeros(len(R))
    for i, f in enumerate(F):
        for k in (1, 2, 3):
            if f == 'thumb' and k == 1: continue
            j = h.k(f, k); a, b = h.head[j], h.tail[j]; d = b - a; L = np.linalg.norm(d); t = ((R - a) @ d) / L ** 2; tc = np.clip(t, .0, 1.25 if k == 3 else 1); e = np.linalg.norm(R - a - tc[:, None] * d, axis=1) / h.rad[f, k]; m = (e < best) & (e < 1.75) & (t > (.0 if k == 1 else -.2)); best[m] = e[m]; own[m] = i; t1[m] = (k - 1 + np.clip(t, 0, 1.3))[m]
    return own, t1
def skin_detail(h, R):
    """displacement in metres and colour masks of bare skin"""
    L = Local(h, R); own, t1 = owner(h, R); H = np.zeros(len(R)); red = np.zeros(len(R)); dark = np.zeros(len(R)); nail = np.zeros(len(R)); wob = fbm(R, 260, 2) * .0011
    for i, f in enumerate(grasp.FING + ('thumb',)):
        m = own == i
        for k in (2, 3):
            a, u, v, ln, r = L(f, k); a = a + wob; dors, pal = sm(-.10, .45, u / r) * m, sm(.10, -.45, u / r) * m; bow = .9 * v * v / r * .35; big = 1.0 if k == 2 else .62
            for o, dp in ((-.0052, .55), (-.0030, .9), (-.0008, 1.0), (.0014, .85), (.0036, .55)): H += crease(a - o * big - bow * np.sign(o + .0001), .00052) * dors * .00036 * dp * big * sm(1.05, .6, np.abs(v) / r)
            H += dors * np.exp(-(a / .0062) ** 2) * fbm(R, 900, 5, 2) * .00030
            for o, dp in (((-.0012, 1), (.0016, .7)) if k == 2 else ((0, .9),)): c = crease(a - o + .12 * u, .00062) * pal * dp; H += c * .00062; dark = np.maximum(dark, -c * .75)
            red = np.maximum(red, dors * np.exp(-(a / .0085) ** 2) * .55); dark = np.maximum(dark, dors * np.exp(-(a / .0060) ** 2) * .22)
        a, u, v, ln, r = L(f, 1)
        if f != 'thumb':
            pal = sm(.10, -.45, u / r) * m
            for o, dp in ((.50, 1), (.56, .6)): c = crease(a - o * ln + wob, .00070) * pal * dp; H += c * .00055; dark = np.maximum(dark, -c * .6)
            red = np.maximum(red, sm(.0, .5, u / r) * np.exp(-((a / .012) ** 2 + (v / .009) ** 2)) * .5)
        a, u, v, ln, r = L(f, 3); t = a / ln; red = np.maximum(red, m * sm(.35, .8, t) * sm(.3, -.3, u / r) * .55); nail = np.maximum(nail, m * sm(.40, .47, t - .10 * (v / r) ** 2) * sm(.36, .52, u / r) * sm(.80, .70, np.abs(v) / r)); edge = np.abs(t - .435 - .10 * (v / r) ** 2) * ln; H += -np.exp(-(edge / .00055) ** 2) * m * sm(.35, .55, u / r) * sm(.85, .7, np.abs(v) / r) * .00028
        H += m * np.sin(v / r * 9 + 2 * np.sin(a * 900)) * sm(.25, -.2, u / r) * sm(.3, .6, t) * .00003
    q = R - h.h; dn = q @ h.n; hb = (own < 0) * sm(.0, .012, dn)
    for i, f in enumerate(grasp.FING):                                          # tendons fan out from the wrist
        a, b = h.h + h.n * .012 + np.cross(h.d, h.n) * (.004 * (i - 1.5)) * (1 if h.S == 'r' else -1), h.head[h.k(f, 1)] + h.n * .008; d = b - a; t = np.clip(((R - a) @ d) / (d @ d), 0, 1); e = R - a - t[:, None] * d; e = e - (e @ h.n)[:, None] * h.n; H += hb * np.exp(-(np.linalg.norm(e, axis=1) / .0021) ** 2) * .00062 * sm(.05, .3, t) * sm(1.02, .9, t)
    vn = np.abs(perlin(R + fbm(R, 60, 9)[:, None] * .008, 38, 4)); H += hb * np.exp(-(vn / .050) ** 2) * .00042; H += fbm(R, 330, 11, 3) * .00012; return H, np.clip(red, 0, 1), np.clip(dark, 0, 1), np.clip(nail, 0, 1)
CUT = dict(index=.60, middle=.60, ring=.60, pinky=.58, thumb=.62)
def glove_detail(h, R):
    """height of the glove over the skin and its masks: palm leather, seams"""
    L = Local(h, R); own, t1 = owner(h, R); q = R - h.h; dn = q @ h.n; al = q @ h.d; pal = sm(.004, -.006, dn); H = np.full(len(R), .0011); seam = np.zeros(len(R)); wr = np.abs(fbm(R, 85, 3)); H += (np.minimum(wr * 3.6, 1) ** .7 - .5) * .00055 * (1 - .3 * pal); H += (np.minimum(np.abs(perlin(R, 210, 8)) * 3.4, 1) ** .8 - .5) * .00022
    for i, f in enumerate(grasp.FING + ('thumb',)):
        k = 2 if f == 'thumb' else 1; a, u, v, ln, r = L(f, k); m = own == i; c = CUT[f] * ln; hem = sm(c - .0052, c - .0040, a) * m; H += hem * .00065; s1 = np.exp(-((a - (c - .0050)) / .00045) ** 2) * m; s2 = np.exp(-((np.abs(np.arctan2(v, u)) - 1.15) * r / .00050) ** 2) * m * (1 - hem); H -= (s1 + s2) * .00055; seam = np.maximum(seam, np.maximum(s1, s2)); H += m * (1 - hem) * np.sin(a * 1500 + 3 * fbm(R, 120, 5)) * .00012
        if f != 'thumb': b = np.exp(-(((a + .001) / .0105) ** 4 + (v / .0088) ** 4)) * sm(.1, .5, u / r); H += b * .0016; ring_ = np.exp(-((((a + .001) / .0118) ** 4 + (v / .0098) ** 4 - 1) / .22) ** 2) * sm(.1, .5, u / r); H -= ring_ * .0005; seam = np.maximum(seam, ring_ * .8)
    lat = q @ np.cross(h.d, h.n) * (1 if h.S == 'r' else -1); back = sm(.002, .008, dn) * (own < 0)
    se = lambda ca, cl_, ra, rl, p=3.2: (np.abs((al - ca) / ra) ** p + np.abs((lat - cl_) / rl) ** p) ** (1 / p)          # rounded panels on the back of the hand
    for ca, cl_, ra, rl, up in ((.050, .002, .031, .029, .00055),):
        e = se(ca, cl_, ra, rl); H += sm(1.0, .93, e) * back * up; g_ = np.exp(-((e - 1.0) * ra / .00055) ** 2) * back; st = np.exp(-((e - .925) * ra / .00040) ** 2) * back * (np.sin(np.arctan2(lat - cl_, al - ca) * 95) > -.35); H -= g_ * .0008 + st * .00028; seam = np.maximum(seam, np.maximum(g_, st * .7))
    w_ = (np.array(h.J['index_01_' + h.S][0]) + np.array(h.J['thumb_02_' + h.S][0])) / 2; dw = np.linalg.norm(R - w_, axis=1); sad = sm(.030, .027, dw); rs = np.exp(-((dw - .0285) / .00055) ** 2); H += sad * .0005; H -= rs * .0006; seam = np.maximum(seam, rs * .8); pal = np.maximum(pal, sad)                     # leather patch between thumb and finger
    side = np.exp(-(dn / .0011) ** 2) * (own < 0) * sm(.01, .03, al); H -= side * .0006; seam = np.maximum(seam, side); return H, pal, np.clip(seam, 0, 1)
def split(H, h, extra=0.0, arm=None):
    """faces of the glove (with a bit of the forearm) and of the bare fingers"""
    P = H['P']; own, t1 = owner(h, P); L = Local(h, P); inh = np.zeros(len(P), bool); inh[h.id] = True; g = inh.copy(); f_ = np.zeros(len(P), bool)
    for i, f in enumerate(grasp.FING + ('thumb',)): k = 2 if f == 'thumb' else 1; a, u, v, ln, r = L(f, k); m = inh & (own == i); g &= ~(m & (a > (CUT[f] + .02) * ln)); f_ |= m & (a > (CUT[f] - .42) * ln)
    if arm is not None: g |= arm
    return g, f_
def piece(H, P, keep, h, name):
    """mesh of a region in the posed state, carrying rest position and photo coordinates"""
    I, F = cl.region(H, keep); o = cl.obj(name, P[I], F); a = o.data.attributes.new('rest', 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set('vector', H['P'][I].astype(np.float32).ravel()); fm = H.setdefault('_fm', {tuple(f): j for j, f in enumerate(H['F'])}); uv = o.data.uv_layers.new(name='MH'); uv.data.foreach_set('uv', [c for f in F for z in H['FT'][fm[tuple(I[i] for i in f)]] for c in H['uv'][z]]); return o, I
def restof(o): a = np.empty(len(o.data.vertices) * 3, np.float32); o.data.attributes['rest'].data.foreach_get('vector', a); return a.reshape(-1, 3).astype(float)
def attr(o, n, v): a = o.data.attributes.get(n) or o.data.attributes.new(n, 'FLOAT', 'POINT'); a.data.foreach_set('value', np.asarray(v, np.float32).ravel())
def build(H, h, P, m_skin, m_glove, m_strap, lv=3, lo_glove=900, lo_fing=1000, arm=None):
    """P: posed body vertices with the closed hand. returns (hi objects, lo object); all in the same space as P"""
    gk, fk = split(H, h, arm=arm); S = h.S; g, gi = piece(H, P, gk, h, 'glove_h' + S); f, fi = piece(H, P, fk, h, 'fing_h' + S); out = []
    for o, n, base in ((g, lo_glove, 'glove_l'), (f, lo_fing, 'fing_l')):
        q = o.copy(); q.data = o.data.copy(); cl.link(q); cl.subdivide(q, 1, False); l = cl.decimate(q, n, base + S); bpy.data.objects.remove(q)
        if o is g: setco(l, co(l) + nors(l) * .0017)
        out.append(l)
    cl.subdivide(f, lv, False); R = restof(f); H_, red, dark, nail = skin_detail(h, R); setco(f, co(f) + nors(f) * H_[:, None]); attr(f, 'red', red); attr(f, 'crease', dark); attr(f, 'nail', nail); f.data.materials.append(m_skin)
    cl.subdivide(g, lv, False); R = restof(g); H_, pal, seam = glove_detail(h, R); N = nors(g); setco(g, co(g) + N * H_[:, None]); attr(g, 'mask', pal); attr(g, 'seam', seam); g.data.materials.append(m_glove); sd = g.modifiers.new('s', 'SOLIDIFY'); sd.thickness = .0012; sd.offset = -1; cl.active(g); bpy.ops.object.modifier_apply(modifier='s'); return [f, g], out
