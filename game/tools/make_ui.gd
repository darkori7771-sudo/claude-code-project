extends SceneTree
# renders weapon icons, the minimap and mode pictures from the real models: godot --script tools/make_ui.gd -- [icons] [map] [modes]
func snap(p: String, vp: Viewport) -> Image:
	for i in 4: await process_frame
	await RenderingServer.frame_post_draw; var im := vp.get_texture().get_image(); if p != "": im.save_png(p)
	return im
func _initialize() -> void:
	var a := OS.get_cmdline_user_args(); var out := ProjectSettings.globalize_path("res://assets/ui/")
	if "icons" in a:
		var v := SubViewport.new(); v.own_world_3d = true; v.transparent_bg = true; v.size = Vector2i(1024, 420); v.msaa_3d = Viewport.MSAA_4X; v.render_target_update_mode = SubViewport.UPDATE_ALWAYS; get_root().add_child(v); var we := WorldEnv.new(); v.add_child(we); we.env.background_mode = Environment.BG_COLOR; we.env.background_color = Color(0, 0, 0, 0); we.env.glow_enabled = false; we.env.fog_enabled = false; we.env.adjustment_enabled = false; we.env.ambient_light_energy = 1.5; we.sun.shadow_enabled = false
		var c := Camera3D.new(); c.projection = Camera3D.PROJECTION_ORTHOGONAL; c.near = 0.01; v.add_child(c); c.position = Vector3(0, 0, 2)
		for id in DB.WEAPONS:
			var g := Models.weapon(id); v.add_child(g); g.rotation.y = -PI / 2; c.size = 0.42 if id not in ["palang", "kord"] else 0.20; var x := -0.1 if id not in ["palang", "kord"] else (0.0 if id == "palang" else -0.04); g.position = Vector3(x, 0.02 if id != "palang" else 0.03, 0); Models.light(Models.meshes(g), Vector2(1.3, 1.0))
			var im: Image = await snap("", v); im = im.get_region(im.get_used_rect()); im.resize(int(360.0 * minf(1.0, im.get_width() / 700.0)), int(360.0 * minf(1.0, im.get_width() / 700.0) * im.get_height() / im.get_width()), Image.INTERPOLATE_LANCZOS); im.save_png(out + "w_%s.png" % id); print(id, " ", im.get_size()); g.free()
		v.queue_free()
	if "map" in a:
		var v := SubViewport.new(); v.own_world_3d = true; v.transparent_bg = true; v.size = Vector2i(1088, 1088); v.render_target_update_mode = SubViewport.UPDATE_ALWAYS; get_root().add_child(v); var m: Node3D = (load("res://scenes/qala.scn") as PackedScene).instantiate(); v.add_child(m); m.get_node("Occluder").queue_free()
		var sh := Shader.new(); sh.code = "shader_type spatial; render_mode unshaded, cull_back; varying vec3 w; void vertex(){ w=(MODEL_MATRIX*vec4(VERTEX,1.)).xyz; } void fragment(){ float h=smoothstep(.15,1.3,w.y); vec3 c=mix(vec3(.10,.15,.20),vec3(.27,.36,.43),h); float g=smoothstep(.0,.25,w.y); ALBEDO=mix(vec3(.12,.18,.235),c,g); }"; var mt := ShaderMaterial.new(); mt.shader = sh
		for q in m.find_children("*", "MeshInstance3D", true, false): q.material_override = mt; if "leaves" in q.name or "ikat" in q.name or "plain" in q.name: q.visible = false
		var c := Camera3D.new(); c.projection = Camera3D.PROJECTION_ORTHOGONAL; c.size = 68; c.near = 0.02; c.far = 8; v.add_child(c); c.look_at_from_position(Vector3(2, 2.9, 0), Vector3(2, 0, 0), Vector3(0, 0, -1)); var im: Image = await snap("", v); im.resize(544, 544, Image.INTERPOLATE_LANCZOS); im.save_png(out + "minimap.png"); print("map ok"); v.queue_free()
	if "modes" in a:
		var w := Node3D.new(); get_root().add_child(w); w.add_child(WorldEnv.new()); w.add_child((load("res://scenes/qala.scn") as PackedScene).instantiate()); var c := Camera3D.new(); c.fov = 46; w.add_child(c); c.make_current(); get_root().size = Vector2i(720, 660)
		var put := func(k: String, p: Vector3, y: float, an: String, at: float, g: String) -> Soldier: var s := Soldier.new(); w.add_child(s); s.setup(k); s.arm(g); s.position = p; s.rotation.y = deg_to_rad(y); s.go(an); s.tree.advance(0.3); s.tree.advance(at); s.tree.active = false; s.light(LightGrid.at(p)); return s
		var L := []; L.append(put.call("a", Vector3(17.7, 0.12, -13.4), 25.0, "plant", 0.2, "barq")); L.append(put.call("a", Vector3(20.4, 0.12, -12.6), 200.0, "crouch", 0.4, "sher")); var b := Models.item("bomb"); w.add_child(b); b.position = Vector3(17.55, 0.13, -14.05); b.rotation.y = 0.5; Models.light(Models.meshes(b), LightGrid.at(b.position)); c.look_at_from_position(Vector3(15.6, 1.15, -15.9), Vector3(18.4, 0.85, -13.2)); await snap(out + "mode_bomb.png", get_root())
		for s in L: s.queue_free()
		b.queue_free(); L = []; L.append(put.call("b", Vector3(-1.6, 0, 7.2), 12.0, "run_f", 0.12, "barq")); L.append(put.call("b", Vector3(0.4, 0, 8.4), 5.0, "idle", 0.3, "mor")); L.append(put.call("b", Vector3(-3.2, 0, 8.8), 20.0, "crouch", 0.3, "uqob")); c.look_at_from_position(Vector3(-2.9, 1.1, 3.6), Vector3(-1.2, 1.15, 8.0)); await snap(out + "mode_tdm.png", get_root())
		for s in L: s.queue_free()
		L = []; L.append(put.call("a", Vector3(20.6, 0, 6.6), -20.0, "run_f", 0.30, "sher")); L.append(put.call("b", Vector3(23.2, 0, 9.4), 40.0, "run_l", 0.2, "tufon")); L.append(put.call("a", Vector3(18.6, 0, 11.2), -30.0, "idle", 0.1, "mor")); c.look_at_from_position(Vector3(21.6, 1.05, 3.0), Vector3(21.0, 1.2, 8.0)); await snap(out + "mode_ffa.png", get_root()); print("modes ok")
	quit()
