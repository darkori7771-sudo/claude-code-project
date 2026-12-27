extends Node
# Pooled 2D and positional sound.
var lib := {}; var ui: Array[AudioStreamPlayer] = []; var pos: Array[AudioStreamPlayer3D] = []; var ui_i := 0; var pos_i := 0
var music: AudioStreamPlayer; var wind: AudioStreamPlayer
func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	for i in 10: var a := AudioStreamPlayer.new(); add_child(a); ui.append(a)
	for i in 22: var b := AudioStreamPlayer3D.new(); b.unit_size = 7.0; b.max_distance = 80.0; b.attenuation_model = AudioStreamPlayer3D.ATTENUATION_INVERSE_DISTANCE; b.attenuation_filter_cutoff_hz = 9000.0; b.attenuation_filter_db = -14.0; add_child(b); pos.append(b)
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
