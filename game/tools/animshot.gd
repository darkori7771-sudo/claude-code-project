extends SceneTree
# godot --script tools/animshot.gd -- out.png "a:idle:0.2:yaw,b:run_f:0.1:yaw,..." [camera height]
func mk(n: String) -> ShaderMaterial: var m := ShaderMaterial.new(); m.shader = load("res://shaders/dyn.gdshader"); m.set_shader_parameter("alb", load("res://assets/models/%s_a.webp" % n)); m.set_shader_parameter("nrm", load("res://assets/models/%s_n.jpg" % n)); return m
func _initialize() -> void:
	var a := OS.get_cmdline_user_args(); var w := Node3D.new(); get_root().add_child(w); var we := WorldEnv.new(); w.add_child(we)
	var fl := MeshInstance3D.new(); var pm := PlaneMesh.new(); pm.size = Vector2(60, 60); fl.mesh = pm; var fm := StandardMaterial3D.new(); fm.albedo_color = Color(.55, .48, .40); fl.material_override = fm; w.add_child(fl)
	var l := a[1].split(","); var x := 0.0; var sks := []
	for s in l:
		var p := s.split(":"); var o: Node3D = (load("res://assets/models/soldier_%s.glb" % p[0]) as PackedScene).instantiate(); w.add_child(o); o.position.x = x; x += 1.25; o.rotation_degrees.y = float(p[3]) if p.size() > 3 else 150.0
		var sk: Skeleton3D = o.find_children("*", "Skeleton3D", true, false)[0]; for c in sk.find_children("*", "MeshInstance3D", true, false): c.material_override = mk("soldier_" + p[0])
		var ba := BoneAttachment3D.new(); sk.add_child(ba); ba.bone_name = "weapon";  var g: Node3D = (load("res://assets/models/w_%s.glb" % (p[4] if p.size() > 4 else "barq")) as PackedScene).instantiate(); ba.add_child(g); g.transform = Transform3D(Basis(Vector3.RIGHT, PI / 2), Vector3.ZERO); for c in g.find_children("*", "MeshInstance3D", true, false): c.material_override = mk("w_" + (p[4] if p.size() > 4 else "barq"))
		var ap: AnimationPlayer = o.find_children("*", "AnimationPlayer", true, false)[0]
		if s == l[0]: print(ap.get_animation_list()); print("weapon rest ", sk.get_bone_global_rest(sk.find_bone("weapon")))
		ap.play(p[1]); ap.seek(float(p[2]), true); ap.speed_scale = 0.0; sks.append([p[1], sk])
	var c := Camera3D.new(); c.fov = 20; w.add_child(c); c.look_at_from_position(Vector3((x - 1.25) / 2, float(a[2]) if a.size() > 2 else 1.5, 2.2 + x * 1.02), Vector3((x - 1.25) / 2, .92, 0)); c.make_current()
	for k in 5: await process_frame
	for q in sks: print(q[0], " hips ", q[1].get_bone_global_pose(q[1].find_bone("hips")).origin)
	await RenderingServer.frame_post_draw; get_root().get_texture().get_image().save_png(a[0]); quit()
