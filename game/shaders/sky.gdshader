// upper half of the panorama only; below the horizon a plain warm haze
shader_type sky;
#include "res://shaders/color.gdshaderinc"
uniform sampler2D pano : source_color, filter_linear_mipmap, repeat_enable;
void sky() {
	vec3 d = EYEDIR;
	vec2 uv = vec2(atan(d.x, -d.z) / 6.28318531, clamp(acos(clamp(d.y, -1.0, 1.0)) / 1.57079633, 0.0, 0.998));
	vec3 c = to_lin(textureLod(pano, uv, 0.0).rgb);
	COLOR = to_out(mix(c, vec3(0.36, 0.28, 0.20), smoothstep(0.0, -0.22, d.y)));
}
