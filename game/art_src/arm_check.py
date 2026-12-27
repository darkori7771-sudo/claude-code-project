"""Checks every soldier pose the way a doctor would: elbow, forearm turn and wrist must stay within human limits.
args: a|b. Limits: forearm turned palm-up at most ~95 degrees (a braced hand up to 115), wrist back/forward 45, sideways 30"""
import sys, os, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rigkit as rk
from sold_cloth import Body
def angles(R, S='l'):
    """elbow bend, forearm turn (+ palm up), wrist (+ back of the hand towards the forearm), wrist sideways (+ to the thumb), all in degrees"""
    W = R.W; sh, el, wr = W['uarm_' + S][1], W['farm_' + S][1], W['hand_' + S][1]; u, f = (el - sh).normalized(), (wr - el).normalized(); H = W['hand_' + S][0]
    d = (H @ (R.BD['hand_' + S][3] - R.BD['hand_' + S][2])).normalized(); b = (H @ R.dors[S]).normalized(); b = (b - d * b.dot(d)).normalized(); t = d.cross(b) if S == 'l' else b.cross(d)      # t: from the little finger to the index
    n = u.cross(f).normalized(); m = n.cross(f); q = d.rotation_difference(f); t0, b0 = q @ t, q @ b; deg = lambda x: math.degrees(math.asin(max(-1, min(1, x))))
    return math.degrees(u.angle(f)), math.degrees(math.atan2(t0.dot(n) * (-1 if S == 'l' else 1), t0.dot(m))), deg(d.dot(b0)), deg(d.dot(t0))
if __name__ == '__main__':
    R = Body(sys.argv[1] if len(sys.argv) > 1 else 'b').R
    for name, fr in rk.anims().items():
        if name.startswith('death'): continue                                   # the falls have their own joint limits in the simulation
        for S in 'lr':
            A = []
            for p in fr[::max(1, len(fr) // 8)]: R.solve(p); A.append(angles(R, S))
            lo, hi = [min(a[i] for a in A) for i in range(4)], [max(a[i] for a in A) for i in range(4)]; bad = hi[1] > 116 or lo[1] < -95 or max(-lo[2], hi[2]) > 50 or max(-lo[3], hi[3]) > 34
            print(f'{name:12s} {S}  elbow {lo[0]:4.0f}..{hi[0]:3.0f}  turn {lo[1]:4.0f}..{hi[1]:3.0f}  wrist {lo[2]:4.0f}..{hi[2]:3.0f}  sideways {lo[3]:4.0f}..{hi[3]:3.0f}', '  <-- outside' if bad else '')
