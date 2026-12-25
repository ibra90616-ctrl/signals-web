// Miniatura: reduce a la mitad, aplica la curva y saca alfa por profundidad.
layout(binding = 8) uniform sampler2D tC; layout(binding = 12) uniform sampler2D tZ; in vec2 vUv; out vec4 o;
vec3 c1(vec3 x) { x *= .62; return clamp((x * (2.51 * x + .03)) / (x * (2.43 * x + .59) + .14), 0., 1.); }
void main() { vec2 p = .5 / vec2(textureSize(tC, 0)); vec4 s = vec4(0); for (int i = 0; i < 4; i++) { vec2 u = vUv + vec2(i & 1, i >> 1) * p * 2. - p; float a = textureLod(tZ, u, 0.).r > 0. ? 1. : 0.; s += vec4(c1(textureLod(tC, u, 0.).rgb) * a, a); } s /= 4.; vec3 c = s.a > 0. ? s.rgb / s.a : vec3(0); o = vec4(pow(c, vec3(1. / 2.2)), s.a); }
