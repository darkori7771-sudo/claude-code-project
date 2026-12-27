class_name Surf
extends RefCounted
# What the floor is made of, for footsteps and falls. Made by tools/make_surf.gd.
const NAMES := ["stone", "soil", "wood", "rug", "stone"]
static var img: Image
static func at(p: Vector3) -> String:
	if img == null: img = (load("res://assets/map/surf.png") as Texture2D).get_image()
	var c := img.get_pixel(clampi(int((p.x + 32.0) * 4.0), 0, 255), clampi(int((p.z + 30.0) * 4.0), 0, 255))
	return NAMES[clampi(roundi((c.g if p.y > c.b * 8.0 else c.r) * 5.1), 0, 4)]
