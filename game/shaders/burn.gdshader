// Soot left on the ground by an explosion.
shader_type spatial;
render_mode unshaded, cull_back, depth_draw_never, shadows_disabled, blend_mix;
#include "res://shaders/color.gdshaderinc"
uniform sampler2D noise : filter_linear_mipmap, repeat_enable;
instance uniform float seed = 0.0;
void fragment() {
	vec2 u = UV * 2.0 - 1.0; float r = length(u); float an = atan(u.y, u.x);
	vec3 n = texture(noise, UV * 0.7 + vec2(seed, seed * 1.7)).rgb; float ray = texture(noise, vec2(an * 0.32 + seed, 0.15 + r * 0.10)).g;
	float d = r + (n.r - 0.5) * 0.45 - (ray - 0.5) * 0.75 * smoothstep(0.15, 0.7, r);
	ALBEDO = to_out(mix(vec3(0.012, 0.011, 0.010), vec3(0.10, 0.085, 0.065), smoothstep(0.25, 0.9, d)));
	ALPHA = smoothstep(0.95, 0.12, d) * smoothstep(1.0, 0.8, r) * 0.86;
}
