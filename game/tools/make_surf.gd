extends SceneTree
# Floor material map for footsteps: assets/map/surf.png, 0.25 m per pixel. r: ground, g: upper floor, b: height that separates them (m / 8).
const N := 256
const KIND := {"soil": 1, "wood": 2, "rug": 3, "metal": 4}        # everything else is stone (0)
const OF := {}
func kind(m: String) -> int:
	for k in ["sand", "soil", "dirt", "earth", "ground", "grass", "hay", "straw", "garden"]: if m.contains(k): return 1
	for k in ["wood", "plank", "crate", "door", "beam", "table", "log"]: if m.contains(k): return 2
	for k in ["carpet", "rug", "burlap", "suzani", "cloth", "ban", "ikat"]: if m.contains(k): return 3
	for k in ["metal", "iron", "steel", "brass"]: if m.contains(k): return 4
	return 0
func _initialize() -> void:
	var root: Node = (load("res://scenes/qala.scn") as PackedScene).instantiate(); var cells := {}; var area := {}
	for mi in root.get_node("Geo").get_children():
		var parts := String(mi.name).split("__"); var base := parts[1] if parts.size() > 1 and parts[0].begins_with("lm") else parts[0]; base = base.rstrip("0123456789_."); var k := kind(base)
		for s in mi.mesh.get_surface_count():
			var a: Array = mi.mesh.surface_get_arrays(s); var v: PackedVector3Array = a[Mesh.ARRAY_VERTEX]; var ix: PackedInt32Array = a[Mesh.ARRAY_INDEX]
			for t in range(0, ix.size(), 3):
				var p: Vector3 = mi.transform * v[ix[t]]; var q: Vector3 = mi.transform * v[ix[t + 1]]; var r: Vector3 = mi.transform * v[ix[t + 2]]; var c := (r - p).cross(q - p); var ar := c.length() * 0.5
				if ar < 1e-6 or c.y / (ar * 2.0) < 0.6: continue
				area[base] = float(area.get(base, 0.0)) + ar
				var x0 := maxi(0, int(floor((minf(p.x, minf(q.x, r.x)) + 32.0) * 4.0 - 0.5))); var x1 := mini(N - 1, int(ceil((maxf(p.x, maxf(q.x, r.x)) + 32.0) * 4.0))); var z0 := maxi(0, int(floor((minf(p.z, minf(q.z, r.z)) + 30.0) * 4.0 - 0.5))); var z1 := mini(N - 1, int(ceil((maxf(p.z, maxf(q.z, r.z)) + 30.0) * 4.0)))
				var A := Vector2(p.x, p.z); var B := Vector2(q.x, q.z); var C := Vector2(r.x, r.z); var d := (B - A).cross(C - A); if absf(d) < 1e-9: continue
				for z in range(z0, z1 + 1): for x in range(x0, x1 + 1):
					var P := Vector2((x + 0.5) / 4.0 - 32.0, (z + 0.5) / 4.0 - 30.0); var w1 := (P - A).cross(C - A) / d; var w2 := (B - A).cross(P - A) / d; if w1 < -1e-4 or w2 < -1e-4 or w1 + w2 > 1.0001: continue
					var h := p.y + (q.y - p.y) * w1 + (r.y - p.y) * w2; if h > -1.0 and h < 5.5: cells.get_or_add(z * N + x, []).append(Vector2(h, k))
	var im := Image.create(N, N, false, Image.FORMAT_RGB8); var cnt := [0, 0, 0, 0, 0]
	for i in N * N:
		var l: Array = cells.get(i, []); l.sort_custom(func(a: Vector2, b: Vector2) -> bool: return a.x < b.x)
		var g := 0; var u := 0; var split := 8.0
		if not l.is_empty():
			var h0: float = l[0].x; for e in l: if e.x < h0 + 0.22: g = int(e.y); h0 = maxf(h0, minf(e.x, l[0].x + 0.2))      # topmost thin layer: a rug on stone is a rug
			for e in l:
				if e.x > l[0].x + 0.5: u = int(e.y); split = e.x - 0.3; break
		cnt[g] += 1; im.set_pixel(i % N, i / N, Color8(g * 50, u * 50, int(clampf(split / 8.0, 0, 1) * 255.0)))
	im.save_png("res://assets/map/surf.png"); print("areas ", area); print("ground cells stone/soil/wood/rug/metal ", cnt); root.free(); quit()
