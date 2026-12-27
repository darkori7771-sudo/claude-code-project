extends SceneTree
func _initialize() -> void:
	var v := SubViewport.new(); v.own_world_3d = true; v.transparent_bg = true; v.size = Vector2i(864, 864); v.msaa_3d = Viewport.MSAA_4X; v.render_target_update_mode = SubViewport.UPDATE_ALWAYS; get_root().add_child(v); var we := WorldEnv.new(); v.add_child(we); we.env.background_mode = Environment.BG_COLOR; we.env.background_color = Color(0, 0, 0, 0); we.env.glow_enabled = false; we.env.fog_enabled = false; we.env.adjustment_enabled = false; we.env.ambient_light_energy = 1.0; we.sun.shadow_enabled = false
	var s := Soldier.new(); v.add_child(s); s.setup("b"); s.arm("barq"); s.go("idle"); s.rotation.y = deg_to_rad(208); s.aim.on = false; s.light(Vector2(1.25, 1.0)); var c := Camera3D.new(); c.fov = 25; v.add_child(c); c.look_at_from_position(Vector3(0.10, 1.50, 2.75), Vector3(0.02, 1.43, 0)); c.current = true
	for i in 14: await process_frame
	await RenderingServer.frame_post_draw; v.get_texture().get_image().save_png(OS.get_cmdline_user_args()[0]); quit()
