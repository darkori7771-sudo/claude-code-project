// Small props: light baked per vertex. leaf = 1 enables cut-out and wind.
shader_type spatial;
render_mode unshaded, cull_back;
#include "res://shaders/color.gdshaderinc"
uniform sampler2D alb : source_color, filter_linear_mipmap, repeat_enable;
uniform float has_tex = 1.0;
void fragment() {
	vec3 t = has_tex > 0.5 ? to_lin(texture(alb, UV).rgb) : vec3(1.0);
	ALBEDO = to_out(t * COLOR.rgb * COLOR.rgb * 2.5);
}
