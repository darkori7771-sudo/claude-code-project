class_name Bot
extends Actor
# Computer soldier: looks, listens, aims with human-like delay and error, plays the objective.
var sol := Soldier.new(); var path := PackedVector3Array(); var pi := 0; var goal := Vector3.ZERO; var has_goal := false; var repath := 0.0; var route: Array = []; var hold := {}; var role := ""
var foe: Actor; var foe_t := 0.0; var lost_t := 0.0; var foe_last := Vector3.ZERO; var see_cd := 0.0; var err := Vector2.ZERO; var err_t := 0.0; var burst := 0; var rest := 0.0; var strafe := 0.0; var strafe_t := 0.0; var look := 0.0; var look_t := 0.0; var stuck := 0.0; var stuck_p := Vector3.ZERO; var use_h := 0.0; var react := 0.3; var skill := 0.5; var wait_t := 0.0; var heard := Vector3.INF; var heard_t := 0.0; var lit := 0.0; var skin := 0; var nade_cd := 0.0; var hop := false
func _ready() -> void: add_child(sol)
func side_model() -> String: return "a" if ar.is_attack(self) else "b"
func dress() -> void: sol.setup(side_model()); sol.gun_id = ""; sol.arm(w().id, skin)
func reset(p: Vector3, y: float, full := true) -> void:
	super(p, y, full); dress(); sol.rotation.y = y; foe = null; foe_t = 0; has_goal = false; path.clear(); route = []; hold = {}; role = ""; burst = 0; rest = 0; use_h = 0; stuck = 0; heard = Vector3.INF; wait_t = randf() * 0.8; react = lerpf(0.62, 0.24, skill) * randf_range(0.85, 1.2); nade_cd = randf_range(6, 20)
func on_select() -> void: sol.arm(w().id, skin)
func go(p: Vector3) -> void: goal = p; has_goal = true; repath = 0.0
func at_goal(r := 1.0) -> bool: return not has_goal or Vector2(goal.x - global_position.x, goal.z - global_position.z).length() < r
func _path() -> void: path = NavigationServer3D.map_get_path(ar.nav, global_position, goal, true); pi = 1 if path.size() > 1 else 0
func tick(dt: float, frozen: bool) -> void:
	if not alive: return
	if spawn_t > 0.0: spawn_t -= dt
	_see(dt); if not frozen: _think(dt)
	var wish := Vector3.ZERO if frozen else _steer(dt); var bk := -wish.dot(flat()); if bk > 0.3: wish *= lerpf(1.0, 0.72, bk)                # nobody runs backwards at full speed
	_aim(dt, wish); walk(dt, wish, hop); hop = false; tick_weapon(dt); if not frozen: _shoot(dt)
	sol.rotation.y = lerp_angle(sol.rotation.y, yaw, 1.0 - exp(-dt * 14.0)); sol.aim.pitch = lerpf(sol.aim.pitch, pitch, 1.0 - exp(-dt * 12.0))
	if use_h > 0.0: sol.go("plant")
	elif sol.move(hvel, crouch, is_on_floor() or air < 0.15, sol.rotation.y, dt, foe != null or rl > 0.0 or heard_t > 0.0 or ar.now - last_shot < 1.0 or ar.now - last_hurt < 1.4): boot()
	lit -= dt; if lit <= 0.0: lit = 0.12; light = light.lerp(LightGrid.at(global_position), 0.6); sol.light(light)
	var on := sol.vis.is_on_screen()                                         # hidden soldiers skip their animation
	if sol.tree.active != on: sol.tree.active = on
func _see(dt: float) -> void:
	see_cd -= dt; heard_t -= dt
	if see_cd <= 0.0:
		see_cd = randf_range(0.09, 0.16); var best: Actor; var bd := 1e9; var e := eye(); var f := fwd()
		for a in ar.actors:
			if not a.alive or a.spawn_t > 0.0 or not ar.enemies(self, a): continue
			var v := a.chest_p() - e; var d := v.length(); if d > 58.0: continue
			var cosv := f.dot(v / maxf(d, 0.01)); var fov := 0.34 if d > 7.0 else -0.2; if a == foe: fov = -0.6
			if cosv < fov: continue
			if not ar.visible(e, a.chest_p()) and not ar.visible(e, a.head_p()): continue
			var sc := d * (0.6 if a == foe else 1.0) * (0.75 if a.has_bomb else 1.0); if sc < bd: bd = sc; best = a
		if best:
			if best != foe: foe = best; foe_t = react * 0.35 if not has_goal and hold.has("l") else 0.0; ar.spotted(self, best); err = Vector2(randf_range(-1, 1), randf_range(-0.7, 0.7)) * lerpf(0.13, 0.045, skill); burst = 0; rest = 0.0
			lost_t = 0.0; foe_last = best.global_position
		elif foe: lost_t += 0.12; if lost_t > 1.3 or not foe.alive: foe = null
	if foe: foe_t += dt; if not foe.alive: foe = null
func hear(p: Vector3) -> void:
	if foe == null and global_position.distance_to(p) < 26.0: heard = p; heard_t = 2.2
func on_hurt(from: Actor, d: float) -> void:
	if from and from != self:
		sol.flinch((global_position - from.global_position).normalized(), d / 34.0)
		if from == ar.player: Sfx.at("hit_body%d" % (randi() % 3), chest_p(), -9.0, randf_range(0.9, 1.1), 6.0)
	if from and from != self and (foe == null or lost_t > 0.3): heard = from.global_position; heard_t = 2.5; if randf() < 0.55 + skill * 0.4: look = atan2(-(from.global_position.x - global_position.x), -(from.global_position.z - global_position.z)); look_t = 1.2
func _think(dt: float) -> void:
	if hp < 45.0 and foe == null and meds > 0 and use_t <= 0.0 and ar.now - last_hurt > 1.5: use_med()
	if foe == null and int(w().ammo) < int(wd().mag) * 0.45: do_reload()
	if int(w().ammo) == 0:
		if foe and foe_t > 0.0 and cur == 0 and inv.size() > 1 and global_position.distance_to(foe.global_position) < 14.0 and randf() < 0.02 + skill * 0.05: select(1)
		else: do_reload()
	if foe == null and cur != 0 and int(inv[0].ammo) + int(inv[0].res) > 0 and lost_t <= 0.0 and draw_t <= 0.0: select(0); if int(w().ammo) == 0: do_reload()
	ar.bot_plan(self, dt); nade_cd -= dt
	if foe and nade_cd <= 0.0 and nades > 0 and lost_t > 0.3: var d := global_position.distance_to(foe_last); if d > 8.0 and d < 22.0: nades -= 1; nade_cd = 99.0; ar.throw_item(self, "grenade", 0.1, foe_last)
func do_reload() -> void: if reload(): sol.reload_anim(rl_max); Sfx.at("mag_out", global_position + Vector3.UP, -10.0, 1.0, 3.0)
func _steer(dt: float) -> Vector3:
	if use_h > 0.0 or use_t > 0.0 and foe == null: return Vector3.ZERO
	var out := Vector3.ZERO; want_crouch = false
	if foe and lost_t < 0.5 and foe_t > react * 0.6:                        # fight: strafe, keep distance
		strafe_t -= dt; if strafe_t <= 0.0: strafe_t = randf_range(0.35, 1.1); var r := randf(); strafe = 0.0 if r < 0.30 - skill * 0.12 else (1.0 if r < 0.65 else -1.0); want_crouch = false
		var to := foe.global_position - global_position; to.y = 0; var d := to.length(); to = to.normalized(); var side := Vector3(-to.z, 0, to.x) * strafe; var pref := 9.0 if wd().cls in ["shot", "smg"] else 17.0
		if role == "carry" and ar.site_dist(self) < 6.0: pref = 6.0
		out = side * 0.85 + to * (0.55 if d > pref * 1.4 else (-0.45 if d < pref * 0.4 else 0.0)); want_crouch = strafe == 0.0 and d > 12.0 and skill > 0.25
		var pr := global_position + out * 0.9; var np := NavigationServer3D.map_get_closest_point(ar.nav, pr); if Vector2(np.x - pr.x, np.z - pr.z).length() > 0.35: strafe = -strafe; out = (np - global_position) * 0.4
	elif has_goal:
		repath -= dt; if repath <= 0.0: repath = randf_range(1.4, 2.4); _path()
		while pi < path.size() and Vector2(path[pi].x - global_position.x, path[pi].z - global_position.z).length() < 0.55: pi += 1
		if pi < path.size(): var v := path[pi] - global_position; v.y = 0; out = v.normalized()
		elif not at_goal(0.8): var v := goal - global_position; v.y = 0; out = v.normalized() * 0.8
		if at_goal(0.7): out = Vector3.ZERO; has_goal = false
		stuck += dt
		if stuck > 0.9:
			if out.length() > 0.5 and stuck_p.distance_to(global_position) < 0.35: strafe = 1.0 if randf() < 0.5 else -1.0; hvel += Vector3(-out.z, 0, out.x) * strafe * 4.0; repath = 0.0; hop = true
			stuck = 0.0; stuck_p = global_position
	elif hold.has("c") and hold.c: want_crouch = true
	for a in ar.actors:                                                      # do not stand inside a friend
		if a != self and a.alive: var v := global_position - a.global_position; v.y = 0; var d := v.length(); if d < 0.85 and d > 0.01: out += v / d * (0.85 - d) * 1.6
	return out.limit_length(1.0)
func _aim(dt: float, wish: Vector3) -> void:
	var ty := yaw; var tp := 0.0; var k := 6.0; look_t -= dt
	if foe and foe_t > react * 0.35:
		var aimp := foe.chest_p().lerp(foe.head_p(), 0.25 + 0.55 * skill) if lost_t < 0.3 else foe_last + Vector3.UP * 1.3; var v := aimp + foe.velocity * 0.03 - eye(); err_t -= dt; if err_t <= 0.0: err_t = randf_range(0.25, 0.6); err = Vector2(randf_range(-1, 1), randf_range(-0.8, 0.8)) * lerpf(0.060, 0.012, skill) * clampf(1.7 - foe_t * 0.7, 0.6, 1.7) * (1.0 + 0.5 * foe.hvel.length() / 5.0) * (0.72 if hvel.length() < 0.6 else 1.15)
		ty = atan2(-v.x, -v.z) + err.x; tp = asin(clampf(v.normalized().y, -1, 1)) + err.y; k = lerpf(6.5, 13.0, skill)
	elif look_t > 0.0: ty = look; k = 9.0
	elif heard_t > 0.0 and heard != Vector3.INF: ty = atan2(-(heard.x - global_position.x), -(heard.z - global_position.z)); k = 7.0
	elif wish.length() > 0.3: ty = atan2(-wish.x, -wish.z) + sin(ar.now * 0.9 + float(get_index())) * 0.25
	elif hold.has("l"): var v: Vector3 = hold.l - global_position; ty = atan2(-v.x, -v.z) + sin(ar.now * 0.6 + float(get_index()) * 2.0) * 0.35; k = 4.0
	yaw = lerp_angle(yaw, ty, 1.0 - exp(-dt * k)); pitch = lerpf(pitch, clampf(tp, -1.2, 1.2), 1.0 - exp(-dt * k))
func _shoot(dt: float) -> void:
	rest -= dt
	if foe == null or foe_t < react or lost_t > 0.35 or rest > 0.0 or use_h > 0.0 or not can_fire(): return
	var v := foe.chest_p() - eye(); var d := v.length(); var c: String = wd().cls; if c == "shot" and d > 20.0: return
	if fwd().angle_to(v) > lerpf(0.13, 0.08, skill) + 0.35 / maxf(d, 1.0): return
	cd = 60.0 / float(wd().rpm) * (1.0 if c in ["auto", "smg"] else lerpf(1.7, 1.15, skill)); w().ammo -= 1; last_shot = ar.now; var sp := deg_to_rad(float(wd().spread) if c == "shot" else lerpf(2.1, 0.75, skill) + bloom * 0.5); bloom = minf(2.2, bloom + float(wd().bloom)); sol.aim.recoil = 0.05
	ar.shoot(self, eye(), fwd(), w().id, sol.muzzle_p(), sp); ar.gun_sound(self); burst += 1; if burst >= randi_range(3, 5 + int(6.0 * skill)): burst = 0; rest = lerpf(0.55, 0.16, skill) * randf_range(0.6, 1.4)
func die(from: Actor, wid: String, head: bool) -> void:
	var v := hvel; var low := crouch > 0.5; super(from, wid, head); foe = null; use_h = 0.0; var shot := -flat()
	if from and from != self: shot = (global_position - from.global_position).normalized()
	sol.tree.active = true; sol.die(shot, v, head, low, ar)
func boot() -> void:
	"""footstep at the exact moment of the visible step"""
	foot = 0.0
	if crouch < 0.5: Sfx.step(global_position, -4.0 if ar.enemies(self, ar.player) else -13.0, false)
