class_name Arena
extends Node3D
# One match: rounds, bomb, hits, bots' plans, rewards.
signal finished
const PLANT_T := 3.0
const DEFUSE_T := 5.0
const ROUND_T := 110.0
const BOMB_T := 35.0
const SITE := {"A": Vector3(-25.5, 1.05, -21.3), "B": Vector3(18.6, 0.12, -14.6)}
const SITE_R := {"A": 3.4, "B": 2.8}
const SP_ATT := [Vector3(0, 0, 28), Vector3(-2.6, 0, 27), Vector3(2.6, 0, 27), Vector3(-1.4, 0, 30), Vector3(1.6, 0, 30), Vector3(0, 0, 25.4)]
const SP_DEF := [Vector3(0, 0, -23.6), Vector3(-2.4, 0, -22.6), Vector3(2.4, 0, -22.6), Vector3(-1.4, 0, -25.8), Vector3(1.4, 0, -25.8), Vector3(0, 0, -20.4)]
const SP_ANY := [Vector3(0, 0, 28), Vector3(-26, 0, 22), Vector3(22, 0, 26), Vector3(-27, 0, 12), Vector3(22, 0, 11), Vector3(-13, 0, -25), Vector3(0, 0, -24), Vector3(26.8, 0, -26), Vector3(-14, 0, -7.5), Vector3(13.4, 0, -20), Vector3(-6, 0, -6), Vector3(5, 0, 8), Vector3(-19, 0, 26), Vector3(12, 0, 24)]
const ROUTES := {"A0": [Vector3(-26.8, 0, 21.5), Vector3(-26.6, 0, 9.0), Vector3(-25.6, 0, -1.5), Vector3(-25.6, 0, -7.0)], "A1": [Vector3(0, 0, 19.5), Vector3(0.4, 0, 8.2), Vector3(-5.8, 0, 1.5), Vector3(-7.6, 0, -7.9), Vector3(-13.5, 0, -8.2)], "B0": [Vector3(22.0, 0, 21.0), Vector3(20.0, 0, 11.0), Vector3(19.2, 0, 1.0), Vector3(21.4, 0, -6.5)], "B1": [Vector3(0, 0, 19.5), Vector3(-0.4, 0, 8.2), Vector3(5.9, 0, 0.5), Vector3(7.6, 0, -7.9), Vector3(13.0, 0, -8.4)]}
const HOLDS := {
	"A": [{"p": Vector3(-28.4, 1.05, -23.6), "l": Vector3(-26.5, 1, -4), "c": true}, {"p": Vector3(-13.0, 0, -23.6), "l": Vector3(-12, 1, -8), "c": false}, {"p": Vector3(-16.6, 0, -15.0), "l": Vector3(-26, 1, -5), "c": true}, {"p": Vector3(-20.0, 0, -25.5), "l": Vector3(-20, 1, -8), "c": false}],
	"B": [{"p": Vector3(27.6, 0, -24.6), "l": Vector3(21.5, 1, -5), "c": false}, {"p": Vector3(13.4, 0, -22.4), "l": Vector3(12, 1, -8), "c": false}, {"p": Vector3(23.9, 0, -20.4), "l": Vector3(21.5, 1, -4), "c": true}, {"p": Vector3(27.8, 0, -9.0), "l": Vector3(20, 1, -5), "c": true}],
	"M": [{"p": Vector3(-5.7, 0, -11.6), "l": Vector3(0, 1, 10), "c": false}, {"p": Vector3(5.7, 0, -11.6), "l": Vector3(0, 1, 10), "c": false}, {"p": Vector3(-7.6, 0, 2.8), "l": Vector3(0, 1, 12), "c": true}]}
const PATROL := [Vector3(0, 0, 21), Vector3(-26.5, 0, 14), Vector3(-25.5, 0, 0), Vector3(-16, 0, -10), Vector3(-25, 1.05, -21), Vector3(-13, 0, -21), Vector3(0, 0, -17), Vector3(-6, 0, -8), Vector3(6, 0, 4), Vector3(0, 0, 8), Vector3(12.5, 0, 4.5), Vector3(-16, 0, 5.5), Vector3(20, 0, 10), Vector3(21, 0, -1), Vector3(14, 0, -8), Vector3(18.6, 0.12, -14.6), Vector3(27, 0, -18), Vector3(16, 0, -21), Vector3(-20, 0, 20), Vector3(22, 0, 22)]
var mode := "bomb"; var actors: Array[Actor] = []; var player: Player; var fx: FX; var hud: Hud; var touch: TouchPad; var nav: RID; var env: WorldEnv; var now := 0.0
var state := "warm"; var timer := 6.0; var round_n := 0; var score := [0, 0]; var att := 1; var first_blood := false; var over := false; var win_side := -1; var mvp: Actor; var alert := ""; var alert_t := 0.0
var bomb := "none"; var bomb_p := Vector3.ZERO; var bomb_t := 0.0; var bomb_n: Node3D; var bomb_site := ""; var beep := 0.0; var plan := "A"; var defuser: Actor; var led: OmniLight3D
var timers: Array[Dictionary] = []; var items: Array[Dictionary] = []; var respawns: Array[Dictionary] = []; var auto := false; var space: PhysicsDirectSpaceState3D
func _ready() -> void:
	mode = Game.tests.get("mode", Game.s.mode); env = WorldEnv.new(); add_child(env); quality(); var m: Node3D = (load("res://scenes/qala.scn") as PackedScene).instantiate(); add_child(m); apply_static(m)
	fx = FX.new(); add_child(fx); nav = get_world_3d().navigation_map; bomb_n = Models.item("bomb"); bomb_n.visible = false; add_child(bomb_n); led = OmniLight3D.new(); led.light_color = Color(1, 0.12, 0.05); led.omni_range = 2.6; led.position.y = 0.3; led.light_energy = 0; bomb_n.add_child(led)
	var layer := CanvasLayer.new(); add_child(layer); hud = Hud.new(); hud.ar = self; layer.add_child(hud); touch = TouchPad.new(); touch.ar = self; layer.add_child(touch); hud.touch = touch; touch.hud = hud
	player = Player.new(); player.nick = Game.p.name; player.team = 0; player.level = int(Game.p.lvl); player.ar = self; player.touch = touch; player.hud = hud; add_child(player); player.give(Game.tests.get("gun", Game.p.prim), Game.up(Game.p.prim)); player.give("palang", Game.up("palang")); player.give("kord", Game.up("kord")); actors.append(player); hud.pl = player
	var names := DB.NAMES.duplicate(); names.shuffle(); var sk := Game.bot_skill(); var guns := ["barq", "sher", "mor", "sher", "barq", "tufon", "mor", "uqob"]; var n := 12 if mode != "ffa" else 10
	for i in range(1, n):
		var b := Bot.new(); b.ar = self; b.team = (0 if i < 6 else 1) if mode != "ffa" else i; b.nick = Loc.nick(names[i]); b.skill = clampf(sk + randf_range(-0.16, 0.16), 0.04, 1.0); b.level = clampi(int(Game.p.lvl) + randi_range(-2, 4), 1, 40); b.skin = randi() % DB.SKINS.size() if randf() < 0.35 else 0; add_child(b); b.give(guns[randi() % (guns.size() if sk > 0.2 else 7)], 1 + int(b.skill * 5)); b.give("palang", 1); actors.append(b)
	att = 1 if randf() < 0.5 else 0
	if Game.tests.has("att"): att = int(Game.tests.att)
	auto = Game.tests.has("autoplay"); await get_tree().physics_frame; space = get_world_3d().direct_space_state; place_all(); Sfx.set_wind(true); Sfx.set_music(false)
	if auto: touch.robot = Robot.new(self)
func quality() -> void:
	var g := int(Game.s.gfx); env.sun.shadow_enabled = g >= 1 and not Game.compat; env.sun.directional_shadow_max_distance = [0.0, 22.0, 30.0, 42.0][g]; env.env.glow_enabled = g >= 2; env.env.fog_enabled = g >= 1; RenderingServer.directional_shadow_atlas_set_size([512, 1024, 2048, 4096][g], true)
	RenderingServer.directional_soft_shadow_filter_set_quality([RenderingServer.SHADOW_QUALITY_HARD, RenderingServer.SHADOW_QUALITY_SOFT_VERY_LOW, RenderingServer.SHADOW_QUALITY_SOFT_LOW, RenderingServer.SHADOW_QUALITY_SOFT_MEDIUM][g])
static func apply_static(m: Node) -> void:
	"""low quality swaps in the fully baked shader"""
	var lo := load("res://shaders/static_low.gdshader"); var hi := load("res://shaders/static.gdshader"); var low := int(Game.s.gfx) == 0 or Game.compat; var done := {}
	for c in m.find_children("*", "MeshInstance3D", true, false):
		var q := (c as MeshInstance3D).get_surface_override_material(0) as ShaderMaterial
		if q and not done.has(q) and (q.shader == lo or q.shader == hi): done[q] = true; q.shader = lo if low else hi
func enemies(a: Actor, b: Actor) -> bool: return a != b and (mode == "ffa" or a.team != b.team)
func is_attack(a: Actor) -> bool: return a.team == att if mode == "bomb" else a.team != 0
func alive(t: int) -> int:
	var n := 0
	for a in actors: if a.team == t and a.alive: n += 1
	return n
func later(t: float, f: Callable) -> void: timers.append({"t": t, "f": f})
func snd(n: String, p: Vector3, db: float, unit: float) -> void: Sfx.at(n, p, db, randf_range(0.92, 1.07), unit)
func ray(a: Vector3, b: Vector3) -> Dictionary: var q := PhysicsRayQueryParameters3D.create(a, b, 1); return space.intersect_ray(q)
func visible(a: Vector3, b: Vector3) -> bool: return ray(a, b).is_empty() and not fx.blocked(a, b)
func site_dist(a: Actor) -> float: var s: Vector3 = SITE[plan]; return Vector2(a.global_position.x - s.x, a.global_position.z - s.z).length()
func in_site(p: Vector3) -> String:
	for k in SITE: var s: Vector3 = SITE[k]; if Vector2(p.x - s.x, p.z - s.z).length() < SITE_R[k] and absf(p.y - s.y) < 0.8: return k
	return ""
# ---------------------------------------------------------------- flow
func place_all() -> void:
	fx.clear(); items.clear(); timers.clear(); respawns.clear(); bomb = "none"; bomb_n.visible = false; led.light_energy = 0; alert = ""; defuser = null; first_blood = false; mvp = null
	if mode == "bomb":
		var ia := 0; var id := 0; var car: Array[Actor] = []
		for a in actors:
			if a.team == att: a.reset(SP_ATT[ia % 6], 0.0); ia += 1; car.append(a)
			else: a.reset(SP_DEF[id % 6], PI); id += 1
		var c: Actor = player if att == 0 and randf() < 0.45 else car[randi() % car.size()]
		if Game.tests.has("carry") and att == 0: c = player
		c.has_bomb = true; bomb = "carried"; plan = "A" if randf() < 0.5 else "B"; var h := {"A": 0, "B": 0, "M": 0}; var order := ["A", "B", "M", "A", "B", "M"]; order.shuffle(); var j := 0
		for a in actors:
			if a is Bot:
				if a.team == att: a.role = "carry" if a.has_bomb else "entry"; a.route = ROUTES[plan + str(j % 2)].duplicate(); a.sol.carry_bomb(a.has_bomb)
				else: var k: String = order[j % 6]; a.role = "hold" + k; a.hold = HOLDS[k][h[k] % HOLDS[k].size()]; h[k] += 1; a.go(a.hold.p); a.sol.carry_bomb(false)
				j += 1
	else: for a in actors: _spawn(a)
	hud.refresh()
func _spawn(a: Actor) -> void:
	var best := Vector3.ZERO; var bs := -1e9
	for p in SP_ANY:
		var s := randf() * 9.0
		for o in actors:
			if o == a or not o.alive: continue
			var d := o.global_position.distance_to(p)
			if enemies(a, o):
				s -= maxf(0, 22.0 - d) * 2.2
				if d < 30.0 and ray(o.eye(), p + Vector3.UP * 1.2).is_empty(): s -= 30.0
			elif d < 1.5: s -= 40.0
			else: s += maxf(0, 18.0 - d) * 0.25
		if s > bs: bs = s; best = p
	a.reset(best, atan2(best.x, best.z)); a.spawn_t = 1.2
func start_round() -> void: round_n += 1; state = "live"; timer = ROUND_T if mode == "bomb" else 300.0; Sfx.play("start", -4.0); hud.banner(Loc.t("round") % round_n if mode == "bomb" else Loc.t("m_" + mode), Loc.t("obj_a" if player.team == att else "obj_d") if mode == "bomb" else "", 2.2, Color(0.2, 0.85, 0.85)); if mode == "bomb" and player.has_bomb: later(2.3, func() -> void: hud.banner(Loc.t("you_bomb"), "", 2.0, Color(1, 0.72, 0.25)))
func _physics_process(dt: float) -> void:
	if space == null or over: return
	now += dt; alert_t -= dt
	for i in range(timers.size() - 1, -1, -1): timers[i].t -= dt; if timers[i].t <= 0.0: var f: Callable = timers[i].f; timers.remove_at(i); f.call()
	timer -= dt
	match state:
		"warm": if timer <= 0.0: state = "freeze"; timer = 3.0
		"freeze": if timer <= 0.0: start_round()
		"live": _live(dt)
		"end": if timer <= 0.0: _next()
	if touch.robot: touch.robot.tick(dt)
	var frozen := state in ["warm", "freeze"]
	for a in actors: a.tick(dt, frozen)
	_items(dt)
func _live(dt: float) -> void:
	if mode != "bomb":
		for i in range(respawns.size() - 1, -1, -1): respawns[i].t -= dt; if respawns[i].t <= 0.0: var a: Actor = respawns[i].a; respawns.remove_at(i); _spawn(a); if a == player: hud.refresh()
		if timer <= 0.0: _finish()
		return
	if bomb == "planted":
		bomb_t -= dt; beep -= dt; led.light_energy = maxf(0.0, led.light_energy - dt * 9.0)
		if beep <= 0.0: beep = clampf(bomb_t / BOMB_T, 0.12, 1.0); Sfx.at("beep", bomb_p, -1.0, 1.0, 6.0); led.light_energy = 2.4
		if bomb_t <= 0.0: bomb = "gone"; bomb_n.visible = false; explode(bomb_p + Vector3.UP * 0.4, null, 13.0, 260.0); fx.explosion(bomb_p + Vector3.UP * 1.2, true); _round_over(att, "exploded"); return
		if alive(1 - att) == 0: _round_over(att, ""); return
	else:
		if bomb == "down": for a in actors: if a.alive and a.team == att and a.global_position.distance_to(bomb_p) < 1.25: take_bomb(a); break
		if alive(att) == 0: _round_over(1 - att, ""); return
		if alive(1 - att) == 0: _round_over(att, ""); return
		if timer <= 0.0: _round_over(1 - att, "")
func take_bomb(a: Actor) -> void:
	bomb = "carried"; a.has_bomb = true; bomb_n.visible = false
	if a == player: hud.banner(Loc.t("you_bomb"), "", 1.8, Color(1, 0.72, 0.25))
	if a is Bot: a.role = "carry"; a.route = []; a.has_goal = false; a.sol.carry_bomb(true)
func drop_bomb(a: Actor) -> void:
	a.has_bomb = false; bomb = "down"; var h := ray(a.global_position + Vector3.UP * 0.5, a.global_position + Vector3.DOWN * 3); bomb_p = h.position if h else a.global_position; bomb_n.global_position = bomb_p; bomb_n.rotation.y = randf() * TAU; bomb_n.visible = true; Models.light(Models.meshes(bomb_n), LightGrid.at(bomb_p))
	if a is Bot: a.sol.carry_bomb(false)
	if player.team == att: hud.banner(Loc.t("bomb_down"), "", 1.6, Color(1, 0.5, 0.25))
func can_use(a: Actor) -> String:
	if mode != "bomb" or not a.alive: return ""
	if a.has_bomb and state == "live" and in_site(a.global_position) != "": return "plant"
	if bomb == "planted" and a.team != att and state == "live" and a.global_position.distance_to(bomb_p) < 1.7: return "defuse"
	return ""
func use_done(a: Actor, k: String) -> void:
	a.points += 3; if a == player: Game.quest("bomb"); hud.medal("+ " + Loc.t("plant" if k == "plant" else "defuse"))
	if k == "plant":
		a.has_bomb = false; if a is Bot: a.sol.carry_bomb(false)
		bomb = "planted"; bomb_t = BOMB_T; bomb_site = in_site(a.global_position); if bomb_site == "": bomb_site = plan
		plan = bomb_site; var f := a.global_position + a.flat() * 0.45; var h := ray(f + Vector3.UP, f + Vector3.DOWN * 2); bomb_p = h.position if h else a.global_position; bomb_n.global_position = bomb_p; bomb_n.rotation.y = a.yaw; bomb_n.visible = true; Models.light(Models.meshes(bomb_n), LightGrid.at(bomb_p)); beep = 0.0; hud.banner(Loc.t("planted"), bomb_site, 2.4, Color(1, 0.35, 0.2)); Sfx.play("start", -6.0, 0.8)
		for b in actors: if b is Bot: b.route = []; b.has_goal = false; b.hold = {}
	else: bomb = "safe"; led.light_energy = 0; Sfx.play("defuse", -2.0); _round_over(1 - att, "defused")
func _round_over(side: int, why: String) -> void:
	if state != "live": return
	state = "end"; timer = 5.0; win_side = side; score[side] += 1; var best: Actor
	for a in actors: if a.team == side and (best == null or a.rkills > best.rkills): best = a
	if auto: print("ROUND %d side=%s why=%s t=%.0f bomb=%s left=%d:%d me=%d" % [round_n, "ATT" if side == att else "DEF", why if why != "" else ("time" if timer > 4.9 and alive(att) > 0 and alive(1 - att) > 0 else "kills"), now, bomb, alive(att), alive(1 - att), player.rkills])
	mvp = best; best.points += 2; var w := side == player.team; if best == player: Game.p.mvp = int(Game.p.mvp) + 1
	hud.banner(Loc.t("win_r" if w else "lose_r"), (Loc.t(why) + "   ·   " if why != "" else "") + Loc.t("mvp") % best.nick, 4.2, Color(0.25, 0.9, 0.75) if w else Color(1, 0.38, 0.28)); Sfx.play("win" if w else "lose", -4.0)
func _next() -> void:
	var need := int(Game.tests.get("rounds", "5"))
	if score[0] >= need or score[1] >= need: _finish(); return
	if round_n == need - 1: att = 1 - att; later(0.2, func() -> void: hud.banner(Loc.t("swap"), Loc.t("attack" if player.team == att else "defend"), 2.2, Color(1, 0.8, 0.35)))
	place_all(); state = "freeze"; timer = 4.0
func _finish() -> void:
	if over: return
	over = true; var list := actors.duplicate(); list.sort_custom(func(a: Actor, b: Actor) -> bool: return a.kills * 3 + a.assists + a.points > b.kills * 3 + b.assists + b.points); var res := 0
	if mode == "ffa": var pos := list.find(player); res = 1 if pos < 3 else -1; score = [player.kills, list[0].kills if list[0] != player else list[1].kills]
	else: res = signi(score[0] - score[1])
	var xp := (120 if res > 0 else (70 if res == 0 else 50)) + player.kills * 12 + player.hs * 5 + player.assists * 5 + player.points * 8; var tr := 20 if res > 0 else (4 if res == 0 else -8); var money := (260 if res > 0 else 120) + player.kills * 22 + player.hs * 8 + player.points * 15; var p: Dictionary = Game.p; var t0 := int(p.trophies)
	p.matches += 1; p.wins += 1 if res > 0 else 0; p.kills += player.kills; p.deaths += player.deaths; p.hs += player.hs; p.trophies = maxi(0, p.trophies + tr); p.money += money; p.time += now; if res > 0: Game.quest("win")
	Game.quest("play"); var ups := Game.add_xp(xp); var rows := []
	for a in list: rows.append({"n": a.nick, "k": a.kills, "a": a.assists, "d": a.deaths, "t": a.team, "me": a == player, "l": a.level, "s": "a" if is_attack(a) else "b", "g": a.inv[0].id})
	Game.last = {"res": res, "score": score.duplicate(), "xp": xp, "money": money, "tr": int(p.trophies) - t0, "rows": rows, "ups": ups, "mode": mode}; Game.save(); Sfx.set_wind(false); finished.emit()
# ---------------------------------------------------------------- hits
func _part(a: Actor, f: Vector3, d: Vector3, m: float) -> Dictionary:
	var hp := a.head_p(); var t := (hp - f).dot(d); var out := {"d": 1e9, "k": ""}
	if t > 0.0: var q := (f + d * t).distance_to(hp); if q < 0.150: out = {"d": t - sqrt(0.0225 - q * q), "k": "head"}
	var c := a.crouch; var b := a.global_position; var up := Vector3.UP
	for s in [[b + up * lerpf(0.98, 0.52, c), b + up * lerpf(1.42, 0.92, c) + a.flat() * 0.10 * c, 0.235, "body"], [b + up * 0.12, b + up * lerpf(0.86, 0.46, c), 0.190, "leg"]]:
		var r := Geometry3D.get_closest_points_between_segments(f, f + d * m, s[0], s[1]); var q := r[0].distance_to(r[1])
		if q < s[2]: var dd := f.distance_to(r[0]) - sqrt(s[2] * s[2] - q * q); if dd < out.d - (0.10 if out.k == "head" else 0.0): out = {"d": maxf(0.05, dd), "k": s[3]}
	return out
func hitscan(sh: Actor, from: Vector3, dir: Vector3, maxd: float) -> Dictionary:
	var h := ray(from, from + dir * maxd); var best := maxd; var out := {}
	if h: best = from.distance_to(h.position); out = {"pos": h.position, "normal": h.normal, "dist": best}
	for a in actors:
		if a == sh or not a.alive or not enemies(sh, a): continue
		var rel := a.global_position + Vector3.UP * 0.95 - from; var al := rel.dot(dir); if al < -1.0 or al > best + 1.2 or (rel - dir * al).length_squared() > 1.7: continue
		var r := _part(a, from, dir, best); if r.d < best: best = r.d; out = {"actor": a, "pos": from + dir * best, "normal": -dir, "dist": best, "part": r.k}
	return out
func shoot(sh: Actor, from: Vector3, dir: Vector3, id: String, muz: Vector3, sp := -1.0) -> void:
	var d: Dictionary = DB.WEAPONS[id]; if sp < 0.0: sp = deg_to_rad((sh as Player).spread_deg()) if sh is Player else 0.01
	var right := dir.cross(Vector3.UP).normalized(); var up := right.cross(dir); var acc := {}
	for i in int(d.pellets):
		var r := sqrt(randf()) * sp; var an := randf() * TAU; var v := (dir + right * cos(an) * r + up * sin(an) * r).normalized(); var h := hitscan(sh, from, v, 120.0); var end: Vector3 = h.get("pos", from + v * 120.0)
		if i < 3 and (sh != player or randf() < 0.75): fx.tracer(muz, end)
		if h.is_empty(): continue
		if not h.has("actor"):
			if i < 5: fx.impact(h.pos, h.normal)
			continue
		var a: Actor = h.actor; var k := 1.0 - 0.45 * clampf((h.dist - float(d.range)) / float(d.range), 0.0, 1.0); var head: bool = h.part == "head"; var dm := float(d.dmg) * DB.up_mul(int(sh.w().lvl)) * k * (float(d.head) if head else (0.72 if h.part == "leg" else 1.0))
		if sh is Bot: dm *= lerpf(0.42, 0.92, (sh as Bot).skill) if a == player else 0.85
		if i < 4: fx.blood(h.pos, v)
		var q: Array = acc.get(a, [0.0, false, h.pos]); acc[a] = [q[0] + dm, q[1] or head, h.pos]
	for a in acc: a.hurt(acc[a][0], sh, id, acc[a][1], acc[a][2])
	if sh != player: var c := Geometry3D.get_closest_point_to_segment(player.eye(), from, from + dir * 60.0); if player.alive and enemies(sh, player) and c.distance_to(player.eye()) < 1.6 and randf() < 0.5: Sfx.at("whiz", c, -4.0, randf_range(0.9, 1.2), 3.0)
	for b in actors: if b is Bot and b.alive and enemies(sh, b) and (not d.sup or b.global_position.distance_to(from) < 13.0): b.hear(from)
func gun_sound(a: Actor) -> void:
	var d := a.global_position.distance_to(player.cam.global_position); var sup: bool = a.wd().sup; Sfx.at(a.wd().snd, a.global_position + Vector3.UP * 1.4, -1.0 if not sup else -7.0, randf_range(0.94, 1.06), 8.0); if d > 26.0 and not sup: Sfx.at("shot_far", a.global_position, -4.0, randf_range(0.9, 1.1), 20.0)
	if a is Bot: fx.flash((a as Bot).sol.muzzle_p(), 0.5 if not sup else 0.22, false)
func stab(a: Actor) -> void:
	var hit := false
	for o in actors:
		if not o.alive or not enemies(a, o): continue
		var v := o.chest_p() - a.eye(); var d := v.length(); if d > 2.15 or a.fwd().angle_to(v) > 0.85 or not visible(a.eye(), o.chest_p()): continue
		var back := o.flat().dot(a.flat()) > 0.5; o.hurt((140.0 if back else 58.0) * DB.up_mul(int(a.w().lvl)), a, "kord", false, o.chest_p()); fx.blood(o.chest_p(), a.fwd()); hit = true; break
	if hit: Sfx.play("stab", -3.0)
	else: var h := ray(a.eye(), a.eye() + a.fwd() * 1.7); if h: fx.impact(h.position, h.normal)
func explode(p: Vector3, by: Actor, r: float, dm: float) -> void:
	for a in actors:
		if not a.alive or (by and a != by and not enemies(by, a)): continue
		var d := a.chest_p().distance_to(p); if d > r: continue
		if not ray(p + Vector3.UP * 0.15, a.chest_p()).is_empty() and not ray(p + Vector3.UP * 0.15, a.head_p()).is_empty(): continue
		a.hurt(dm * pow(1.0 - d / r, 0.8), by, "grenade" if by else "bomb", false, a.chest_p())
	var q := player.global_position.distance_to(p); player.shake = clampf(player.shake + 1.4 - q / 18.0, 0.0, 1.0)
func throw_item(a: Actor, kind: String, delay: float, at := Vector3.INF) -> void:
	later(delay, func() -> void:
		if not a.alive: return
		var o := a.eye() + a.fwd() * 0.45; var v := a.fwd() * 14.5 + Vector3.UP * 3.2 + a.hvel * 0.5
		if at != Vector3.INF: var d := at - o; var t := clampf(Vector2(d.x, d.z).length() / 12.0, 0.6, 1.6); v = Vector3(d.x / t, d.y / t + 7.0 * t, d.z / t)
		var n := Models.item(kind); add_child(n); n.global_position = o; items.append({"n": n, "v": v, "t": 1.7 if kind == "grenade" else 1.3, "k": kind, "a": a, "b": 0.0}))
func _items(dt: float) -> void:
	for i in range(items.size() - 1, -1, -1):
		var q := items[i]; var n: Node3D = q.n; q.t -= dt; q.b -= dt; var v: Vector3 = q.v; v.y -= 14.0 * dt; var a := n.global_position; var b := a + v * dt; var h := ray(a, b + v.normalized() * 0.05)
		if h: b = h.position + h.normal * 0.05; var im := absf(v.dot(h.normal)); v = v.bounce(h.normal) * (0.46 if im > 1.5 else 0.2); v = v.lerp(v.slide(h.normal), 0.25); if im > 1.6 and q.b <= 0.0: q.b = 0.12; Sfx.at("bounce%d" % mini(int(q.get("hits", 0)), 3), b, -5.0, randf_range(0.92, 1.08), 4.5); q.hits = int(q.get("hits", 0)) + 1
		q.v = v; n.global_position = b; n.rotate(Vector3(0.7, 0.2, 0.5).normalized(), minf(v.length(), 9.0) * dt * 1.6); Models.light(Models.meshes(n), LightGrid.at(b))
		if q.t <= 0.0:
			if q.k == "grenade": fx.explosion(b + Vector3.UP * 0.2); explode(b, q.a, 6.6, 150.0)
			else: fx.smoke(b)
			n.queue_free(); items.remove_at(i)
func on_death(v: Actor, k: Actor, id: String, head: bool) -> void:
	if v.has_bomb: drop_bomb(v)
	if k and k != v:
		k.kills += 1; k.rkills += 1; k.spree += 1; if head: k.hs += 1
		for a in v.hurt_by: if a != k and is_instance_valid(a) and float(v.hurt_by[a]) > 34.0: a.assists += 1; if a == player: hud.medal(Loc.t("assist"))
		if k == player:
			Game.quest("kill"); if head: Game.quest("head")
			if id == "kord": Game.quest("knife"); hud.medal(Loc.t("knife"))
			if not first_blood: hud.medal(Loc.t("first"))
			if head: hud.medal(Loc.t("head"))
			if k.spree >= 2: hud.medal(Loc.t("k%d" % mini(5, k.spree)))
			if mode == "bomb" and k.rkills == 6: hud.medal(Loc.t("ace"))
		first_blood = true
	hud.feed(k, v, id, head); var sd := in_site(v.global_position); if mode == "bomb" and v.team != att and alert_t <= 0.0: for s in SITE: if v.global_position.distance_to(SITE[s]) < 17.0: alert = s; alert_t = 14.0
	if mode != "bomb" and state == "live":
		respawns.append({"a": v, "t": 3.0 if v == player else randf_range(2.6, 4.2)})
		if mode == "tdm" and k and k != v and score.max() < int(Game.tests.get("frags", "40")): score[k.team] += 1; if score[k.team] >= int(Game.tests.get("frags", "40")): later(0.6, _finish)
		if mode == "ffa" and k and k.kills >= int(Game.tests.get("frags", "20")): later(0.6, _finish)
# ---------------------------------------------------------------- what bots want
func spotted(b: Bot, e: Actor) -> void:
	"""a defender calls out the attack, the others rotate"""
	if mode != "bomb" or b.team == att or bomb == "planted": return
	for s in SITE: if e.global_position.distance_to(SITE[s]) < 19.0 and (alert != s or alert_t <= 0.0): alert = s; alert_t = 14.0; return
func jit(p: Vector3, r := 0.9) -> Vector3: return NavigationServer3D.map_get_closest_point(nav, p + Vector3(randf_range(-r, r), 0, randf_range(-r, r)))
func bot_plan(b: Bot, dt: float) -> void:
	if state == "end": return
	if mode != "bomb":
		if not b.has_goal:
			b.wait_t -= dt
			if b.wait_t > 0.0: return
			b.wait_t = randf_range(0.0, 1.6); var e: Array[Actor] = []
			for a in actors: if a.alive and enemies(b, a): e.append(a)
			b.go(jit(e[randi() % e.size()].global_position, 5.0) if not e.is_empty() and randf() < 0.55 else jit(PATROL[randi() % PATROL.size()], 2.0))
		return
	if b.team == att: _plan_att(b, dt)
	else: _plan_def(b, dt)
func _plan_att(b: Bot, dt: float) -> void:
	if bomb == "planted":
		if bomb_t < 6.5:
			if not b.has_goal or b.goal.distance_to(bomb_p) < 13.0: var d := (b.global_position - bomb_p); d.y = 0; b.go(jit(b.global_position + d.normalized() * 14.0, 2.0))
		elif not b.has_goal and not b.hold.has("l"): var h: Array = HOLDS[bomb_site]; var q: Dictionary = h[b.get_index() % h.size()]; b.hold = {"p": q.p, "l": bomb_p + Vector3(randf_range(-6, 6), 1, randf_range(-8, 2)), "c": randf() < 0.5}; b.go(jit(q.p, 0.7))
		return
	if bomb == "down":
		var near: Bot; var nd := 1e9
		for a in actors: if a is Bot and a.alive and a.team == att: var d := a.global_position.distance_to(bomb_p); if d < nd: nd = d; near = a
		if near == b:
			if b.goal.distance_to(bomb_p) > 0.6 or not b.has_goal: b.go(bomb_p)
			return
	if b.wait_t > 0.0: b.wait_t -= dt; return
	if player.has_bomb and player.alive and player.global_position.z < 3.0: var s := "A" if player.global_position.x < 0.0 else "B"; if s != plan: plan = s; for a in actors: if a is Bot and a.team == att and a.route.is_empty(): a.has_goal = false
	if b.has_bomb and b.route.is_empty():
		if in_site(b.global_position) != "" and site_dist(b) < float(SITE_R[plan]) - 0.6:
			if b.foe == null or b.lost_t > 0.5:
				b.has_goal = false; b.use_h += dt
				if fmod(b.use_h, 0.4) < dt: Sfx.at("key", b.global_position, -6.0)
			else: b.use_h = 0.0
			if b.use_h >= PLANT_T: b.use_h = 0.0; use_done(b, "plant")
			return
		b.use_h = 0.0; if not b.has_goal: b.go(jit(SITE[plan], 0.9))
		return
	if not b.has_goal:
		if not b.route.is_empty(): b.go(jit(b.route.pop_front(), 1.1))
		elif site_dist(b) > 9.0: b.go(jit(SITE[plan], 3.0))
		else: b.wait_t = randf_range(1.0, 2.5); b.go(jit(SITE[plan] + Vector3(randf_range(-7, 7), 0, randf_range(-5, 7)), 0.6)); b.hold = {"l": Vector3(0, 1, -20), "c": randf() < 0.4}
func _plan_def(b: Bot, dt: float) -> void:
	if bomb == "planted":
		var d := b.global_position.distance_to(bomb_p); if defuser == null or not defuser.alive or (defuser == b and d > 24.0): defuser = b
		if defuser == b:
			if d < 1.45:
				if b.foe == null or b.lost_t > 0.4 or bomb_t < DEFUSE_T + 1.5:
					b.has_goal = false; b.use_h += dt
					if fmod(b.use_h, 0.4) < dt: Sfx.at("key", b.global_position, -6.0, 1.2)
				else: b.use_h = 0.0
				if b.use_h >= DEFUSE_T and state == "live": b.use_h = 0.0; use_done(b, "defuse")
			else: b.use_h = 0.0; if not b.has_goal or b.goal.distance_to(bomb_p) > 1.0: b.go(bomb_p)
			for a in actors: if a is Bot and a != b and a.alive and a.team == b.team and a.global_position.distance_to(bomb_p) < d - 4.0: defuser = a
		elif not b.has_goal: b.wait_t -= dt; if b.wait_t <= 0.0: b.wait_t = randf_range(0.8, 2.2); b.go(jit(bomb_p + Vector3(randf_range(-6, 6), 0, randf_range(-6, 6)), 0.6)); b.hold = {"l": bomb_p + Vector3(randf_range(-9, 9), 1, 6), "c": randf() < 0.4}
		return
	b.use_h = 0.0
	if alert_t > 0.0 and alert != "" and b.role != "hold" + alert and b.role.begins_with("hold"): b.role = "hold" + alert if randf() < 0.80 else "stay"; if b.role != "stay": var h: Array = HOLDS[alert]; b.hold = h[randi() % h.size()]; b.go(jit(b.hold.p, 1.2))
	if not b.has_goal:
		b.wait_t -= dt
		if b.wait_t <= 0.0:
			b.wait_t = randf_range(6.0, 14.0); var k := b.role.trim_prefix("hold"); if not HOLDS.has(k): k = ["A", "B", "M"][b.get_index() % 3]
			if randf() < 0.45: var h: Array = HOLDS[k]; b.hold = h[randi() % h.size()]
			if b.hold.has("p"): b.go(jit(b.hold.p, 0.6))
