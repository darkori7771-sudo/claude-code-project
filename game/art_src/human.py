"""Anatomical human base (MakeHuman hm08 mesh, shape targets, joints and weights: CC0 public domain).
Returns numpy geometry in metres: x to the person's right, y forward, z up. Faces of our soldiers are our own shape mixes."""
import os, json, gzip, math
import bpy
import numpy as np
from mathutils import Matrix, Vector, Euler
MH = os.environ.get('MPFB_DATA', '/home/user/makehumancommunity/mpfb2/src/mpfb/data')
_cache = {}
def base():
    if 'b' in _cache: return _cache['b']
    V, T, F, FT, G, g = [], [], [], [], [], ''
    for l in open(f'{MH}/3dobjs/base.obj'):
        p = l.split()
        if not p: continue
        if p[0] == 'v': V.append([float(x) for x in p[1:4]])
        elif p[0] == 'vt': T.append([float(x) for x in p[1:3]])
        elif p[0] == 'g': g = p[1]
        elif p[0] == 'f':
            a = [q.split('/') for q in p[1:]]; F.append([int(q[0]) - 1 for q in a]); FT.append([int(q[1]) - 1 for q in a]); G.append(g)
    _cache['b'] = (np.array(V), np.array(T), F, FT, G); return _cache['b']
def target(V, path, k):
    if abs(k) < 1e-4: return
    I, D = [], []
    for l in gzip.open(f'{MH}/targets/{path}.target.gz', 'rt'):
        p = l.split()
        if len(p) == 4 and p[0][0] != '#': I.append(int(p[0])); D.append([float(x) for x in p[1:]])
    if I: V[np.array(I)] += np.array(D) * k
def make(race=(.75, .25, 0), age=.55, muscle=.70, weight=.50, height=.62, prop=.72, detail=None, metres=1.80):
    """race = caucasian, asian, african; other sliders 0..1 as in MakeHuman"""
    V0, T, F, FT, G = base(); V = V0.copy(); yo = 1 - max(0, (age - .5) * 2); ages = {'young': yo, 'old': 1 - yo}
    three = lambda x, n: {f'min{n}': max(0, 1 - 2 * x), f'average{n}': 1 - abs(2 * x - 1), f'max{n}': max(0, 2 * x - 1)}
    for a, ka in ages.items():
        for r, kr in zip(('caucasian', 'asian', 'african'), race): target(V, f'macrodetails/{r}-male-{a}', ka * kr)
        for m, km in three(muscle, 'muscle').items():
            for w, kw in three(weight, 'weight').items():
                k = ka * km * kw; target(V, f'macrodetails/universal-male-{a}-{m}-{w}', k)
                target(V, f"macrodetails/height/male-{a}-{m}-{w}-{'max' if height > .5 else 'min'}height", k * abs(2 * height - 1)); target(V, f"macrodetails/proportions/male-{a}-{m}-{w}-{'ideal' if prop > .5 else 'uncommon'}proportions", k * abs(2 * prop - 1))
    for n, k in (detail or {}).items():
        if n.startswith('LR:'): target(V, n[3:].replace('@', 'l'), k); target(V, n[3:].replace('@', 'r'), k)
        else: target(V, n, k)
    body = np.zeros(len(V), bool)
    for f, g in zip(F, G):
        if g == 'body': body[f] = True
    lo, hi = V[body][:, 1].min(), V[body][:, 1].max(); s = metres / (hi - lo); P = np.stack([-V[:, 0], V[:, 2], V[:, 1] - lo], 1) * s
    J = {}
    for f, g in zip(F, G):
        if g.startswith('joint-'): J.setdefault(g, set()).update(f)
    J = {k: P[list(v)].mean(0) for k, v in J.items()}
    return dict(P=P, uv=T, F=F, FT=FT, G=G, J=J, body=body, scale=s)
def rig():
    if 'r' not in _cache: r = json.load(open(f'{MH}/rigs/standard/rig.game_engine.json')); _cache['r'] = r.get('bones', r); _cache['w'] = json.load(open(f'{MH}/rigs/standard/weights.game_engine.json'))['weights']
    return _cache['r'], _cache['w']
def joints(H):
    """head/tail of every bone of the finger-capable rig"""
    R, _ = rig(); out = {}
    for b, d in R.items():
        def pt(q):
            if q.get('strategy') == 'CUBE': return H['J'][q['cube_name']]
            if q.get('strategy') == 'VERTEX': return H['P'][q['vertex_index']]
            if q.get('strategy') == 'MEAN': return H['P'][q['vertex_indices']].mean(0)
            if q.get('strategy') == 'XYZ': return np.array([H['P'][i][k] for k, i in enumerate(q['vertex_indices'])])
            return np.array(q['default_position'])
        out[b] = (pt(d['head']), pt(d['tail']), d.get('parent') or None)
    return out
def weights(n=19158):
    _, w = rig(); names = [k for k in w if w[k]]; M = np.zeros((n, len(names)), np.float32)
    for j, k in enumerate(names):
        for i, x in w[k]: M[i, j] = x
    s = M.sum(1, keepdims=True); return names, M / np.maximum(s, 1e-6)
def pose(H, rot, P=None):
    """linear blend skinning; rot[bone] = 3x3 world-space rotation about the bone head, applied down the chain"""
    B = joints(H); names, M = weights(); P = H['P'] if P is None else P; X = {}
    def xf(b):
        if b in X: return X[b]
        h, t, p = B[b]; m = xf(p) if p in B else Matrix.Identity(4)
        if b in rot: m = m @ Matrix.Translation(h) @ Matrix(rot[b]).to_4x4() @ Matrix.Translation(-Vector(h))
        X[b] = m; return m
    out = np.zeros_like(P); hom = np.concatenate([P, np.ones((len(P), 1))], 1)
    for j, b in enumerate(names):
        w = M[:, j]; i = w > 0
        if i.any(): out[i] += (hom[i] @ np.array(xf(b)).T)[:, :3] * w[i, None]
    miss = M.sum(1) < 1e-6; out[miss] = P[miss]; return out, {b: (np.array(xf(b) @ Vector(B[b][0])), np.array(xf(b) @ Vector(B[b][1]))) for b in B}
# two people of our own
FACE_A = {'nose/nose-hump-incr': .45, 'nose/nose-scale-vert-incr': .25, 'chin/chin-width-incr': .35, 'chin/chin-prominent-incr': .25, 'LR:cheek/@-cheek-bones-incr': .45, 'LR:cheek/@-cheek-volume-decr': .35, 'eyebrows/eyebrows-trans-down': .35, 'eyebrows/eyebrows-trans-forward': .35, 'head/head-square': .35, 'neck/neck-scale-horiz-incr': .25}
FACE_B = {'nose/nose-scale-horiz-incr': .15, 'nose/nose-curve-convex': .25, 'chin/chin-width-incr': .25, 'chin/chin-height-incr': .20, 'LR:cheek/@-cheek-bones-incr': .30, 'LR:cheek/@-cheek-volume-decr': .20, 'eyebrows/eyebrows-trans-down': .25, 'eyebrows/eyebrows-trans-forward': .25, 'head/head-rectangular': .30, 'neck/neck-scale-horiz-incr': .20}
def person(k):
    have = lambda d: {n: v for n, v in d.items() if os.path.exists(f"{MH}/targets/{n.replace('LR:', '').replace('@', 'l')}.target.gz")}
    if k == 'a': return make((.72, .28, 0), .62, .70, .50, .60, .75, have(FACE_A), 1.80)
    return make((.88, .12, 0), .52, .78, .50, .64, .80, have(FACE_B), 1.82)
if __name__ == '__main__':
    H = person('b'); B = joints(H); print('verts', len(H['P']), 'height', H['P'][H['body']][:, 2].max().round(3))
    for b in ('pelvis', 'spine_01', 'spine_02', 'spine_03', 'neck_01', 'head', 'clavicle_r', 'upperarm_r', 'lowerarm_r', 'hand_r', 'index_01_r', 'thigh_r', 'calf_r', 'foot_r', 'ball_r'): print(f'{b:12s}', B[b][0].round(3), B[b][1].round(3))
    for n in list(FACE_A) + list(FACE_B):
        if not os.path.exists(f"{MH}/targets/{n.replace('LR:', '').replace('@', 'l')}.target.gz"): print('no target', n)
