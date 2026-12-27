class_name Ui
extends RefCounted
# Shared look: dark navy glass, turquoise and amber, slanted corners.
const TEAL := Color(0.13, 0.80, 0.78); const AMBER := Color(1.0, 0.70, 0.22); const RED := Color(1.0, 0.34, 0.27); const INK := Color(0.030, 0.050, 0.078); const TXT := Color(0.93, 0.96, 0.98); const DIM := Color(0.62, 0.70, 0.77); const PANEL := Color(0.035, 0.060, 0.090, 0.80)
static var head: Font = load("res://assets/fonts/head_it.ttf"); static var head_n: Font = load("res://assets/fonts/head.ttf"); static var body: Font = load("res://assets/fonts/body.ttf")
static var inl := 0.0; static var inr := 0.0
static func insets(v: Viewport) -> void:
	"""camera cut-outs and rounded corners, in interface units"""
	var w := v.get_visible_rect().size.x; var s := Vector2(DisplayServer.window_get_size()); var r := Rect2(DisplayServer.get_display_safe_area()); if s.x < 1.0 or r.size.x < s.x * 0.5: return
	inl = clampf(r.position.x * w / s.x, 0.0, 120.0); inr = clampf((s.x - r.end.x) * w / s.x, 0.0, 120.0)
	if Game.tests.has("inset"): inl = float(Game.tests.inset); inr = inl
static func slant(r: Rect2, k := 14.0) -> PackedVector2Array: return PackedVector2Array([r.position + Vector2(k, 0), r.position + Vector2(r.size.x, 0), r.end - Vector2(k, 0), r.position + Vector2(0, r.size.y)])
static func cut(r: Rect2, k := 14.0) -> PackedVector2Array: return PackedVector2Array([r.position + Vector2(k, 0), r.position + Vector2(r.size.x, 0), r.position + Vector2(r.size.x, r.size.y - k), r.end - Vector2(k, 0), r.position + Vector2(0, r.size.y), r.position + Vector2(0, k)])
static func text(c: CanvasItem, f: Font, p: Vector2, s: String, sz: int, col: Color, al := HORIZONTAL_ALIGNMENT_LEFT, w := -1.0, sh := true) -> void:
	"""p is the vertical centre; al relative to p"""
	var asc := f.get_ascent(sz); var h := f.get_height(sz); var tw := f.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, sz).x
	while w > 0.0 and tw > w and sz > 8: sz -= 1; tw = f.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, sz).x; asc = f.get_ascent(sz); h = f.get_height(sz)
	var x := p.x - (tw * 0.5 if al == HORIZONTAL_ALIGNMENT_CENTER else (tw if al == HORIZONTAL_ALIGNMENT_RIGHT else 0.0)); var q := Vector2(x, p.y - h * 0.5 + asc)
	if sh: c.draw_string(f, q + Vector2(1.5, 2.0), s, HORIZONTAL_ALIGNMENT_LEFT, -1, sz, Color(0, 0, 0, 0.55 * col.a))
	c.draw_string(f, q, s, HORIZONTAL_ALIGNMENT_LEFT, -1, sz, col)
static func num(n: int) -> String:
	var s := str(absi(n)); var o := ""
	while s.length() > 3: o = " " + s.right(3) + o; s = s.left(s.length() - 3)
	return ("-" if n < 0 else "") + s + o
static func coin(c: CanvasItem, p: Vector2, r: float) -> void: c.draw_circle(p, r, Color(0.75, 0.46, 0.08)); c.draw_circle(p, r * 0.86, AMBER); c.draw_colored_polygon(star(p, r * 0.52, r * 0.24, 8), Color(0.62, 0.36, 0.04))
static func star(p: Vector2, a: float, b: float, n: int, rot := 0.0) -> PackedVector2Array:
	var o := PackedVector2Array()
	for i in n * 2: var t := PI * i / n + rot; o.append(p + Vector2(cos(t), sin(t)) * (a if i % 2 == 0 else b))
	return o
static func cup(c: CanvasItem, p: Vector2, s: float, col := AMBER) -> void:
	c.draw_colored_polygon(PackedVector2Array([p + Vector2(-0.5, -0.6) * s, p + Vector2(0.5, -0.6) * s, p + Vector2(0.36, 0.06) * s, p + Vector2(0.10, 0.26) * s, p + Vector2(0.10, 0.44) * s, p + Vector2(0.34, 0.60) * s, p + Vector2(-0.34, 0.60) * s, p + Vector2(-0.10, 0.44) * s, p + Vector2(-0.10, 0.26) * s, p + Vector2(-0.36, 0.06) * s]), col); c.draw_arc(p + Vector2(-0.48, -0.30) * s, 0.20 * s, PI * 0.5, PI * 1.5, 10, col, 0.09 * s); c.draw_arc(p + Vector2(0.48, -0.30) * s, 0.20 * s, -PI * 0.5, PI * 0.5, 10, col, 0.09 * s)
class Btn extends Control:
	signal hit
	var label := ""; var sub := ""; var kind := 0; var icon := ""; var sz := 30; var on := false; var off := false; var pr := 0.0; var down := false; var badge := false; var tex: Texture2D; var t := 0.0; var align_left := false; var sw := Color(0, 0, 0, 0); var lock := false; var tl := ""; var tr := ""; var chk := false
	func _init(l := "", k := 0, s := 30) -> void: label = l; kind = k; sz = s; mouse_filter = Control.MOUSE_FILTER_STOP
	func _gui_input(e: InputEvent) -> void:
		if e is InputEventMouseButton and e.button_index == MOUSE_BUTTON_LEFT:
			if e.pressed: down = true
			elif down:
				down = false
				if Rect2(Vector2.ZERO, size).grow(12).has_point(e.position):
					if off: Sfx.play("deny", -6.0)
					else: Sfx.play("tap", -6.0); hit.emit()
			accept_event(); queue_redraw()
	func _process(dt: float) -> void:
		var q := pr; pr = move_toward(pr, 1.0 if down else 0.0, dt * 9.0); t += dt
		if q != pr or kind == 1 or badge: queue_redraw()
	func _draw() -> void:
		var r := Rect2(Vector2.ZERO, size).grow(-3.0 * pr); var a := 0.45 if off else 1.0
		match kind:
			0:
				draw_colored_polygon(Ui.cut(r, 12), Color(0.13, 0.80, 0.78, 0.92 * a) if on else Color(0.050, 0.085, 0.125, 0.86 * a)); if not on: draw_polyline(_loop(Ui.cut(r, 12)), Color(0.35, 0.75, 0.80, 0.30 * a), 1.5, true)
				var c := Ui.INK if on else Color(Ui.TXT, a); var x := size.x * 0.5
				if align_left: Ui.text(self, Ui.head, Vector2(62 if icon != "" else 22, size.y * 0.5), label, sz, c, HORIZONTAL_ALIGNMENT_LEFT, size.x - 74, not on)
				else: Ui.text(self, Ui.head, Vector2(x, size.y * (0.5 if sub == "" else 0.36)), label, sz, c, HORIZONTAL_ALIGNMENT_CENTER, size.x - 22, not on); if sub != "": Ui.text(self, Ui.body, Vector2(x, size.y * 0.72), sub, int(sz * 0.62), Color(c, 0.75 * a), HORIZONTAL_ALIGNMENT_CENTER, size.x - 20, false)
			1:
				var g := 0.5 + 0.5 * sin(t * 3.0); draw_colored_polygon(Ui.slant(r.grow(3 + 3 * g), 26), Color(1.0, 0.62, 0.12, (0.12 + 0.14 * g) * a)); draw_polygon(Ui.slant(r, 24), PackedColorArray([Color(1.0, 0.78, 0.30, a), Color(1.0, 0.74, 0.24, a), Color(0.95, 0.48, 0.08, a), Color(0.98, 0.52, 0.10, a)]))
				var sx := fmod(t * 0.45, 2.4) * size.x; if sx < size.x - 60: draw_colored_polygon(PackedVector2Array([Vector2(sx + 34, r.position.y), Vector2(sx + 58, r.position.y), Vector2(sx + 34, r.end.y), Vector2(sx + 10, r.end.y)]), Color(1, 1, 1, 0.22))
				Ui.text(self, Ui.head, Vector2(size.x * 0.5, size.y * (0.5 if sub == "" else 0.40)), label, sz, Color(0.12, 0.06, 0.01, a), HORIZONTAL_ALIGNMENT_CENTER, size.x - 46, false); if sub != "": Ui.text(self, Ui.body, Vector2(size.x * 0.5, size.y * 0.77), sub, int(sz * 0.46), Color(0.20, 0.10, 0.02, a), HORIZONTAL_ALIGNMENT_CENTER, size.x - 50, false)
			2: draw_colored_polygon(Ui.cut(r, 10), Color(0.10, 0.62, 0.42, 0.95 * a)); Ui.text(self, Ui.head, Vector2(size.x * 0.5, size.y * (0.5 if sub == "" else 0.34)), label, sz, Color(1, 1, 1, a), HORIZONTAL_ALIGNMENT_CENTER, size.x - 20); if sub != "": Ui.coin(self, Vector2(size.x * 0.5 - Ui.body.get_string_size(sub, HORIZONTAL_ALIGNMENT_LEFT, -1, int(sz * 0.8)).x * 0.5 - 8, size.y * 0.70), sz * 0.30); Ui.text(self, Ui.body, Vector2(size.x * 0.5 + 10, size.y * 0.70), sub, int(sz * 0.8), Color(1, 0.95, 0.75, a), HORIZONTAL_ALIGNMENT_CENTER)
			3: draw_circle(size * 0.5, size.x * 0.5 - 2 - 2 * pr, Color(0.03, 0.05, 0.08, 0.72)); draw_arc(size * 0.5, size.x * 0.5 - 3 - 2 * pr, 0, TAU, 40, Color(0.5, 0.8, 0.85, 0.5), 2.0, true)
			4: draw_colored_polygon(Ui.cut(r, 10), Color(0.62, 0.13, 0.12, 0.92 * a)); Ui.text(self, Ui.head, size * 0.5, label, sz, Color(1, 1, 1, a), HORIZONTAL_ALIGNMENT_CENTER, size.x - 20)
		if icon != "": Icons.draw(self, icon, size * 0.5 if kind == 3 else Vector2(34, size.y * 0.5), (size.x * 0.28 if kind == 3 else size.y * 0.27), Ui.INK if on else Ui.TEAL if kind == 0 else Ui.TXT)
		if tex:
			var s := tex.get_size(); var k := minf((size.x - 44) / s.x, (size.y - (34 if tl != "" else 14)) / s.y); draw_texture_rect(tex, Rect2(Vector2(size.x * 0.5 - s.x * k * 0.5, (24 if tl != "" else 7) + (size.y - (32 if tl != "" else 14) - s.y * k) * 0.5), s * k), false, Color(1, 1, 1, 0.45 if lock else 1.0))
		if tl != "": Ui.text(self, Ui.head, Vector2(16, 15), tl, 17, Ui.INK if on else Ui.TXT, HORIZONTAL_ALIGNMENT_LEFT, -1, not on)
		if tr != "": Ui.text(self, Ui.head_n, Vector2(size.x - 14, 15), tr, 15, Ui.INK if on else (Ui.AMBER if lock else Ui.TEAL), HORIZONTAL_ALIGNMENT_RIGHT, -1, not on)
		if chk: Icons.draw(self, "check", Vector2(size.x - 20, 15), 9, Ui.INK if on else Ui.TEAL)
		if sw.a > 0.0:
			draw_colored_polygon(Ui.cut(Rect2(7, 7, size.x - 14, size.y - 14), 9), sw if not lock else Color(sw, 0.35)); draw_colored_polygon(PackedVector2Array([Vector2(16, 7), Vector2(size.x * 0.55, 7), Vector2(7, size.y * 0.55), Vector2(7, 16)]), Color(1, 1, 1, 0.16))
			if lock and tr == "": Ui.coin(self, size * 0.5, 9)
		if badge: draw_circle(Vector2(size.x - 9, 9), 7.0 + sin(t * 5.0), Ui.RED)
	func _loop(p: PackedVector2Array) -> PackedVector2Array: p.append(p[0]); return p
