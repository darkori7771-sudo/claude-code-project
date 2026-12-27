shader_type spatial;
render_mode unshaded, cull_back, depth_draw_never, shadows_disabled, blend_mix;
#include "res://shaders/color.gdshaderinc"
instance uniform float seed = 0.0;
instance uniform float fade = 1.0;
void fragment() {
	vec2 u = UV * 2.0 - 1.0; float r = length(u); float an = atan(u.y, u.x);
	float ed = 0.62 + 0.16 * sin(an * 3.0 + seed * 9.0) + 0.10 * sin(an * 7.0 + seed * 31.0);
	float chip = smoothstep(ed, ed - 0.22, r); float core = smoothstep(0.26, 0.12, r);
	ALBEDO = to_out(mix(vec3(0.62, 0.52, 0.40), vec3(0.03, 0.025, 0.02), core));
	ALPHA = max(chip * 0.55, core * 0.95) * fade;
}
