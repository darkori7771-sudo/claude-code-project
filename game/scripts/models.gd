class_name Models
extends RefCounted
# Loads generated models and shares their materials.
static var mats := {}; static var scenes := {}
static func mat(n: String, vm := false, tint := Color(1, 1, 1)) -> ShaderMaterial:
	var k := "%s|%s|%s" % [n, vm, tint.to_html()]
	if not mats.has(k):
		var m := ShaderMaterial.new(); m.shader = load("res://shaders/vm.gdshader" if vm else "res://shaders/dyn.gdshader"); m.set_shader_parameter("alb", load("res://assets/models/%s_a.webp" % n)); m.set_shader_parameter("nrm", load("res://assets/models/%s_n.jpg" % n)); m.set_shader_parameter("tint", Vector3(tint.r, tint.g, tint.b)); mats[k] = m
	return mats[k]
static func scene(n: String) -> Node3D:
	if not scenes.has(n): scenes[n] = load("res://assets/models/%s.glb" % n)
	return (scenes[n] as PackedScene).instantiate()
static func meshes(r: Node) -> Array[MeshInstance3D]:
	var o: Array[MeshInstance3D] = []
	for c in r.find_children("*", "MeshInstance3D", true, false): o.append(c)
	return o
static func weapon(id: String, vm := false, skin := 0) -> Node3D:
	var r := scene("w_" + id); var b: Color = DB.WEAPONS[id].tint; var s: Color = DB.SKINS[skin].tint; var m := mat("w_" + id, vm, Color(b.r * s.r, b.g * s.g, b.b * s.b))
	for c in meshes(r):
		if c.name == "lens": c.visible = false
		c.material_override = m; c.layers = 2 if vm else 1; c.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF if vm else GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	return r
static func item(n: String, vm := false) -> Node3D:
	var r := scene("items"); var o := Node3D.new()
	for c in meshes(r):
		if c.name == n: c.owner = null; c.get_parent().remove_child(c); c.material_override = mat("items", vm); c.layers = 2 if vm else 1; o.add_child(c)
	r.free(); return o
static func light(list: Array[MeshInstance3D], l: Vector2) -> void:
	for m in list: m.set_instance_shader_parameter("amb", l.x); m.set_instance_shader_parameter("sunv", l.y)
