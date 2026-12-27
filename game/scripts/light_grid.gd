class_name LightGrid
extends RefCounted
# Baked light 1.2 m above the ground, used to light everything that moves.
static var img: Image
static func at(p: Vector3) -> Vector2:
	if img == null: img = (load("res://assets/map/probe.png") as Texture2D).get_image(); if img.is_compressed(): img.decompress()
	var u := clampf((p.x + 32.0) / 64.0, 0.0, 0.999) * img.get_width() - 0.5; var v := clampf((p.z + 30.0) / 64.0, 0.0, 0.999) * img.get_height() - 0.5
	var x := int(floor(u)); var y := int(floor(v)); var fx := u - x; var fy := v - y; var m := img.get_width() - 1; var x1 := clampi(x + 1, 0, m); var y1 := clampi(y + 1, 0, m); x = clampi(x, 0, m); y = clampi(y, 0, m)
	var c := img.get_pixel(x, y).lerp(img.get_pixel(x1, y), fx).lerp(img.get_pixel(x, y1).lerp(img.get_pixel(x1, y1), fx), fy); var l := (c.r * c.r + c.g * c.g + c.b * c.b) / 3.0 * 2.5
	return Vector2(clampf(l / 0.50, 0.10, 1.25), c.a)       # x ambient, y sun
