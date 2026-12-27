extends SceneTree
# godot --headless --script tools/build_map.gd : turns the exported geometry into a ready scene
const GLOSS = {"tile": 1.0, "dome": 1.0, "metal": 0.4}
var mats := {}
func tex(p: String) -> Texture2D: return load(p) if ResourceLoader.exists(p) else null
func mat_for(base: String, atlas: String) -> Material:
	var key := base + "_" + atlas
	if mats.has(key): return mats[key]
	var m := ShaderMaterial.new()
	match base:
		"leaves": m.shader = load("res://shaders/leaf.gdshader"); m.set_shader_parameter("alb", tex("res://assets/tex/leaves_a.webp"))
		"water":
			m.shader = load("res://shaders/water.gdshader"); m.set_shader_parameter("sky", tex("res://assets/tex/sky.jpg")); m.set_shader_parameter("noise", tex("res://assets/tex/clay_n.jpg"))
		"emit":
			var s := StandardMaterial3D.new(); s.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED; s.albedo_color = Color(2.6, 1.75, 0.85); s.resource_name = "emit"; mats[key] = s
			ResourceSaver.save(s, "res://assets/mat/%s.tres" % key); s.take_over_path("res://assets/mat/%s.tres" % key); return s
		"plain", "burlap", "metal":
			m.shader = load("res://shaders/vlit.gdshader"); m.set_shader_parameter("has_tex", 0.0 if base == "plain" else 1.0)
			if base != "plain": m.set_shader_parameter("alb", tex("res://assets/tex/%s_a.webp" % base))
		"decalA", "decalB":
			m.shader = load("res://shaders/decal.gdshader"); m.set_shader_parameter("alb", tex("res://assets/tex/%s_a.webp" % base)); m.set_shader_parameter("lm", tex("res://assets/map/%s.webp" % atlas)); m.render_priority = 1
		_:
			m.shader = load("res://shaders/static.gdshader"); m.set_shader_parameter("alb", tex("res://assets/tex/%s_a.webp" % base)); var n := tex("res://assets/tex/%s_n.jpg" % base)
			m.set_shader_parameter("nrm", n if n else tex("res://assets/tex/ikat1_n.jpg")); m.set_shader_parameter("lm", tex("res://assets/map/%s.webp" % atlas)); m.set_shader_parameter("gloss", GLOSS.get(base, 0.0)); m.set_shader_parameter("bump", 1.0 if n else 0.3)
	m.resource_name = key
	ResourceSaver.save(m, "res://assets/mat/%s.tres" % key); m.take_over_path("res://assets/mat/%s.tres" % key); mats[key] = m
	return m
func _initialize() -> void:
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://assets/mat"))
	var src: Node = (load("res://assets/map/qala.glb") as PackedScene).instantiate()
	var root := Node3D.new(); root.name = "Qala"
	var geo := Node3D.new(); geo.name = "Geo"; root.add_child(geo); geo.owner = root
	var tris := 0
	for c in src.get_children():
		if c is MeshInstance3D and c.name != "occ":
			var parts := String(c.name).split("__"); var atlas := parts[0]; var base := parts[1] if parts[0].begins_with("lm") else parts[0]
			if not parts[0].begins_with("lm"): atlas = "x"
			var mi := MeshInstance3D.new(); mi.name = c.name; mi.mesh = c.mesh; mi.transform = c.transform; mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; mi.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
			mi.set_surface_override_material(0, mat_for(base, atlas)); geo.add_child(mi); mi.owner = root
			tris += c.mesh.surface_get_array_index_len(0) / 3
		elif c.name == "occ":
			var a: Array = c.mesh.surface_get_arrays(0); var oc := ArrayOccluder3D.new(); oc.set_arrays(a[Mesh.ARRAY_VERTEX], a[Mesh.ARRAY_INDEX]); var oi := OccluderInstance3D.new(); oi.name = "Occluder"; oi.occluder = oc; root.add_child(oi); oi.owner = root
		elif c is StaticBody3D:
			var b := StaticBody3D.new(); b.name = "World"; b.collision_layer = 1; b.collision_mask = 0
			for s in c.get_children(): var cs := CollisionShape3D.new(); cs.shape = s.shape; cs.name = "Shape"; b.add_child(cs)
			root.add_child(b); b.owner = root
			for s in b.get_children(): s.owner = root
	get_root().add_child(root)
	await process_frame
	var nm := NavigationMesh.new(); nm.cell_size = 0.15; nm.cell_height = 0.10; nm.agent_radius = 0.45; nm.agent_height = 1.7; nm.agent_max_climb = 0.3; nm.agent_max_slope = 48.0; nm.region_min_size = 24.0; nm.geometry_parsed_geometry_type = NavigationMesh.PARSED_GEOMETRY_STATIC_COLLIDERS; nm.geometry_collision_mask = 1; nm.filter_baking_aabb = AABB(Vector3(-31, -0.5, -30), Vector3(61, 3.2, 63)); nm.edge_max_error = 1.1
	var sg := NavigationMeshSourceGeometryData3D.new(); NavigationServer3D.parse_source_geometry_data(nm, sg, root); NavigationServer3D.bake_from_source_geometry_data(nm, sg)
	print("nav polygons ", nm.get_polygon_count(), " verts ", nm.get_vertices().size())
	var nr := NavigationRegion3D.new(); nr.name = "Nav"; nr.navigation_mesh = nm; root.add_child(nr); nr.owner = root
	get_root().remove_child(root)
	var ps := PackedScene.new(); ps.pack(root); var e := ResourceSaver.save(ps, "res://scenes/qala.scn", ResourceSaver.FLAG_COMPRESS)
	print("map saved err=", e, " meshes=", geo.get_child_count(), " tris=", tris, " materials=", mats.size())
	quit()
