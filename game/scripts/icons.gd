class_name Icons
extends RefCounted
# Vector icons, no image files.
static func draw(c: CanvasItem, n: String, p: Vector2, s: float, col: Color) -> void:
	var L := func(a: Array, w := 0.16) -> void: c.draw_polyline(_pts(a, p, s), col, w * s, true)
	var P := func(a: Array, k := col) -> void: c.draw_colored_polygon(_pts(a, p, s), k)
	match n:
		"fire":
			for i in 3: var x := -0.55 + i * 0.55; P.call([x - 0.17, 0.72, x - 0.17, -0.25, x, -0.80, x + 0.17, -0.25, x + 0.17, 0.72])
		"ads": c.draw_arc(p, s * 0.72, 0, TAU, 32, col, s * 0.13, true); for a in 4: var d := Vector2.from_angle(a * PI / 2); c.draw_line(p + d * s * 0.42, p + d * s * 1.0, col, s * 0.14, true)
		"reload": c.draw_arc(p, s * 0.70, -PI * 0.35, PI * 1.20, 28, col, s * 0.17, true); var e := p + Vector2.from_angle(-PI * 0.35) * s * 0.70; c.draw_colored_polygon(PackedVector2Array([e + Vector2(-0.42, -0.18) * s, e + Vector2(0.20, -0.36) * s, e + Vector2(0.10, 0.30) * s]), col)
		"jump": L.call([-0.55, 0.05, 0, -0.55, 0.55, 0.05], 0.20); L.call([-0.55, 0.60, 0, 0.0, 0.55, 0.60], 0.20)
		"crouch": L.call([-0.55, -0.55, 0, 0.0, 0.55, -0.55], 0.20); L.call([-0.60, 0.50, 0.60, 0.50], 0.20)
		"nade": c.draw_circle(p + Vector2(-0.06, 0.18) * s, s * 0.52, col); P.call([-0.24, -0.62, 0.12, -0.62, 0.12, -0.28, -0.24, -0.28]); L.call([0.10, -0.58, 0.50, -0.36, 0.58, 0.10], 0.13)
		"smoke": for q in [[-0.38, 0.12, 0.36], [0.12, -0.16, 0.44], [0.46, 0.22, 0.30], [0.02, 0.26, 0.36]]: c.draw_circle(p + Vector2(q[0], q[1]) * s, q[2] * s, col)
		"med": P.call([-0.22, -0.70, 0.22, -0.70, 0.22, -0.22, 0.70, -0.22, 0.70, 0.22, 0.22, 0.22, 0.22, 0.70, -0.22, 0.70, -0.22, 0.22, -0.70, 0.22, -0.70, -0.22, -0.22, -0.22])
		"bomb": P.call([-0.62, -0.10, 0.62, -0.10, 0.62, 0.55, -0.62, 0.55]); L.call([-0.30, -0.10, -0.30, -0.45, 0.20, -0.45, 0.20, -0.70], 0.12); c.draw_circle(p + Vector2(0.20, -0.74) * s, s * 0.13, col)
		"knife": P.call([-0.75, 0.62, -0.55, 0.78, 0.02, 0.18, -0.14, 0.02]); P.call([-0.10, 0.10, 0.08, 0.20, 0.72, -0.44, 0.80, -0.82, 0.42, -0.66])
		"gun": P.call([-0.85, -0.30, 0.85, -0.30, 0.85, -0.02, 0.10, -0.02, 0.10, 0.10, -0.22, 0.10, -0.38, 0.62, -0.70, 0.62, -0.58, 0.02, -0.85, 0.02])
		"task": L.call([-0.60, -0.70, 0.60, -0.70, 0.60, 0.75, -0.60, 0.75, -0.60, -0.70], 0.13); L.call([-0.32, 0.02, -0.08, 0.28, 0.36, -0.26], 0.17)
		"stats": for i in 3: var h: float = [0.55, 1.0, 1.4][i]; P.call([-0.65 + i * 0.48, 0.70, -0.65 + i * 0.48, 0.70 - h, -0.32 + i * 0.48, 0.70 - h, -0.32 + i * 0.48, 0.70])
		"gear": c.draw_colored_polygon(Ui.star(p, s * 0.86, s * 0.60, 8), col); c.draw_circle(p, s * 0.28, Color(0.04, 0.07, 0.10))
		"back": L.call([0.25, -0.62, -0.35, 0, 0.25, 0.62], 0.22)
		"pause": P.call([-0.45, -0.55, -0.12, -0.55, -0.12, 0.55, -0.45, 0.55]); P.call([0.12, -0.55, 0.45, -0.55, 0.45, 0.55, 0.12, 0.55])
		"gift": P.call([-0.65, -0.10, 0.65, -0.10, 0.65, 0.70, -0.65, 0.70]); P.call([-0.75, -0.42, 0.75, -0.42, 0.75, -0.18, -0.75, -0.18]); L.call([-0.32, -0.75, 0, -0.42, 0.32, -0.75], 0.14)
		"check": L.call([-0.70, 0.05, -0.20, 0.55, 0.75, -0.55], 0.26)
		"skull": c.draw_circle(p + Vector2(0, -0.16) * s, s * 0.58, col); P.call([-0.32, 0.20, 0.32, 0.20, 0.26, 0.66, -0.26, 0.66]); var k := Color(0.03, 0.05, 0.08, 0.95); c.draw_circle(p + Vector2(-0.23, -0.12) * s, s * 0.16, k); c.draw_circle(p + Vector2(0.23, -0.12) * s, s * 0.16, k)
		"head": c.draw_circle(p, s * 0.55, col); c.draw_arc(p, s * 0.85, 0, TAU, 24, col, s * 0.10, true)
static func _pts(a: Array, p: Vector2, s: float) -> PackedVector2Array:
	var q := PackedVector2Array()
	for i in range(0, a.size(), 2): q.append(p + Vector2(a[i], a[i + 1]) * s)
	return q
