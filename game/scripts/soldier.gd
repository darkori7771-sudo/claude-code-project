class_name Soldier
extends Node3D
# Third-person body: animation blending, aim, weapon in hands.
class AimMod extends SkeletonModifier3D:
	var pitch := 0.0; var twist := 0.0; var recoil := 0.0; var jolt := Vector3.ZERO; var on := true; var b1 := -1; var b2 := -1; var b3 := -1
	func _process_modification_with_delta(_d: float) -> void: _run()
	func _run() -> void:
		var sk := get_skeleton(); if sk == null or not on: return
		if b1 < 0: b1 = sk.find_bone("spine"); b2 = sk.find_bone("chest"); b3 = sk.find_bone("head")
		for b in [b1, b2]: var g := sk.get_bone_global_pose(b); var r := Basis(Vector3.UP, twist * 0.5 + jolt.y * 0.5) * Basis(Vector3.RIGHT, pitch * 0.5 + recoil * 0.4 + jolt.x * 0.5) * Basis(Vector3.BACK, jolt.z * 0.5); g.basis = r * g.basis; sk.set_bone_global_pose(b, g)
var body: Node3D; var sk: Skeleton3D; var ap: AnimationPlayer; var tree: AnimationTree; var aim: AimMod; var hold: BoneAttachment3D; var gun: Node3D; var gun_id := ""; var ms: Array[MeshInstance3D] = []; var gms: Array[MeshInstance3D] = []; var muzzle := Vector3(0, 0.02, -0.55); var state := ""; var look := "a"; var tr: AnimationNodeTransition; var phase := 0.0; var jv := Vector3.ZERO; var legs := 0.0; var dead := false; var vis: VisibleOnScreenNotifier3D; var bombm: Node3D; var blob: MeshInstance3D; var loose: RigidBody3D; static var bm: ShaderMaterial
static func _blob_mat() -> ShaderMaterial:
	if bm == null: bm = ShaderMaterial.new(); bm.shader = load("res://shaders/blob.gdshader")
	return bm
const LOCO := ["idle", "run_f", "sprint", "run_b", "run_l", "run_r", "crouch", "crouch_walk", "jump", "plant", "lobby", "death_b0", "death_b1", "death_b2", "death_f0", "death_f1", "death_r", "death_l", "death_run0", "death_run1", "death_h0", "death_h1", "death_c"]
# where the farthest part of the body comes to rest (x right, y forward, m) and when it hits the ground (s)
const FALL := {"death_b0": [Vector2(-0.46, -1.53), 0.70], "death_b1": [Vector2(-0.69, -1.29), 0.60], "death_b2": [Vector2(-0.40, -1.25), 0.53], "death_f0": [Vector2(1.28, 1.50), 0.97], "death_f1": [Vector2(0.87, 1.61), 1.05], "death_r": [Vector2(1.88, 0.35), 1.12], "death_l": [Vector2(-1.50, -0.36), 0.57], "death_run0": [Vector2(0.22, 3.27), 0.52], "death_run1": [Vector2(0.55, 3.23), 0.60], "death_h0": [Vector2(0.09, -0.90), 0.47], "death_h1": [Vector2(0.14, -0.77), 0.53], "death_c": [Vector2(-0.91, -0.76), 0.43]}
# moments of the cycle when a boot meets the ground
const STRIKE := {"run_f": Vector2(0.30, 0.75), "sprint": Vector2(0.21, 0.68), "run_b": Vector2(0.45, 0.95), "run_r": Vector2(0.30, 0.70), "run_l": Vector2(0.30, 0.70), "crouch_walk": Vector2(0.14, 0.59)}
func setup(kind: String) -> void:
	look = kind
	for c in get_children(): c.queue_free()
	if is_instance_valid(loose): loose.queue_free()
	loose = null; body = Models.scene("soldier_" + kind); add_child(body); sk = body.find_children("*", "Skeleton3D", true, false)[0]; ap = body.find_children("*", "AnimationPlayer", true, false)[0]; ms = Models.meshes(sk); gun = null; gun_id = ""; dead = false; state = ""
	for m in ms: m.material_override = Models.mat("soldier_" + kind); m.extra_cull_margin = 0.6
	for n in ["idle", "run_f", "sprint", "run_b", "run_l", "run_r", "crouch", "crouch_walk", "plant", "lobby"]: ap.get_animation(n).loop_mode = Animation.LOOP_LINEAR
	aim = AimMod.new(); sk.add_child(aim); hold = BoneAttachment3D.new(); hold.bone_name = "weapon"; sk.add_child(hold)
	var bt := AnimationNodeBlendTree.new(); tr = AnimationNodeTransition.new(); tr.xfade_time = 0.18; tr.input_count = LOCO.size(); bt.add_node("t", tr)
	for i in LOCO.size(): var a := AnimationNodeAnimation.new(); a.animation = LOCO[i]; tr.set_input_name(i, LOCO[i]); tr.set_input_reset(i, LOCO[i].begins_with("death") or LOCO[i] == "jump"); bt.add_node(LOCO[i], a); bt.connect_node("t", i, LOCO[i])
	var ts := AnimationNodeTimeScale.new(); bt.add_node("ts", ts); bt.connect_node("ts", 0, "t"); var ra := AnimationNodeAnimation.new(); ra.animation = "reload"; bt.add_node("rl", ra); var rs := AnimationNodeTimeScale.new(); bt.add_node("rs", rs); bt.connect_node("rs", 0, "rl"); var os := AnimationNodeOneShot.new(); os.fadein_time = 0.15; os.fadeout_time = 0.2; os.filter_enabled = true
	var root := String(ap.get_node(ap.root_node).get_path_to(sk)); for b in ["weapon", "clav_r", "uarm_r", "farm_r", "hand_r", "clav_l", "uarm_l", "farm_l", "hand_l", "head", "neck"]: os.set_filter_path(NodePath(root + ":" + b), true)
	bt.add_node("os", os); bt.connect_node("os", 0, "ts"); bt.connect_node("os", 1, "rs"); bt.connect_node("output", 0, "os")
	tree = AnimationTree.new(); body.add_child(tree); tree.anim_player = tree.get_path_to(ap); tree.root_node = tree.get_path_to(ap.get_node(ap.root_node)); tree.tree_root = bt; tree.active = true
	blob = MeshInstance3D.new(); var bq := QuadMesh.new(); bq.size = Vector2(1.25, 1.25); bq.orientation = PlaneMesh.FACE_Y; blob.mesh = bq; blob.material_override = _blob_mat(); blob.position.y = 0.03; blob.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; add_child(blob)
	vis = VisibleOnScreenNotifier3D.new(); vis.aabb = AABB(Vector3(-0.9, -0.1, -0.9), Vector3(1.8, 2.1, 1.8)); add_child(vis)
func arm(id: String, skin := 0) -> void:
	if id == gun_id: return
	if gun: gun.queue_free()
	gun_id = id; gun = Models.weapon(id, false, skin); gun.transform = Transform3D(Basis(Vector3.RIGHT, PI / 2), Vector3.ZERO); hold.add_child(gun); gms = Models.meshes(gun); var s := gun.find_child("s_muzzle", true, false); muzzle = s.position if s else Vector3(0, 0, -0.2)
	if id == "kord": gun.transform.basis = Basis(Vector3.RIGHT, PI / 2) * Basis(Vector3.RIGHT, 0.5)
func muzzle_p() -> Vector3: return gun.global_transform * muzzle if gun else global_position + Vector3.UP * 1.4
func go(s: String, speed := 1.0) -> void:
	if dead: return
	if s != state: state = s; tree.set("parameters/t/transition_request", s)
	tree.set("parameters/ts/scale", speed)
func reload_anim(t: float) -> void:
	if not dead: tree.set("parameters/rs/scale", 2.0 / maxf(t, 0.5)); tree.set("parameters/os/request", AnimationNodeOneShot.ONE_SHOT_REQUEST_FIRE)
func move(v: Vector3, crouch: float, on_floor: bool, face: float, dt: float, alert := true) -> bool:
	"""v world velocity, face yaw of the aim; not alert: rifle lowered, plain running. Returns true when a boot hits the ground"""
	if dead: return false
	var loc := v.rotated(Vector3.UP, -face); var sp := Vector2(loc.x, loc.z).length(); var want := 0.0
	if not on_floor: go("jump")
	elif sp < 0.5: go("crouch" if crouch > 0.5 else "idle")
	else:
		var a := atan2(loc.x, -loc.z)                     # 0 forward, + right
		if crouch > 0.5: go("crouch_walk", clampf(sp / 2.05, 0.6, 1.5) * (-1.0 if absf(a) > 2.0 else 1.0)); want = clampf(-a, -0.8, 0.8) if absf(a) < 2.0 else clampf(-wrapf(a + PI, -PI, PI), -0.6, 0.6)
		elif absf(a) < 0.95:
			if alert or sp < 3.0: go("run_f", maxf(sp / 4.8, 0.6))
			else: go("sprint", sp / 5.2)
			want = -a
		elif absf(a) > 2.2: go("run_b", maxf(sp / 3.3, 0.6)); want = -wrapf(a + PI, -PI, PI)
		elif a > 0: go("run_r", maxf(sp / 4.2, 0.6)); want = -(a - PI / 2)
		else: go("run_l", maxf(sp / 4.2, 0.6)); want = -(a + PI / 2)
	jv += (-aim.jolt * 230.0 - jv * 17.0) * minf(dt, 0.03); aim.jolt += jv * minf(dt, 0.03)
	legs = lerpf(legs, want, 1.0 - exp(-dt * 10.0)); body.rotation.y = legs; aim.twist = lerpf(aim.twist, 0.0 if state == "sprint" else -legs, 1.0 - exp(-dt * 12.0)); aim.recoil = move_toward(aim.recoil, 0.0, dt * 1.2)
	if not STRIKE.has(state) or not tree.active: return false
	var len: float = tree.get("parameters/%s/current_length" % state); var ph := fposmod(float(tree.get("parameters/%s/current_position" % state)) / maxf(len, 0.01), 1.0); var hit := false
	for s in [STRIKE[state].x, STRIKE[state].y]: if (phase < s and ph >= s) or (ph < phase and (s <= ph or s > phase)): hit = true
	phase = ph; return hit and sp > 1.0
func flinch(shot: Vector3, power: float) -> void:
	"""the bullet pushes the chest; the body swings back like on a spring"""
	var d := global_transform.basis.orthonormalized().inverse() * shot; jv += Vector3(d.z * 5.2, randf_range(-1.6, 1.6), -d.x * 4.4) * clampf(power, 0.35, 1.3)
func die(shot: Vector3, v: Vector3, head: bool, low: bool, ar) -> void:
	"""shot: flight of the bullet, v: own velocity. Chooses a fall that has room, lets the body slide a little and rest on the real floor"""
	var b := global_transform.basis.orthonormalized(); var d := b.inverse() * shot; var m := b.inverse() * v; var sp := Vector2(m.x, m.z).length(); var ahead := sp > 3.0 and absf(atan2(m.x, -m.z)) < 0.95; var want: Array[String] = []
	if low: want = ["death_c"]
	elif ahead: want = ["death_run0", "death_run1"]
	elif head: want = ["death_h0", "death_h1"]
	elif absf(d.x) > absf(d.z) * 1.2: want = ["death_r" if d.x > 0.0 else "death_l"]
	elif d.z > 0.0: want = ["death_b0", "death_b1", "death_b2"]
	else: want = ["death_f0", "death_f1"]
	want.shuffle(); var rest: Array[String] = ["death_h0", "death_h1", "death_b2", "death_l", "death_b1", "death_f1", "death_r"]; rest.shuffle(); want.append_array(rest); var o := global_position + Vector3.UP * 0.5; var kind := "death_h1"; var turn := legs if ahead else 0.0; var end := Vector3.ZERO
	for k in want:
		var f: Vector2 = FALL[k][0]; var g := b * (Basis(Vector3.UP, turn) * Vector3(f.x, 0, -f.y)); if not (ar.ray(o, o + g + g.normalized() * 0.2) as Dictionary).is_empty(): continue
		kind = k; end = g * 0.55; break
	body.rotation.y = turn; tr.xfade_time = 0.10; go(kind); var off := Vector3.ZERO
	if not kind.begins_with("death_run"):
		var s := Vector3(v.x, 0, v.z) * 0.15
		if s.length() > 0.1 and (ar.ray(o, o + end + s + s.normalized() * 0.5) as Dictionary).is_empty(): off = s
	var fl: Dictionary = ar.ray(global_position + end + off + Vector3.UP * 0.9, global_position + end + off + Vector3.DOWN * 2.5); var dy := clampf(fl.position.y - global_position.y, -2.4, 0.5) if not fl.is_empty() else 0.0
	var tw := create_tween().set_parallel(true); var l := b.inverse() * off; var hit: float = FALL[kind][1]
	if off != Vector3.ZERO: tw.tween_property(body, "position:x", l.x, 0.55).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_QUAD); tw.tween_property(body, "position:z", l.z, 0.55).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_QUAD)
	if absf(dy) > 0.02: tw.tween_property(body, "position:y", dy, hit * 0.7).set_delay(hit * 0.3).set_ease(Tween.EASE_IN).set_trans(Tween.TRANS_QUAD)
	var snd := global_position + end; tw.tween_callback(func() -> void: ar.snd("fall%d" % (randi() % 4), snd, -3.0, 4.5)).set_delay(hit * 0.92); if gun_id != "kord": tw.tween_callback(func() -> void: ar.snd("gun_drop", snd, -7.0, 4.0)).set_delay(0.55)
	blob.visible = false; dead = true; aim.jolt = Vector3.ZERO; jv = Vector3.ZERO; aim.on = false; tree.set("parameters/os/request", AnimationNodeOneShot.ONE_SHOT_REQUEST_ABORT); get_tree().create_timer(0.09).timeout.connect(_drop)
func _drop() -> void:
	"""the weapon slips out of the dying hands and lands by itself"""
	if not dead or gun == null or is_instance_valid(loose): return
	var x := gun.global_transform.orthonormalized(); var long := gun_id not in ["palang", "kord"]; loose = RigidBody3D.new(); loose.collision_layer = 0; loose.collision_mask = 1; loose.mass = 3.2 if long else 0.9; loose.continuous_cd = true; loose.angular_damp = 1.2
	var c := CollisionShape3D.new(); var b := BoxShape3D.new(); b.size = Vector3(0.045, 0.15, 0.72) if long else Vector3(0.03, 0.10, 0.20); c.shape = b; c.position = Vector3(0, -0.03, -0.06) if long else Vector3(0, -0.03, 0.02); loose.add_child(c)
	get_parent().get_parent().add_child(loose); loose.global_transform = x; hold.remove_child(gun); loose.add_child(gun); gun.transform = Transform3D(); loose.linear_velocity = x.basis.x * randf_range(-0.5, 0.9) + Vector3.UP * randf_range(0.3, 0.9) - x.basis.z * 0.5; loose.angular_velocity = Vector3(randf_range(-2.5, 2.5), randf_range(-2.0, 2.0), randf_range(-3.0, 3.0))
func _exit_tree() -> void:
	if is_instance_valid(loose): loose.queue_free()
func light(l: Vector2) -> void: Models.light(ms, l); Models.light(gms, l)
func carry_bomb(on: bool) -> void:
	if on and bombm == null: var b := BoneAttachment3D.new(); b.bone_name = "chest"; sk.add_child(b); bombm = Models.item("bomb"); b.add_child(bombm); bombm.transform = Transform3D(Basis(Vector3(1, 0, 0), Vector3(0, 0, -1), Vector3(0, 1, 0)).scaled(Vector3.ONE * 0.92), Vector3(0.0, 0.03, -0.285 if look == "a" else -0.185))
	if bombm: bombm.visible = on
