class_name ViewModel
extends Node3D
# First-person hands and weapon. All motion is procedural. Every hand is modelled in weapon space around its own weapon, so a zero offset is a perfect grip.
const PALM := {"rifle": Vector3(0.0069, -0.0903, 0.0706), "palang": Vector3(-0.0353, -0.0643, 0.0225), "kord": Vector3(0.0162, 0.0018, 0.0634), "barq": Vector3(-0.0077, -0.0132, -0.1524), "sher": Vector3(-0.0047, -0.0203, -0.1517), "mor": Vector3(-0.0139, -0.0326, -0.1306), "tufon": Vector3(-0.0095, -0.0289, -0.2739), "uqob": Vector3(-0.0050, -0.0329, -0.1836), "mag": Vector3(-0.0222, -0.1118, 0.0015)}
const MAG_REF := Vector3(0, -0.110, 0)                # the hand "mag" holds a box whose lower end is here
# where the lower end of the magazine is, and how far it leans forward
const GRAB := {"barq": [Vector3(0, -0.156, -0.055), 0.28], "sher": [Vector3(0, -0.154, -0.085), 0.62], "mor": [Vector3(0, -0.172, -0.036), 0.09], "uqob": [Vector3(0, -0.086, -0.057), 0.0], "palang": [Vector3(0, -0.150, 0.106), -0.27], "tufon": [Vector3(0, -0.078, -0.060), 0.0]}
# turns the palm-up hand of the magazine into a hand laid flat on the left side of the receiver: fingers forward, thumb up, elbow still low
static var SLAP := (Basis(Vector3(0.10, 0.70, -0.70), Vector3(0.995, -0.07, 0.07), Vector3(0, -0.70, -0.70)).orthonormalized() * Basis(Vector3(0.84, 0, -0.54), Vector3(0, 1, 0), Vector3(0.54, 0, 0.84)).orthonormalized().inverse()).get_rotation_quaternion()
var pl: Player; var gun: Node3D; var id := ""; var hr: Node3D; var hl: Node3D; var hm: Node3D; var arms: Node3D; var pivot := Node3D.new(); var fix := Node3D.new(); var mag: Node3D; var bolt: Node3D; var ms: Array[MeshInstance3D] = []; var aim_y := 0.05; var muz := Vector3(0, 0, -0.5); var grab := Transform3D()
var sway := Vector2.ZERO; var bob := 0.0; var bobk := 0.0; var kick := 0.0; var kickv := 0.0; var kr := Vector2.ZERO; var ads := 0.0; var t := 0.0; var pump := 9.0; var nade: Node3D; var nade_t := 9.0; var bomb: Node3D; var thr := Node3D.new(); var medr := Node3D.new(); var plant := Node3D.new(); var typ: Node3D; var bomb_on := false; var low := 0.0; var slash := 9.0; var slash_k := 0; var snd := 0; var snd2 := -1; var insp := 9.0
func _ready() -> void:
	add_child(pivot); add_child(fix); arms = Models.scene("vm_arms"); pivot.add_child(arms)
	for m in Models.meshes(arms): m.material_override = Models.mat("vm_arms", true); m.layers = 2; m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; m.extra_cull_margin = 4.0; m.visible = false
	hm = _hand("l_mag")
	# hands with a grenade, an injector and the bomb live in camera space
	nade = Models.item("grenade", true); nade.rotation.y = -2.03; thr.add_child(nade); _lend("r_nade", thr); var med := Models.item("medkit", true); med.transform = Transform3D(Basis(Vector3.RIGHT, PI / 2), Vector3(0, -0.001, 0.070)); medr.add_child(med); var fist := _hand("r_kord").duplicate(); medr.add_child(fist); fist.visible = true
	bomb = Models.item("bomb", true); plant.add_child(bomb); _lend("l_slab", plant); typ = _lend("r_typing", plant)
	for n in [thr, medr, plant]:
		fix.add_child(n); n.visible = false
		for m in Models.meshes(n): m.extra_cull_margin = 4.0
func _lend(n: String, to: Node3D) -> Node3D: var h := _hand(n); h.get_parent().remove_child(h); h.owner = null; to.add_child(h); h.visible = true; return h
func _hand(n: String) -> Node3D: return arms.find_child("hand_" + n, true, false)
func equip(i: String, skin: int) -> void:
	if gun: gun.queue_free(); gun = null
	id = i; gun = Models.weapon(i, true, skin); pivot.add_child(gun); mag = gun.find_child("mag", true, false); bolt = gun.find_child("bolt", true, false)
	for m in Models.meshes(gun): m.extra_cull_margin = 4.0
	var g := func(n: String, d: Vector3) -> Vector3: var s := gun.find_child("s_" + n, true, false); return s.position if s else d
	muz = g.call("muzzle", Vector3(0, 0, -0.5)); aim_y = g.call("aim", Vector3(0, 0.05, 0)).y
	for m in Models.meshes(arms): m.visible = false; m.transform = Transform3D()
	hr = _hand("r_" + (i if i in ["palang", "kord"] else "rifle")); hr.visible = true; hl = _hand("l_" + ("pist2" if i == "palang" else i))
	if hl: hl.visible = true
	if GRAB.has(i): grab = Transform3D(Basis(Vector3.RIGHT, GRAB[i][1]), GRAB[i][0]) * Transform3D(Basis(), -MAG_REF)
	ms = Models.meshes(self); pump = 9.0; slash = 9.0; insp = 9.0
func _left(h: float, arc := Vector3(-0.015, -0.035, 0.0), on := Transform3D()) -> void:
	"""left hand on its way from the hand-guard (0) to the magazine (1); the palm path is continuous, the fingers change half way"""
	var gp: Vector3 = PALM.get(id, Vector3(-0.06, -0.42, 0.10)); var tg := on * grab; var mp := tg * PALM.mag; var pm := gp.lerp(mp, h) + arc * sin(PI * h); hm.visible = h > 0.5 or hl == null
	if hl: hl.visible = not hm.visible; hl.position = pm - gp
	hm.transform = Transform3D(tg.basis, tg.origin + pm - mp)
func muzzle_w() -> Vector3: return pivot.global_transform * (muz * Vector3(1, 1, 0.9))
func shoot(p: float) -> void: kickv += 7.5 * p; kr += Vector2(randf_range(-0.5, 0.5), randf_range(0.4, 1.0)) * 0.035 * p; if id in ["tufon", "uqob"]: pump = 0.0
func swing() -> void: slash = 0.0; slash_k = 1 - slash_k
func throw_nade(kind: String) -> void:
	nade.queue_free(); nade = Models.item(kind, true); nade.rotation.y = -2.03; thr.add_child(nade); for m in Models.meshes(nade): m.extra_cull_margin = 4.0
	nade_t = 0.0; ms = Models.meshes(self)
func look(d: Vector2) -> void: sway = (sway + d * 0.0011).limit_length(0.055)
static func k(x: float, a: Array) -> float:
	for i in a.size() - 1: if x <= a[i + 1][0]: var u := clampf((x - a[i][0]) / maxf(0.0001, a[i + 1][0] - a[i][0]), 0, 1); return lerpf(a[i][1], a[i + 1][1], u * u * (3.0 - 2.0 * u))
	return a[-1][1]
func tick(dt: float) -> void:
	t += dt; if gun == null: return
	var knife := id == "kord"; var pist := id == "palang"; var sp := Vector2(pl.hvel.x, pl.hvel.z).length(); var fl := pl.is_on_floor(); ads = move_toward(ads, 1.0 if pl.ads and not knife else 0.0, dt * (5.5 if id != "uqob" else 4.0)); var ea := ads * ads * (3.0 - 2.0 * ads)
	bobk = lerpf(bobk, clampf(sp / 5.0, 0, 1) if fl else 0.0, 1.0 - exp(-dt * 8.0)); bob += dt * lerpf(7.0, 11.2, clampf(sp / 5.0, 0, 1)); sway = sway.lerp(Vector2.ZERO, 1.0 - exp(-dt * 9.0)); kickv += (-kick * 260.0 - kickv * 24.0) * dt; kick += kickv * dt; kr = kr.lerp(Vector2.ZERO, 1.0 - exp(-dt * 11.0))
	var hip := Vector3(0.098, -0.114, -0.275); if pist: hip = Vector3(0.090, -0.098, -0.36)
	if knife: hip = Vector3(0.125, -0.105, -0.345)
	if id == "mor": hip = Vector3(0.096, -0.112, -0.255)
	if id == "uqob": hip = Vector3(0.100, -0.128, -0.255)
	var sight := Vector3(0, -aim_y, {"barq": -0.128, "mor": -0.168}.get(id, -0.165)); if pist: sight = Vector3(0, -aim_y, -0.36)
	if id == "sher": sight = Vector3(0, -aim_y - 0.0068, -0.275)
	if id == "tufon": sight = Vector3(0, -aim_y + 0.0008, -0.235)
	if id == "uqob": sight = Vector3(0, -aim_y, -0.10)
	var bk := bobk * lerpf(1.0, 0.12, ea); var p := hip.lerp(sight, ea); var r := Vector3(0, 0, 0)
	p += Vector3(cos(bob) * 0.0105, -absf(sin(bob)) * 0.0125, 0) * bk + Vector3(sin(t * 1.1) * 0.0012, sin(t * 1.7) * 0.0016, 0) * (1.0 - ea * 0.8); r += Vector3(sin(bob * 2.0) * 0.010, cos(bob) * 0.014, cos(bob) * 0.022) * bk
	p += Vector3(-sway.x * 0.55, sway.y * 0.5, 0) * (1.0 - ea * 0.8); r += Vector3(sway.y * 1.1, -sway.x * 1.4, -sway.x * 1.9) * (1.0 - ea * 0.7)
	p.y += clampf(-pl.velocity.y * 0.006, -0.03, 0.03) * (0.0 if fl else 1.0) - 0.018 * pl.crouch * (1.0 - ea); r.z += 0.05 * pl.crouch * (1.0 - ea)
	p.z += kick * lerpf(0.085, 0.045, ea); r.x += kick * lerpf(0.10, 0.035, ea) + kr.y * lerpf(1.0, 0.25, ea); r.y += kr.x * lerpf(0.6, 0.2, ea)
	# draw / put away
	var dr := clampf(pl.draw_t / 0.42, 0, 1); var hide := maxf(dr * dr, low); p += Vector3(0.02, -0.26, 0.05) * hide; r.x -= 0.9 * hide; r.z += 0.35 * hide
	hr.transform = Transform3D(); hm.visible = false
	if hl: hl.transform = Transform3D(); hl.visible = true
	if mag: mag.transform = Transform3D()
	if bolt: bolt.position.z = clampf(kick, 0, 0.30) * (0.12 if not pist else 0.10) if id != "uqob" else 0.0
	# reload
	if pl.rl > 0.0:
		var x := 1.0 - pl.rl / pl.rl_max; var stage := 0 if x < 0.20 else (1 if x < 0.58 else (2 if x < 0.79 else 3))
		if stage != snd:
			snd = stage
			if stage > 0 and id != "tufon": Sfx.play(["", "mag_out", "mag_in", "bolt"][stage], -7.0)
		if id == "tufon":
			var n := int(x * 5.0 - 0.42)
			if n != snd2 and x > 0.10 and n < 5: snd2 = n; Sfx.play("shell_in%d" % (n % 3), -6.0, randf_range(0.95, 1.05))
			if x > 0.90 and snd2 < 9: snd2 = 9; Sfx.play("pump", -7.0)
			var a := k(x, [[0, 0], [0.12, 1], [0.86, 1], [1, 0]]); var c := 0.5 - 0.5 * cos(x * TAU * 5.0); r += Vector3(0.30, 0.30, -0.50) * a; p += Vector3(-0.02, 0.060, -0.03) * a
			_left(k(x, [[0, 0], [0.12, 1], [0.86, 1], [0.96, 0]]), Vector3(-0.02, -0.03, 0), Transform3D(Basis(), Vector3(-0.045, -0.075, 0.03) * c * a))
		elif pist:
			var a := k(x, [[0, 0], [0.18, 1], [0.78, 1], [1, 0]]); r += Vector3(0.34, 0.16, 0.42) * a; p += Vector3(-0.03, 0.035, 0.04) * a; var m := k(x, [[0.16, 0], [0.32, 1], [0.44, 1], [0.60, 0]])
			mag.transform = Transform3D(Basis(Vector3.RIGHT, 0.25 * m), Vector3(-0.01, -0.24, 0.07) * m); _left(k(x, [[0.0, 0], [0.16, 1], [0.66, 1], [0.86, 0]]), Vector3(-0.02, 0, 0), mag.transform); bolt.position.z = 0.026 * k(x, [[0.0, 1], [0.80, 1], [0.86, 0]])
		else:
			var a := k(x, [[0, 0], [0.16, 1], [0.78, 1], [1, 0]]); r += Vector3(0.34, 0.34, -0.55) * a; p += Vector3(-0.03, 0.055, -0.05) * a; var m := k(x, [[0.20, 0], [0.36, 1], [0.46, 1], [0.62, 0]])
			mag.transform = Transform3D(Basis(Vector3.RIGHT, 0.5 * m), Vector3(-0.02, -0.30, 0.08) * m)
			# after the magazine clicks in, the palm hits the bolt catch on the left side
			var c := k(x, [[0.63, 0], [0.75, 1], [0.84, 1], [0.92, 0.4], [0.96, 0]]); var hit := k(x, [[0.77, 0], [0.805, 1], [0.86, 0]]); var tr := Basis(Quaternion.IDENTITY.slerp(SLAP, c)); var from: Vector3 = mag.transform * (grab * PALM.mag); var to := from.lerp(Vector3(-0.058 + 0.026 * hit, -0.006, 0.004), c); var b := tr * mag.transform.basis
			_left(k(x, [[0, 0], [0.18, 1], [0.86, 1], [0.99, 0]]), Vector3(-0.02, -0.035, 0), Transform3D(b, to - b * (grab * PALM.mag))); bolt.position.z += 0.045 * k(x, [[0.60, 1], [0.795, 1], [0.815, 0]]) * float(x > 0.05) if id != "uqob" else 0.0
	else:
		snd = 0; snd2 = -1
		if pist and int(pl.w().ammo) == 0: bolt.position.z = 0.026
	# pump and bolt action
	if pump < 1.0:
		pump += dt * (2.1 if id == "tufon" else 1.05)
		if id == "tufon":
			var c := k(pump, [[0.18, 0], [0.45, 1], [0.60, 1], [0.92, 0]]); mag.position.z = 0.062 * c; bolt.position.z = 0.055 * c; r.x += 0.05 * c
			if hl.visible: hl.position.z += 0.062 * c
			if pump > 0.40 and pump - dt * 2.1 <= 0.40: Sfx.play("pump", -7.0, randf_range(0.97, 1.03))
		else:
			# the right hand leaves the grip, turns the handle up, pulls and pushes it home
			var go := k(pump, [[0.08, 0], [0.26, 1], [0.84, 1], [1.0, 0]]); var turn := k(pump, [[0.24, 0], [0.34, 1], [0.76, 1], [0.84, 0]]); var c := k(pump, [[0.34, 0], [0.50, 1], [0.60, 1], [0.76, 0]]); bolt.transform = Transform3D(Basis(), Vector3(0, 0.029, 0)) * Transform3D(Basis(Vector3.BACK, 0.75 * turn), Vector3(0, -0.029, 0.075 * c)); r += Vector3(0.05, 0, 0.14) * k(pump, [[0.10, 0], [0.30, 1], [0.80, 1], [1, 0]]) * (1.0 - ea)
			hr.position = Vector3(0.052 + 0.012 * turn, 0.078 + 0.034 * turn, 0.026 + 0.075 * c) * go; hr.rotation = Vector3(0.10, 0, -0.35) * go
			if pump > 0.44 and pump - dt * 1.05 <= 0.44: Sfx.play("bolt", -7.0, 0.92)
	if knife:
		r += Vector3(0.92, 0.30, 0.24); if slash < 1.0: slash += dt * 2.7; var a := k(slash, [[0, 0], [0.16, -0.35], [0.42, 1], [0.60, 0.9], [1, 0]]); if slash_k == 0: p += Vector3(-0.20, 0.03, -0.15) * a; r += Vector3(0.1, 1.15, 0.55) * a
		if slash < 1.0 and slash_k == 1: var a := k(slash, [[0, 0], [0.18, -0.30], [0.40, 1], [0.55, 0.95], [1, 0]]); p += Vector3(-0.09, 0.06, -0.26) * a; r += Vector3(-0.55, 0.12, -0.2) * a
	# grenade, medicine, bomb are held up while the gun drops
	var q := false
	if nade_t < 1.0:
		nade_t += dt * 1.9; q = true; thr.visible = true; nade.visible = nade_t < 0.50; var n := nade_t
		thr.position = Vector3(k(n, [[0, 0.20], [0.20, 0.155], [0.36, 0.20], [0.50, 0.045], [0.74, -0.03], [1, 0.0]]), k(n, [[0, -0.46], [0.20, -0.115], [0.36, -0.045], [0.50, -0.030], [0.74, -0.27], [1, -0.52]]), k(n, [[0, -0.30], [0.20, -0.36], [0.36, -0.27], [0.50, -0.52], [0.74, -0.44], [1, -0.36]]))
		thr.rotation = Vector3(k(n, [[0, -0.2], [0.20, 0.10], [0.36, 0.55], [0.50, -0.45], [0.74, -1.1], [1, -1.2]]), k(n, [[0, 0], [0.36, -0.15], [0.50, 0.35], [1, 0.5]]), k(n, [[0, 0.1], [0.36, -0.12], [0.50, 0.18], [1, 0.3]]))
	else: thr.visible = false
	if pl.use_t > 0.0:
		q = true; medr.visible = true; var x := 1.0 - pl.use_t / 0.9; var jab := k(x, [[0.34, 0], [0.46, 1], [0.80, 1], [0.95, 0.3]])
		medr.position = Vector3(0.115, -0.48, -0.30).lerp(Vector3(0.080, -0.090, -0.37), k(x, [[0, 0], [0.22, 1], [0.84, 1], [1, 0]])) + Vector3(-0.055, -0.040, 0.012) * jab; medr.rotation = Vector3(1.05 + 0.18 * jab, 0.25, 0.12)
	else: medr.visible = false
	if bomb_on:
		q = true; plant.visible = true; plant.position = plant.position.lerp(Vector3(0.0, -0.215 + 0.0025 * sin(t * 2.1), -0.40), 1.0 - exp(-dt * 9.0)); plant.rotation = Vector3(0.72, 0.0, 0.015 * sin(t * 1.7)); var key := int(t * 3.4); var u := fposmod(t * 3.4, 1.0); var kp := func(i: int) -> Vector3: return Vector3(-0.034 + 0.0235 * float((i * 7 + i / 3) % 4), 0.080, 0.0425 - 0.0135 * float((i * 5 + i / 4) % 3))
		typ.position = (kp.call(key) as Vector3).lerp(kp.call(key + 1), smoothstep(0.35, 0.85, u)) + Vector3(0, 0.017 * sin(PI * clampf((u - 0.22) / 0.78, 0, 1)), 0)
	else: plant.visible = false; plant.position = Vector3(0, -0.60, -0.40)
	low = move_toward(low, 1.0 if q else 0.0, dt * (7.0 if q else 4.0))
	position = p; rotation = r; fix.transform = transform.affine_inverse()
	visible = not (id == "uqob" and ads > 0.85) and pl.alive
	var f := tan(deg_to_rad(pl.cam.fov) * 0.5) / tan(deg_to_rad(lerpf(56.0, 46.0 if not pist else 50.0, ea)) * 0.5)
	for m in ms: if is_instance_valid(m) and m.is_visible_in_tree(): (m.material_override as ShaderMaterial).set_shader_parameter("fov_scale", f); m.set_instance_shader_parameter("amb", pl.light.x); m.set_instance_shader_parameter("sunv", pl.light.y)
