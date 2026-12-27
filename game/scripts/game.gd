extends Node
# Player profile, settings and progress. Saved on the device only.
const PATH := "user://zarba.json"
signal changed
var p := {"name": "Ҷанговар", "lvl": 1, "xp": 0, "money": 1500, "trophies": 0, "kills": 0, "deaths": 0, "hs": 0, "wins": 0, "matches": 0, "shots": 0, "hits": 0, "time": 0.0, "mvp": 0, "own": ["barq", "palang", "kord"], "up": {}, "skin": {}, "skins": {}, "prim": "barq", "day": "", "streak": 0, "quests": [], "qday": "", "named": false, "seen": false}
var s := {"lang": -1, "gfx": -1, "fps": 60, "sens": 0.42, "sens_ads": 0.34, "autofire": true, "assist": true, "vol": 0.9, "music": 0.5, "dmgtext": true, "fire2": false, "showfps": false, "layout": {}, "mode": "bomb", "diff": 0}
var last := {}                 # result of the last match for the result screen
var compat := false            # OpenGL fallback on phones without Vulkan
var tests := {}                # command line overrides for automatic checks
func _ready() -> void:
	compat = RenderingServer.get_current_rendering_method() == "gl_compatibility"
	for a in OS.get_cmdline_user_args(): var q := a.split("="); tests[q[0].trim_prefix("--")] = q[1] if q.size() > 1 else "1"
	if FileAccess.file_exists(PATH) and not tests.has("fresh"):
		var d: Variant = JSON.parse_string(FileAccess.get_file_as_string(PATH))
		if d is Dictionary:
			for k in d.get("p", {}): if p.has(k): p[k] = _fix(d.p[k], p[k])
			for k in d.get("s", {}): if s.has(k): s[k] = _fix(d.s[k], s[k])
	if int(s.lang) < 0 or int(s.lang) > 2: s.lang = Loc.by_phone()
	if tests.has("lang"): s.lang = int(tests.lang)
	Loc.lang = int(s.lang)
	if String(p.name) in Loc.HERO: p.name = Loc.HERO[Loc.lang]
	if int(s.gfx) < 0: s.gfx = _guess_gfx()
	apply()
func _fix(v: Variant, like: Variant) -> Variant: return int(v) if like is int and v is float else v
func _guess_gfx() -> int:
	if tests.has("gfx"): return int(tests.gfx)
	var mem := int(OS.get_memory_info().get("physical", 4 << 30) / (1 << 20)); var cores := OS.get_processor_count()
	if mem < 3300 or cores < 6: return 0
	return 1 if mem < 6200 else 2
func save() -> void:
	if tests.has("nosave"): return
	var f := FileAccess.open(PATH, FileAccess.WRITE)
	if f: f.store_string(JSON.stringify({"p": p, "s": s}))
func apply() -> void:
	Engine.max_fps = int(s.fps) if not tests.has("bench") else 0
	var v := get_viewport(); var g := int(s.gfx)
	v.scaling_3d_mode = Viewport.SCALING_3D_MODE_BILINEAR; v.scaling_3d_scale = [0.62, 0.78, 0.92, 1.0][g]
	v.msaa_3d = [Viewport.MSAA_DISABLED, Viewport.MSAA_DISABLED, Viewport.MSAA_2X, Viewport.MSAA_4X][g]
	v.screen_space_aa = Viewport.SCREEN_SPACE_AA_FXAA if g == 1 else Viewport.SCREEN_SPACE_AA_DISABLED
	v.mesh_lod_threshold = [3.0, 2.0, 1.2, 0.8][g]
	AudioServer.set_bus_volume_db(0, linear_to_db(maxf(0.0001, float(s.vol))))
	changed.emit()
func up(id: String) -> int: return int(p.up.get(id, 1))
func skin(id: String) -> int: return int(p.skin.get(id, 0))
func rating() -> float: return clampf(float(p.trophies) / 1800.0 + 0.10, 0.08, 1.0)
func bot_skill() -> float:
	if tests.has("skill"): return float(tests.skill)
	return [rating(), 0.18, 0.45, 0.85][int(s.diff)]
func add_xp(n: int) -> int:
	var ups := 0; p.xp += n
	while p.xp >= DB.xp_need(p.lvl): p.xp -= DB.xp_need(p.lvl); p.lvl += 1; ups += 1; p.money += 300 + 100 * int(p.lvl)
	return ups
func today() -> String: return Time.get_date_string_from_system()
func quests() -> Array:
	if p.qday != today():
		p.qday = today(); var r := RandomNumberGenerator.new(); r.seed = hash(p.qday); var pool := [["kill", 15, 700], ["head", 5, 800], ["win", 2, 900], ["bomb", 1, 700], ["knife", 1, 900], ["play", 3, 600]]; p.quests = []
		while p.quests.size() < 3: var q: Array = pool.pop_at(r.randi() % pool.size()); p.quests.append({"k": q[0], "n": q[1], "r": q[2], "v": 0, "c": false})
		save()
	return p.quests
func quest(k: String, n := 1) -> void:
	for q in quests(): if q.k == k: q.v = mini(int(q.v) + n, int(q.n))
func daily_ready() -> bool: return p.day != today()
func claim_daily() -> int:
	if not daily_ready(): return 0
	var y := Time.get_date_string_from_unix_time(int(Time.get_unix_time_from_system()) - 86400); p.streak = int(p.streak) % 7 + 1 if p.day == y else 1; p.day = today(); var m := 400 + 200 * int(p.streak); p.money += m; save(); changed.emit(); return m
