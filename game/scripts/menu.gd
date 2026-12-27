class_name Menu
extends Control
# Lobby, armory, tasks, statistics, settings. Everything is built in code so it scales to any phone.
signal play
var world: Node3D; var cam: Camera3D; var sol: Soldier; var page := "home"; var box: Control; var wid := "barq"; var view: SubViewport; var vroot: Node3D; var vgun: Node3D; var spin := 0.4; var t := 0.0; var toast_s := ""; var toast_t := 0.0; var pop: Control; var drag := false; var pages_t := 0.0; var vbox_rect := Rect2(); var pics := {}
func _ready() -> void:
	for m in ["bomb", "tdm", "ffa"]: pics[m] = load("res://assets/ui/mode_%s.png" % m)
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT); offset_left = Ui.inl; offset_right = -Ui.inr; mouse_filter = Control.MOUSE_FILTER_IGNORE; _world(); resized.connect(_rebuild); Sfx.set_music(true); Sfx.set_wind(false); open("home")
	if Game.daily_ready() and int(Game.p.matches) > 0 and not Game.tests.has("shotui"): _daily()
func _world() -> void:
	world = Node3D.new(); add_child(world); world.add_child(WorldEnv.new()); var w := world.get_child(0) as WorldEnv; w.sun.shadow_enabled = int(Game.s.gfx) >= 1 and not Game.compat; w.env.glow_enabled = int(Game.s.gfx) >= 2; w.sun.directional_shadow_max_distance = 12.0
	var m: Node3D = (load("res://scenes/qala.scn") as PackedScene).instantiate(); world.add_child(m); Arena.apply_static(m); for n in ["Nav", "World"]: var q := m.get_node_or_null(n); if q: q.queue_free()
	sol = Soldier.new(); world.add_child(sol); sol.setup("b"); sol.arm(Game.p.prim, Game.skin(Game.p.prim)); sol.position = Vector3(-3.0, 0, 4.0); sol.rotation.y = deg_to_rad(200); sol.go("lobby"); sol.aim.on = false; cam = Camera3D.new(); cam.fov = 38; cam.near = 0.1; cam.far = 260; world.add_child(cam); cam.current = true
	view = SubViewport.new(); view.own_world_3d = true; view.transparent_bg = true; view.msaa_3d = Viewport.MSAA_4X; view.size = Vector2i(1000, 460); view.render_target_update_mode = SubViewport.UPDATE_DISABLED; add_child(view); vroot = Node3D.new(); view.add_child(vroot); var e := WorldEnv.new(); vroot.add_child(e); e.env.background_mode = Environment.BG_COLOR; e.env.background_color = Color(0, 0, 0, 0); e.env.glow_enabled = false; e.env.fog_enabled = false; e.env.adjustment_enabled = false; e.sun.shadow_enabled = false; var c := Camera3D.new(); c.fov = 22; c.position = Vector3(0, 0.05, 2.15); vroot.add_child(c); c.current = true
func _process(dt: float) -> void:
	t += dt; pages_t += dt; toast_t = maxf(0, toast_t - dt); var hx := sin(t * 0.16) * 0.10; cam.look_at_from_position(Vector3(-3.35 + hx, 1.36, 7.6), Vector3(-3.02 + hx * 0.4, 1.18, 4.0)); if vgun and not drag: spin += dt * 0.35
	if vgun: vgun.rotation.y = spin
	var l := LightGrid.at(sol.position); sol.light(Vector2(maxf(l.x, 0.95), maxf(l.y, 0.85))); queue_redraw()
func toast(s: String) -> void: toast_s = s; toast_t = 2.0
func open(p: String) -> void: page = p; pages_t = 0.0; sol.visible = p == "home"; view.render_target_update_mode = SubViewport.UPDATE_ALWAYS if p == "armory" else SubViewport.UPDATE_DISABLED; _rebuild()
func _rebuild() -> void:
	if box: box.queue_free()
	box = Control.new(); box.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT); box.mouse_filter = Control.MOUSE_FILTER_IGNORE; add_child(box); if pop: move_child(pop, -1)
	match page:
		"home": _home()
		"armory": _armory()
		"mode": _mode()
		"missions": _missions()
		"stats": _back()
		"settings": _settings()
		"layout": _layout()
func btn(l: String, r: Rect2, f: Callable, kind := 0, sz := 26, icon := "", par: Control = null) -> Ui.Btn: var b := Ui.Btn.new(l, kind, sz); b.icon = icon; b.position = r.position; b.size = r.size; b.hit.connect(f); (par if par else box).add_child(b); return b
func _back() -> void: btn("", Rect2(36, 20, 56, 56), func() -> void: open("home"), 3, 26, "back")
func _home() -> void:
	var y := 150.0; var ready_ := false; for q in Game.quests(): if int(q.v) >= int(q.n) and not q.c: ready_ = true
	for d in [["armory", "gun"], ["missions", "task"], ["stats", "stats"], ["settings", "gear"]]: var b := btn(Loc.t(d[0]), Rect2(36, y, 250, 58), open.bind(d[0]), 0, 25, d[1]); b.align_left = true; b.badge = d[0] == "missions" and ready_; y += 70
	var g := btn(Loc.t("daily"), Rect2(36, y + 6, 250, 58), _daily, 0, 25, "gift"); g.align_left = true; g.badge = Game.daily_ready()
	btn(Loc.t("battle"), Rect2(size.x - 376, size.y - 128, 330, 96), func() -> void: play.emit(), 1, 46); btn(Loc.t("m_" + Game.s.mode), Rect2(size.x - 376, size.y - 206, 330, 64), open.bind("mode"), 0, 26).sub = Loc.t("mode") + "  ·  " + Loc.t("map")
	var nm := btn("", Rect2(36, 16, 380, 84), _name, 3); nm.modulate.a = 0.0
func _mode() -> void:
	_back(); var w := minf(360.0, (size.x - 160) / 3.0); var x := size.x * 0.5 - w * 1.5 - 20
	for m in ["bomb", "tdm", "ffa"]: var b := btn("", Rect2(x, 130, w, 330), func() -> void: Game.s.mode = m; Game.save(); _rebuild(), 0); b.on = false; b.modulate.a = 0.0; x += w + 20
	var y := size.y - 138.0; x = size.x * 0.5 - 330
	for i in 4: btn(Loc.t(["auto", "easy", "normal", "hard"][i]), Rect2(x + i * 118, y + 22, 110, 52), func() -> void: Game.s.diff = i; Game.save(); _rebuild(), 0, 20).on = int(Game.s.diff) == i
	btn(Loc.t("play"), Rect2(x + 490, y, 270, 82), func() -> void: play.emit(), 1, 34)
func _armory() -> void:
	_back(); var ids: Array = DB.PRIMARY + ["palang", "kord"]; var h := (size.y - 118.0) / ids.size(); var y := 100.0
	for id in ids: var b := btn("", Rect2(36, y, 250, h - 8), func() -> void: wid = id; _show_gun(); _rebuild(), 0); b.on = id == wid; b.tex = load("res://assets/ui/w_%s.png" % id); b.tl = Loc.gun(id); b.lock = id not in Game.p.own; b.chk = id == Game.p.prim; b.tr = ("" if b.chk else str(Game.up(id))) if not b.lock else (Ui.num(int(DB.WEAPONS[id].price)) if int(Game.p.lvl) >= int(DB.WEAPONS[id].lvl) else Loc.t("level") + " %d" % int(DB.WEAPONS[id].lvl)); y += h
	_show_gun(); vbox_rect = Rect2(300, 90, size.x - 300 - 370, size.y - 250); var d: Dictionary = DB.WEAPONS[wid]; var own: bool = wid in Game.p.own; var x := size.x - 350.0; y = size.y - 178.0
	var sx := 316.0
	for i in DB.SKINS.size(): var k: Dictionary = DB.SKINS[i]; var sb := btn("", Rect2(sx, size.y - 100, 76, 62), _skin.bind(i), 0); sb.on = Game.skin(wid) == i; sb.sw = [Color(0.72, 0.62, 0.48), Color(0.17, 0.18, 0.21), Color(0.13, 0.30, 0.72), Color(0.62, 0.10, 0.10), Color(0.90, 0.66, 0.20)][i]; sb.lock = i > 0 and not Game.p.skins.has("%s%d" % [wid, i]); sb.tr = str(int(k.lvl)) if sb.lock and int(Game.p.lvl) < int(k.lvl) else ""; sx += 84
	if not own:
		if int(Game.p.lvl) < int(d.lvl): btn(Loc.t("locked") % int(d.lvl), Rect2(x, y, 310, 66), func() -> void: Sfx.play("deny"), 0, 26).off = true
		else: btn(Loc.t("buy"), Rect2(x, y, 310, 72), _buy, 2, 26).sub = Ui.num(int(d.price))
	else:
		var u := Game.up(wid); if u >= DB.MAX_UP: btn(Loc.t("maxed"), Rect2(x, y, 310, 66), func() -> void: pass, 0, 24).off = true
		else: btn(Loc.t("upgrade") + "  %d > %d" % [u, u + 1], Rect2(x, y, 310, 72), _upgrade, 2, 24).sub = Ui.num(DB.up_cost(wid, u))
		if d.slot == 0: var e: bool = Game.p.prim == wid; btn(Loc.t("equipped" if e else "equip"), Rect2(x, y + 82, 310, 60), func() -> void: Game.p.prim = wid; Game.save(); sol.arm(wid, Game.skin(wid)); _rebuild(), 0 if e else 1, 26).on = e
func _show_gun() -> void:
	if vgun: vgun.queue_free()
	vgun = Models.weapon(wid, false, Game.skin(wid)); var ab := AABB(); var first := true
	for m in Models.meshes(vgun):
		var a := m.get_aabb(); a.position += m.position
		if first: ab = a; first = false
		else: ab = ab.merge(a)
	var hold := Node3D.new(); vroot.add_child(hold); vgun.position = -ab.get_center(); hold.add_child(vgun); hold.scale = Vector3.ONE * (1.05 / maxf(ab.size.z, 0.30)) * (0.9 if wid in ["palang", "kord"] else 1.0) * (0.62 if wid in ["palang", "kord"] else 1.0); vgun = hold; Models.light(Models.meshes(vgun), Vector2(1.15, 1.0)); for c in vroot.get_children(): if c != hold and c.get_class() == "Node3D" and not c is WorldEnv and c.get_child_count() > 0: c.queue_free()
func _buy() -> void:
	var c := int(DB.WEAPONS[wid].price); if int(Game.p.money) < c: toast(Loc.t("nomoney")); Sfx.play("deny"); return
	Game.p.money -= c; Game.p.own.append(wid); if DB.WEAPONS[wid].slot == 0: Game.p.prim = wid; sol.arm(wid, Game.skin(wid))
	Game.save(); Sfx.play("buy"); _rebuild()
func _upgrade() -> void:
	var u := Game.up(wid); var c := DB.up_cost(wid, u); if int(Game.p.money) < c: toast(Loc.t("nomoney")); Sfx.play("deny"); return
	Game.p.money -= c; Game.p.up[wid] = u + 1; Game.save(); Sfx.play("buy"); _rebuild()
func _skin(i: int) -> void:
	var k: Dictionary = DB.SKINS[i]; var key := "%s%d" % [wid, i]; if wid not in Game.p.own: Sfx.play("deny"); return
	if i > 0 and not Game.p.skins.has(key):
		if int(Game.p.lvl) < int(k.lvl): toast(Loc.t("locked") % int(k.lvl)); Sfx.play("deny"); return
		if int(Game.p.money) < int(k.price): toast(Loc.t("nomoney")); Sfx.play("deny"); return
		Game.p.money -= int(k.price); Game.p.skins[key] = true; Sfx.play("buy")
	Game.p.skin[wid] = i; Game.save(); if Game.p.prim == wid: sol.gun_id = ""; sol.arm(wid, i)
	_rebuild()
func _missions() -> void:
	_back(); var i := 0
	for q in Game.quests():
		var y := 150.0 + i * 128.0; var done := int(q.v) >= int(q.n); var b := btn(Loc.t("claimed") if q.c else Loc.t("claim"), Rect2(size.x * 0.5 + 220, y + 20, 220, 66), func() -> void: if int(q.v) >= int(q.n) and not q.c: q.c = true; Game.p.money += int(q.r); Game.save(); Sfx.play("coin"); _rebuild(), 2 if done and not q.c else 0, 24); b.off = q.c or not done; if done and not q.c: b.sub = "+" + Ui.num(int(q.r))
		i += 1
func _settings() -> void:
	_back(); var x := size.x * 0.5 - 470.0; var yy := [104.0]; var s: Dictionary = Game.s; var row := func(l: String, opts: Array, cur: int, f: Callable) -> void:
		var y: float = yy[0]; yy[0] += 46.0; var lb := Label.new(); lb.text = l; lb.add_theme_font_override("font", Ui.body); lb.add_theme_font_size_override("font_size", 20); lb.add_theme_color_override("font_color", Ui.TXT); lb.position = Vector2(x + 14, y + 8); box.add_child(lb); var bw := 420.0 / opts.size()
		for i in opts.size(): btn(opts[i], Rect2(x + 26, y, 0, 0), func() -> void: f.call(i); Game.save(); Game.apply(); _rebuild(), 0, 19).on = i == cur; var b := box.get_child(-1) as Control; b.position = Vector2(x + 34 + (900 - 440) + i * bw, y); b.size = Vector2(bw - 6, 40)
	var oo := ["✕", "✓"]; oo = ["OFF", "ON"]
	row.call(Loc.t("lang"), Loc.LANGS, int(s.lang), func(i: int) -> void: s.lang = i; Loc.lang = i; Game.p.name = Loc.HERO[i] if String(Game.p.name) in Loc.HERO else Game.p.name); row.call(Loc.t("gfx"), [Loc.t("low"), Loc.t("med"), Loc.t("high"), Loc.t("ultra")], int(s.gfx), func(i: int) -> void: s.gfx = i; _reworld()); row.call(Loc.t("fps"), ["30", "60", "90", "120"], [30, 60, 90, 120].find(int(s.fps)), func(i: int) -> void: s.fps = [30, 60, 90, 120][i])
	var sl := [0.22, 0.32, 0.42, 0.56, 0.75, 1.0]; var near := func(v: float) -> int: return _near(sl, v)
	row.call(Loc.t("sens"), ["1", "2", "3", "4", "5", "6"], near.call(float(s.sens)), func(i: int) -> void: s.sens = sl[i]); row.call(Loc.t("sens_ads"), ["1", "2", "3", "4", "5", "6"], near.call(float(s.sens_ads)), func(i: int) -> void: s.sens_ads = sl[i])
	row.call(Loc.t("autofire"), oo, int(s.autofire), func(i: int) -> void: s.autofire = i == 1); row.call(Loc.t("assist_"), oo, int(s.assist), func(i: int) -> void: s.assist = i == 1); row.call(Loc.t("fire2"), oo, int(s.fire2), func(i: int) -> void: s.fire2 = i == 1); row.call(Loc.t("dmgtext"), oo, int(s.dmgtext), func(i: int) -> void: s.dmgtext = i == 1); row.call(Loc.t("showfps"), oo, int(s.showfps), func(i: int) -> void: s.showfps = i == 1)
	var vl := [0.0, 0.25, 0.5, 0.75, 1.0]; row.call(Loc.t("vol"), ["0", "25", "50", "75", "100"], clampi(int(round(float(s.vol) * 4)), 0, 4), func(i: int) -> void: s.vol = vl[i]); row.call(Loc.t("music"), ["0", "25", "50", "75", "100"], clampi(int(round(float(s.music) * 4)), 0, 4), func(i: int) -> void: s.music = vl[i]; Sfx.set_music(i > 0))
	btn(Loc.t("layout"), Rect2(size.x - 330, 22, 290, 52), open.bind("layout"), 0, 22, "ads").align_left = true
func _near(l: Array, v: float) -> int:
	var b := 0
	for i in l.size(): if absf(l[i] - v) < absf(l[b] - v): b = i
	return b
func _reworld() -> void: for m in world.get_children(): if m.name == "Qala": Arena.apply_static(m)
func _layout() -> void:
	var tp := TouchPad.new(); tp.edit = true; box.add_child(tp); btn(Loc.t("save"), Rect2(size.x * 0.5 - 250, 24, 220, 56), func() -> void: Game.save(); open("settings"), 2, 26); btn(Loc.t("reset"), Rect2(size.x * 0.5 + 30, 24, 220, 56), func() -> void: Game.s.layout = {}; _rebuild(), 4, 26)
	for i in 2: btn("−" if i == 0 else "+", Rect2(size.x * 0.5 - 70 + i * 76, 96, 64, 52), func() -> void: if tp.sel != "": var d := tp.info(tp.sel).duplicate(); d[2] = clampf(float(d[2]) + (4 if i == 1 else -4), 24, 90); Game.s.layout[tp.sel] = d, 0, 34)
func _popup() -> Control:
	if pop: pop.queue_free()
	pop = Control.new(); pop.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT); pop.mouse_filter = Control.MOUSE_FILTER_STOP; add_child(pop); pop.draw.connect(func() -> void: pop.draw_rect(Rect2(Vector2.ZERO, pop.size).grow(140), Color(0, 0, 0, 0.62))); return pop
func _close() -> void: if pop: pop.queue_free(); pop = null
func _daily() -> void:
	var q := _popup(); var c := size * 0.5; var rd := Game.daily_ready(); var y := Time.get_date_string_from_unix_time(int(Time.get_unix_time_from_system()) - 86400); var day := (int(Game.p.streak) % 7 + 1 if Game.p.day == y else 1) if rd else int(Game.p.streak)
	q.draw.connect(func() -> void:
		q.draw_colored_polygon(Ui.cut(Rect2(c - Vector2(430, 170), Vector2(860, 340)), 20), Color(0.04, 0.07, 0.105, 0.97)); Ui.text(q, Ui.head, c - Vector2(0, 132), Loc.t("daily"), 34, Ui.AMBER, HORIZONTAL_ALIGNMENT_CENTER)
		for i in 7: var r := Rect2(c.x - 406 + i * 117, c.y - 92, 108, 128); var now_ := i + 1 == day; q.draw_colored_polygon(Ui.cut(r, 10), Color(0.13, 0.80, 0.78, 0.30) if now_ else Color(1, 1, 1, 0.05)); Ui.text(q, Ui.body, Vector2(r.get_center().x, r.position.y + 20), Loc.t("day") % (i + 1), 16, Ui.TXT if now_ else Ui.DIM, HORIZONTAL_ALIGNMENT_CENTER); Ui.coin(q, Vector2(r.get_center().x, r.position.y + 62), 19); Ui.text(q, Ui.head_n, Vector2(r.get_center().x, r.position.y + 106), Ui.num(400 + 200 * (i + 1)), 20, Ui.AMBER if i + 1 >= day else Ui.DIM, HORIZONTAL_ALIGNMENT_CENTER))
	if rd: btn(Loc.t("claim"), Rect2(c.x - 140, c.y + 66, 280, 72), func() -> void: Game.claim_daily(); Sfx.play("coin"); _close(); _rebuild(), 1, 30, "", q)
	else: btn(Loc.t("tomorrow"), Rect2(c.x - 200, c.y + 66, 400, 66), _close, 0, 24, "", q)
func _name() -> void:
	var q := _popup(); var c := size * 0.5; var e := LineEdit.new(); e.text = Game.p.name; e.max_length = 14; e.position = c - Vector2(220, 40); e.size = Vector2(440, 62); e.alignment = HORIZONTAL_ALIGNMENT_CENTER; e.add_theme_font_override("font", Ui.head_n); e.add_theme_font_size_override("font_size", 30); q.add_child(e); q.draw.connect(func() -> void: Ui.text(q, Ui.head, c - Vector2(0, 84), Loc.t("enter"), 30, Ui.TXT, HORIZONTAL_ALIGNMENT_CENTER)); btn(Loc.t("save"), Rect2(c.x - 130, c.y + 44, 260, 66), func() -> void: _set_name(e.text), 2, 28, "", q); e.grab_focus()
func _set_name(n: String) -> void:
	n = n.strip_edges()
	if n != "": Game.p.name = n; Game.p.named = true; Game.save()
	_close(); queue_redraw()
func _input(e: InputEvent) -> void:
	if page == "armory" and pop == null:
		if e is InputEventMouseButton and e.button_index == MOUSE_BUTTON_LEFT: drag = e.pressed and vbox_rect.has_point(e.position)
		elif e is InputEventMouseMotion and drag: spin += e.relative.x * 0.008
func _draw() -> void:
	var W := size.x; var H := size.y; var a := clampf(pages_t * 5.0, 0, 1)
	if page != "home": draw_rect(Rect2(Vector2.ZERO, size).grow(140), Color(0.02, 0.035, 0.055, 0.80 if page != "layout" else 0.35))
	else: draw_polygon(PackedVector2Array([Vector2(-140, 0), Vector2(420, 0), Vector2(330, H), Vector2(-140, H)]), PackedColorArray([Color(0.02, 0.04, 0.06, 0.78), Color(0.02, 0.04, 0.06, 0.0), Color(0.02, 0.04, 0.06, 0.0), Color(0.02, 0.04, 0.06, 0.78)])); draw_polygon(PackedVector2Array([Vector2(-140, 0), Vector2(W + 140, 0), Vector2(W + 140, 130), Vector2(-140, 130)]), PackedColorArray([Color(0.02, 0.04, 0.06, 0.7), Color(0.02, 0.04, 0.06, 0.7), Color(0, 0, 0, 0), Color(0, 0, 0, 0)]))
	var p: Dictionary = Game.p
	if page == "home":                                                          # profile card and logo
		draw_colored_polygon(Ui.star(Vector2(78, 60), 40, 31, 8, PI / 8), Color(0.10, 0.62, 0.62, 0.95)); draw_colored_polygon(Ui.star(Vector2(78, 60), 33, 25, 8, PI / 8), Color(0.03, 0.06, 0.09)); Ui.text(self, Ui.head_n, Vector2(78, 60), str(int(p.lvl)), 30, Ui.TXT, HORIZONTAL_ALIGNMENT_CENTER); Ui.text(self, Ui.head, Vector2(132, 40), p.name, 27, Ui.TXT); var k := float(p.xp) / DB.xp_need(int(p.lvl)); draw_colored_polygon(Ui.slant(Rect2(132, 62, 210, 9), 4), Color(1, 1, 1, 0.16)); if k > 0.02: draw_colored_polygon(Ui.slant(Rect2(132, 62, maxf(8, 210 * k), 9), 4), Ui.TEAL)
		Ui.text(self, Ui.body, Vector2(132, 86), "%d / %d XP" % [int(p.xp), DB.xp_need(int(p.lvl))], 15, Ui.DIM); var cx := W * 0.5 + 40.0; Ui.text(self, Ui.head, Vector2(cx, 44), "ZARBA", 58, Ui.TXT, HORIZONTAL_ALIGNMENT_CENTER); draw_colored_polygon(Ui.slant(Rect2(cx - 92, 76, 184, 5), 5), Ui.AMBER)
		var rk := DB.rank_of(int(p.trophies)); var rx := W - 376.0; draw_colored_polygon(Ui.cut(Rect2(rx, 116, 330, 76), 12), Color(0.04, 0.07, 0.105, 0.80)); Ui.cup(self, Vector2(rx + 42, 154), 38); Ui.text(self, Ui.head, Vector2(rx + 82, 141), Loc.t(DB.RANKS[rk]), 25, Ui.AMBER); var nx: int = DB.RANK_AT[mini(rk + 1, 6)]; var bk := 1.0 if rk == 6 else float(int(p.trophies) - DB.RANK_AT[rk]) / float(nx - DB.RANK_AT[rk]); draw_colored_polygon(Ui.slant(Rect2(rx + 82, 164, 150, 8), 4), Color(1, 1, 1, 0.15)); if bk > 0.05: draw_colored_polygon(Ui.slant(Rect2(rx + 82, 164, 150 * bk, 8), 4), Ui.AMBER)
		Ui.text(self, Ui.head_n, Vector2(rx + 312, 154), str(int(p.trophies)), 27, Ui.TXT, HORIZONTAL_ALIGNMENT_RIGHT)
	else: Ui.text(self, Ui.head, Vector2(112, 48), Loc.t(page if page != "mode" else "mode"), 36, Ui.TXT)
	if page != "layout" and page != "settings": var mw := Ui.head_n.get_string_size(Ui.num(int(p.money)), HORIZONTAL_ALIGNMENT_LEFT, -1, 26).x; draw_colored_polygon(Ui.slant(Rect2(W - 116 - mw, 26, mw + 72, 46), 14), Color(0.04, 0.07, 0.105, 0.85)); Ui.coin(self, Vector2(W - 84 - mw, 49), 14); Ui.text(self, Ui.head_n, Vector2(W - 60, 49), Ui.num(int(p.money)), 26, Ui.AMBER, HORIZONTAL_ALIGNMENT_RIGHT)
	match page:
		"armory": _draw_armory(W, H, a)
		"mode": _draw_mode(W, H)
		"missions": _draw_missions(W)
		"stats": _draw_stats(W, H)
		"settings": for i in 12: draw_colored_polygon(Ui.slant(Rect2(W * 0.5 - 476, 102 + i * 46, 960, 42), 8), Color(1, 1, 1, 0.045 if i % 2 == 0 else 0.02))
		"layout": Ui.text(self, Ui.body, Vector2(W * 0.5, H - 40), Loc.t("drag"), 20, Ui.TXT, HORIZONTAL_ALIGNMENT_CENTER)
	if toast_t > 0.0: var ta := minf(1, toast_t * 2); draw_colored_polygon(Ui.slant(Rect2(W * 0.5 - 220, H * 0.5 - 30, 440, 60), 20), Color(0.45, 0.10, 0.08, 0.92 * ta)); Ui.text(self, Ui.head, Vector2(W * 0.5, H * 0.5), toast_s, 26, Color(1, 1, 1, ta), HORIZONTAL_ALIGNMENT_CENTER, 400)
func _bar(x: float, y: float, l: String, v: float, s: String) -> void: Ui.text(self, Ui.body, Vector2(x, y), l, 17, Ui.DIM); Ui.text(self, Ui.head_n, Vector2(x + 310, y), s, 19, Ui.TXT, HORIZONTAL_ALIGNMENT_RIGHT); draw_colored_polygon(Ui.slant(Rect2(x, y + 13, 310, 7), 3), Color(1, 1, 1, 0.13)); draw_colored_polygon(Ui.slant(Rect2(x, y + 13, maxf(8, 310 * clampf(v, 0, 1)), 7), 3), Ui.TEAL)
func _draw_armory(W: float, H: float, a: float) -> void:
	var r := vbox_rect; draw_colored_polygon(Ui.star(r.get_center(), r.size.y * 0.62, r.size.y * 0.50, 8, t * 0.05), Color(0.10, 0.55, 0.60, 0.10 * a)); draw_polyline(_ring(r.get_center(), r.size.y * 0.52, t * -0.04), Color(0.2, 0.8, 0.8, 0.22 * a), 2.0, true); var vs := Vector2(view.size); var k := minf(r.size.x / vs.x, r.size.y / vs.y) * 1.45; draw_texture_rect(view.get_texture(), Rect2(r.get_center() - vs * k * 0.5, vs * k), false, Color(1, 1, 1, a))
	var d: Dictionary = DB.WEAPONS[wid]; Ui.text(self, Ui.head, Vector2(320, 118), Loc.gun(wid), 44, Ui.TXT); Ui.text(self, Ui.body, Vector2(322, 152), Loc.t("c_" + d.cls) + "   ·   " + Loc.t("level") + " %d" % Game.up(wid), 19, Ui.TEAL); var x := W - 350.0; var y := 116.0; var u := DB.up_mul(Game.up(wid)); var dm := float(d.dmg) * int(d.pellets) * u
	_bar(x, y, Loc.t("dmg"), dm / 140.0, str(int(round(dm)))); y += 44; if d.cls != "knife": _bar(x, y, Loc.t("rate"), float(d.rpm) / 950.0, str(int(d.rpm))); y += 44; _bar(x, y, Loc.t("accu"), 1.0 - minf(float(d.spread), 4.2) / 5.0 if d.cls != "snip" else 0.98, "%d%%" % int((1.0 - minf(float(d.spread), 4.2) / 5.0 if d.cls != "snip" else 0.98) * 100)); y += 44; _bar(x, y, Loc.t("range"), float(d.range) / 90.0, "%d %s" % [int(d.range), Loc.m()]); y += 44; _bar(x, y, Loc.t("magz"), float(d.mag) / 34.0, str(int(d.mag))); y += 44
	_bar(x, y, Loc.t("mob"), (float(d.move) - 0.7) / 0.42, "%d%%" % int(float(d.move) * 100)); Ui.text(self, Ui.body, Vector2(320, H - 118), Loc.t("skin") + ":  " + Loc.t(DB.SKINS[Game.skin(wid)].n), 18, Ui.DIM)
func _ring(c: Vector2, r: float, o: float) -> PackedVector2Array: var q := Ui.star(c, r, r * 0.80, 8, o); q.append(q[0]); return q
func _draw_mode(W: float, _H: float) -> void:
	var w := minf(360.0, (W - 160) / 3.0); var x := W * 0.5 - w * 1.5 - 20; var i := 0
	for m in ["bomb", "tdm", "ffa"]:
		var r := Rect2(x, 130, w, 330); var on: bool = Game.s.mode == m; var tx: Texture2D = pics.get(m); if tx: var s := tx.get_size(); var k := maxf(w / s.x, 330.0 / s.y); var sr := Vector2(w, 330) / k; draw_texture_rect_region(tx, r, Rect2((s - sr) * 0.5, sr), Color(1, 1, 1, 1.0 if on else 0.55))
		draw_polygon(PackedVector2Array([Vector2(x, 300), Vector2(x + w, 300), r.end, Vector2(x, r.end.y)]), PackedColorArray([Color(0, 0, 0, 0), Color(0, 0, 0, 0), Color(0.01, 0.03, 0.05, 0.96), Color(0.01, 0.03, 0.05, 0.96)])); draw_rect(r, Ui.AMBER if on else Color(1, 1, 1, 0.18), false, 4.0 if on else 1.5); Ui.text(self, Ui.head, Vector2(x + w * 0.5, 392), Loc.t("m_" + m), 28, Ui.AMBER if on else Ui.TXT, HORIZONTAL_ALIGNMENT_CENTER, w - 24); draw_multiline_string(Ui.body, Vector2(x + 18, 420), Loc.t("d_" + m), HORIZONTAL_ALIGNMENT_CENTER, w - 36, 16, 2, Color(0.82, 0.88, 0.92)); x += w + 20; i += 1
	Ui.text(self, Ui.body, Vector2(W * 0.5 - 328, size.y - 134), Loc.t("diff"), 18, Ui.DIM)
func _draw_missions(W: float) -> void:
	var i := 0
	for q in Game.quests():
		var y := 150.0 + i * 128.0; var r := Rect2(W * 0.5 - 470, y, 940, 108); draw_colored_polygon(Ui.cut(r, 14), Color(0.05, 0.085, 0.125, 0.92)); Ui.text(self, Ui.head, Vector2(r.position.x + 34, y + 36), Loc.t("q_" + q.k) % int(q.n), 26, Ui.TXT, HORIZONTAL_ALIGNMENT_LEFT, 620); var k := float(q.v) / float(q.n); draw_colored_polygon(Ui.slant(Rect2(r.position.x + 34, y + 68, 480, 12), 5), Color(1, 1, 1, 0.13)); if k > 0.02: draw_colored_polygon(Ui.slant(Rect2(r.position.x + 34, y + 68, 480 * k, 12), 5), Ui.TEAL)
		Ui.text(self, Ui.head_n, Vector2(r.position.x + 532, y + 74), "%d/%d" % [int(q.v), int(q.n)], 21, Ui.DIM); Ui.coin(self, Vector2(r.position.x + 618, y + 74), 11); Ui.text(self, Ui.head_n, Vector2(r.position.x + 634, y + 74), Ui.num(int(q.r)), 21, Ui.AMBER); i += 1
func _draw_stats(W: float, _H: float) -> void:
	var p: Dictionary = Game.p; var kd := float(p.kills) / maxf(1.0, float(p.deaths)); var l := [["kills", str(int(p.kills))], ["deaths", str(int(p.deaths))], ["kd", "%.2f" % kd], ["hs", "%d%%" % int(100.0 * p.hs / maxf(1.0, p.kills))], ["matches", str(int(p.matches))], ["wins", "%d%%" % int(100.0 * p.wins / maxf(1.0, p.matches))], ["acc", "%d%%" % int(100.0 * minf(1.0, float(p.hits) / maxf(1.0, p.shots)))], ["mvps", str(int(p.mvp))], ["time", "%d:%02d" % [int(p.time) / 3600, int(p.time) / 60 % 60]]]
	for i in l.size(): var r := Rect2(W * 0.5 - 470 + (i % 3) * 318, 140 + int(i / 3) * 146, 304, 130); draw_colored_polygon(Ui.cut(r, 14), Color(0.05, 0.085, 0.125, 0.92)); Ui.text(self, Ui.body, r.position + Vector2(24, 32), Loc.t(l[i][0]), 19, Ui.DIM); Ui.text(self, Ui.head_n, r.position + Vector2(24, 84), l[i][1], 48, Ui.TXT)
