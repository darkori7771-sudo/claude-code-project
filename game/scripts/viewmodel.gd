class_name ViewModel
extends Node3D
# First-person hands and weapon. All motion is procedural.
var pl: Player; var gun: Node3D; var id := ""; var hr: Node3D; var hl: Node3D; var arms: Node3D; var pivot := Node3D.new(); var fix := Node3D.new(); var mag: Node3D; var bolt: Node3D; var ms: Array[MeshInstance3D] = []; var lh := Vector3.ZERO; var magp := Vector3.ZERO; var aim_y := 0.05; var muz := Vector3(0, 0, -0.5)
var sway := Vector2.ZERO; var bob := 0.0; var bobk := 0.0; var kick := 0.0; var kickv := 0.0; var kr := Vector2.ZERO; var ads := 0.0; var t := 0.0; var pump := 9.0; var nade: Node3D; var nade_t := 9.0; var med: Node3D; var bomb: Node3D; var bomb_on := false; var low := 0.0; var slash := 9.0; var slash_k := 0; var snd := 0; var insp := 9.0
func _ready() -> void:
	add_child(pivot); add_child(fix); arms = Models.scene("vm_arms"); pivot.add_child(arms); hr = arms.find_child("hand_r", true, false); hl = arms.find_child("hand_l", true, false)
	for m in Models.meshes(arms): m.material_override = Models.mat("vm_arms", true); m.layers = 2; m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; m.extra_cull_margin = 4.0
	nade = Models.item("grenade", true); med = Models.item("medkit", true); bomb = Models.item("bomb", true); for n in [nade, med, bomb]: fix.add_child(n); n.visible = false; for m in Models.meshes(n): m.extra_cull_margin = 4.0
func equip(i: String, skin: int) -> void:
	if gun: gun.queue_free(); gun = null
	id = i; gun = Models.weapon(i, true, skin); pivot.add_child(gun); mag = gun.find_child("mag", true, false); bolt = gun.find_child("bolt", true, false)
	for m in Models.meshes(gun): m.extra_cull_margin = 4.0
	var g := func(n: String, d: Vector3) -> Vector3: var s := gun.find_child("s_" + n, true, false); return s.position if s else d
	lh = g.call("lhand", Vector3(0, -0.01, -0.2)); magp = g.call("mag", Vector3(0, -0.1, -0.04)); muz = g.call("muzzle", Vector3(0, 0, -0.5)); aim_y = g.call("aim", Vector3(0, 0.05, 0)).y; hl.visible = i not in ["palang", "kord"]; ms = Models.meshes(self); pump = 9.0; slash = 9.0; insp = 9.0
func muzzle_w() -> Vector3: return pivot.global_transform * (muz * Vector3(1, 1, 0.9))
func shoot(p: float) -> void: kickv += 7.5 * p; kr += Vector2(randf_range(-0.5, 0.5), randf_range(0.4, 1.0)) * 0.035 * p; if id in ["tufon", "uqob"]: pump = 0.0
func swing() -> void: slash = 0.0; slash_k = 1 - slash_k
func throw_nade(kind: String) -> void:
	nade.queue_free(); nade = Models.item(kind, true); fix.add_child(nade); for m in Models.meshes(nade): m.extra_cull_margin = 4.0
	nade_t = 0.0; ms = Models.meshes(self)
func look(d: Vector2) -> void: sway = (sway + d * 0.0011).limit_length(0.055)
static func k(x: float, a: Array) -> float:
	for i in a.size() - 1: if x <= a[i + 1][0]: var u := clampf((x - a[i][0]) / maxf(0.0001, a[i + 1][0] - a[i][0]), 0, 1); return lerpf(a[i][1], a[i + 1][1], u * u * (3.0 - 2.0 * u))
	return a[-1][1]
func tick(dt: float) -> void:
	t += dt; if gun == null: return
	var knife := id == "kord"; var pist := id == "palang"; var sp := Vector2(pl.hvel.x, pl.hvel.z).length(); var fl := pl.is_on_floor(); ads = move_toward(ads, 1.0 if pl.ads and not knife else 0.0, dt * (5.5 if id != "uqob" else 4.0)); var ea := ads * ads * (3.0 - 2.0 * ads)
	bobk = lerpf(bobk, clampf(sp / 5.0, 0, 1) if fl else 0.0, 1.0 - exp(-dt * 8.0)); bob += dt * lerpf(7.0, 11.2, clampf(sp / 5.0, 0, 1)); sway = sway.lerp(Vector2.ZERO, 1.0 - exp(-dt * 9.0)); kickv += (-kick * 260.0 - kickv * 24.0) * dt; kick += kickv * dt; kr = kr.lerp(Vector2.ZERO, 1.0 - exp(-dt * 11.0))
	var hip := Vector3(0.105, -0.142, -0.285); if pist: hip = Vector3(0.095, -0.120, -0.38)
	if knife: hip = Vector3(0.125, -0.105, -0.345)
	if id == "mor": hip = Vector3(0.10, -0.138, -0.26)
	var sight := Vector3(0, -aim_y, -0.165 if id not in ["barq", "mor"] else -0.118); if pist: sight = Vector3(0, -aim_y, -0.36)
	if id == "sher": sight = Vector3(0, -aim_y - 0.0035, -0.275)
	if id == "tufon": sight = Vector3(0, -aim_y - 0.0105, -0.235)
	if id == "uqob": sight = Vector3(0, -aim_y, -0.10)
	var bk := bobk * lerpf(1.0, 0.12, ea); var p := hip.lerp(sight, ea); var r := Vector3(0, 0, 0)
	p += Vector3(cos(bob) * 0.0105, -absf(sin(bob)) * 0.0125, 0) * bk + Vector3(sin(t * 1.1) * 0.0012, sin(t * 1.7) * 0.0016, 0) * (1.0 - ea * 0.8); r += Vector3(sin(bob * 2.0) * 0.010, cos(bob) * 0.014, cos(bob) * 0.022) * bk
	p += Vector3(-sway.x * 0.55, sway.y * 0.5, 0) * (1.0 - ea * 0.8); r += Vector3(sway.y * 1.1, -sway.x * 1.4, -sway.x * 1.9) * (1.0 - ea * 0.7)
	p.y += clampf(-pl.velocity.y * 0.006, -0.03, 0.03) * (0.0 if fl else 1.0) - 0.018 * pl.crouch * (1.0 - ea); r.z += 0.05 * pl.crouch * (1.0 - ea)
	p.z += kick * lerpf(0.085, 0.045, ea); r.x += kick * lerpf(0.10, 0.035, ea) + kr.y * lerpf(1.0, 0.25, ea); r.y += kr.x * lerpf(0.6, 0.2, ea)
	# draw / put away
	var dr := clampf(pl.draw_t / 0.42, 0, 1); var hide := maxf(dr * dr, low); p += Vector3(0.02, -0.26, 0.05) * hide; r.x -= 0.9 * hide; r.z += 0.35 * hide
	hl.position = lh; hl.rotation = Vector3.ZERO; hr.position = Vector3.ZERO; hr.rotation = Vector3.ZERO; if mag: mag.position = Vector3.ZERO; mag.rotation = Vector3.ZERO
	if bolt: bolt.position.z = clampf(kick, 0, 0.30) * (0.12 if not pist else 0.10) if id != "uqob" else 0.0
	# reload
	if pl.rl > 0.0:
		var x := 1.0 - pl.rl / pl.rl_max; var stage := 0 if x < 0.22 else (1 if x < 0.62 else (2 if x < 0.80 else 3))
		if stage != snd: snd = stage; if stage > 0: Sfx.play(["", "mag_out", "mag_in", "bolt"][stage], -7.0)
		if id == "tufon":
			var c := sin(x * PI * 7.0); r += Vector3(0.30, 0.32, 0.55) * k(x, [[0, 0], [0.14, 1], [0.86, 1], [1, 0]]); p += Vector3(-0.03, 0.055, -0.03) * k(x, [[0, 0], [0.14, 1], [0.86, 1], [1, 0]]); hl.position = lh.lerp(Vector3(-0.005, -0.105 + c * 0.028, 0.0), k(x, [[0, 0], [0.12, 1], [0.86, 1], [0.95, 0]]))
		elif pist:
			var a := k(x, [[0, 0], [0.18, 1], [0.78, 1], [1, 0]]); r += Vector3(0.34, 0.16, 0.42) * a; p += Vector3(-0.03, 0.035, 0.04) * a; hl.visible = true; var m := k(x, [[0.16, 0], [0.32, 1], [0.44, 1], [0.60, 0]]); if mag: mag.position = Vector3(0, -0.24, 0.07) * m
			hl.position = Vector3(-0.055, -0.13, 0.13) + Vector3(-0.05, -0.30, 0.10) * k(x, [[0, 1], [0.16, 0], [0.32, 1], [0.44, 1], [0.60, 0], [0.80, 0.0], [0.95, 1]]); hl.rotation = Vector3(0.6, -0.5, 0); bolt.position.z = 0.026 * k(x, [[0.0, 1], [0.80, 1], [0.86, 0]])
		else:
			var a := k(x, [[0, 0], [0.16, 1], [0.78, 1], [1, 0]]); r += Vector3(0.34, 0.34, -0.55) * a; p += Vector3(-0.03, 0.055, -0.05) * a; var m := k(x, [[0.20, 0], [0.36, 1], [0.46, 1], [0.62, 0]]); if mag: mag.position = Vector3(-0.02, -0.30, 0.08) * m; mag.rotation = Vector3(0.5, 0, 0) * m
			var hand := magp + Vector3(0.0, -0.035, 0.0); var h := k(x, [[0, 0], [0.18, 1], [0.66, 1], [0.76, 0]]); hl.position = lh.lerp(hand, h) + Vector3(-0.02, -0.30, 0.08) * m; hl.rotation = Vector3(0.35, -0.30, 0.45) * h
			var c := k(x, [[0.76, 0], [0.82, 1], [0.88, 1], [0.93, 0]]); hl.position += Vector3(-0.012, 0.055, 0.12) * c; if bolt: bolt.position.z += 0.045 * k(x, [[0.82, 0], [0.87, 1], [0.90, 0]])
	else:
		snd = 0; if pist: hl.visible = false; if int(pl.w().ammo) == 0: bolt.position.z = 0.026
	# pump and bolt action
	if pump < 1.0:
		pump += dt * (2.1 if id == "tufon" else 1.05)
		if id == "tufon":
			var c := k(pump, [[0.18, 0], [0.45, 1], [0.60, 1], [0.92, 0]])
			if mag: mag.position.z = 0.062 * c
			hl.position.z += 0.062 * c; r.x += 0.05 * c
			if pump > 0.40 and pump - dt * 2.1 <= 0.40: Sfx.play("bolt", -8.0, 0.86)
		elif bolt:
			var c := k(pump, [[0.30, 0], [0.50, 1], [0.62, 1], [0.84, 0]]); bolt.position.z = 0.075 * c; r += Vector3(0.05, 0, 0.16) * k(pump, [[0.20, 0], [0.34, 1], [0.80, 1], [1, 0]]) * (1.0 - ea)
			if pump > 0.44 and pump - dt * 1.05 <= 0.44: Sfx.play("bolt", -7.0, 0.92)
	if knife:
		r += Vector3(0.62, 0.38, 0.30); if slash < 1.0: slash += dt * 2.7; var a := k(slash, [[0, 0], [0.16, -0.35], [0.42, 1], [0.60, 0.9], [1, 0]]); if slash_k == 0: p += Vector3(-0.20, 0.03, -0.15) * a; r += Vector3(0.1, 1.15, 0.55) * a
		if slash < 1.0 and slash_k == 1: var a := k(slash, [[0, 0], [0.18, -0.30], [0.40, 1], [0.55, 0.95], [1, 0]]); p += Vector3(-0.09, 0.06, -0.26) * a; r += Vector3(-0.55, 0.12, -0.2) * a
	# grenade, medicine, bomb are held up while the gun drops
	var q := false
	if nade_t < 1.0:
		nade_t += dt * 1.9; q = true; nade.visible = nade_t < 0.52; var a := k(nade_t, [[0, 0], [0.22, 1], [0.38, 1.15], [0.55, 2.2], [1, 0]]); nade.position = Vector3(0.13, -0.32 + 0.24 * minf(a, 1.2), -0.36 - 0.16 * maxf(0, a - 1.15)); nade.rotation = Vector3(0.3, 0, 0.2)
	else: nade.visible = false
	if pl.use_t > 0.0: q = true; med.visible = true; var x := 1.0 - pl.use_t / 0.9; var a := k(x, [[0, 0], [0.25, 1], [0.9, 1], [1, 0]]); med.position = Vector3(-0.07 - 0.05 * k(x, [[0.35, 0], [0.55, 1]]), -0.34 + 0.21 * a, -0.34); med.rotation = Vector3(0.5, 0.4, -1.0 - 0.5 * k(x, [[0.35, 0], [0.55, 1]]))
	else: med.visible = false
	if bomb_on: q = true; bomb.visible = true; bomb.position = bomb.position.lerp(Vector3(0.0, -0.19 + 0.004 * sin(t * 19.0), -0.37), 1.0 - exp(-dt * 9.0)); bomb.rotation = Vector3(0.62, 0, 0.02 * sin(t * 13.0))
	else: bomb.visible = false; bomb.position = Vector3(0, -0.55, -0.37)
	low = move_toward(low, 1.0 if q else 0.0, dt * (7.0 if q else 4.0))
	position = p; rotation = r; fix.transform = transform.affine_inverse()
	visible = not (id == "uqob" and ads > 0.85) and pl.alive
	var f := tan(deg_to_rad(pl.cam.fov) * 0.5) / tan(deg_to_rad(lerpf(58.0, 46.0 if not pist else 50.0, ea)) * 0.5)
	for m in ms: if is_instance_valid(m): (m.material_override as ShaderMaterial).set_shader_parameter("fov_scale", f); m.set_instance_shader_parameter("amb", pl.light.x); m.set_instance_shader_parameter("sunv", pl.light.y)
