extends SceneTree
# renders still views: godot --script tools/shot.gd -- out_prefix "x,y,z>tx,ty,tz>fov;..."
func _initialize() -> void:
	var a := OS.get_cmdline_user_args(); var w := Node3D.new(); get_root().add_child(w)
	w.add_child(WorldEnv.new()); w.add_child((load("res://scenes/qala.scn") as PackedScene).instantiate())
	var c := Camera3D.new(); c.near = 0.05; c.far = 300; w.add_child(c); c.make_current(); var i := 0
	for v in a[1].split(";"):
		var p := v.split(">"); var f := func(s: String) -> Vector3: var q := s.split_floats(","); return Vector3(q[0], q[1], q[2])
		c.fov = float(p[2]); c.look_at_from_position(f.call(p[0]), f.call(p[1])); for k in 3: await process_frame
		await RenderingServer.frame_post_draw; get_root().get_texture().get_image().save_png("%s_%d.png" % [a[0], i]); i += 1
	print("draw calls ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME), " prims ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME)); quit()
