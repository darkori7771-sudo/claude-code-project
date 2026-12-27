// soft contact shadow under a character
shader_type spatial;
render_mode unshaded, cull_back, depth_draw_never, shadows_disabled, blend_mix, fog_disabled;
#include "res://shaders/color.gdshaderinc"
void fragment() { float r = length(UV * 2.0 - 1.0); ALBEDO = to_out(vec3(0.02, 0.018, 0.015)); ALPHA = 0.55 * pow(clamp(1.0 - r, 0.0, 1.0), 1.4); }
