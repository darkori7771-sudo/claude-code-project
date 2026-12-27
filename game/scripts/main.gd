extends Node
# Switches between lobby, loading, match and result.
var menu: Menu; var arena: Arena; var layer := CanvasLayer.new(); var cover: Control; var cov_a := 0.0; var tip := 0; var res: Control
func _ready() -> void:
	RenderingServer.set_default_clear_color(Ui.INK); layer.layer = 10; add_child(layer); cover = Control.new(); cover.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT); cover.mouse_filter = Control.MOUSE_FILTER_IGNORE; cover.draw.connect(_cover); layer.add_child(cover); cover.visible = false
	get_tree().auto_accept_quit = false; get_tree().quit_on_go_back = false
	if (Game.tests.has("shots") or Game.tests.has("shotui") or Game.tests.has("poses") or Game.tests.has("film")) and ResourceLoader.exists("res://tools/shots.gd"): var h := Node.new(); h.set_script(load("res://tools/shots.gd")); add_child(h)
	if Game.tests.has("autoplay") or Game.tests.has("match") or Game.tests.has("poses"): start.call_deferred()
	else: lobby()
func _notification(w: int) -> void:
	if w == NOTIFICATION_WM_CLOSE_REQUEST: Game.save(); get_tree().quit()
	elif w == NOTIFICATION_WM_GO_BACK_REQUEST:
		if arena:
			if arena.over: return
			if arena.hud.menu_open: _resume()
			else: arena.hud.open_menu(true)
		elif menu:
			if menu.pop: menu._close()
			elif menu.page != "home": menu.open("home")
			else: Game.save(); get_tree().quit()
	elif w == NOTIFICATION_APPLICATION_PAUSED: Game.save(); if arena and not arena.over and not arena.hud.menu_open: arena.hud.open_menu(true)
func lobby() -> void:
	Ui.insets(get_viewport())
	if arena: arena.queue_free(); arena = null
	menu = Menu.new(); menu.play.connect(start); add_child(menu)
func start() -> void:
	Ui.insets(get_viewport()); tip = randi() % 5 if int(Game.p.matches) > 0 else 9; cov_a = 1.0; cover.visible = true; cover.queue_redraw(); if res: res.queue_free(); res = null
	for i in 3: await get_tree().process_frame
	if menu: menu.queue_free(); menu = null
	if arena: arena.queue_free(); arena = null
	await get_tree().process_frame; arena = Arena.new(); arena.finished.connect(_result); add_child(arena); arena.hud.pause.connect(_pause)
	for i in 12: await get_tree().process_frame
	var tw := create_tween(); tw.tween_method(func(v: float) -> void: cov_a = v; cover.queue_redraw(), 1.0, 0.0, 0.5); tw.tween_callback(func() -> void: cover.visible = false)
func _cover() -> void:
	var s := cover.size; var a := cov_a; cover.draw_rect(Rect2(Vector2.ZERO, s), Color(0.022, 0.038, 0.058, a)); cover.draw_colored_polygon(Ui.star(s * 0.5 - Vector2(0, 40), 230, 184, 8, PI / 8), Color(0.10, 0.50, 0.54, 0.16 * a)); cover.draw_colored_polygon(Ui.star(s * 0.5 - Vector2(0, 40), 150, 120, 8), Color(0.10, 0.50, 0.54, 0.16 * a)); Ui.text(cover, Ui.head, s * 0.5 - Vector2(0, 62), Loc.t("map"), 76, Color(1, 1, 1, a), HORIZONTAL_ALIGNMENT_CENTER); Ui.text(cover, Ui.head, s * 0.5 + Vector2(0, 4), Loc.t("m_" + Game.tests.get("mode", Game.s.mode)), 30, Color(Ui.AMBER, a), HORIZONTAL_ALIGNMENT_CENTER); Ui.text(cover, Ui.body, Vector2(s.x * 0.5, s.y - 110), Loc.t("tip%d" % tip), 21, Color(0.85, 0.92, 0.95, a), HORIZONTAL_ALIGNMENT_CENTER, s.x - 200); Ui.text(cover, Ui.body, Vector2(s.x * 0.5, s.y - 62), Loc.t("loading"), 17, Color(Ui.TEAL, a), HORIZONTAL_ALIGNMENT_CENTER)
func _sheet() -> Control: var c := Control.new(); c.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT); c.mouse_filter = Control.MOUSE_FILTER_STOP; c.process_mode = Node.PROCESS_MODE_ALWAYS; layer.add_child(c); layer.move_child(cover, -1); return c
func _b(p: Control, l: String, r: Rect2, k: int, sz: int, f: Callable) -> void: var b := Ui.Btn.new(l, k, sz); b.position = r.position; b.size = r.size; b.hit.connect(f); p.add_child(b)
func _resume() -> void:
	get_tree().paused = false
	if res: res.queue_free(); res = null
	if arena: arena.hud.menu_open = false
func _pause() -> void:
	if res: return
	res = _sheet(); var c := get_viewport().get_visible_rect().size * 0.5; res.draw.connect(func() -> void: res.draw_rect(Rect2(Vector2.ZERO, c * 2), Color(0.01, 0.02, 0.04, 0.72)); Ui.text(res, Ui.head, c - Vector2(0, 190), "ZARBA", 60, Ui.TXT, HORIZONTAL_ALIGNMENT_CENTER)); get_tree().paused = true
	_b(res, Loc.t("resume"), Rect2(c.x - 190, c.y - 116, 380, 78), 1, 34, _resume)
	var y := c.y - 20.0
	for d in [["autofire", "autofire"], ["assist_", "assist"]]: var k: String = d[1]; _b(res, Loc.t(d[0]) + (":  ON" if Game.s[k] else ":  OFF"), Rect2(c.x - 190, y, 380, 56), 0, 23, func() -> void: Game.s[k] = not Game.s[k]; Game.save(); _resume(); arena.hud.open_menu(true)); y += 66
	_b(res, Loc.t("sens") + ":  %d%%" % int(round(float(Game.s.sens) * 100)), Rect2(c.x - 190, y, 380, 56), 0, 23, func() -> void: Game.s.sens = 0.22 if float(Game.s.sens) >= 0.98 else minf(1.0, float(Game.s.sens) + 0.1); Game.save(); _resume(); arena.hud.open_menu(true)); y += 76
	_b(res, Loc.t("leave"), Rect2(c.x - 190, y, 380, 56), 4, 23, func() -> void: _resume(); Sfx.set_wind(false); lobby())
func _result() -> void:
	await get_tree().create_timer(0.4).timeout; var r: Dictionary = Game.last; res = _sheet(); var s := get_viewport().get_visible_rect().size; var c := s * 0.5; var t0 := Time.get_ticks_msec(); var win: bool = r.res > 0; Sfx.play("win" if win else "lose", -2.0); if int(r.ups) > 0: Sfx.play("buy", -4.0)
	res.draw.connect(func() -> void:
		var t := (Time.get_ticks_msec() - t0) / 1000.0; var k := clampf(t * 2.5, 0, 1); k = 1.0 - pow(1.0 - k, 3); var col := Ui.TEAL if win else (Ui.AMBER if r.res == 0 else Ui.RED); res.draw_rect(Rect2(Vector2.ZERO, s), Color(0.01, 0.025, 0.04, 0.84 * k)); res.draw_colored_polygon(Ui.star(Vector2(c.x, 84), 210, 168, 8, t * 0.12), Color(col, 0.13)); Ui.text(res, Ui.head, Vector2(c.x, 62), Loc.t("victory" if win else ("draw" if r.res == 0 else "defeat")), int(68 * lerpf(1.5, 1.0, k)), Color(col, k), HORIZONTAL_ALIGNMENT_CENTER)
		Ui.text(res, Ui.head_n, Vector2(c.x, 118), "%d  :  %d" % r.score, 36, Color(1, 1, 1, k), HORIZONTAL_ALIGNMENT_CENTER); var x0 := c.x - 560.0; var teams := 2 if r.mode != "ffa" else 1; var w := 370.0
		for tm in teams:
			var x := x0 + tm * (w + 16); var y := 172.0; var tc := Ui.TEAL if tm == 0 else Ui.AMBER; res.draw_line(Vector2(x, y + 14), Vector2(x + w, y + 14), Color(tc, 0.7), 2.0); for i in 3: Ui.text(res, Ui.body, Vector2(x + 238 + i * 50, y), Loc.t("kad")[i], 15, Ui.DIM, HORIZONTAL_ALIGNMENT_CENTER)
			var n := 0
			for q in r.rows:
				if not (r.mode == "ffa" or q.t == tm) or n >= 8: continue
				n += 1; y += 40
				if q.me: res.draw_colored_polygon(Ui.slant(Rect2(x, y - 17, w, 35), 8), Color(tc, 0.28))
				Ui.text(res, Ui.body, Vector2(x + 14, y), "%s" % q.n, 20, Ui.TXT, HORIZONTAL_ALIGNMENT_LEFT, 200); for i in 3: Ui.text(res, Ui.head_n, Vector2(x + 238 + i * 50, y), str([q.k, q.a, q.d][i]), 20, Ui.TXT, HORIZONTAL_ALIGNMENT_CENTER)
		var rx := c.x + 240.0; res.draw_colored_polygon(Ui.cut(Rect2(rx, 160, 320, 262), 14), Color(0.05, 0.085, 0.125, 0.95)); Ui.text(res, Ui.head, Vector2(rx + 160, 186), Loc.t("reward"), 24, Ui.DIM, HORIZONTAL_ALIGNMENT_CENTER); var cn := clampf((t - 0.4) * 1.2, 0, 1); Ui.coin(res, Vector2(rx + 44, 234), 17); Ui.text(res, Ui.head_n, Vector2(rx + 290, 234), "+" + Ui.num(int(r.money * cn)), 32, Ui.AMBER, HORIZONTAL_ALIGNMENT_RIGHT); Ui.text(res, Ui.head, Vector2(rx + 26, 284), "XP", 25, Ui.TEAL); Ui.text(res, Ui.head_n, Vector2(rx + 290, 284), "+" + str(int(r.xp * cn)), 32, Ui.TXT, HORIZONTAL_ALIGNMENT_RIGHT); Ui.cup(res, Vector2(rx + 44, 334), 28); Ui.text(res, Ui.head_n, Vector2(rx + 290, 334), "%+d" % int(r.tr), 32, Ui.TXT if r.tr >= 0 else Ui.RED, HORIZONTAL_ALIGNMENT_RIGHT); var bk := float(Game.p.xp) / DB.xp_need(int(Game.p.lvl)) * cn; res.draw_rect(Rect2(rx + 26, 374, 268, 10), Color(1, 1, 1, 0.14)); res.draw_rect(Rect2(rx + 26, 374, 268 * bk, 10), Ui.TEAL); Ui.text(res, Ui.body, Vector2(rx + 160, 402), Loc.t("newlvl") % int(Game.p.lvl) if int(r.ups) > 0 else Loc.t("level") + " %d" % int(Game.p.lvl), 18, Ui.AMBER if int(r.ups) > 0 else Ui.DIM, HORIZONTAL_ALIGNMENT_CENTER))
	var tk := Timer.new(); tk.wait_time = 0.033; tk.autostart = true; res.add_child(tk); tk.timeout.connect(func() -> void: if res: res.queue_redraw())
	_b(res, Loc.t("again"), Rect2(c.x + 240, 440, 320, 76), 1, 32, start); _b(res, Loc.t("cont"), Rect2(c.x + 240, 528, 320, 60), 0, 26, func() -> void: res.queue_free(); res = null; lobby())
	if Game.tests.has("autoplay"): print("RESULT ", JSON.stringify({"res": r.res, "score": r.score, "rows": r.rows.map(func(q: Dictionary) -> String: return "%s%s %d/%d/%d" % ["*" if q.me else "", q.n, q.k, q.a, q.d])})); if Game.tests.has("quit"): get_tree().quit()
