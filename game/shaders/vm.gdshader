// First-person arms and weapon: own field of view, never clips into walls.
shader_type spatial;
render_mode cull_back, shadows_disabled, fog_disabled;
#include "res://shaders/color.gdshaderinc"
uniform sampler2D alb : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D nrm : filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec3 tint = vec3(1.0);
uniform vec3 pattern_col = vec3(0.0);
uniform float pattern = 0.0;
uniform float rim = 0.0;
instance uniform float amb = 1.0;
instance uniform float sunv = 1.0;
instance uniform vec4 flash : source_color = vec4(0.0);
uniform float fov_scale = 1.0;
void vertex() {
	POSITION = PROJECTION_MATRIX * (MODELVIEW_MATRIX * vec4(VERTEX, 1.0));
	POSITION.xy *= fov_scale;
	POSITION.z = POSITION.w * 0.5 + POSITION.z * 0.5;
}
void fragment() {
	vec4 a = texture(alb, UV);
	vec3 n = texture(nrm, UV).xyz;
	vec3 al = to_lin(a.rgb) * tint;
	ALBEDO = to_out(al);
	METALLIC = COLOR.r;
	ROUGHNESS = a.a;
	SPECULAR = 0.5;
	NORMAL_MAP = vec3(n.xy, 1.0);
	AO = n.z * (0.30 + 0.78 * amb);
	AO_LIGHT_AFFECT = 0.0;
	float f = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 3.0);
	vec3 em = to_lin(a.rgb) * COLOR.g * 5.0 + to_lin(flash.rgb) * flash.a * (0.25 + f) + vec3(0.55, 0.65, 0.8) * rim * f * amb;
#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
	// OpenGL fallback has no sky ambient for this shader: simple two-colour ambient instead
	vec3 wn = normalize((INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
	em += al * mix(vec3(0.34, 0.27, 0.20), vec3(0.54, 0.62, 0.76), wn.y * 0.5 + 0.5) * n.z * amb * 0.9;
	em += mix(vec3(0.05), al + 0.05, COLOR.r) * vec3(0.55, 0.66, 0.85) * (1.15 - a.a) * (0.45 + 1.6 * f) * n.z * amb;   // fake sky reflection
#endif
	// soft fill from the player's side: hands and weapon stay readable in deep shade
	em += al * (1.0 - 0.6 * COLOR.r) * vec3(0.185, 0.178, 0.170) * n.z * (0.55 + 0.45 * dot(NORMAL, vec3(-0.30, 0.62, 0.72))) * (0.45 + 0.55 * amb);
	EMISSION = to_out(em);
}
void light() {
	float nl = clamp(dot(NORMAL, LIGHT), 0.0, 1.0);
	vec3 e = LIGHT_COLOR * ATTENUATION * (LIGHT_IS_DIRECTIONAL ? sunv : 1.0);
	DIFFUSE_LIGHT += e * nl * (1.0 - METALLIC) / 3.14159265;
	vec3 h = normalize(VIEW + LIGHT);
	float r = max(ROUGHNESS * ROUGHNESS, 0.015);
	float nh = clamp(dot(NORMAL, h), 0.0, 1.0);
	float d = nh * nh * (r * r - 1.0) + 1.0;
	float vis = 0.25 / max(mix(max(dot(NORMAL, VIEW), 0.05) * nl, 0.5, r) , 0.05);
	vec3 f0 = mix(vec3(0.04), ALBEDO, METALLIC);
	SPECULAR_LIGHT += min(e * nl * f0 * vis * r * r / (3.14159265 * d * d), vec3(6.0));
}
