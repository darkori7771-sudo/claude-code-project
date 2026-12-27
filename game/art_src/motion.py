"""One clean running cycle taken from motion capture (CMU, mocap.cs.cmu.edu), stored as joint paths for the soldiers. usage: motion.py <folder with bvh> -> motion.json"""
import numpy as np, sys, json, os, math, bvh
from scipy.spatial.transform import Rotation as Ro
HERE = os.path.dirname(os.path.abspath(__file__)); N = 40; MIR = np.diag([-1., 1, 1])
def cycle(path, f0, f1, sym=.65):
    c = bvh.Clip(path); t = f0 + (f1 - f0) * np.arange(N + 1) / N; i = np.floor(t).astype(int); u = (t - i)[:, None]; at = lambda X: X[i] * (1 - u) + X[np.minimum(i + 1, c.n - 1)] * u; hip = lambda: (c.p('LeftUpLeg') + c.p('RightUpLeg')) / 2; h = hip(); v = (h[f1] - h[f0])[:2] * c.fps / (f1 - f0); a = math.atan2(v[0], v[1]); Z = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]]); sp = float(np.linalg.norm(v)); T = (f1 - f0) / c.fps
    P = lambda X: at(X) @ Z.T; H = P(h); s = np.linspace(0, 1, N + 1)[:, None]; tr = H[:1] * (1 - s) + H[-1:] * s; tr[:, 2] = 0; leg = np.linalg.norm(c.rest[c.ix['LeftUpLeg']] - c.rest[c.ix['LeftLeg']]) + np.linalg.norm(c.rest[c.ix['LeftLeg']] - c.rest[c.ix['LeftFoot']]); R = lambda n: Z @ np.array([(Ro.from_matrix(c.r(n)[j]) * Ro.from_rotvec((Ro.from_matrix(c.r(n)[j]).inv() * Ro.from_matrix(c.r(n)[min(j + 1, c.n - 1)])).as_rotvec() * w)).as_matrix() for j, w in zip(i, u[:, 0])])
    D = {'hip': H - tr}; Q = {'hips': R('Hips'), 'chest': R('Spine1') if 'Spine1' in c.ix else R('Spine')}
    for S, n in (('r', 'Right'), ('l', 'Left')): D['foot_' + S] = P(c.p(n + 'Foot')) - tr; D['toe_' + S] = P(c.p(n + 'ToeBase')) - tr; D['knee_' + S] = P(c.p(n + 'Leg')) - tr; D['hand_' + S] = P(c.p(n + 'Hand')) - tr; Q['foot_' + S] = R(n + 'Foot')
    zf = min(c.p(n + 'Foot')[f0:f1, 2].min() for n in ('Left', 'Right')); V = {k: Ro.from_matrix(q).as_rotvec() for k, q in Q.items()}      # rotations about the heading frame are small enough for vectors
    for d in (D, V):
        for k in d: d[k] = d[k] - (d[k][-1:] - d[k][:1]) * (s - .5)              # close the loop
    half = lambda X: np.roll(X[:N], -(N // 2), 0)
    for d, m in ((D, np.array([-1., 1, 1])), (V, np.array([1., -1, -1]))):        # both legs do the same: average with the mirrored half cycle
        O = {k: x[:N].copy() for k, x in d.items()}
        for k in O: o = k[:-1] + ('l' if k.endswith('_r') else 'r') if k[-2:] in ('_r', '_l') else k; d[k] = O[k] * (1 - sym / 2) + half(O[o]) * m * sym / 2 if True else O[k]
    return dict(speed=sp, period=T, leg=leg, ankle=zf, **{k: np.round(x, 5).tolist() for k, x in D.items()}, **{'R' + k: np.round(x, 5).tolist() for k, x in V.items()})
def info(n, c):
    f = np.array(c['foot_r']); v = -np.gradient(f[:, 1]) * N / c['period']; st = f[:, 2] < c['ankle'] + .035; print(f"{n}: speed {c['speed']:.2f} period {c['period']:.3f} stride {c['speed'] * c['period']:.2f} ankle {c['ankle']:.3f} contact {st.mean():.2f} foot speed in contact {np.round(v[st], 1).tolist()[:12]} foot y {f[:, 1].min():.2f}..{f[:, 1].max():.2f} z max {f[:, 2].max():.2f} pitch in contact {np.round(np.degrees(np.array(c['Rfoot_r'])[st, 0])).astype(int).tolist()[:12]} hip z {np.array(c['hip'])[:, 2].min():.3f}..{np.array(c['hip'])[:, 2].max():.3f}")
if __name__ == '__main__':
    d = sys.argv[1]; O = {}
    for n, f, a, b in (('run', '127_07', 50, 131), ('fast', '127_08', 57, 134), ('jog', '09_01', 53, 143), ('slow', '35_17', 4, 94)): O[n] = cycle(f'{d}/{f}.bvh', a, b); info(n + ' ' + f, O[n])
    json.dump(O, open(f'{HERE}/motion.json', 'w')); print(os.path.getsize(f'{HERE}/motion.json') // 1024, 'KB')
