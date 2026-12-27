class_name WorldEnv
extends Node3D
# Sun, sky and post effects shared by the match, the lobby and the test shots.
const SUN_TRAVEL := Vector3(0.47, -0.643, -0.60)
var sun: DirectionalLight3D
var env: Environment
func _init() -> void:
	name = "WorldEnv"
	sun = DirectionalLight3D.new(); sun.light_color = Color(1.0, 0.934, 0.839); sun.light_energy = 1.34
	sun.shadow_enabled = true; sun.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL; sun.directional_shadow_max_distance = 30.0; sun.shadow_bias = 0.04; sun.shadow_normal_bias = 1.2; sun.shadow_blur = 1.2; sun.light_angular_distance = 0.0
	add_child(sun)
	env = Environment.new(); env.background_mode = Environment.BG_SKY
	var sky := Sky.new(); var pm := ShaderMaterial.new(); pm.shader = load("res://shaders/sky.gdshader"); pm.set_shader_parameter("pano", load("res://assets/tex/sky.jpg")); sky.sky_material = pm; sky.radiance_size = Sky.RADIANCE_SIZE_128; sky.process_mode = Sky.PROCESS_MODE_QUALITY
	env.sky = sky; env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY; env.ambient_light_energy = 0.75; env.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	if RenderingServer.get_current_rendering_method() == "gl_compatibility": env.ambient_light_source = Environment.AMBIENT_SOURCE_DISABLED; env.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED
	env.tonemap_mode = Environment.TONE_MAPPER_ACES; env.tonemap_exposure = 1.0; env.tonemap_white = 5.0
	env.fog_enabled = true; env.fog_light_color = Color(0.80, 0.78, 0.76); env.fog_light_energy = 0.9; env.fog_density = 0.0016; env.fog_sky_affect = 0.0; env.fog_sun_scatter = 0.12
	env.glow_enabled = true; env.glow_intensity = 0.55; env.glow_strength = 1.0; env.glow_bloom = 0.03; env.glow_hdr_threshold = 1.05; env.glow_blend_mode = Environment.GLOW_BLEND_MODE_SOFTLIGHT
	env.adjustment_enabled = true; env.adjustment_contrast = 1.06; env.adjustment_saturation = 1.12; env.adjustment_brightness = 1.02
	if RenderingServer.get_current_rendering_method() == "gl_compatibility":   # grading and glow need an extra full-screen pass, too costly for old phones
		env.adjustment_enabled = false; env.glow_enabled = false
	var we := WorldEnvironment.new(); we.environment = env; add_child(we)
func _ready() -> void: sun.look_at_from_position(Vector3.ZERO, SUN_TRAVEL, Vector3.UP)
