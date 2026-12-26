// variantes: BAJA 1 | SUBE 1 | LUM 1
#include "comun.glsl"
layout(binding = 8) uniform sampler2D tC; layout(binding = 9) uniform sampler2D tM; in vec2 vUv; out vec4 o; uniform float uK, uVac;
void main() { vec2 p = 1. / vec2(textureSize(tC, 0));
#ifdef LUM
    vec4 c = vec4(0); for (int y = 0; y < 4; y++) for (int x = 0; x < 4; x++) { vec2 u = vUv + (vec2(x, y) - 1.5) * uK * p; float w = uVac > .5 ? step(.5, textureLod(tM, u, 0.).a) : 1.; c += vec4(min(textureLod(tC, u, 0.).rgb, vec3(6e4)) * w, w); } o = vec4(c.a < 3.5 ? -60. : log2(max(luma(c.rgb / c.a), 1e-7))); // en el vacio el fondo de estrellas no se mide
#elif defined(BAJA)
#define T(a, b) min(textureLod(tC, vUv + vec2(a, b) * p, 0.).rgb, vec3(3e4))
    vec3 e = T(0, 0), s = T(-2, -2) + T(2, -2) + T(-2, 2) + T(2, 2), c = T(0, -2) + T(0, 2) + T(-2, 0) + T(2, 0), i = T(-1, -1) + T(1, -1) + T(-1, 1) + T(1, 1); o = vec4(e * .125 + s * .03125 + c * .0625 + i * .125, 1); if (uK > .5) o.rgb /= 1. + luma(o.rgb) * .004;
#else
    vec3 s = vec3(0); for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) s += textureLod(tC, vUv + vec2(x, y) * p, 0.).rgb * float((2 - abs(x)) * (2 - abs(y))); o = vec4(s / 16. * uK, 1);
#endif
}
