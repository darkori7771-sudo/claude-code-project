"""First-person gloved hands. right hand is modelled around the shared pistol grip, left hand around a hand-guard whose lower centre is the origin."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from mathutils import noise
def chain(P, r): return [(P[i], P[i + 1], r[i], r[i + 1]) for i in range(len(P) - 1)]
def folds(o, amp, sc, axis_a, axis_b):
    a, b = Vector(axis_a), Vector(axis_b); d = (b - a); L = d.length; d.normalize(); o.data.update(); N = [v.normal.copy() for v in o.data.vertices]
    for v, n in zip(o.data.vertices, N):
        t = (v.co - a).dot(d); ring = math.sin(t * 210 + 5 * noise.noise(v.co * 24)) * .5 + noise.noise(v.co * sc) * 1.1; v.co += n * amp * ring * min(1, max(0, t / L * 6))
    return o
def right():
    f = []; cx = [-.080, -.087, -.094]
    for i, z in enumerate((-.061, -.082, -.1025)):
        c = cx[i]; k = (1, .97, .88)[i]; f += chain([(c - .016, -.0255, z + .006), (c + .020, -.0265, z + .001), (c + .0365, -.006, z), (c + .027, .0200, z - .001), (c + .006, .0258, z - .002)], [.0115 * k, .0108 * k, .0102 * k, .0096 * k, .0084 * k])
    f += chain([(-.090, -.0250, -.045), (-.046, -.0285, -.037), (-.018, -.0268, -.034), (.007, -.0235, -.0345)], [.0118, .0106, .0098, .0085]); f += chain([(-.124, .002, -.060), (-.102, .0240, -.048), (-.072, .0280, -.040), (-.047, .0262, -.037)], [.0165, .0135, .0118, .0098])
    W = (-.168, -.014, -.112); f += [(W, (c - .016, -.0235, z + .006), .0225, .0145) for c, z in zip(cx, (-.061, -.082, -.1025))] + [(W, (-.092, -.023, -.045), .0215, .0145), ((-.122, -.004, -.056), (-.132, -.004, -.108), .0170, .0175), (W, (-.124, .002, -.060), .0215, .0170), (W, (-.205, -.024, -.136), .0225, .0265)]
    h = blob(f, .0021, 'glove', 'hr', 5, 3600); E = (-.44, -.105, -.285); S = Vector(W).lerp(Vector(E), .10); sl = folds(blob([(tuple(S), E, .0365, .0540), (tuple(S), tuple(Vector(W).lerp(Vector(E), .16)), .0385, .0395)], .0042, 'camo', 'sr', 3, 1800), .0026, 34, S, E)
    d = (Vector(E) - Vector(W)).normalized(); q = d.to_track_quat('Z', 'Y').to_euler(); c = Vector(W) + d * .020; st = turn([(-.011, .0270), (-.010, .0290), (.010, .0290), (.011, .0270)], 'rubber', 22, 'z'); st.data.transform(Matrix.LocRotScale(c, q, Vector((1, .92, 1))))
    pl = []
    for x, z in [(-.098, -.046), (-.099, -.061), (-.105, -.082), (-.111, -.1015)]: p = turn([(-.002, .0072), (.0015, .0080), (.0040, .0050)], 'polyg', 12, 'z', smooth=True, ang=70); p.data.transform(Matrix.LocRotScale(Vector((x, -.0375, z)), __import__('mathutils').Euler((math.radians(90), 0, math.radians(-14))), Vector((1.25, 1, 1)))); pl.append(p)
    return join([h, sl, st] + pl, 'hand_r')
def left():
    f = []; X = [.036, .014, -.008, -.029]; Rr = [1, 1.02, .97, .87]
    for x, k in zip(X, Rr): f += chain([(x - .004, -.010, -.0165), (x + .001, -.0345, -.006), (x + .003, -.0385, .020), (x + .001, -.0325, .040)], [.0118 * k, .0108 * k, .0100 * k, .0086 * k])
    P0 = (-.052, .010, -.034); f += [(P0, (x - .004, -.008, -.0170), .0185, .0135) for x in X] + [(P0, (-.010, .016, -.0175), .018, .014), ((-.010, .014, -.0170), (.022, .008, -.0165), .0130, .0120)]; f += chain([(-.036, .022, -.026), (-.008, .0385, -.008), (.016, .0375, .014), (.031, .0335, .029)], [.0165, .0132, .0115, .0095])
    W = (-.092, .022, -.058); f += [(P0, W, .0205, .0225), (W, (-.120, .034, -.082), .0225, .0260), (W, (-.036, .022, -.026), .0190, .0165)]
    h = blob(f, .0021, 'glove', 'hl', 5, 3600); E = (-.335, .130, -.285); S = Vector(W).lerp(Vector(E), .12); sl = folds(blob([(tuple(S), E, .0365, .0540), (tuple(S), tuple(Vector(W).lerp(Vector(E), .18)), .0385, .0395)], .0042, 'camo', 'slv', 3, 1800), .0026, 34, S, E)
    d = (Vector(E) - Vector(W)).normalized(); q = d.to_track_quat('Z', 'Y').to_euler(); c = Vector(W) + d * .022; st = turn([(-.011, .0270), (-.010, .0290), (.010, .0290), (.011, .0270)], 'rubber', 22, 'z'); st.data.transform(Matrix.LocRotScale(c, q, Vector((1, .92, 1))))
    c2 = Vector(W) + d * .058; up = Vector((0, 0, 1)) - d * d.z; up.normalize(); w = [turn([(-.008, .0405), (.008, .0405)], 'rubber', 22, 'z'), turn([(.0375, .0150), (.0445, .0165), (.0475, .0150)], 'metal', 20, 'z'), turn([(.0470, .0125), (.0480, .0125)], 'lens', 18, 'z')]; w[0].data.transform(Matrix.LocRotScale(c2, q, Vector((1, .95, 1)))); qq = up.to_track_quat('Z', 'Y').to_euler(); [x.data.transform(Matrix.LocRotScale(c2, qq, Vector((1, 1, 1)))) for x in w[1:]]
    return join([h, sl, st] + w, 'hand_l')
if __name__ == '__main__':
    reset(); o = [right(), left()]; n = bake(o, 'vm_arms', 1024, 7, spread=True); [move(x, (0, 0, 0), (0, 0, 90)) for x in o]; print('ARMS', [tris(x) for x in o], export(o, 'vm_arms.glb'), 'MB')
