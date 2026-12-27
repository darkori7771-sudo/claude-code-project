extends SceneTree
# godot --script tools/modelshot.gd -- out.png name1,name2 [dist] [yaw] [pitch]
func _initialize() -> void:
	var a := OS.get_cmdline_user_args(); var w := Node3D.new(); get_root().add_child(w); var we := WorldEnv.new(); w.add_child(we); we.env.background_mode = Environment.BG_COLOR; we.env.background_color = Color(0.10, 0.12, 0.15)
	var names := a[1].split(","); var y := 0.0; var gap := float(a[2]) if a.size() > 2 else 0.24
	for n in names:
		var r := Node3D.new(); w.add_child(r); r.position.y = -y; y += gap
		var s: Node3D = (load("res://assets/models/%s.glb" % n) as PackedScene).instantiate(); r.add_child(s); s.rotation_degrees.y = float(a[3]) if a.size() > 3 else -90.0
		var m := ShaderMaterial.new(); m.shader = load("res://shaders/dyn.gdshader"); m.set_shader_parameter("alb", load("res://assets/models/%s_a.webp" % n)); m.set_shader_parameter("nrm", load("res://assets/models/%s_n.jpg" % n))
		for c in s.find_children("*", "MeshInstance3D", true, false):
			if c.name == "lens": c.visible = false
			else: c.material_override = m
	var c := Camera3D.new(); c.projection = Camera3D.PROJECTION_ORTHOGONAL; c.size = gap * names.size() * 1.02; c.near = 0.01; w.add_child(c); var p := deg_to_rad(float(a[4]) if a.size() > 4 else 14.0); var mid := Vector3(0, -(y - gap) / 2, 0); c.look_at_from_position(mid + Vector3(0, sin(p), cos(p)) * 3, mid); c.make_current()
	for k in 4: await process_frame
	await RenderingServer.frame_post_draw; get_root().get_texture().get_image().save_png(a[0]); quit()
