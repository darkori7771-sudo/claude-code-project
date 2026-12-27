class_name Player
extends Actor
const FOV := 66.0                                      # vertical; wide phone screens make it about 105 degrees across
var cam := Camera3D.new(); var vm := ViewModel.new(); var touch: TouchPad; var hud: Hud
var ads := false; var rec := Vector2.ZERO; var rec_t := Vector2.ZERO; var shake := 0.0; var auto_t := 0.0; var aim_at: Actor; var fov := FOV; var use_hold := 0.0; var using := ""; var dead_t := 0.0; var spec: Actor; var killer: Actor; var kick_fov := 0.0; var semi := false; var land_k := 0.0; var bot := false; var brain: Node
func _ready() -> void:
	is_player = true; add_child(cam); cam.near = 0.04; cam.far = 260.0; cam.fov = FOV; cam.cull_mask = 3; cam.current = true; cam.add_child(vm); vm.pl = self
func on_select() -> void: ads = false; vm.equip(w().id, Game.skin(w().id)); Sfx.play("draw" if w().id != "kord" else "knife_out", -10.0)
func reset(p: Vector3, y: float, full := true) -> void: super(p, y, full); ads = false; rec = Vector2.ZERO; rec_t = Vector2.ZERO; vm.equip(w().id, Game.skin(w().id)); killer = null; spec = null; use_hold = 0.0; using = ""; cam.rotation = Vector3.ZERO; cam.position = Vector3(0, 1.6, 0); hud.refresh()
func tick(dt: float, frozen: bool) -> void:
	light = light.lerp(LightGrid.at(global_position), 1.0 - exp(-dt * 6.0))
	if not alive: _dead(dt); return
	if spawn_t > 0.0: spawn_t -= dt
	_look(dt); var mv := touch.move_vec(); var wish := (flat() * mv.y + Vector3(cos(yaw), 0, -sin(yaw)) * mv.x).limit_length(1.0)
	if frozen or using != "": wish = Vector3.ZERO
	if ads: wish *= 0.62
	want_crouch = touch.crouch or using != ""; var j := touch.take("jump") and not frozen and using == ""; if j and touch.crouch: touch.crouch = false; j = false
	walk(dt, wish, j); tick_weapon(dt); _actions(dt, frozen); _fire(dt, frozen)
	land_k = lerpf(land_k, 0.0, 1.0 - exp(-dt * 9.0)); shake = maxf(0.0, shake - dt * 2.4); rec = rec.lerp(rec_t, 1.0 - exp(-dt * 26.0)); rec_t = rec_t.lerp(Vector2.ZERO, 1.0 - exp(-dt * (5.0 if cd > 0.0 else 9.0)))
	var sh := shake * shake * 0.05; cam.position = Vector3(0, eye().y - global_position.y - land_k * 0.12 + sin(foot * 3.3) * 0.012, 0); cam.rotation = Vector3(pitch + rec.y + randf_range(-sh, sh), yaw + rec.x + randf_range(-sh, sh), randf_range(-sh, sh) * 0.6)
	var zt := float(wd().zoom) if ads and vm.ads > 0.25 else FOV; fov = lerpf(fov, zt, 1.0 - exp(-dt * 14.0)); kick_fov = lerpf(kick_fov, 0.0, 1.0 - exp(-dt * 16.0)); cam.fov = fov + kick_fov; vm.tick(dt)
func _land(a: float) -> void: super(a); land_k = clampf(a, 0.3, 1.0)
func _look(dt: float) -> void:
	var d := touch.take_look(); var vh := get_viewport().get_visible_rect().size.y; var k := deg_to_rad(230.0) / vh * float(Game.s.sens_ads if ads else Game.s.sens) * 1.7 * (cam.fov / FOV if ads else 1.0); aim_at = null; var best := deg_to_rad(6.0); var f := fwd()
	for a in ar.actors:
		if a.alive and ar.enemies(self, a):
			var v := a.chest_p() - eye(); var an := f.angle_to(v); if an < best and v.length() < 55.0 and ar.visible(eye(), a.chest_p()): best = an; aim_at = a
	if aim_at and Game.s.assist:
		var fr := clampf(best / deg_to_rad(6.0), 0.0, 1.0); k *= lerpf(0.52, 1.0, fr)
		if (touch.fire or touch.move_vec().length() > 0.3 or auto_t > 0.0) and best < deg_to_rad(4.5):
			var v := aim_at.chest_p().lerp(aim_at.head_p(), 0.35) - eye(); var ty := atan2(-v.x, -v.z); var tp := asin(clampf(v.normalized().y, -1, 1)); var pull := dt * (2.6 if ads else 1.7) * (1.0 - fr * 0.6); yaw += wrapf(ty - yaw, -PI, PI) * pull; pitch += (tp - pitch) * pull * 0.8
	yaw -= d.x * k; pitch = clampf(pitch - d.y * k, -1.45, 1.45); yaw = wrapf(yaw, -PI, PI); vm.look(d)
func _actions(dt: float, frozen: bool) -> void:
	if touch.take("reload") and reload(): ads = false
	if touch.take("ads") and wd().cls != "knife" and rl <= 0.0: ads = not ads; Sfx.play("tick", -8.0)
	var sw := touch.take_slot(); if sw >= 0 and using == "": select(sw)
	if touch.take("med") and use_med(): Sfx.play("heal", -4.0); ads = false
	if not frozen and touch.take("nade") and nades > 0 and vm.nade_t >= 1.0: nades -= 1; ads = false; vm.throw_nade("grenade"); _throw_snd(); ar.throw_item(self, "grenade", 0.26)
	if not frozen and touch.take("smoke") and smokes > 0 and vm.nade_t >= 1.0: smokes -= 1; ads = false; vm.throw_nade("smoke"); _throw_snd(); ar.throw_item(self, "smoke", 0.26)
	var can := ar.can_use(self) if not frozen else ""
	if can != "" and touch.use and is_on_floor():
		if using != can: using = can; use_hold = 0.0; ads = false
		use_hold += dt; var need := ar.PLANT_T if can == "plant" else ar.DEFUSE_T; if fmod(use_hold, 0.34) < dt: Sfx.play("key", -8.0, randf_range(0.9, 1.15))
		if use_hold >= need: ar.use_done(self, can); using = ""; use_hold = 0.0; touch.use = false
	else: using = ""; use_hold = 0.0
	vm.bomb_on = using == "plant"
	if int(w().ammo) == 0 and wd().cls != "knife" and cd <= 0.0 and rl <= 0.0:
		if int(w().res) > 0: reload(); ads = false
func _fire(dt: float, frozen: bool) -> void:
	var c: String = wd().cls; var want := touch.fire; auto_t = maxf(0.0, auto_t - dt)
	if Game.s.autofire and not want and not frozen and can_fire():
		var h := ar.hitscan(self, eye(), aim_dir(), float(wd().range) * (1.7 if c != "shot" else 1.15) if c != "knife" else 1.9)
		if h.has("actor") and ar.enemies(self, h.actor) and (c != "snip" or vm.ads > 0.9) and not ar.fx.blocked(eye(), h.pos): auto_t = 0.12 if c != "knife" else 0.05; semi = false
		if auto_t > 0.0: want = true
	if not touch.fire and auto_t <= 0.0: semi = false
	if not want or frozen or using != "": return
	if int(w().ammo) == 0 and c != "knife":
		if cd <= 0.0 and rl <= 0.0 and int(w().res) == 0: cd = 0.3; Sfx.play("dry", -6.0)
		return
	if not can_fire() or vm.nade_t < 0.6: return
	if c in ["pist"] and semi and touch.fire and cd > -1.0 and not Game.s.autofire: return
	semi = true; cd = 60.0 / float(wd().rpm); last_shot = ar.now
	if c == "knife": vm.swing(); Sfx.play("swing%d" % vm.slash_k, -6.0, randf_range(0.95, 1.08)); ar.later(0.14, func() -> void: if alive: ar.stab(self)); return
	w().ammo -= 1; Game.p.shots = int(Game.p.shots) + 1; var r: Vector2 = wd().rec * (1.0 - 0.02 * float(int(w().lvl) - 1)) * (0.62 if crouch > 0.5 else 1.0) * (0.72 if ads else 1.0)
	ar.shoot(self, eye(), aim_dir(), w().id, vm.muzzle_w()); bloom = minf(bloom + float(wd().bloom), 2.4); rec_t += Vector2(deg_to_rad(randf_range(-r.y, r.y)), deg_to_rad(r.x)); yaw += deg_to_rad(randf_range(-r.y, r.y)) * 0.25; pitch = minf(1.45, pitch + deg_to_rad(r.x) * 0.16); vm.shoot(clampf(r.x, 0.5, 1.7)); shake = minf(1.0, shake + 0.12 * r.x); kick_fov = -0.7 * minf(1.6, r.x)
	Sfx.play(wd().snd, -5.0, randf_range(0.96, 1.04)); if vm.muz.z < -0.01: ar.fx.flash(vm.muzzle_w() + aim_dir() * 0.05, 0.16 if wd().sup else 0.34, not wd().sup)
	if c == "snip": ads = false
	if randf() < 0.4: ar.later(0.45, func() -> void: Sfx.play("shell%d" % (randi() % 3), -24.0, randf_range(0.9, 1.1)))
func aim_dir() -> Vector3: return -cam.global_transform.basis.z if alive else fwd()
func spread_deg() -> float:
	var d := wd(); var sp := Vector2(hvel.x, hvel.z).length() / 5.0; var s := float(d.spread) * (1.0 + 0.9 * clampf(sp, 0, 1)) * (0.70 if crouch > 0.5 else 1.0) * (1.0 if is_on_floor() else 2.2) * (1.0 - 0.02 * float(int(w().lvl) - 1)) + bloom
	return s * lerpf(1.0, 0.02 if d.cls == "snip" else (0.8 if d.cls == "shot" else 0.26), vm.ads)
func on_hit_done(v: Actor, d: float, head: bool, kill: bool, p: Vector3) -> void:
	Game.p.hits = int(Game.p.hits) + 1; hud.hit(v, d, head, kill, p); Sfx.play("head" if head else "hit", -5.0, randf_range(0.97, 1.05)); if kill: Sfx.play("kill", -3.0)
func on_hurt(from: Actor, d: float) -> void:
	shake = minf(1.0, shake + d * 0.012); Sfx.play("hit_body%d" % (randi() % 3), -4.0, randf_range(0.9, 1.1)); if using != "": use_hold = maxf(0.0, use_hold - 0.4)
	hud.hurt(from.global_position if from else global_position, d)
func _throw_snd() -> void:
	"""pin, swing of the arm, safety lever flying off"""
	Sfx.play("pin", -5.0); ar.later(0.20, func() -> void: Sfx.play("throw", -7.0, randf_range(0.95, 1.05))); ar.later(0.40, func() -> void: Sfx.play("lever", -15.0, randf_range(0.95, 1.1)))
func die(from: Actor, wid: String, head: bool) -> void: killer = from; dead_t = 0.0; ads = false; vm.visible = false; vm.bomb_on = false; ar.later(0.38, func() -> void: Sfx.play("fall%d" % (randi() % 4), -3.0)); super(from, wid, head)
func _dead(dt: float) -> void:
	dead_t += dt; touch.take_look(); cam.fov = lerpf(cam.fov, FOV, 1.0 - exp(-dt * 6.0)); vm.visible = false
	if dead_t < 1.6 or ar.mode != "bomb":
		cam.position = cam.position.lerp(Vector3(0, 0.38, 0), 1.0 - exp(-dt * 6.0)); cam.rotation.z = lerp_angle(cam.rotation.z, 0.7, 1.0 - exp(-dt * 5.0))
		if killer and killer != self and dead_t > 0.25: var v := (killer.chest_p() - cam.global_position); cam.rotation.y = lerp_angle(cam.rotation.y, atan2(-v.x, -v.z), 1.0 - exp(-dt * 5.0)); cam.rotation.x = lerp_angle(cam.rotation.x, asin(clampf(v.normalized().y, -1, 1)), 1.0 - exp(-dt * 5.0))
		return
	if touch.take("jump") or touch.take_tap() or spec == null or not spec.alive:
		var l: Array[Actor] = []; for a in ar.actors: if a.alive and a != self and a.team == team: l.append(a)
		if l.is_empty(): for a in ar.actors: if a.alive and a != self: l.append(a)
		if l.is_empty(): return
		spec = l[(l.find(spec) + 1) % l.size()]
	var e := spec.eye() + Vector3.UP * 0.25; var back := -spec.flat() * 2.6 + Vector3(cos(spec.yaw), 0, -sin(spec.yaw)) * 0.5; var h := ar.ray(e, e + back); var pos: Vector3 = h.position + (e - h.position).normalized() * 0.25 if h else e + back; cam.global_position = cam.global_position.lerp(pos, 1.0 - exp(-dt * 9.0)); cam.rotation = Vector3(lerp_angle(cam.rotation.x, spec.pitch - 0.10, 1.0 - exp(-dt * 8.0)), lerp_angle(cam.rotation.y, spec.yaw, 1.0 - exp(-dt * 8.0)), 0)
