"""Reader for motion capture files (BVH). World here: x right, y forward, z up, metres."""
import numpy as np, math
S_ = .0254 / .45                                                                # CMU units (inches / 0.45) -> metres
def rx(a): c, s = np.cos(a), np.sin(a); o, z = np.ones_like(a), np.zeros_like(a); return np.stack([np.stack([o, z, z], -1), np.stack([z, c, -s], -1), np.stack([z, s, c], -1)], -2)
def ry(a): c, s = np.cos(a), np.sin(a); o, z = np.ones_like(a), np.zeros_like(a); return np.stack([np.stack([c, z, s], -1), np.stack([z, o, z], -1), np.stack([-s, z, c], -1)], -2)
def rz(a): c, s = np.cos(a), np.sin(a); o, z = np.ones_like(a), np.zeros_like(a); return np.stack([np.stack([c, -s, z], -1), np.stack([s, c, z], -1), np.stack([z, z, o], -1)], -2)
C = np.array([[-1, 0, 0], [0, 0, 1], [0, 1, 0]], float)                         # file axes (y up, facing +z, left = +x) -> ours
class Clip:
    def __init__(s, path, fps=120.0):
        T = open(path).read().split('MOTION'); s.names, s.par, s.off, ch, st = [], [], [], [], []; cur = -1; end = False
        for l in T[0].splitlines():
            w = l.split()
            if not w: continue
            if w[0] in ('ROOT', 'JOINT'): s.names.append(w[1]); s.par.append(st[-1] if st else -1); s.off.append(None); ch.append([]); cur = len(s.names) - 1
            elif w[0] == 'End': end = True; s.names.append(s.names[cur] + '_end'); s.par.append(cur); s.off.append(None); ch.append([]); cur = len(s.names) - 1
            elif w[0] == '{': st.append(cur)
            elif w[0] == '}': st.pop(); cur = st[-1] if st else -1
            elif w[0] == 'OFFSET': s.off[cur] = [float(x) for x in w[1:4]]
            elif w[0] == 'CHANNELS': ch[cur] = w[2:]
        L = T[1].strip().splitlines(); s.n = int(L[0].split()[1]); s.fps = 1 / float(L[1].split()[2]); D = np.array([[float(x) for x in l.split()] for l in L[2:2 + s.n]]); s.n = len(D); s.off = np.array(s.off) * S_; i = 0; F = {'Xrotation': rx, 'Yrotation': ry, 'Zrotation': rz}; s.R = np.zeros((s.n, len(s.names), 3, 3)); s.P = np.zeros((s.n, len(s.names), 3)); s.ix = {n: k for k, n in enumerate(s.names)}
        for j, c in enumerate(ch):
            R = np.tile(np.eye(3), (s.n, 1, 1)); t = np.zeros((s.n, 3))
            for k in c:
                if k.endswith('position'): t[:, 'XYZ'.index(k[0])] = D[:, i] * S_
                else: R = R @ F[k](np.radians(D[:, i]))
                i += 1
            p = s.par[j]
            if p < 0: s.R[:, j] = R; s.P[:, j] = t
            else: s.R[:, j] = s.R[:, p] @ R; s.P[:, j] = s.P[:, p] + np.einsum('nij,j->ni', s.R[:, p], s.off[j])
        rest = np.zeros((len(s.names), 3))
        for j, p in enumerate(s.par): rest[j] = (rest[p] if p >= 0 else 0) + (s.off[j] if p >= 0 else 0)
        s.P = s.P @ C.T; s.R = C @ s.R @ C.T; s.rest = rest @ C.T
    def p(s, n): return s.P[:, s.ix[n]]
    def r(s, n): return s.R[:, s.ix[n]]
