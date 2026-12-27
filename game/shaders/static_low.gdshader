// Same look for weak phones: everything baked, no per-pixel lights.
shader_type spatial;
render_mode unshaded, cull_back;
#include "res://shaders/color.gdshaderinc"
uniform sampler2D alb : source_color, filter_linear_mipmap, repeat_enable;
uniform sampler2D nrm : filter_linear_mipmap, repeat_enable;
uniform sampler2D lm : filter_linear, repeat_disable;
uniform float bump = 1.0;
uniform float gloss = 0.0;
uniform vec3 sky_tint : source_color = vec3(0.42, 0.60, 0.92);
uniform vec3 sun_col = vec3(1.337, 1.15, 0.91);
void fragment() {
	vec4 a = texture(alb, UV);
	vec4 L = textureLod(lm, UV2, 0.0);
	ALBEDO = to_out(to_lin(a.rgb) * COLOR.rgb * 2.0 * (L.rgb * L.rgb * 2.5 + sun_col * L.a));
}
