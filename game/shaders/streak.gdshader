// tracers (mode 0) and muzzle flashes (mode 1)
shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, shadows_disabled, blend_add;
#include "res://shaders/color.gdshaderinc"
instance uniform float mode = 0.0;
instance uniform float power = 1.0;
instance uniform float seed = 0.0;
void fragment() {
	vec2 u = UV * 2.0 - 1.0;
	float a;
	if (mode < 0.5) a = exp(-u.x * u.x * 14.0) * smoothstep(1.0, 0.2, abs(u.y));
	else {
		float r = length(u); float an = atan(u.y, u.x) + seed;
		float star = 0.42 + 0.34 * pow(abs(cos(an * 2.5)), 3.0) + 0.20 * pow(abs(cos(an * 4.0 + seed * 3.0)), 6.0);
		a = smoothstep(star, 0.0, r) * 1.6 + exp(-r * r * 16.0) * 1.5;
	}
	ALBEDO = to_out(vec3(1.0, 0.72, 0.36) * 3.2);
	ALPHA = clamp(a * power, 0.0, 1.0);
}
