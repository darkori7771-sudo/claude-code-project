class_name DB
extends RefCounted
# Balance tables. No real-money items: everything is unlocked by playing.
const WEAPONS := {
	"barq": {"n": "БАРҚ-5", "cls": "auto", "slot": 0, "dmg": 27.0, "rpm": 700.0, "mag": 30, "res": 120, "reload": 2.2, "spread": 1.0, "bloom": 0.20, "rec": Vector2(0.50, 0.20), "range": 42.0, "pellets": 1, "zoom": 52.0, "move": 0.96, "head": 2.5, "snd": "shot_barq", "sup": true, "lvl": 1, "price": 0, "tint": Color(0.80, 0.77, 0.72)},
	"sher": {"n": "ШЕР-47", "cls": "auto", "slot": 0, "dmg": 34.0, "rpm": 590.0, "mag": 30, "res": 90, "reload": 2.5, "spread": 1.25, "bloom": 0.28, "rec": Vector2(0.82, 0.30), "range": 46.0, "pellets": 1, "zoom": 56.0, "move": 0.94, "head": 2.6, "snd": "shot_sher", "sup": false, "lvl": 1, "price": 6000, "tint": Color(1, 1, 1)},
	"mor": {"n": "МОР-9", "cls": "smg", "slot": 0, "dmg": 21.0, "rpm": 900.0, "mag": 32, "res": 128, "reload": 1.9, "spread": 1.35, "bloom": 0.16, "rec": Vector2(0.36, 0.22), "range": 24.0, "pellets": 1, "zoom": 58.0, "move": 1.0, "head": 2.2, "snd": "shot_mor", "sup": true, "lvl": 1, "price": 4000, "tint": Color(1, 1, 1)},
	"tufon": {"n": "ТӮФОН-12", "cls": "shot", "slot": 0, "dmg": 14.0, "rpm": 88.0, "mag": 7, "res": 35, "reload": 2.8, "spread": 3.6, "bloom": 0.0, "rec": Vector2(2.6, 0.7), "range": 11.0, "pellets": 9, "zoom": 62.0, "move": 0.95, "head": 1.5, "snd": "shot_tufon", "sup": false, "lvl": 3, "price": 9000, "tint": Color(1, 1, 1)},
	"uqob": {"n": "УҚОБ", "cls": "snip", "slot": 0, "dmg": 105.0, "rpm": 46.0, "mag": 5, "res": 25, "reload": 2.9, "spread": 4.2, "bloom": 0.0, "rec": Vector2(3.2, 0.6), "range": 90.0, "pellets": 1, "zoom": 17.0, "move": 0.88, "head": 2.5, "snd": "shot_uqob", "sup": false, "lvl": 5, "price": 15000, "tint": Color(0.88, 0.90, 0.86)},
	"palang": {"n": "ПАЛАНГ", "cls": "pist", "slot": 1, "dmg": 29.0, "rpm": 330.0, "mag": 12, "res": 48, "reload": 1.6, "spread": 1.1, "bloom": 0.35, "rec": Vector2(0.9, 0.25), "range": 26.0, "pellets": 1, "zoom": 60.0, "move": 1.02, "head": 2.5, "snd": "shot_palang", "sup": false, "lvl": 1, "price": 0, "tint": Color(1, 1, 1)},
	"kord": {"n": "КОРД", "cls": "knife", "slot": 2, "dmg": 55.0, "rpm": 110.0, "mag": 0, "res": 0, "reload": 0.0, "spread": 0.0, "bloom": 0.0, "rec": Vector2.ZERO, "range": 2.1, "pellets": 1, "zoom": 70.0, "move": 1.10, "head": 1.3, "snd": "swing0", "sup": true, "lvl": 1, "price": 0, "tint": Color(1, 1, 1)},
}
const PRIMARY := ["barq", "sher", "mor", "tufon", "uqob"]
const MAX_UP := 10
# paint jobs: tint multiplier for the light parts, unlocked by level
const SKINS := [
	{"n": "s_std", "tint": Color(1, 1, 1), "lvl": 1, "price": 0}, {"n": "s_night", "tint": Color(0.42, 0.44, 0.50), "lvl": 2, "price": 1500},
	{"n": "s_lapis", "tint": Color(0.38, 0.62, 1.25), "lvl": 4, "price": 3000}, {"n": "s_pome", "tint": Color(1.25, 0.40, 0.36), "lvl": 6, "price": 4500}, {"n": "s_gold", "tint": Color(1.65, 1.20, 0.50), "lvl": 9, "price": 9000}]
const RANKS := ["r0", "r1", "r2", "r3", "r4", "r5", "r6"]
const RANK_AT := [0, 100, 300, 600, 1000, 1600, 2400]
const NAMES := ["Рустам", "Siyovush", "Фарҳод", "Komron", "Зарина", "Umed_TJ", "Ҷамшед", "Парвиз", "Firuz", "Дилшод", "Anush", "Меҳрубон", "Баҳром", "Shahlo", "Сомон", "Исфандиёр", "Kaveh", "Нозанин", "Тоҷиддин", "Doro", "Ардашер", "Гулрухсор", "Behruz", "Муниса", "Хуршед", "Daler_98", "Фирдавс", "Сухроб"]
static func up_mul(l: int) -> float: return 1.0 + 0.025 * float(l - 1)
static func up_cost(id: String, l: int) -> int: return int(400 + 350 * l + 90 * l * l) * (1 if WEAPONS[id].price < 8000 else 2)
static func xp_need(l: int) -> int: return 250 + 150 * l
static func rank_of(t: int) -> int:
	var r := 0
	for i in RANK_AT.size(): if t >= RANK_AT[i]: r = i
	return r
