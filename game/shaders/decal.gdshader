shader_type spatial;
render_mode unshaded, cull_back, depth_draw_never, blend_mix;
#include "res://shaders/color.gdshaderinc"
uniform sampler2D alb : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D lm : filter_linear, repeat_disable;
uniform vec3 sun_col = vec3(1.337, 1.15, 0.91);
void fragment() {
	vec4 a = texture(alb, UV);
	vec4 L = textureLod(lm, UV2, 0.0);
	ALBEDO = to_out(to_lin(a.rgb) * (L.rgb * L.rgb * 2.5 + sun_col * L.a));
	ALPHA = a.a;
}
