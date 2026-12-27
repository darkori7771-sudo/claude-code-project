class_name FX
extends Node3D
# Pooled effects: nothing is allocated during a fight.
var puffs: Array[MeshInstance3D] = []; var pd: Array[Dictionary] = []; var pi_ := 0
var streaks: Array[MeshInstance3D] = []; var sd: Array[float] = []; var si := 0
var holes: Array[MeshInstance3D] = []; var hi := 0
var lamp: OmniLight3D; var lamp_t := 0.0
var smokes: Array[Dictionary] = []        # {p, r, t}
func _quad(m: Material, n: int, arr: Array, sz := Vector2.ONE) -> void:
	var q := QuadMesh.new(); q.size = sz
	for i in n: var mi := MeshInstance3D.new(); mi.mesh = q; mi.material_override = m; mi.visible = false; mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; mi.ignore_occlusion_culling = true; mi.extra_cull_margin = 3.0; add_child(mi); arr.append(mi)
func _ready() -> void:
	var a := ShaderMaterial.new(); a.shader = load("res://shaders/puff.gdshader"); a.set_shader_parameter("noise", load("res://assets/tex/noise.jpg")); _quad(a, 110, puffs, Vector2(2, 2)); for i in puffs.size(): pd.append({"t": 9.0})
	var b := ShaderMaterial.new(); b.shader = load("res://shaders/streak.gdshader"); _quad(b, 26, streaks); for i in streaks.size(): sd.append(0.0)
	var c := ShaderMaterial.new(); c.shader = load("res://shaders/hole.gdshader"); _quad(c, 44, holes, Vector2(0.15, 0.15))
	lamp = OmniLight3D.new(); lamp.light_color = Color(1, 0.7, 0.4); lamp.omni_range = 7.0; lamp.light_energy = 0.0; lamp.visible = false; add_child(lamp)
func puff(p: Vector3, v: Vector3, col: Color, s0: float, s1: float, life: float, hot := 0.0, fade_in := 0.05, drag := 2.5) -> void:
	var i := pi_; pi_ = (pi_ + 1) % puffs.size(); var m := puffs[i]; m.global_position = p; m.visible = true
	pd[i] = {"t": 0.0, "l": life, "v": v, "s0": s0, "s1": s1, "c": col, "fi": fade_in, "d": drag}; m.set_instance_shader_parameter("seed", randf()); m.set_instance_shader_parameter("hot", hot); m.set_instance_shader_parameter("col", Color(col, 0)); m.set_instance_shader_parameter("size", s0)
func tracer(a: Vector3, b: Vector3) -> void:
	var d := b - a; var l := d.length(); if l < 3.0: return
	var i := si; si = (si + 1) % streaks.size(); var m := streaks[i]; var dir := d / l; var len_ := minf(l * 0.55, 9.0); var s := randf_range(0.15, 0.75) * maxf(0.0, l - len_)
	var cam := get_viewport().get_camera_3d(); var mid := a + dir * (s + len_ * 0.5); var side := dir.cross(cam.global_position - mid).normalized() if cam else Vector3.UP
	m.global_transform = Transform3D(Basis(side * 0.035, dir * len_, side.cross(dir)), mid); m.set_instance_shader_parameter("mode", 0.0); m.set_instance_shader_parameter("power", 0.75); m.visible = true; sd[i] = 0.045
func flash(p: Vector3, size := 0.5, light := true) -> void:
	var i := si; si = (si + 1) % streaks.size(); var m := streaks[i]; var cam := get_viewport().get_camera_3d(); if cam == null: return
	m.global_transform = Transform3D(cam.global_transform.basis.scaled(Vector3.ONE * size), p); m.set_instance_shader_parameter("mode", 1.0); m.set_instance_shader_parameter("power", 1.0); m.set_instance_shader_parameter("seed", randf() * 6.0); m.visible = true; sd[i] = 0.035
	if light and int(Game.s.gfx) >= 1: lamp.global_position = p; lamp.light_energy = 2.2; lamp.omni_range = 7.0; lamp.visible = true; lamp_t = 0.05
func hole(p: Vector3, n: Vector3) -> void:
	var m := holes[hi]; hi = (hi + 1) % holes.size(); var up := Vector3.UP if absf(n.y) < 0.9 else Vector3.RIGHT; m.global_transform = Transform3D(Basis.looking_at(-n, up), p + n * 0.012).scaled_local(Vector3.ONE * randf_range(0.7, 1.25)); m.set_instance_shader_parameter("seed", randf()); m.visible = true
func impact(p: Vector3, n: Vector3) -> void:
	hole(p, n); var lg := LightGrid.at(p); var k := clampf(lg.x * 0.55 + lg.y * 0.45, 0.25, 1.0); var c := Color(0.80 * k, 0.70 * k, 0.56 * k, 0.55)
	puff(p + n * 0.06, n * 1.5 + Vector3(randf() - 0.5, randf() * 0.5, randf() - 0.5) * 0.6, c, 0.05, 0.36, 0.55); puff(p + n * 0.04, n * 3.0 + Vector3(randf() - 0.5, 0.4, randf() - 0.5), Color(c, 0.7), 0.025, 0.11, 0.30)
	if randf() < 0.5: Sfx.at("hit_wall%d" % (randi() % 3), p, -7.0, randf_range(0.9, 1.15), 4.0)
func blood(p: Vector3, d: Vector3) -> void:
	for i in 3: puff(p, d * randf_range(0.6, 2.0) + Vector3(randf() - 0.5, randf() * 0.6, randf() - 0.5) * 1.4, Color(0.42, 0.02, 0.02, 0.75), 0.04, randf_range(0.12, 0.24), 0.32)
func explosion(p: Vector3) -> void:
	for i in 9: var v := Vector3(randf() - 0.5, randf() * 0.9, randf() - 0.5).normalized(); puff(p + v * 0.5, v * randf_range(3, 8), Color(0.20, 0.18, 0.16, 0.9), 0.7, randf_range(1.5, 2.4), randf_range(0.6, 1.1), 1.0, 0.01, 4.0)
	for i in 8: var v := Vector3(randf() - 0.5, 0.35 + randf() * 0.6, randf() - 0.5).normalized(); puff(p + v * 0.7, v * randf_range(1.5, 4.0), Color(0.34, 0.31, 0.28, 0.62), 0.9, randf_range(2.2, 3.4), randf_range(1.4, 2.6), 0.0, 0.12, 2.0)
	for i in 10: var v := Vector3(randf() - 0.5, 0.1 + randf(), randf() - 0.5).normalized(); puff(p, v * randf_range(8, 16), Color(0.5, 0.42, 0.32, 0.9), 0.06, 0.10, 0.6, 0.6, 0.01, 1.5)
	lamp.global_position = p + Vector3.UP; lamp.light_energy = 14.0; lamp.omni_range = 16.0; lamp.visible = true; lamp_t = 0.18; Sfx.at("boom", p, 6.0, randf_range(0.94, 1.06), 16.0)
func smoke(p: Vector3) -> void:
	smokes.append({"p": p + Vector3.UP * 1.1, "r": 0.4, "t": 0.0, "n": 0.0}); Sfx.at("smoke", p, -2.0)
func blocked(a: Vector3, b: Vector3) -> bool:
	for s in smokes: if s.r > 1.6 and Geometry3D.get_closest_point_to_segment(s.p, a, b).distance_to(s.p) < s.r * 0.82: return true
	return false
func clear() -> void:
	smokes.clear()
	for i in puffs.size(): puffs[i].visible = false; pd[i].t = 99.0
	for h in holes: h.visible = false
func _process(dt: float) -> void:
	for i in puffs.size():
		var m := puffs[i]; if not m.visible: continue
		var d := pd[i]; d.t += dt; var k: float = d.t / d.l
		if k >= 1.0: m.visible = false; continue
		d.v *= maxf(0.0, 1.0 - d.d * dt); m.global_position += d.v * dt; var e := 1.0 - pow(1.0 - k, 2.4); m.set_instance_shader_parameter("life", k); m.set_instance_shader_parameter("size", lerpf(d.s0, d.s1, e)); var c: Color = d.c; c.a *= clampf(d.t / maxf(0.001, d.fi), 0, 1) * (1.0 - k * k); m.set_instance_shader_parameter("col", c)
	for i in streaks.size():
		if sd[i] > 0.0: sd[i] -= dt; if sd[i] <= 0.0: streaks[i].visible = false
	if lamp_t > 0.0: lamp_t -= dt; lamp.light_energy *= maxf(0.0, 1.0 - dt * 9.0); if lamp_t <= 0.0: lamp.visible = false
	for j in range(smokes.size() - 1, -1, -1):
		var s := smokes[j]; s.t += dt; s.r = minf(3.1, s.r + dt * 3.2) if s.t < 11.0 else maxf(0.0, s.r - dt * 1.6); s.n -= dt
		if s.t < 11.0 and s.n <= 0.0: s.n = 0.14; var a := randf() * TAU; var q: float = sqrt(randf()) * s.r * 0.72; var lg := LightGrid.at(s.p); var g := clampf(lg.x * 0.5 + lg.y * 0.42, 0.3, 0.92); puff(s.p + Vector3(cos(a) * q, randf_range(-0.8, 0.9), sin(a) * q), Vector3(cos(a), 0.12, sin(a)) * 0.25, Color(g, g * 0.985, g * 0.96, 0.80), 0.8, randf_range(1.5, 2.1), 3.6, 0.0, 0.5, 0.6)
		if s.t > 12.6: smokes.remove_at(j)
