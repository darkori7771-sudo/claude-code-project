shader_type spatial;
render_mode unshaded, cull_disabled, depth_prepass_alpha;
#include "res://shaders/color.gdshaderinc"
uniform sampler2D alb : source_color, filter_linear_mipmap, repeat_disable;
void vertex() {
	vec3 w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	float s = sin(TIME * 1.3 + w.x * 0.7 + w.z * 0.5) * 0.5 + sin(TIME * 2.9 + w.x * 2.1 + w.y * 1.7) * 0.22;
	VERTEX += vec3(s, s * 0.35, s * 0.6) * 0.045 * smoothstep(0.3, 4.0, w.y);
}
void fragment() {
	vec4 a = texture(alb, UV);
	ALPHA = a.a;
	ALPHA_SCISSOR_THRESHOLD = 0.42;
	ALBEDO = to_out(to_lin(a.rgb) * COLOR.rgb * COLOR.rgb * 2.5);
}
