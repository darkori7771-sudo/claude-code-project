shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, shadows_disabled, blend_mix;
#include "res://shaders/color.gdshaderinc"
uniform sampler2D noise : filter_linear_mipmap, repeat_enable;
instance uniform float life = 0.0;
instance uniform vec4 col : source_color = vec4(1.0);
instance uniform float size = 1.0;
instance uniform float seed = 0.0;
instance uniform float hot = 0.0;
void vertex() {
	float a = seed * 6.2831 + life * (fract(seed * 7.7) - 0.5) * 1.4;
	vec2 q = mat2(vec2(cos(a), sin(a)), vec2(-sin(a), cos(a))) * VERTEX.xy * size;
	vec3 w = MODEL_MATRIX[3].xyz + INV_VIEW_MATRIX[0].xyz * q.x + INV_VIEW_MATRIX[1].xyz * q.y;
	POSITION = PROJECTION_MATRIX * VIEW_MATRIX * vec4(w, 1.0);
}
void fragment() {
	float r = length(UV * 2.0 - 1.0);
	vec3 n = texture(noise, UV * 0.55 + vec2(seed, seed * 1.7)).rgb;
	float d = r + (n.r - 0.5) * 0.85 + (n.g - 0.5) * 0.30;
	float a = smoothstep(0.95, 0.18, d) * smoothstep(1.0, 0.80, r);
	vec3 fire = mix(vec3(3.2, 0.9, 0.12), vec3(5.0, 3.6, 1.6), clamp(1.0 - d * 1.3, 0.0, 1.0));
	ALBEDO = mix(to_lin(col.rgb) * (0.72 + 0.56 * n.g), fire, hot * clamp(1.0 - life * 2.2 + (n.r - 0.5), 0.0, 1.0));
	ALBEDO = to_out(ALBEDO);
	ALPHA = a * col.a;
}
