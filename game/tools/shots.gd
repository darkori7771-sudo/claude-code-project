extends Node
# test helper, loaded only with command line arguments (never by players)
# --shots=5,12.5  match times      --shotui=home,armory,...  menu pages      --out=folder
var times: Array = []; var ui: Array = []; var out := "user://"; var main: Node
func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS; main = get_parent(); out = Game.tests.get("out", OS.get_user_data_dir()) + "/"
	if Game.tests.has("shots"): for s in Game.tests.shots.split(","): times.append(float(s))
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
		p.ads = k[1] == "ads"; p.vm.ads = 1.0 if p.ads else 0.0; p.draw_t = 0.0; p.rl = 0.0; p.use_t = 0.0; p.vm.bomb_on = k[1] == "bomb"; p.vm.low = 1.0 if k[1] in ["bomb", "nade", "med"] else 0.0; p.fov = float(p.wd().zoom) if p.ads else 72.0; p.vm.slash = 9.0; p.vm.nade_t = 9.0; p.vm.kick = 0.0; p.vm.kickv = 0.0
		if k[1].begins_with("r"): p.rl_max = 1.0; p.rl = 1.0 - float(k[1].substr(1)) / 100.0
		if k[1] == "stab": p.vm.slash = 0.36; p.vm.slash_k = 1
		if k[1] == "cut": p.vm.slash = 0.36; p.vm.slash_k = 0
		if k[1] == "nade": p.vm.nade_t = 0.34
		if k[1] == "med": p.use_t = 0.45
		if k[1] == "bomb": p.vm.bomb.position = Vector3(0, -0.19, -0.37)
		p.cam.position = Vector3(0, 1.6, 0); p.cam.rotation = Vector3.ZERO; p.cam.fov = p.fov
		for i in 2: p.vm.tick(0.001); await get_tree().process_frame
		if k[1] == "fire": p.vm.kick = 0.16; p.vm.tick(0.001); ar.fx.flash(p.vm.muzzle_w() - p.cam.global_basis.z * 0.05, 0.3, true); ar.fx.tracer(p.vm.muzzle_w(), Vector3(0.6, 1.3, -16)); ar.fx.impact(Vector3(-1.2, 1.4, -11.3), Vector3(0, 0, 1)); ar.fx.blood(Vector3(1.2, 1.3, -4.0), Vector3(0, 0, -1)); p.on_hit_done(ar.actors[8], 68, true, false, Vector3(1.2, 1.5, -4.0))
		if k[1] == "boom":
			ar.fx.explosion(Vector3(-1.0, 0.3, -1.5))
			for i in 5: await get_tree().process_frame
		if k[1] == "smoke":
			ar.fx.smoke(Vector3(-2.2, 0.0, 0.5))
			for i in 75: await get_tree().process_frame
		if k[1] == "face":
			for i in ar.actors.size():
				var a := ar.actors[i]
				if a is Bot: a.global_position = Vector3(-2.6 + (i % 6) * 1.15, 0.05, 6.2 - (i % 2) * 1.4 - float(i / 6) * 2.4); a.yaw = PI + 0.25 * (i % 3 - 1); a.sol.rotation.y = a.yaw; a.light = LightGrid.at(a.global_position); a.sol.light(a.light); a.sol.go(["idle", "crouch", "run_f"][i % 3])
			for i in 6: await get_tree().process_frame
		v.disable_3d = false; await get_tree().process_frame; await get_tree().process_frame; await _save("p_" + q.replace(":", "_")); v.disable_3d = true
	get_tree().quit()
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
		var a := Game.tests.film.split_floats(",")
		while main.arena == null or main.arena.space == null: await get_tree().process_frame
		v.disable_3d = true
		while main.arena.now < a[0]: await get_tree().process_frame
		v.disable_3d = false; print("FILM frame ", Engine.get_process_frames())
		while main.arena.now < a[1] and not main.arena.over: await get_tree().process_frame
	get_tree().quit()
