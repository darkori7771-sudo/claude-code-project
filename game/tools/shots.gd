extends Node
# test helper, loaded only with command line arguments (never by players)
# --shots=5,12.5  match times      --shotui=home,armory,...  menu pages      --out=folder
var times: Array = []; var ui: Array = []; var out := "user://"; var main: Node
func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS; main = get_parent(); out = Game.tests.get("out", OS.get_user_data_dir()) + "/"
	if Game.tests.has("shots"): for s in Game.tests.shots.split(","): times.append(float(s))
	if Game.tests.has("touchtest"): _touch_test(); return
	if Game.tests.has("film"): _film(); return
	if Game.tests.has("poses"): _poses(); return
	if Game.tests.has("shotui"): ui = Array(Game.tests.shotui.split(",")); _ui()
	elif not times.is_empty(): _match()
func _save(n: String) -> void: await RenderingServer.frame_post_draw; get_viewport().get_texture().get_image().save_png(out + n + ".png"); print("shot ", n)
func _match() -> void:
	var v := get_viewport()
	while main.arena == null or main.arena.space == null: await get_tree().process_frame
	v.disable_3d = true
	for t in times:
		while main.arena and main.arena.now < t - 0.35 and not main.arena.over: await get_tree().process_frame
		v.disable_3d = false
		while main.arena and main.arena.now < t and not main.arena.over: await get_tree().process_frame
		await _save(Game.tests.get("pre", "m") + "_%05.1f" % t); v.disable_3d = true
	if Game.tests.has("pausemenu"):
		main.arena.hud.open_menu(true); v.disable_3d = false
		for i in 4: await get_tree().process_frame
		await _save("m_pause"); main._resume()
	if Game.tests.has("result"):
		main.arena._finish(); v.disable_3d = false
		for i in 40: await get_tree().process_frame
		await _save(Game.tests.get("pre", "m") + "_result")
	get_tree().quit()
func _ui() -> void:
	while main.menu == null: await get_tree().process_frame
	if Game.tests.has("rich"): Game.p.money = 48250; Game.p.lvl = 7; Game.p.xp = 640; Game.p.trophies = 720; Game.p.own = ["barq", "sher", "mor", "tufon", "palang", "kord"]; Game.p.up = {"barq": 4, "sher": 2}; Game.p.kills = 312; Game.p.deaths = 121; Game.p.hs = 140; Game.p.matches = 38; Game.p.wins = 27; Game.p.shots = 4100; Game.p.hits = 1650; Game.p.mvp = 44; Game.p.time = 14200.0; Game.p.skin = {"sher": 0}
	for p in ui:
		var q: PackedStringArray = p.split(":")
		if q[0] == "daily": main.menu.open("home"); main.menu._daily()
		elif q[0] == "name": main.menu.open("home"); main.menu._name()
		else:
			main.menu._close()
			if q.size() > 1: main.menu.wid = q[1]
			main.menu.open(q[0])
		for i in 3: await get_tree().process_frame
		main.menu.pages_t = 1.0; main.menu.queue_redraw(); await get_tree().process_frame
		await _save("ui_" + p.replace(":", "_"))
	get_tree().quit()
func _poses() -> void:
	"""--poses=barq:hip,barq:ads,barq:r30,... first-person states from a fixed place"""
	var v := get_viewport()
	while main.arena == null or main.arena.space == null: await get_tree().process_frame
	v.disable_3d = true; var ar: Arena = main.arena
	for i in 30: await get_tree().process_frame
	ar.set_physics_process(false); var p := ar.player; p.global_position = Vector3(0.6, 0.05, 9.6); p.yaw = 0.0; p.pitch = 0.0; p.light = LightGrid.at(p.global_position); ar.state = "live"
	for a in ar.actors: if a is Bot: a.global_position = Vector3(-2.0 + a.get_index() % 6 * 1.6, 0.05, -4.0 - a.get_index() % 3 * 2.0); a.yaw = PI; a.sol.rotation.y = PI; a.sol.go("idle")
	for q in Game.tests.poses.split(","):
		var k: PackedStringArray = q.split(":"); if p.w().id != k[0]:
			p.inv[0] = {"id": k[0], "ammo": 20, "res": 60, "lvl": 1}; p.cur = 0; p.vm.equip(k[0], int(Game.tests.get("skin", "0")))
		p.ads = k[1] == "ads"; p.vm.ads = 1.0 if p.ads else 0.0; p.draw_t = 0.0; p.rl = 0.0; p.use_t = 0.0; p.vm.bomb_on = k[1] == "bomb"; p.vm.low = 1.0 if k[1] in ["bomb", "nade", "med"] else 0.0; p.fov = float(p.wd().zoom) if p.ads else 72.0; p.vm.slash = 9.0; p.vm.nade_t = 9.0; p.vm.pump = 9.0; p.vm.kick = 0.0; p.vm.kickv = 0.0
		if k[1].begins_with("r") and k[1].substr(1).is_valid_int(): p.rl_max = 1.0; p.rl = 1.0 - float(k[1].substr(1)) / 100.0
		if k[1] == "stab": p.vm.slash = 0.36; p.vm.slash_k = 1
		if k[1] == "cut": p.vm.slash = 0.36; p.vm.slash_k = 0
		if k[1] == "nade": p.vm.nade_t = 0.34
		if k[1].length() > 1 and k[1].substr(1).is_valid_int():                    # p40: pump or bolt at 40 percent, n35: throw at 35 percent
			if k[1][0] == "p": p.vm.pump = float(k[1].substr(1)) / 100.0
			if k[1][0] == "n": p.vm.nade_t = float(k[1].substr(1)) / 100.0; p.vm.low = 1.0
		if k[1] == "med": p.use_t = 0.45
		if k[1] == "bomb": p.vm.plant.position = Vector3(0, -0.215, -0.40)
		p.cam.position = Vector3(0, 1.6, 0); p.cam.rotation = Vector3.ZERO; p.cam.fov = p.fov
		for i in 2: p.vm.tick(0.001); await get_tree().process_frame
		if k[1] == "fire": p.vm.kick = 0.16; p.vm.tick(0.001); ar.fx.flash(p.vm.muzzle_w() - p.cam.global_basis.z * 0.05, 0.3, true); ar.fx.tracer(p.vm.muzzle_w(), Vector3(0.6, 1.3, -16)); ar.fx.impact(Vector3(-1.2, 1.4, -11.3), Vector3(0, 0, 1)); ar.fx.blood(Vector3(1.2, 1.3, -4.0), Vector3(0, 0, -1)); p.on_hit_done(ar.actors[8], 68, true, false, Vector3(1.2, 1.5, -4.0))
		if k[1] == "boom":
			ar.fx.explosion(Vector3(-1.0, 0.3, -1.5))
			for i in int(Game.tests.get("wait", "3")): await get_tree().process_frame
		if k[1] == "smoke":
			ar.fx.smoke(Vector3(-2.2, 0.0, 0.5))
			for i in 75: await get_tree().process_frame
		if k[1] == "back":                                                    # who carries the bomb, seen from behind and from the side
			for i in ar.actors.size():
				var a := ar.actors[i]
				if a is Bot: a.global_position = Vector3(-2.4 + (i % 4) * 1.5, 0.05, 6.6 - float(i / 4) * 2.0); a.yaw = [0.3, 1.2, -0.5, 2.4][i % 4]; a.sol.rotation.y = a.yaw; a.sol.tree.active = true; a.light = LightGrid.at(a.global_position); a.sol.light(a.light); a.sol.go("idle"); a.sol.carry_bomb(true)
			for i in 6: await get_tree().process_frame
		if k[1] == "face":
			for i in ar.actors.size():
				var a := ar.actors[i]
				if a is Bot: a.global_position = Vector3(-2.6 + (i % 6) * 1.15, 0.05, 6.2 - (i % 2) * 1.4 - float(i / 6) * 2.4); a.yaw = PI + 0.25 * (i % 3 - 1); a.sol.rotation.y = a.yaw; a.light = LightGrid.at(a.global_position); a.sol.light(a.light); a.sol.go(["idle", "crouch", "run_f"][i % 3])
			for i in 6: await get_tree().process_frame
		if k[1] in ["fall", "run"]: await _stage(k[1], p, ar, v); continue
		v.disable_3d = false; await get_tree().process_frame; await get_tree().process_frame; await _save("p_" + q.replace(":", "_")); v.disable_3d = true
	get_tree().quit()
func _stage(what: String, p: Player, ar: Arena, v: Viewport) -> void:
	"""soldiers in a row falling or running, several moments; use with --fixed-fps 30"""
	p.vm.visible = false; ar.hud.visible = false; p.touch.visible = false; p.cam.global_position = Vector3(0.0, 1.9, 7.4); p.cam.rotation = Vector3(-0.17, 0, 0); p.cam.fov = 58.0; var L: Array[Bot] = []
	for a in ar.actors: if a is Bot and L.size() < 7: L.append(a)
	for a in ar.actors: if a is Bot and a not in L: a.global_position = Vector3(0, -40, 0)
	var dirs := [Vector3(0, 0, 1), Vector3(0, 0, -1), Vector3(1, 0, 0), Vector3(-1, 0, 0), Vector3(0, 0, 1), Vector3(0, 0, 1), Vector3(0, 0, 1)]
	for i in L.size(): var a := L[i]; a.global_position = Vector3(-4.2 + i * 1.4, 0.05, 1.2 if what == "fall" else 2.6 - i * 0.7); a.yaw = PI if what == "fall" else (-PI / 2 if i < 4 else PI); a.sol.rotation.y = a.yaw; a.sol.tree.active = true; a.sol.go("idle" if what == "fall" else "run_f"); a.light = LightGrid.at(a.global_position); a.sol.light(a.light)
	for i in 12: await get_tree().process_frame
	if what == "fall": for i in L.size(): var a := L[i]; a.sol.die(a.sol.global_transform.basis * dirs[i], a.sol.global_transform.basis * Vector3(0, 0, -4.5) if i == 5 else Vector3.ZERO, i == 4, false, ar)
	var n := 0
	for m in ([5, 12, 20, 30, 50] if what == "fall" else [14, 18, 22, 26]):
		while n < m:
			if what == "run": for i in L.size(): var a := L[i]; var d: Vector3 = a.sol.global_transform.basis * [Vector3(0, 0, -4.9), Vector3(0, 0, -4.9), Vector3(4.5, 0, 0), Vector3(-4.5, 0, 0), Vector3(0, 0, -4.9), Vector3(0, 0, 3.5), Vector3(0, 0, -4.9)][i]; a.sol.move(d, 0.0, true, a.sol.rotation.y, 1.0 / 30.0, i != 1 and i != 6)
			await get_tree().process_frame; n += 1
		v.disable_3d = false; await get_tree().process_frame; n += 1; await _save("s_%s_%02d" % [what, m]); v.disable_3d = true
func _film() -> void:
	"""--film=lobby or --film=from,to (match seconds); used with --write-movie"""
	var v := get_viewport()
	if Game.tests.film == "lobby":
		while main.menu == null: await get_tree().process_frame
		Game.p.money = 48250; Game.p.lvl = 7; Game.p.xp = 640; Game.p.trophies = 720; Game.p.own = ["barq", "sher", "mor", "tufon", "palang", "kord"]; Game.p.up = {"barq": 4, "sher": 2}; main.menu._close(); main.menu.open("home")
		for q in [["", 75], ["armory:barq", 60], ["armory:sher", 50], ["armory:kord", 45], ["mode", 55]]:
			if q[0] != "":
				var k: PackedStringArray = q[0].split(":")
				if k.size() > 1: main.menu.wid = k[1]
				main.menu.open(k[0]); Sfx.play("tap", -6.0)
			for i in q[1]: await get_tree().process_frame
	else:
		var a: PackedFloat64Array = String(Game.tests.film).split_floats(",")
		while main.arena == null or main.arena.space == null: await get_tree().process_frame
		v.disable_3d = true
		while main.arena.now < a[0]: await get_tree().process_frame
		v.disable_3d = false; print("FILM frame ", Engine.get_process_frames())
		while main.arena.now < a[1] and not main.arena.over: await get_tree().process_frame
	get_tree().quit()
var bad := 0
func _ok(n: String, c: bool, info := "") -> void:
	if not c: bad += 1
	print("TOUCH ", "ok   " if c else "FAIL ", n, "  ", info)
func _f(i: int, p: Vector2, down: bool) -> void: var e := InputEventScreenTouch.new(); e.index = i; e.position = p; e.pressed = down; Input.parse_input_event(e)
func _d(i: int, p: Vector2, r: Vector2) -> void: var e := InputEventScreenDrag.new(); e.index = i; e.position = p; e.relative = r; Input.parse_input_event(e)
func _w(n: int) -> void:
	for i in n: await get_tree().physics_frame
func _tap(p: Vector2) -> void: _f(5, p, true); await _w(3); _f(5, p, false); await _w(3)
func _touch_test() -> void:
	"""--touchtest: drives the real multi-touch path with fingers, starting from the lobby"""
	get_viewport().disable_3d = true; print("TOUCH window ", DisplayServer.window_get_size(), " view ", get_viewport().get_visible_rect().size)
	while main.menu == null: await get_tree().process_frame
	Game.s.mode = "bomb"; Game.s.autofire = false; Game.s.assist = false; await _w(5)
	var v := get_viewport().get_visible_rect().size; await _tap(Vector2(v.x - 210, v.y - 80)); await _w(40)
	_ok("lobby button starts a match", main.arena != null); if main.arena == null: get_tree().quit(1); return
	var ar: Arena = main.arena; while ar.space == null: await get_tree().process_frame
	ar.timer = 0.1; while ar.state != "live": await _w(1); ar.timer = minf(ar.timer, 0.1) if ar.state != "live" else ar.timer
	for a in ar.actors: if a is Bot: a.spawn_t = 999.0; a.inv[0].ammo = 0; a.inv[0].res = 0; a.inv[1].ammo = 0; a.inv[1].res = 0; (a as Bot).skill = 0.0
	var p := ar.player; var t := ar.touch; p.spawn_t = 999.0; p.has_bomb = false; p.global_position = Vector3(0, 0.1, 29); p.yaw = 0.0; await _w(30)
	var o := p.global_position; _f(0, Vector2(200, v.y - 160), true); _d(0, Vector2(200, v.y - 250), Vector2(0, -90)); await _w(40); _ok("left stick walks forward", o.z - p.global_position.z > 1.5, "%.1f m" % (o.z - p.global_position.z))
	var y := p.yaw; _f(1, Vector2(v.x * 0.62, 300), true)
	for i in 10: _d(1, Vector2(v.x * 0.62 + i * 12, 300), Vector2(12, 0)); await _w(1)
	_ok("second finger turns while walking", p.yaw < y - 0.1 and t.st_id == 0, "%.0f deg" % rad_to_deg(y - p.yaw))
	var am := int(p.w().ammo); _f(2, t.pos("fire"), true); await _w(30); _ok("third finger fires", int(p.w().ammo) < am - 2, "%d shots" % (am - int(p.w().ammo))); y = p.yaw
	for i in 6: _d(2, t.pos("fire") + Vector2(-i * 10, 0), Vector2(-10, 0)); await _w(1)
	_ok("dragging the fire button also aims", p.yaw > y + 0.05); _f(2, t.pos("fire"), false); await _w(8); am = int(p.w().ammo); await _w(20); _ok("fire stops when released", int(p.w().ammo) == am)
	_f(0, Vector2(200, v.y - 250), false); _f(1, Vector2(v.x * 0.7, 300), false); await _w(30); _ok("stick released, player stops", Vector2(p.hvel.x, p.hvel.z).length() < 0.2)
	await _tap(t.pos("ads")); _ok("aim button on", p.ads); await _tap(t.pos("ads")); _ok("aim button off", not p.ads); await _tap(t.pos("crouch")); await _w(20); _ok("crouch", p.crouch > 0.9); await _tap(t.pos("crouch")); await _w(20); _ok("stand up", p.crouch < 0.1)
	_f(5, t.pos("jump"), true); await _w(8); _ok("jump", p.global_position.y > 0.3, "%.2f m" % p.global_position.y); _f(5, t.pos("jump"), false); await _w(50)
	await _tap(t.pos("reload")); _ok("reload starts", p.rl > 0.0); await _w(150); _ok("magazine is full again", int(p.w().ammo) == int(p.wd().mag)); await _tap(ar.hud.panel.get_center()); _ok("weapon panel changes weapon", p.cur == 1, p.w().id); p.select(0); await _w(40)
	await _tap(t.pos("nade")); await _w(24); _ok("grenade is thrown", p.nades == 0 and ar.items.size() == 1); await _w(60); await _tap(t.pos("smoke")); await _w(130); _ok("smoke cloud appears", p.smokes == 0 and ar.fx.smokes.size() == 1); p.hp = 40.0; await _tap(t.pos("med")); await _w(130); _ok("medkit heals", p.hp > 80.0, "%.0f hp" % p.hp)
	await _tap(ar.hud.pause_r.get_center()); await get_tree().process_frame; _ok("pause opens", get_tree().paused and ar.hud.menu_open)
	for d in [true, false]: _f(5, Vector2(v.x * 0.5, v.y * 0.5 - 78), d); await get_tree().process_frame; await get_tree().process_frame; await get_tree().process_frame
	_ok("continue button resumes", not get_tree().paused and not ar.hud.menu_open)
	if ar.state == "live":
		if ar.bomb == "carried": for a in ar.actors: a.has_bomb = false
		ar.att = 0; p.has_bomb = true; ar.bomb = "carried"; p.global_position = Vector3(18.6, 0.2, -14.6); await _w(20); _ok("plant button appears on the site", ar.can_use(p) == "plant"); _f(6, t.pos("use"), true); await _w(200); _f(6, t.pos("use"), false); _ok("holding it plants the bomb", ar.bomb == "planted", ar.bomb)
	get_tree().root.propagate_notification(NOTIFICATION_WM_GO_BACK_REQUEST); await get_tree().process_frame; _ok("Android back opens pause", ar.hud.menu_open); get_tree().root.propagate_notification(NOTIFICATION_WM_GO_BACK_REQUEST); await get_tree().process_frame; _ok("Android back closes pause", not ar.hud.menu_open)
	print("TOUCH RESULT failures=", bad); get_tree().quit(1 if bad else 0)
