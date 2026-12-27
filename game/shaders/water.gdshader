shader_type spatial;
render_mode unshaded, cull_back;
#include "res://shaders/color.gdshaderinc"
uniform sampler2D noise : filter_linear_mipmap, repeat_enable;
uniform sampler2D sky : source_color, filter_linear_mipmap, repeat_enable;
uniform vec3 deep : source_color = vec3(0.03, 0.36, 0.36);
varying vec3 wp;
void vertex() { wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
	vec2 u = wp.xz * 0.35;
	vec2 n1 = texture(noise, u + vec2(TIME * 0.021, TIME * 0.013)).xy - 0.5;
	vec2 n2 = texture(noise, u * 2.3 - vec2(TIME * 0.017, -TIME * 0.026)).xy - 0.5;
	vec3 n = normalize(vec3((n1.x + n2.x) * 0.35, 1.0, (n1.y + n2.y) * 0.35));
	vec3 v = normalize(wp - CAMERA_POSITION_WORLD);
	vec3 r = reflect(v, n); r.y = abs(r.y);
	vec2 suv = vec2(atan(r.x, -r.z) / 6.2831853 , acos(clamp(r.y, 0.0, 1.0)) / 1.57079633);
	vec3 s = to_lin(textureLod(sky, suv, 2.0).rgb);
	float f = 0.04 + 0.66 * pow(1.0 - clamp(dot(-v, n), 0.0, 1.0), 4.5);
	float caust = pow(clamp(1.0 - abs(n1.x + n2.y) * 5.0, 0.0, 1.0), 4.0) * 0.18;
	ALBEDO = to_out(mix(to_lin(deep) + caust * vec3(0.25, 0.6, 0.55), s, f));
}
