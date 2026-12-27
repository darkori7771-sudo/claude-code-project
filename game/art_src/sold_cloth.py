"""Stage 1 of a soldier: posed anatomical body with closed fingers, simulated clothes. args: a|b out.blend"""
import sys, os, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import human, bpy, math
import numpy as np
import rigkit as rk, grasp, cloth as cl
from cloth import sm
from mathutils import Vector, Matrix, noise
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
def grips(k, H):
    """hands on the rifle, solved once per person"""
    f = os.path.join(CACHE, f'grip_{k}.npz'); src = os.path.getmtime(grasp.__file__)
    if os.path.exists(f) and os.path.getmtime(f) > src: z = np.load(f); return {S: (z['q' + S], z['R' + S], z['w' + S], grasp.Hand(H, S)) for S in 'rl'}
    G = grasp.rifle(H, grips('b', human.person('b')) if k == 'a' else None); np.savez(f, **{n + S: v for S, g in G.items() for n, v in zip('qRw', g)}); return G
CACHE = os.environ.get('ZARBA_TMP', '/tmp/claude-0/s/327318189982/scratchpad/work/human')
class Body:
    """posed body of soldier k with everything needed to dress it"""
    def __init__(s, k, gun=None):
        s.k = k; s.H = H = human.person(k); s.R = R = rk.Rig(H); s.G = grips(k, H); R.grip = {S: (v[1], v[2]) for S, v in s.G.items()}; s.D = R.set_bind(rk.BASE); s.W = dict(R.W); s.cols, s.BW = R.bone_weights(); s.ci = {c: i for i, c in enumerate(s.cols)}; s.P0 = H['P']; s.z = s.P0[:, 2]; s.body = H['body']
        s.WM = R.bind['weapon']; s.PF = grasp.apply(H, s.G); s.PP = s.lbs(s.PF, s.BW); s.arm = s.bw('uarm_r', 'uarm_l', 'farm_r', 'farm_l', 'hand_r', 'hand_l'); s.hand = s.bw('hand_r', 'hand_l'); s.wr = np.zeros(len(s.z)); s.el = np.zeros(len(s.z))
        for S in 'rl':
            a, b = (np.array(q) for q in R.BD['farm_' + S][2:4]); t = ((s.P0 - a) @ (b - a)) / ((b - a) @ (b - a)); m = s.bw('farm_' + S, 'hand_' + S) > .5; s.wr = np.where(m, t, s.wr); d = np.linalg.norm(s.P0 - a, axis=1); s.el = np.maximum(s.el, sm(.13, .03, d) * (s.arm > .3))
        s.kn = np.zeros(len(s.z))
        for S in 'rl': d = np.linalg.norm(s.P0 - np.array(R.BD['shin_' + S][2]), axis=1); s.kn = np.maximum(s.kn, sm(.17, .05, d))
    def bw(s, *n): return sum(s.BW[:, s.ci[x]] for x in n)
    def lbs(s, P, B):
        h = np.concatenate([P, np.ones((len(P), 1))], 1); o = np.zeros_like(P)
        for j, b in enumerate(s.cols):
            w = B[:, j]; i = w > 0
            if i.any(): o[i] += (h[i] @ np.array(s.D[b]).T)[:, :3] * w[i, None]
        return o
    def groups(s, ids): return {c: s.BW[ids, j] for j, c in enumerate(s.cols) if s.BW[ids, j].max() > .01}
    def garment(s, name, keep, off, extra, lv, lapn=14, **kw):
        ids, F = cl.region(s.H, keep); Q = cl.lap(s.PP[ids].copy(), F, lapn); N = cl.normals(Q, F); Q = Q + N * off[ids][:, None]; g = s.groups(ids); g.update({k: v[ids] for k, v in extra.items()}); o = cl.obj(name, Q, F, g); rest(o, s.P0[ids]); cl.subdivide(o, lv); return cl.simulate(o, **kw)
def rest(o, P): a = o.data.attributes.new('rest', 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set('vector', np.asarray(P, np.float32).ravel())
def build(k, out):
    bpy.ops.wm.read_factory_settings(use_empty=True); t0 = time.time(); B = Body(k); z, P0 = B.z, B.P0; bf = [f for f, g in zip(B.H['F'], B.H['G']) if g == 'body']
    PC = B.PP.copy(); N = cl.normals(PC, bf); calf = B.bw('shin_r', 'shin_l', 'foot_r', 'foot_l'); PC += N * (.010 * (calf > .5) * sm(.262, .235, z))[:, None]                          # room for the boot shaft
    coll = cl.collider('body', PC, bf); inner = np.clip(1 - np.abs(P0[:, 0]) / .075, 0, 1) * sm(.74, .84, z)
    off_p = (.011 + .012 * sm(1.0, .80, z) + .006 * sm(.62, .50, z) + .012 * sm(.46, .30, z) + .002 * sm(.22, .17, z)) * (1 - .75 * inner)
    B.garment('pants', B.body & (z > .150) & (z < 1.10) & (B.arm < .25), off_p, dict(pin=np.maximum(sm(1.03, 1.07, z), sm(.200, .172, z)), loose=np.clip(.45 * sm(1.0, .80, z) + .55 * B.kn + .9 * sm(.42, .26, z), 0, 1)), 2, grow=.04, grow_max=.19, loose='loose', frames=38, bend=.10)
    off_s = .010 + .010 * B.arm * sm(.02, .3, B.arm) - .008 * sm(.90, 1.0, B.wr) * (B.wr > .5)
    B.garment('shirt', B.body & (z > .93) & (z < 1.60) & (B.hand < .55) & (B.wr < 1.0) & (B.bw('head') < .1) & (B.bw('neck') < .75) & (B.bw('thigh_r', 'thigh_l') < .4), off_s, dict(pin=np.maximum.reduce([sm(1.06, 1.02, z) * (B.arm < .1), sm(.90, .97, B.wr), sm(.45, .7, B.bw('neck')), .12 * (B.arm < .2)]), loose=np.clip(.75 * (B.arm > .4) + .20 * B.el, 0, 1)), 2, grow=.035, grow_max=.15, loose='loose', frames=36, bend=.10)
    print('clothes', round(time.time() - t0), 's', flush=True); bpy.ops.wm.save_as_mainfile(filepath=out)
    np.savez(out.replace('.blend', '.npz'), PP=B.PP, PF=B.PF, P0=B.P0, BW=B.BW)
if __name__ == '__main__': build(sys.argv[1], sys.argv[2])
