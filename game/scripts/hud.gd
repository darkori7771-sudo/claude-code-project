class_name Hud
extends Control
# In-match overlay. Drawn in one pass for speed.
class MiniMap extends Control:
	var h: Hud; var tex: Texture2D
	func _ready() -> void: clip_contents = true; mouse_filter = Control.MOUSE_FILTER_IGNORE; tex = load("res://assets/ui/minimap.png")
	func _draw() -> void:
		draw_rect(Rect2(Vector2.ZERO, size), Color(0.03, 0.06, 0.09, 0.66)); if h.pl == null or h.ar.space == null: return
		var who: Actor = h.pl if h.pl.alive or h.pl.spec == null else h.pl.spec; var c := size * 0.5; var px := size.x / 40.0; var p := who.global_position
		var xf := Transform2D(who.yaw, c); draw_set_transform_matrix(xf); var o := Vector2(-32.0 - p.x, -34.0 - p.z) * px; draw_texture_rect(tex, Rect2(o, Vector2(68, 68) * px), false, Color(1, 1, 1, 0.92))
		if h.ar.mode == "bomb": for s in Arena.SITE: var q: Vector3 = Arena.SITE[s]; var v := Vector2(q.x - p.x, q.z - p.z) * px; var lim := size.x * 0.5 - 12.0; draw_set_transform_matrix(xf); v = v.rotated(who.yaw); v = Vector2(clampf(v.x, -lim, lim), clampf(v.y, -lim, lim)); draw_set_transform(c + v); draw_circle(Vector2.ZERO, 10, Color(1, 0.70, 0.22, 0.92)); Ui.text(self, Ui.head_n, Vector2(0, 0), s, 15, Color(0.1, 0.06, 0), HORIZONTAL_ALIGNMENT_CENTER, -1, false)
		for a in h.ar.actors:
			if not a.alive or a == who: continue
			var foe := h.ar.enemies(h.pl, a); if foe and h.ar.now - a.last_shot > 1.2 and not (h.pl.aim_at == a): continue
			var v := (Vector2(a.global_position.x - p.x, a.global_position.z - p.z) * px).rotated(who.yaw); if absf(v.x) > size.x * 0.5 or absf(v.y) > size.y * 0.5: continue
			draw_set_transform(c + v, who.yaw - a.yaw); draw_colored_polygon(PackedVector2Array([Vector2(0, -7), Vector2(5, 5), Vector2(0, 2.5), Vector2(-5, 5)]), Ui.RED if foe else Color(0.35, 0.95, 0.90))
		if h.ar.bomb in ["planted", "down"] and (h.ar.bomb == "planted" or h.pl.team == h.ar.att): var v := (Vector2(h.ar.bomb_p.x - p.x, h.ar.bomb_p.z - p.z) * px).rotated(who.yaw).limit_length(size.x * 0.46); draw_set_transform(c + v); draw_circle(Vector2.ZERO, 5.0 + 2.0 * sin(h.ar.now * 8.0), Ui.RED)
		draw_set_transform(c); draw_colored_polygon(PackedVector2Array([Vector2(0, -9), Vector2(6, 6), Vector2(0, 3), Vector2(-6, 6)]), Color.WHITE); draw_set_transform(Vector2.ZERO); draw_rect(Rect2(Vector2.ZERO, size), Color(0.5, 0.85, 0.9, 0.45), false, 2.0)
var ar: Arena; var pl: Player; var touch: TouchPad; var mm: MiniMap; var hitm := 0.0; var hit_kill := false; var hit_head := false; var nums: Array[Dictionary] = []; var arcs: Array[Dictionary] = []; var red := 0.0; var feeds: Array[Dictionary] = []; var medals: Array[Dictionary] = []; var ban := {}; var table := false; var table_t := 0.0; var menu_open := false; var vig: GradientTexture2D; var icons := {}; var fps_t := 0.0; var fps_s := ""; var panel := Rect2(); var score_r := Rect2(); var pause_r := Rect2(); signal pause
func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT); mouse_filter = Control.MOUSE_FILTER_IGNORE; mm = MiniMap.new(); mm.h = self; add_child(mm); mm.position = Vector2(maxf(44, Ui.inl + 14), 14); mm.size = Vector2(168, 168)
	var g := Gradient.new(); g.set_color(0, Color(1, 1, 1, 0)); g.set_color(1, Color(1, 1, 1, 1)); g.set_offset(0, 0.62); vig = GradientTexture2D.new(); vig.gradient = g; vig.fill = GradientTexture2D.FILL_RADIAL; vig.fill_from = Vector2(0.5, 0.5); vig.fill_to = Vector2(1.08, 0.5); vig.width = 256; vig.height = 256
	for w in DB.WEAPONS: icons[w] = load("res://assets/ui/w_%s.png" % w); icons[w + "_s"] = load("res://assets/ui/w_%s_s.png" % w)
func refresh() -> void: queue_redraw()
func hit(_v: Actor, d: float, head: bool, kill: bool, p: Vector3) -> void:
	hitm = 0.20; hit_kill = kill; hit_head = head; if Game.s.dmgtext: nums.append({"p": p + Vector3.UP * 0.25, "v": int(round(d)), "h": head, "t": 0.0, "x": randf_range(-14, 14)})
func hurt(p: Vector3, d: float) -> void: red = minf(1.0, red + 0.25 + d * 0.012); arcs.append({"p": p, "t": 0.0}); if arcs.size() > 5: arcs.pop_front()
func feed(k: Actor, v: Actor, id: String, head: bool) -> void: feeds.push_front({"k": k.nick if k and k != v else "", "kt": k and ar.enemies(pl, k), "v": v.nick, "vt": ar.enemies(pl, v), "id": id, "h": head, "t": 0.0, "me": k == pl or v == pl}); if feeds.size() > 5: feeds.pop_back()
func medal(s: String) -> void: medals.append({"s": s, "t": 0.0}); if medals.size() > 4: medals.pop_front()
func banner(a: String, b: String, t: float, col: Color) -> void: ban = {"a": a, "b": b, "t": 0.0, "l": t, "c": col}
func open_menu(o: bool) -> void: menu_open = o; touch.reset_input(); if o: pause.emit()
func tap(p: Vector2) -> bool:
	if pause_r.grow(10).has_point(p): open_menu(true); Sfx.play("tap", -6.0); return true
	if score_r.has_point(p): table = not table; return true
	if panel.has_point(p) and pl.alive: touch.slot = (pl.cur + 1) % pl.inv.size(); return true
	return false
func _process(dt: float) -> void:
	hitm = maxf(0, hitm - dt); red = maxf(0, red - dt * 0.9); fps_t += dt; if fps_t > 0.4: fps_t = 0.0; fps_s = "%d FPS" % Engine.get_frames_per_second()
	for l in [nums, arcs, feeds, medals]:
		for i in range(l.size() - 1, -1, -1): l[i].t += dt; if l[i].t > (0.85 if l == nums else (1.4 if l == arcs else (5.0 if l == feeds else 1.7))): l.remove_at(i)
	if ban.has("t"): ban.t += dt; if ban.t > ban.l: ban = {}
	queue_redraw(); mm.queue_redraw()
func _draw() -> void:
	if ar == null or pl == null or ar.space == null: return
	var W := size.x; var H := size.y; var C := size * 0.5; var cam := pl.cam; var me := pl.alive
	if me and pl.wd().cls == "snip" and pl.vm.ads > 0.85: _scope(C, H)
	var low := clampf((45.0 - pl.hp) / 45.0, 0, 1) * (0.55 + 0.15 * sin(ar.now * 5.0)) if me else 0.0; var v := maxf(low * 0.8, red * 0.55); if v > 0.01: draw_texture_rect(vig, Rect2(Vector2.ZERO, size), false, Color(0.42, 0.01, 0.01, v))
	var view := Rect2(Vector2.ZERO, size); var scoped: bool = me and pl.wd().cls == "snip" and pl.vm.ads > 0.85
	if not scoped:
		for a in ar.actors:                                                     # names over friends
			if a != pl and a.alive and not ar.enemies(pl, a): var p := a.head_p() + Vector3.UP * 0.42; if not cam.is_position_behind(p) and view.has_point(cam.unproject_position(p)): var s := cam.unproject_position(p); var d := cam.global_position.distance_to(p); var al := clampf(1.15 - d / 45.0, 0.25, 0.9); draw_colored_polygon(PackedVector2Array([s + Vector2(-6, -4), s + Vector2(6, -4), s + Vector2(0, 4)]), Color(0.3, 0.95, 0.9, al)); if d < 22.0: Ui.text(self, Ui.body, s - Vector2(0, 16), a.nick, 15, Color(0.8, 1, 0.98, al), HORIZONTAL_ALIGNMENT_CENTER)
	if ar.mode == "bomb" and not scoped:                                        # site and bomb markers
		for k in Arena.SITE:
			if ar.bomb == "planted" and ar.bomb_site != k: continue
			_mark(cam, Arena.SITE[k] + Vector3.UP * 1.6, k, Ui.AMBER if ar.bomb != "planted" else Ui.RED)
		if ar.bomb == "down" and pl.team == ar.att: _mark(cam, ar.bomb_p + Vector3.UP * 0.6, "!", Ui.RED)
	if me: _cross(C)
	for n in nums: if not cam.is_position_behind(n.p): var s := cam.unproject_position(n.p) + Vector2(n.x, -46.0 * n.t); Ui.text(self, Ui.head, s, str(n.v), 34 if n.h else 25, Color(1, 0.76, 0.2, 1.0 - n.t / 0.85) if n.h else Color(1, 1, 1, 1.0 - n.t / 0.85), HORIZONTAL_ALIGNMENT_CENTER)
	for a in arcs: var d: Vector3 = a.p - cam.global_position; var an := atan2(-d.x, -d.z) - cam.global_rotation.y; draw_arc(C, 150, -an - PI / 2 - 0.30, -an - PI / 2 + 0.30, 16, Color(1, 0.18, 0.12, 0.85 * (1.0 - a.t / 1.4)), 9.0, true)
	_top(W); _weapon(W - Ui.inr); _health(W, H); _feed(W - Ui.inr); _center(C, W, H)
	if table or (not me and ar.mode == "bomb" and false) or ar.state == "end" and ar.timer < 2.2: _table(W, H)
	if Game.s.showfps: Ui.text(self, Ui.body, Vector2(230, 200), fps_s, 15, Color(0.6, 1, 0.7), HORIZONTAL_ALIGNMENT_LEFT)
func _mark(cam: Camera3D, p: Vector3, s: String, c: Color) -> void:
	var b := cam.is_position_behind(p); var q := cam.unproject_position(p); if b: q = Vector2(size.x - q.x, size.y - 90.0)
	q = Vector2(clampf(q.x, 260, size.x - 400), clampf(q.y, 120, size.y - 210)); draw_circle(q, 15, Color(c, 0.80)); Ui.text(self, Ui.head_n, q, s, 20, Color(0.08, 0.05, 0.02), HORIZONTAL_ALIGNMENT_CENTER, -1, false); Ui.text(self, Ui.body, q + Vector2(0, 25), "%d %s" % [int(pl.global_position.distance_to(p)), Loc.m()], 14, Color(1, 1, 1, 0.8), HORIZONTAL_ALIGNMENT_CENTER)
func _cross(C: Vector2) -> void:
	var ads := pl.vm.ads; var c := Color(1, 0.30, 0.22, 0.95) if pl.aim_at and hitm <= 0.0 and pl.fwd().angle_to(pl.aim_at.chest_p() - pl.eye()) < 0.03 else Color(1, 1, 1, 0.92)
	if pl.w().id in ["barq", "mor"] and ads > 0.9: draw_circle(C, 3.2, Color(1, 0.16, 0.08)); draw_circle(C, 6.0, Color(1, 0.16, 0.08, 0.25))
	elif ads < 0.6 and pl.rl <= 0.0 and pl.wd().cls != "knife": var g := 5.0 + tan(deg_to_rad(pl.spread_deg())) / tan(deg_to_rad(pl.cam.fov * 0.5)) * size.y * 0.5; for i in 4: var d := Vector2.from_angle(i * PI / 2); draw_line(C + d * g, C + d * (g + 11), Color(0, 0, 0, 0.5), 4.0); draw_line(C + d * g, C + d * (g + 11), c, 2.0)
	if ads < 0.6: draw_circle(C, 1.6, c)
	if hitm > 0.0: var k := hitm / 0.20; var col := Color(1, 0.22, 0.16, k) if hit_kill else (Color(1, 0.78, 0.25, k) if hit_head else Color(1, 1, 1, k)); var q := 9.0 + 7.0 * (1.0 - k) + (5.0 if hit_kill else 0.0); for i in 4: var d := Vector2.from_angle(PI / 4 + i * PI / 2); draw_line(C + d * q, C + d * (q + 12), col, 3.0, true)
	if pl.using != "": var need := Arena.PLANT_T if pl.using == "plant" else Arena.DEFUSE_T; var x := pl.use_hold / need; draw_rect(Rect2(C + Vector2(-130, 96), Vector2(260, 12)), Color(0, 0, 0, 0.6)); draw_rect(Rect2(C + Vector2(-128, 98), Vector2(256 * x, 8)), Ui.AMBER); Ui.text(self, Ui.head, C + Vector2(0, 78), Loc.t(pl.using), 24, Ui.TXT, HORIZONTAL_ALIGNMENT_CENTER)
func _scope(C: Vector2, H: float) -> void:
	var r := H * 0.46; draw_arc(C, r + size.x * 0.5, 0, TAU, 96, Color(0, 0, 0, 1), size.x, true); draw_arc(C, r, 0, TAU, 96, Color(0, 0, 0, 0.9), 5.0, true); draw_line(C - Vector2(r, 0), C + Vector2(r, 0), Color(0, 0, 0, 0.85), 1.5); draw_line(C - Vector2(0, r), C + Vector2(0, r), Color(0, 0, 0, 0.85), 1.5); draw_circle(C, 2.5, Color(1, 0.12, 0.08)); for i in range(1, 5): draw_line(C + Vector2(-9, i * r * 0.12), C + Vector2(9, i * r * 0.12), Color(0, 0, 0, 0.8), 1.5)
func _top(W: float) -> void:
	var c := W * 0.5; score_r = Rect2(c - 210, 6, 420, 70); draw_colored_polygon(PackedVector2Array([Vector2(c - 74, 6), Vector2(c + 74, 6), Vector2(c + 56, 66), Vector2(c - 56, 66)]), Color(0.03, 0.055, 0.085, 0.82)); var t := maxf(0.0, ar.timer); var tc := Ui.TXT
	if ar.bomb == "planted" and ar.state == "live": t = ar.bomb_t; tc = Ui.RED
	elif t < 11.0 and ar.state == "live": tc = Ui.RED
	Ui.text(self, Ui.head_n, Vector2(c, 24), "%d:%02d" % [int(t) / 60, int(t) % 60], 26, tc, HORIZONTAL_ALIGNMENT_CENTER)
	if ar.mode == "ffa": var l := ar.actors.duplicate(); l.sort_custom(func(a: Actor, b: Actor) -> bool: return a.kills > b.kills); Ui.text(self, Ui.head, Vector2(c, 52), "%d  /  %d" % [pl.kills, l[0].kills], 20, Ui.AMBER, HORIZONTAL_ALIGNMENT_CENTER); pause_r = Rect2(mm.position.x + 180, 14, 46, 46); draw_circle(pause_r.get_center(), 22, Color(0.03, 0.05, 0.08, 0.6)); Icons.draw(self, "pause", pause_r.get_center(), 14, Color(1, 1, 1, 0.9)); return
	Ui.text(self, Ui.head_n, Vector2(c - 26, 50), str(ar.score[0]), 28, Ui.TEAL, HORIZONTAL_ALIGNMENT_CENTER); Ui.text(self, Ui.head_n, Vector2(c, 50), ":", 24, Ui.DIM, HORIZONTAL_ALIGNMENT_CENTER); Ui.text(self, Ui.head_n, Vector2(c + 26, 50), str(ar.score[1]), 28, Ui.AMBER, HORIZONTAL_ALIGNMENT_CENTER)
	var i0 := 0; var i1 := 0
	for a in ar.actors:
		var left := a.team == 0; var i := i0 if left else i1; if left: i0 += 1
		else: i1 += 1
		var x := c + (-96.0 - i * 34.0 if left else 66.0 + i * 34.0); var r := Rect2(x, 12, 30, 34); var col := Ui.TEAL if left else Ui.AMBER; draw_colored_polygon(Ui.cut(r, 7), Color(col, 0.88) if a.alive else Color(0.08, 0.10, 0.13, 0.75)); if a.alive: Icons.draw(self, "head", r.get_center(), 10, Color(0.03, 0.06, 0.09)); draw_rect(Rect2(x + 2, 49, 26 * a.hp / 100.0, 3), Color(col, 0.9))
		else: Icons.draw(self, "skull", r.get_center(), 12, Color(1, 1, 1, 0.45))
		if a.has_bomb and pl.team == ar.att: draw_circle(Vector2(x + 26, 14), 5, Ui.RED)
	pause_r = Rect2(mm.position.x + 180, 14, 46, 46); draw_circle(pause_r.get_center(), 22, Color(0.03, 0.05, 0.08, 0.6)); Icons.draw(self, "pause", pause_r.get_center(), 14, Color(1, 1, 1, 0.9))
func _weapon(W: float) -> void:
	if not pl.alive: panel = Rect2(); return
	panel = Rect2(W - 250, 12, 214, 84); draw_colored_polygon(Ui.cut(panel, 12), Color(0.03, 0.055, 0.085, 0.70)); var d := pl.wd(); var tx: Texture2D = icons[pl.w().id]; if tx: var s := tx.get_size(); var k := minf(150.0 / s.x, 44.0 / s.y); draw_texture_rect(tx, Rect2(Vector2(W - 236, 18 + (44 - s.y * k) * 0.5), s * k), false)
	Ui.text(self, Ui.body, Vector2(W - 48, 26), Loc.gun(pl.w().id), 15, Ui.DIM, HORIZONTAL_ALIGNMENT_RIGHT, 70)
	if d.cls != "knife": var am := int(pl.w().ammo); Ui.text(self, Ui.head_n, Vector2(W - 104, 74), str(am), 34, Ui.RED if am <= int(d.mag) * 0.25 else Ui.TXT, HORIZONTAL_ALIGNMENT_RIGHT); Ui.text(self, Ui.body, Vector2(W - 96, 78), "/ %d" % int(pl.w().res), 20, Ui.DIM)
	for i in pl.inv.size(): draw_rect(Rect2(W - 236 + i * 26, 82, 22, 4), Ui.TEAL if i == pl.cur else Color(1, 1, 1, 0.25))
func _health(_W: float, H: float) -> void:
	if not pl.alive: return
	var x := 300.0; var y := H - 46.0; draw_colored_polygon(Ui.slant(Rect2(x, y - 14, 330, 46), 16), Color(0.03, 0.055, 0.085, 0.62)); var hc := Color(0.35, 0.95, 0.55) if pl.hp > 50 else (Ui.AMBER if pl.hp > 25 else Ui.RED); Icons.draw(self, "med", Vector2(x + 30, y + 9), 11, hc); Ui.text(self, Ui.head_n, Vector2(x + 48, y + 9), str(int(ceil(pl.hp))), 26, Ui.TXT); draw_colored_polygon(Ui.slant(Rect2(x + 100, y + 2, 110, 14), 5), Color(0, 0, 0, 0.55)); if pl.hp > 2: draw_colored_polygon(Ui.slant(Rect2(x + 100, y + 2, maxf(8, 110 * pl.hp / 100.0), 14), 5), hc)
	var mx := 50.0 + minf(25.0, float(pl.level) * 2.0); Ui.text(self, Ui.head_n, Vector2(x + 224, y + 9), str(int(ceil(pl.armor))), 22, Color(0.62, 0.84, 1.0)); draw_colored_polygon(Ui.slant(Rect2(x + 260, y + 4, 54, 10), 4), Color(0, 0, 0, 0.55)); if pl.armor > 1: draw_colored_polygon(Ui.slant(Rect2(x + 260, y + 4, maxf(6, 54 * pl.armor / mx), 10), 4), Color(0.45, 0.75, 1.0))
	if pl.has_bomb: Icons.draw(self, "bomb", Vector2(x + 356, y + 8), 17, Color(1, 0.7, 0.25, 0.7 + 0.3 * sin(ar.now * 4.0)))
func _feed(W: float) -> void:
	var y := 116.0
	for f in feeds:
		var a := clampf(5.0 - f.t, 0, 1); var fs := 17; var w1 := Ui.body.get_string_size(f.k, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x; var w2 := Ui.body.get_string_size(f.v, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x; var iw := 50.0 + (20.0 if f.h else 0.0); var tw := w1 + w2 + iw + 36.0; var r := Rect2(W - 36 - tw, y, tw, 26); draw_colored_polygon(Ui.slant(r, 8), Color(0.45, 0.10, 0.08, 0.62 * a) if f.me else Color(0.03, 0.05, 0.08, 0.60 * a)); Ui.text(self, Ui.body, Vector2(r.position.x + 14, y + 13), f.k, fs, Color(Ui.AMBER if f.kt else Ui.TEAL, a)); var tx: Texture2D = icons.get(f.id + "_s"); var ix := r.position.x + 20 + w1
		if tx: var s := tx.get_size(); var k := minf(44.0 / s.x, 18.0 / s.y); draw_texture_rect(tx, Rect2(Vector2(ix, y + 13 - s.y * k * 0.5), s * k), false, Color(1, 1, 1, a))
		else: Icons.draw(self, "bomb" if f.id == "bomb" else "nade", Vector2(ix + 22, y + 13), 9, Color(1, 1, 1, a))
		if f.h: Icons.draw(self, "head", Vector2(ix + 58, y + 13), 8, Color(1, 0.4, 0.3, a))
		Ui.text(self, Ui.body, Vector2(r.end.x - 14, y + 13), f.v, fs, Color(Ui.AMBER if f.vt else Ui.TEAL, a), HORIZONTAL_ALIGNMENT_RIGHT); y += 30
func _center(C: Vector2, W: float, H: float) -> void:
	var my := 190.0
	for m in medals: var a := clampf(m.t * 7.0, 0, 1) * clampf((1.7 - m.t) * 3.0, 0, 1); var s := 1.0 + 0.5 * maxf(0, 0.16 - m.t) / 0.16; Ui.text(self, Ui.head, Vector2(C.x, my), m.s, int(27 * s), Color(1, 0.80, 0.32, a), HORIZONTAL_ALIGNMENT_CENTER); my += 32
	if ban.has("a"): var a := clampf(ban.t * 5.0, 0, 1) * clampf((ban.l - ban.t) * 3.0, 0, 1); var y := 122.0; var hw := maxf(70.0, 330.0 * clampf(ban.t * 4.0, 0, 1)); draw_colored_polygon(PackedVector2Array([Vector2(C.x - hw, y - 30), Vector2(C.x + hw, y - 30), Vector2(C.x + hw - 26, y + 36), Vector2(C.x - hw + 26, y + 36)]), Color(0.02, 0.04, 0.07, 0.66 * a)); draw_line(Vector2(C.x - hw, y - 30), Vector2(C.x + hw, y - 30), Color(ban.c, a), 3.0); Ui.text(self, Ui.head, Vector2(C.x, y - (6 if ban.b != "" else -3)), ban.a, 34, Color(ban.c, a), HORIZONTAL_ALIGNMENT_CENTER, 600); if ban.b != "": Ui.text(self, Ui.body, Vector2(C.x, y + 23), ban.b, 18, Color(1, 1, 1, a * 0.9), HORIZONTAL_ALIGNMENT_CENTER, 590)
	if ar.state == "warm": Ui.text(self, Ui.head, Vector2(C.x, H * 0.72), Loc.t("warmup") % int(ceil(ar.timer)), 28, Ui.TXT, HORIZONTAL_ALIGNMENT_CENTER)
	elif ar.state == "freeze": Ui.text(self, Ui.head_n, Vector2(C.x, H * 0.70), str(int(ceil(ar.timer))), 60, Ui.AMBER, HORIZONTAL_ALIGNMENT_CENTER); Ui.text(self, Ui.body, Vector2(C.x, H * 0.70 + 46), Loc.t("obj_a" if pl.team == ar.att else "obj_d") if ar.mode == "bomb" else Loc.t("m_" + ar.mode), 20, Ui.TXT, HORIZONTAL_ALIGNMENT_CENTER)
	if not pl.alive:
		if pl.killer and pl.dead_t < 4.0: Ui.text(self, Ui.head, Vector2(C.x, H * 0.80), Loc.t("killed_by") % pl.killer.nick, 26, Ui.RED, HORIZONTAL_ALIGNMENT_CENTER)
		for r in ar.respawns: if r.a == pl: Ui.text(self, Ui.head, Vector2(C.x, H * 0.88), Loc.t("respawn") % int(ceil(r.t)), 24, Ui.TXT, HORIZONTAL_ALIGNMENT_CENTER)
		if ar.mode == "bomb" and pl.spec and pl.dead_t > 1.6: Ui.text(self, Ui.body, Vector2(C.x, H * 0.90), "◉  " + pl.spec.nick if false else pl.spec.nick, 22, Ui.TEAL, HORIZONTAL_ALIGNMENT_CENTER)
func _table(W: float, H: float) -> void:
	var r := Rect2(W * 0.5 - 430, 92, 860, minf(H - 130, 420)); draw_colored_polygon(Ui.cut(r, 18), Color(0.02, 0.04, 0.065, 0.90)); Ui.text(self, Ui.head, Vector2(W * 0.5, 114), Loc.t("table"), 22, Ui.TXT, HORIZONTAL_ALIGNMENT_CENTER)
	for t in 2:
		var x := r.position.x + 20 + t * 420; var y := 150.0; var l: Array[Actor] = []; for a in ar.actors: if (a.team == t if ar.mode != "ffa" else (ar.actors.find(a) % 2 == t)): l.append(a)
		l.sort_custom(func(a: Actor, b: Actor) -> bool: return a.kills > b.kills); var col := Ui.TEAL if t == 0 else Ui.AMBER; if ar.mode != "ffa": Ui.text(self, Ui.head, Vector2(x + 6, y), Loc.t("attack" if t == ar.att else "defend") if ar.mode == "bomb" else "", 20, col)
		for i in 3: Ui.text(self, Ui.body, Vector2(x + 262 + i * 54, y), Loc.t("kad")[i], 16, Ui.DIM, HORIZONTAL_ALIGNMENT_CENTER)
		draw_line(Vector2(x, y + 16), Vector2(x + 400, y + 16), Color(col, 0.6), 2.0)
		for a in l:
			y += 38
			if a == pl: draw_rect(Rect2(x, y - 17, 400, 34), Color(col, 0.22))
			Ui.text(self, Ui.body, Vector2(x + 10, y), a.nick, 20, Ui.TXT if a.alive else Color(Ui.DIM, 0.6), HORIZONTAL_ALIGNMENT_LEFT, 210); for i in 3: Ui.text(self, Ui.head_n, Vector2(x + 262 + i * 54, y), str([a.kills, a.assists, a.deaths][i]), 20, Ui.TXT, HORIZONTAL_ALIGNMENT_CENTER)
