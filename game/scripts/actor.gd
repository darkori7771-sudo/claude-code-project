class_name Actor
extends CharacterBody3D
# Shared body of the player and the bots: movement, weapons, health.
const G := 18.0
const STEP := 0.36
var ar: Arena
var team := 0; var nick := ""; var is_player := false; var level := 1
var hp := 100.0; var armor := 50.0; var alive := true; var spawn_t := 0.0
var yaw := 0.0; var pitch := 0.0; var crouch := 0.0; var want_crouch := false; var hvel := Vector3.ZERO; var air := 0.0
var inv: Array[Dictionary] = []; var cur := 0
var cd := 0.0; var rl := 0.0; var rl_max := 1.0; var bloom := 0.0; var draw_t := 0.0; var use_t := 0.0; var heal := 0.0
var nades := 1; var smokes := 1; var meds := 2; var has_bomb := false
var kills := 0; var deaths := 0; var assists := 0; var hs := 0; var points := 0; var rkills := 0; var spree := 0; var hurt_by := {}; var last_hurt := -99.0; var last_shot := -99.0
var shape: CollisionShape3D; var cap: CapsuleShape3D; var foot := 0.0; var light := Vector2(1, 1)
func _init() -> void:
	collision_layer = 2; collision_mask = 1; floor_max_angle = deg_to_rad(52.0); floor_snap_length = 0.35; safe_margin = 0.02
	cap = CapsuleShape3D.new(); cap.radius = 0.34; cap.height = 1.72; shape = CollisionShape3D.new(); shape.shape = cap; shape.position.y = 0.86; add_child(shape)
func give(id: String, lvl: int) -> void: var w: Dictionary = DB.WEAPONS[id]; inv.append({"id": id, "ammo": w.mag, "res": w.res, "lvl": lvl})
func w() -> Dictionary: return inv[cur]
func wd() -> Dictionary: return DB.WEAPONS[inv[cur].id]
func eye() -> Vector3: return global_position + Vector3.UP * lerpf(1.60, 1.08, crouch)
func fwd() -> Vector3: return Vector3(-sin(yaw) * cos(pitch), sin(pitch), -cos(yaw) * cos(pitch))
func flat() -> Vector3: return Vector3(-sin(yaw), 0, -cos(yaw))
func head_p() -> Vector3: return global_position + Vector3.UP * lerpf(1.68, 1.16, crouch) + flat() * lerpf(0.04, 0.20, crouch)
func chest_p() -> Vector3: return global_position + Vector3.UP * lerpf(1.24, 0.80, crouch)
func speed() -> float: return 5.1 * float(wd().move) * lerpf(1.0, 0.52, crouch) * (0.72 if use_t > 0.0 else 1.0)
func reset(p: Vector3, y: float, full := true) -> void:
	global_position = p + Vector3.UP * 0.05; yaw = y; pitch = 0; velocity = Vector3.ZERO; hvel = Vector3.ZERO; crouch = 0; want_crouch = false; alive = true; hp = 100; armor = 50.0 + minf(25.0, float(level) * 2.0); rl = 0; cd = 0; bloom = 0; use_t = 0; heal = 0; cur = 0; draw_t = 0.45; hurt_by.clear(); has_bomb = false; rkills = 0; spree = 0; nades = 1; smokes = 1; meds = 2; collision_layer = 2
	if full: for q in inv: q.ammo = DB.WEAPONS[q.id].mag; q.res = DB.WEAPONS[q.id].res
func walk(dt: float, wish: Vector3, jump: bool) -> void:
	crouch = move_toward(crouch, 1.0 if want_crouch else 0.0, dt * 6.0) if want_crouch or not _roof() else crouch
	var h := lerpf(1.72, 1.18, crouch); if absf(cap.height - h) > 0.01: cap.height = h; shape.position.y = h * 0.5
	var fl := is_on_floor(); hvel = hvel.lerp(wish * speed(), 1.0 - exp(-dt * (13.0 if fl else 2.6)))
	if fl:
		if air > 0.35: _land(air)
		air = 0.0; velocity.y = -0.5
		if jump: velocity.y = 5.7; air = 0.01; Sfx.at("jump", global_position, -12.0) if not is_player else Sfx.play("jump", -14.0)
	else: air += dt; velocity.y -= G * dt
	velocity.x = hvel.x; velocity.z = hvel.z; var before := global_position; move_and_slide()
	if fl and is_on_wall() and wish.length() > 0.2 and not jump: _step_up(dt)
	hvel = Vector3(velocity.x, 0, velocity.z) if is_on_wall() else hvel
	var d := Vector2(global_position.x - before.x, global_position.z - before.z).length(); if fl and d > 0.001: foot += d; if foot > lerpf(1.9, 1.35, crouch): foot = 0.0; _footstep()
	if global_position.y < -6.0: global_position = before + Vector3.UP * 3.0; velocity = Vector3.ZERO
func _roof() -> bool: return crouch > 0.02 and test_move(global_transform.translated(Vector3.UP * 0.05), Vector3.UP * 0.52)
func _step_up(_dt: float) -> void:
	var f := hvel.normalized() * 0.14; var up := Vector3.UP * STEP
	if test_move(global_transform, up): return
	var t := global_transform.translated(up); if test_move(t, f): return
	t = t.translated(f); var c := KinematicCollision3D.new()
	if test_move(t, -up, c): var ny := t.origin.y + c.get_travel().y; if ny > global_position.y + 0.02 and c.get_normal().y > 0.7: global_position = Vector3(t.origin.x, ny + 0.01, t.origin.z); velocity.x = hvel.x; velocity.z = hvel.z
func _land(_a: float) -> void: Sfx.at("land", global_position, -10.0) if not is_player else Sfx.play("land", -12.0)
func _footstep() -> void:
	if crouch > 0.5: return
	if is_player: Sfx.play("step%d" % (randi() % 4), -17.0, randf_range(0.92, 1.08))
	else: Sfx.at("step%d" % (randi() % 4), global_position, -5.0 if ar.enemies(self, ar.player) else -14.0, randf_range(0.9, 1.1), 3.2)
func tick_weapon(dt: float) -> void:
	cd = maxf(0.0, cd - dt); draw_t = maxf(0.0, draw_t - dt); bloom = maxf(0.0, bloom - dt * (2.2 + bloom * 3.0))
	if rl > 0.0: rl -= dt; if rl <= 0.0: var q := w(); var n := mini(int(wd().mag) - int(q.ammo), int(q.res)); q.ammo += n; q.res -= n; on_reloaded()
	if use_t > 0.0: use_t -= dt; if use_t <= 0.0: heal = 55.0
	if heal > 0.0: var k := minf(heal, dt * 60.0); heal -= k; hp = minf(100.0, hp + k)
func can_fire() -> bool: return alive and cd <= 0.0 and rl <= 0.0 and draw_t <= 0.0 and use_t <= 0.0 and (int(w().ammo) > 0 or wd().cls == "knife")
func reload() -> bool:
	if rl > 0.0 or wd().cls == "knife" or int(w().ammo) >= int(wd().mag) or int(w().res) <= 0 or use_t > 0.0: return false
	rl_max = float(wd().reload) * (1.0 - 0.012 * float(int(w().lvl) - 1)); rl = rl_max; return true
func select(i: int) -> void:
	if i == cur or i >= inv.size(): return
	cur = i; rl = 0.0; draw_t = 0.42; cd = 0.0; bloom = 0.0; on_select()
func use_med() -> bool:
	if meds <= 0 or hp >= 99.0 or use_t > 0.0 or heal > 0.0: return false
	meds -= 1; use_t = 0.9; rl = 0.0; return true
func on_reloaded() -> void: pass
func on_select() -> void: pass
func on_hit_done(_v: Actor, _d: float, _head: bool, _kill: bool, _p: Vector3) -> void: pass
func on_hurt(_from: Actor, _d: float) -> void: pass
func hurt(d: float, from: Actor, wid: String, head: bool, p: Vector3) -> void:
	if not alive or spawn_t > 0.0: return
	var soak := minf(armor, d * 0.45); armor -= soak; var real := d - soak; hp -= real; last_hurt = ar.now
	if from and from != self: hurt_by[from] = float(hurt_by.get(from, 0.0)) + real
	on_hurt(from, d); var dead := hp <= 0.0
	if from and from != self: from.on_hit_done(self, d, head, dead, p)
	if dead: hp = 0; die(from, wid, head)
func die(from: Actor, wid: String, head: bool) -> void:
	alive = false; deaths += 1; rl = 0; use_t = 0; heal = 0; collision_layer = 0; ar.on_death(self, from, wid, head)
