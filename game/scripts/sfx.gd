extends Node
# Pooled 2D and positional sound.
var lib := {}; var ui: Array[AudioStreamPlayer] = []; var pos: Array[AudioStreamPlayer3D] = []; var ui_i := 0; var pos_i := 0
var music: AudioStreamPlayer; var wind: AudioStreamPlayer; var deaf := 0.0; var low: AudioEffectLowPassFilter
func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	low = AudioEffectLowPassFilter.new(); low.cutoff_hz = 20000.0; AudioServer.add_bus_effect(0, low); AudioServer.set_bus_effect_enabled(0, 0, false)
	for i in 16: var a := AudioStreamPlayer.new(); add_child(a); ui.append(a)
	for i in 28: var b := AudioStreamPlayer3D.new(); b.unit_size = 7.0; b.max_distance = 80.0; b.attenuation_model = AudioStreamPlayer3D.ATTENUATION_INVERSE_DISTANCE; b.attenuation_filter_cutoff_hz = 9000.0; b.attenuation_filter_db = -14.0; add_child(b); pos.append(b)
	music = AudioStreamPlayer.new(); add_child(music); wind = AudioStreamPlayer.new(); add_child(wind)
func get_s(n: String) -> AudioStream:
	if not lib.has(n):
		var f := "res://assets/sfx/%s.wav" % n; if not ResourceLoader.exists(f): f = "res://assets/sfx/%s.ogg" % n
		lib[n] = load(f) if ResourceLoader.exists(f) else null
	return lib[n]
func play(n: String, db := 0.0, pitch := 1.0) -> void:
	var a := ui[ui_i]; ui_i = (ui_i + 1) % ui.size(); a.stream = get_s(n); a.volume_db = db; a.pitch_scale = pitch; a.play()
func at(n: String, p: Vector3, db := 0.0, pitch := 1.0, unit := 7.0) -> void:
	var b := pos[pos_i]; pos_i = (pos_i + 1) % pos.size(); b.stream = get_s(n); b.volume_db = db; b.pitch_scale = pitch; b.unit_size = unit; b.global_position = p; b.play()
func boom(p: Vector3, big := false) -> void:
	"""explosion: the sound arrives after the light, and a close one leaves the ears dull for a moment"""
	var c := get_viewport().get_camera_3d(); var d := p.distance_to(c.global_position) if c else 10.0; var n := "boom_big" if big else "boom%d" % (randi() % 2)
	get_tree().create_timer(d / 340.0 + 0.001).timeout.connect(func() -> void: at(n, p, 9.0 if big else 6.0, randf_range(0.94, 1.05), 30.0 if big else 17.0))
	var k := clampf(1.0 - d / (24.0 if big else 9.0), 0.0, 1.0); if k > 0.05: deaf = maxf(deaf, k)
func _process(dt: float) -> void:
	if deaf <= 0.0: return
	deaf = maxf(0.0, deaf - dt * 0.42); low.cutoff_hz = lerpf(20000.0, 650.0, pow(deaf, 0.45)); AudioServer.set_bus_effect_enabled(0, 0, deaf > 0.0)
func step(p: Vector3, db: float, own: bool, unit := 3.2) -> void:
	"""one boot strike; the material under the boot decides which recording is used"""
	var s := Surf.at(p); var n := 4 if s == "rug" else 8; last_step = (last_step + 1 + randi() % (n - 1)) % n; var f := "%s%d" % [s, last_step]
	if own: play(f, db, randf_range(0.95, 1.06))
	else: at(f, p, db + 1.5, randf_range(0.93, 1.07), unit)
var last_step := 0
func set_music(on: bool, k := 1.0) -> void:
	if on:
		var m := get_s("music") as AudioStreamOggVorbis; if m: m.loop = true
		music.stream = m; music.volume_db = linear_to_db(maxf(0.0001, float(Game.s.music) * k)) - 4.0
		if not music.playing: music.play()
	else: music.stop()
func set_wind(on: bool) -> void:
	if on:
		var w := get_s("wind") as AudioStreamOggVorbis
		if w: w.loop = true
		wind.stream = w; wind.volume_db = -22.0; wind.play()
	else: wind.stop()
