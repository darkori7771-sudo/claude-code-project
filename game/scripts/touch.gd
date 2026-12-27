class_name TouchPad
extends Control
# Multi-touch controls: floating stick, look area, buttons that can be moved in the settings.
const DEF := {"fire": [138, 196, 62], "ads": [58, 318, 43], "jump": [54, 116, 42], "crouch": [150, 62, 40], "reload": [262, 86, 40], "nade": [262, 270, 36], "smoke": [338, 200, 34], "med": [166, 340, 36], "use": [430, 128, 54], "fire2": [-78, 404, 46]}
var ar: Arena; var hud: Hud; var robot: Robot; var fire := false; var crouch := false; var use := false; var edit := false; var sel := ""; var tapped := {}; var slot := -1; var look := Vector2.ZERO; var st_id := -1; var st_o := Vector2.ZERO; var st_p := Vector2.ZERO; var ids := {}; var last := {}; var kb := Vector2.ZERO; var free_tap := false; var mouse := false
func _ready() -> void: set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT); mouse_filter = Control.MOUSE_FILTER_IGNORE; mouse = OS.has_feature("pc") and not Game.tests.has("shotui")
func info(n: String) -> Array: return Game.s.layout.get(n, DEF[n])
func pos(n: String) -> Vector2: var d := info(n); return Vector2(size.x - Ui.inr - d[0] if d[0] >= 0 else Ui.inl - d[0], size.y - d[1])
func rad(n: String) -> float: return float(info(n)[2])
func names() -> Array: return DEF.keys().filter(func(k: String) -> bool: return (k != "fire2" or Game.s.fire2) and (k != "use" or edit or (ar and ar.player and ar.can_use(ar.player) != "")))
func move_vec() -> Vector2:
	if robot: return robot.mv
	if st_id >= 0: var v := (st_p - st_o) / 78.0; v.y = -v.y; return v.limit_length(1.0) if v.length() > 0.16 else Vector2.ZERO
	return kb.limit_length(1.0)
func take_look() -> Vector2: var v := look; look = Vector2.ZERO; return v
func take(n: String) -> bool: return tapped.erase(n)
func take_tap() -> bool: var f := free_tap; free_tap = false; return f
func take_slot() -> int: var s := slot; slot = -1; return s
func press(n: String) -> void:
	match n:
		"fire", "fire2": fire = true
		"crouch": crouch = not crouch
		"use": use = true
		_: tapped[n] = true
func release(n: String) -> void:
	if n in ["fire", "fire2"]: fire = false
	if n == "use": use = false
func _hit(p: Vector2) -> String:
	var b := ""; var bd := 1e9
	for n in names(): var d := p.distance_to(pos(n)); if d < rad(n) * 1.18 and d < bd: bd = d; b = n
	return b
func _input(e: InputEvent) -> void:
	if not is_visible_in_tree() or (ar and (ar.over or hud.menu_open)): return
	if e is InputEventScreenTouch: _touch(e.index, e.position, e.pressed)
	elif e is InputEventScreenDrag: _drag(e.index, e.position, e.relative)
	elif mouse and not edit: _desktop(e)
func _touch(i: int, p: Vector2, down: bool) -> void:
	if edit:
		sel = _hit(p) if down else sel; queue_redraw(); return
	last[i] = p
	if down:
		if hud.tap(p): ids[i] = "ui"; return
		var n := _hit(p); if n != "": ids[i] = n; press(n)
		elif p.x < size.x * 0.40 and st_id < 0: st_id = i; st_o = p; st_p = p; ids[i] = "stick"
		else: ids[i] = "look"; free_tap = true
	else:
		var n: String = ids.get(i, ""); if n == "stick": st_id = -1
		elif n != "": release(n)
		ids.erase(i)
	queue_redraw()
func _drag(i: int, p: Vector2, rel: Vector2) -> void:
	if edit:
		if sel != "": var d := info(sel).duplicate(); d[0] = maxf(1.0, size.x - Ui.inr - p.x) if d[0] >= 0 else minf(-1.0, Ui.inl - p.x); d[1] = size.y - p.y; Game.s.layout[sel] = d; queue_redraw()
		return
	var n: String = ids.get(i, "")
	if n == "stick":
		st_p = p
		if st_o.distance_to(p) > 92.0: st_o = p + (st_o - p).normalized() * 92.0
	elif n in ["look", "fire", "ads", "jump"]: look += p - last.get(i, p - rel)      # these fingers also turn the view
	last[i] = p
	queue_redraw()
func _desktop(e: InputEvent) -> void:
	if e is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED: look += e.relative * 0.6
	elif e is InputEventMouseButton:
		if e.button_index == MOUSE_BUTTON_LEFT:
			if Input.mouse_mode != Input.MOUSE_MODE_CAPTURED and e.pressed:
				if not hud.tap(e.position): Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
			else: fire = e.pressed
		elif e.button_index == MOUSE_BUTTON_RIGHT and e.pressed: tapped["ads"] = true
	elif e is InputEventKey and not e.echo:
		var d: bool = e.pressed
		match e.keycode:
			KEY_W: kb.y = 1.0 if d else 0.0
			KEY_S: kb.y = -1.0 if d else 0.0
			KEY_A: kb.x = -1.0 if d else 0.0
			KEY_D: kb.x = 1.0 if d else 0.0
			KEY_SPACE: if d: tapped["jump"] = true
			KEY_C: if d: crouch = not crouch
			KEY_R: if d: tapped["reload"] = true
			KEY_G: if d: tapped["nade"] = true
			KEY_F: if d: tapped["smoke"] = true
			KEY_H: if d: tapped["med"] = true
			KEY_E: use = d
			KEY_1: if d: slot = 0
			KEY_2: if d: slot = 1
			KEY_3: if d: slot = 2
			KEY_ESCAPE: if d: Input.mouse_mode = Input.MOUSE_MODE_VISIBLE; hud.open_menu(true)
func reset_input() -> void: fire = false; use = false; ids.clear(); st_id = -1; tapped.clear(); look = Vector2.ZERO; queue_redraw()
func _process(_d: float) -> void: queue_redraw()
func _draw() -> void:
	if ar and ar.player and not ar.player.alive and not edit: return
	var pl: Player = ar.player if ar else null
	for n in names():
		var p := pos(n); var r := rad(n); var held := false; for k in ids: if ids[k] == n: held = true
		var act: bool = held or (n == "crouch" and crouch) or (n == "ads" and pl and pl.ads); var col := Color(1, 1, 1, 0.92); var cnt := -1
		if pl: match n:
			"nade": cnt = pl.nades
			"smoke": cnt = pl.smokes
			"med": cnt = pl.meds
		if cnt == 0: col.a = 0.28
		if n == "use": draw_circle(p, r, Color(1, 0.62, 0.15, 0.85)); draw_arc(p, r, 0, TAU, 40, Color(1, 0.9, 0.6), 2.5, true); Icons.draw(self, "bomb", p - Vector2(0, 8), r * 0.42, Color(0.1, 0.05, 0.0)); Ui.text(self, Ui.head, p + Vector2(0, r * 0.62), Loc.t(ar.can_use(pl)) if pl and ar.can_use(pl) != "" else Loc.t("plant"), 17, Color(0.1, 0.05, 0), HORIZONTAL_ALIGNMENT_CENTER, r * 1.7, false); continue
		var big: bool = n in ["fire", "fire2"]; draw_circle(p, r, Color(0.03, 0.05, 0.08, 0.34) if not act else Color(0.13, 0.80, 0.78, 0.42)); draw_arc(p, r, 0, TAU, 44, Color(1, 1, 1, 0.50 if not big else 0.75), 2.0 if not big else 3.0, true)
		Icons.draw(self, {"fire2": "fire"}.get(n, n), p, r * (0.52 if not big else 0.50), Color(1, 0.72, 0.28, 0.95) if big else col)
		if cnt >= 0: draw_circle(p + Vector2(r * 0.70, -r * 0.70), 12, Color(0.03, 0.05, 0.08, 0.85)); Ui.text(self, Ui.body, p + Vector2(r * 0.70, -r * 0.70), str(cnt), 17, col, HORIZONTAL_ALIGNMENT_CENTER, -1, false)
		if n == "reload" and pl and pl.rl > 0.0: draw_arc(p, r + 4, -PI / 2, -PI / 2 + TAU * (1.0 - pl.rl / pl.rl_max), 40, Ui.AMBER, 4.0, true)
		if edit and n == sel: draw_arc(p, r + 7, 0, TAU, 44, Ui.AMBER, 3.0, true)
	var o := st_o if st_id >= 0 else Vector2(168 + Ui.inl, size.y - 158); var k := st_p if st_id >= 0 else o; k = o + (k - o).limit_length(78.0); var a := 0.55 if st_id >= 0 else 0.26
	if robot: k = o + Vector2(robot.mv.x, -robot.mv.y) * 60.0; a = 0.5
	draw_circle(o, 92, Color(0.03, 0.05, 0.08, a * 0.40)); draw_arc(o, 92, 0, TAU, 60, Color(1, 1, 1, a), 2.0, true); draw_circle(k, 36, Color(1, 1, 1, a * 0.75)); draw_arc(k, 36, 0, TAU, 40, Color(1, 1, 1, a), 2.0, true)
