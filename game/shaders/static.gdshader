// Fortress surfaces: baked bounce light (RGB) + baked sun visibility (A), live shadows only from moving things.
shader_type spatial;
render_mode ambient_light_disabled, cull_back;
uniform sampler2D alb : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D nrm : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D lm : filter_linear, repeat_disable;
uniform float bump = 1.0;
uniform float gloss = 0.0;          // adds a cheap sky reflection to glazed tiles
uniform vec3 sky_tint : source_color = vec3(0.42, 0.60, 0.92);
varying float v_sun;
varying vec3 v_gn;
void fragment() {
	vec4 a = texture(alb, UV);
	vec3 n = texture(nrm, UV).xyz;
	vec2 nxy = (n.xy * 2.0 - 1.0) * bump;
	vec4 L = textureLod(lm, UV2, 0.0);
	vec3 ind = L.rgb * L.rgb * 2.5;
	v_sun = L.a;
	v_gn = NORMAL;
	ALBEDO = a.rgb * COLOR.rgb * 2.0;
	ROUGHNESS = a.a;
	SPECULAR = mix(0.35, 0.6, gloss);
	NORMAL_MAP = vec3(nxy * 0.5 + 0.5, 1.0);
	NORMAL_MAP_DEPTH = 1.0;
	float dirl = clamp(1.0 + dot(nxy, vec2(-0.30, 0.62)), 0.45, 1.6);   // keeps relief visible in the shade
	EMISSION = ALBEDO * ind * dirl * mix(1.0, n.z, 0.65);
	if (gloss > 0.01) {
		vec3 bn = normalize(TANGENT * nxy.x + BINORMAL * nxy.y + NORMAL);
		float f = pow(1.0 - clamp(dot(bn, VIEW), 0.0, 1.0), 4.0) * 0.85 + 0.05;
		vec3 r = (INV_VIEW_MATRIX * vec4(reflect(-VIEW, bn), 0.0)).xyz;
		EMISSION += gloss * f * (1.0 - a.a) * sky_tint * smoothstep(-0.25, 0.7, r.y) * (0.35 + dot(ind, vec3(0.6)));
	}
}
void light() {
	float g = max(dot(normalize(v_gn), LIGHT), 0.12);
	float b = clamp(dot(NORMAL, LIGHT), 0.0, 1.0);
	float k = v_sun * min(b / g, 1.7) * ATTENUATION;
	DIFFUSE_LIGHT += LIGHT_COLOR * (k / 3.14159265);
	vec3 h = normalize(VIEW + LIGHT);
	float r = max(ROUGHNESS * ROUGHNESS, 0.02);
	float nh = clamp(dot(NORMAL, h), 0.0, 1.0);
	float d = nh * nh * (r * r - 1.0) + 1.0;
	SPECULAR_LIGHT += LIGHT_COLOR * min(k * SPECULAR_AMOUNT * 0.08 * r * r / (d * d * 3.14159 * max(0.25, r)) , 2.0);
}
