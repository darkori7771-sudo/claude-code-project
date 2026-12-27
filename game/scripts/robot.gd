class_name Robot
extends RefCounted
# Plays instead of a person for automatic tests and demo videos: uses the same touch interface.
var ar: Arena; var mv := Vector2.ZERO; var path := PackedVector3Array(); var pi := 0; var goal := Vector3.INF; var re := 0.0; var t := 0.0; var foe: Actor; var ft := 0.0; var side := 1.0; var st := 0.0; var route: Array = []; var stuck := 0.0; var sp := Vector3.ZERO; var log_t := 0.0; var smooth := Vector2.ZERO; var last_round := -1
func _init(a: Arena) -> void: ar = a
func tick(dt: float) -> void:
	var p := ar.player; var tp := ar.touch; t += dt; mv = Vector2.ZERO; tp.fire = false; tp.use = false; if not p.alive: route = []; goal = Vector3.INF; return
	if ar.round_n != last_round: last_round = ar.round_n; route = []; goal = Vector3.INF
	var f := p.fwd(); foe = null; var bd := 1e9
	for a in ar.actors: if a.alive and a.spawn_t <= 0.0 and ar.enemies(p, a): var v := a.chest_p() - p.eye(); var d := v.length(); if d < 50.0 and f.dot(v / d) > (0.15 if d > 6 else -0.5) and (ar.visible(p.eye(), a.chest_p()) or ar.visible(p.eye(), a.head_p())) and d < bd: bd = d; foe = a
	var want := Vector3.ZERO; var k := deg_to_rad(230.0) / ar.get_viewport().get_visible_rect().size.y * float(Game.s.sens_ads if p.ads else Game.s.sens) * 1.7 * (p.cam.fov / Player.FOV if p.ads else 1.0); var ty := p.yaw; var tpi := 0.0; var sm := 5.0
	if foe:
		ft += dt; var aim := foe.chest_p().lerp(foe.head_p(), 0.62) + foe.velocity * 0.03 + Vector3(sin(t * 5.1), sin(t * 6.7), cos(t * 4.3)) * 0.045; var v := aim - p.eye(); ty = atan2(-v.x, -v.z); tpi = asin(clampf(v.normalized().y, -1, 1)); sm = 11.0; st -= dt; if st <= 0.0: st = randf_range(0.4, 1.0); side = -side
		want = Vector3(-v.z, 0, v.x).normalized() * side * 0.8; if bd > 16.0 and not p.ads and p.rl <= 0.0 and ft > 0.25 and p.wd().cls != "knife": tp.tapped["ads"] = true
		if p.fwd().angle_to(v) < 0.05 + 0.25 / maxf(bd, 1.0) and ft > 0.22: tp.fire = fmod(t, 0.95) < 0.72
	else:
		ft = 0.0; if p.ads: tp.tapped["ads"] = true
		if p.hp < 50.0: tp.tapped["med"] = true
		if int(p.w().ammo) < int(p.wd().mag) * 0.5: tp.tapped["reload"] = true
		want = _objective(dt); if want.length() > 0.2: ty = atan2(-want.x, -want.z) + sin(t * 1.1) * 0.10
	var dy := wrapf(ty - p.yaw, -PI, PI); var dp := tpi - p.pitch; var a := 1.0 - exp(-dt * sm); smooth = smooth.lerp(Vector2(-dy, -dp) * a / k, 0.55); tp.look += smooth.limit_length(260.0 * dt * 60.0 * 0.12)
	if want.length() > 0.05: var l := want.rotated(Vector3.UP, -p.yaw); mv = Vector2(l.x, -l.z).limit_length(1.0)
	stuck += dt
	if stuck > 1.0:
		if mv.length() > 0.5 and sp.distance_to(p.global_position) < 0.4: tp.tapped["jump"] = true; re = 0.0
		stuck = 0.0; sp = p.global_position
func _objective(dt: float) -> Vector3:
	var p := ar.player
	if ar.state != "live": return Vector3.ZERO
	if ar.mode == "bomb":
		if ar.can_use(p) != "": ar.touch.use = true; return Vector3.ZERO
		if ar.bomb == "planted":
			goal = ar.bomb_p if p.team != ar.att else goal
			if p.team == ar.att and (goal == Vector3.INF or p.global_position.distance_to(goal) < 1.2): return Vector3.ZERO
		elif p.team == ar.att:
			if route.is_empty() and goal == Vector3.INF: route = Arena.ROUTES[ar.plan + "1"].duplicate(); route.append(Arena.SITE[ar.plan])
			if goal == Vector3.INF or p.global_position.distance_to(goal) < 1.1: if not route.is_empty(): goal = route.pop_front(); re = 0.0
		elif goal == Vector3.INF or p.global_position.distance_to(goal) < 1.2: var h: Array = Arena.HOLDS[["A", "B", "M"][randi() % 3]]; goal = h[randi() % h.size()].p; re = 0.0
	elif goal == Vector3.INF or p.global_position.distance_to(goal) < 1.5: goal = Arena.PATROL[randi() % Arena.PATROL.size()]; re = 0.0
	re -= dt; if re <= 0.0 and goal != Vector3.INF: re = 1.2; path = NavigationServer3D.map_get_path(ar.nav, p.global_position, goal, true); pi = 1
	while pi < path.size() and Vector2(path[pi].x - p.global_position.x, path[pi].z - p.global_position.z).length() < 0.6: pi += 1
	if pi >= path.size(): return Vector3.ZERO
	var v := path[pi] - p.global_position; v.y = 0; return v.normalized()
