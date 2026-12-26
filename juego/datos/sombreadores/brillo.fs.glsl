// variantes: BAJA 1 | SUBE 1 | LUM 1 | LUM 2
#include "comun.glsl"
layout(binding = 8) uniform sampler2D tC; layout(binding = 9) uniform sampler2D tM; in vec2 vUv; out vec4 o; uniform float uK, uVac, uOsc; layout(binding = 11) uniform sampler2D tG0; layout(binding = 12) uniform sampler2D tG2; layout(binding = 13) uniform sampler2D tZ; layout(binding = 10) uniform sampler2D tS; layout(binding = 14) uniform sampler2D tH0; layout(binding = 15) uniform sampler2D tH1; uniform float uHum;
void main() { vec2 p = 1. / vec2(textureSize(tC, 0));
#if defined(LUM) && LUM == 2
    float s = 0., h = 0.; for (int y = 0; y < 4; y++) for (int x = 0; x < 4; x++) { vec2 u = vUv + (vec2(x, y) - 1.5) * uK * p; vec3 c = min(textureLod(tC, u, 0.).rgb, vec3(6e4)); s += luma(c); if (uHum > .5) { vec4 a = textureLod(tH1, u, 0.), b = textureLod(tH0, u, 0.); c = min((c * a.a + a.rgb) * b.a + b.rgb, vec3(6e4)); } h += luma(c); } o = vec4(log2(max(s / 16., 1e-7)), log2(max(h / 16., 1e-7)), 0., 0.); // lo iluminado, sin llamas: sin humo, y con el humo de volumen
#elif defined(LUM)
    // g: lo mismo para el fotometro, que descuenta lo oscuro del material: un bosque o un suelo de hojas no abren el diafragma hasta verse gris claro
    vec4 c = vec4(0); float k = 0.; for (int y = 0; y < 4; y++) for (int x = 0; x < 4; x++) { vec2 u = vUv + (vec2(x, y) - 1.5) * uK * p; float w = uVac > .5 ? step(.5, textureLod(tM, u, 0.).a) : 1.; vec3 L = min(textureLod(tC, u, 0.).rgb, vec3(6e4)); c += vec4(L * w, w); float q = 1.; if (uOsc > .5 && textureLod(tZ, u, 0.).r > 0. && int(textureLod(tG2, u, 0.).b * 8. + .5) != 4) { vec3 a = textureLod(tG0, u, 0.).rgb; q = pow(max(.11 / max(luma(a * a), .02), 1.), .75); } k += luma(L) * w * q; } o = c.a < 3.5 ? vec4(-60.) : vec4(log2(max(luma(c.rgb / c.a), 1e-7)), log2(max(k / c.a, 1e-7)), textureLod(tS, vUv, 0.).rg); /* b: lo iluminado, sin llamas ni humo; a: con el humo */ // en el vacio el fondo de estrellas no se mide
#elif defined(BAJA)
#define T(a, b) min(textureLod(tC, vUv + vec2(a, b) * p, 0.).rgb, vec3(3e4))
    vec3 e = T(0, 0), s = T(-2, -2) + T(2, -2) + T(-2, 2) + T(2, 2), c = T(0, -2) + T(0, 2) + T(-2, 0) + T(2, 0), i = T(-1, -1) + T(1, -1) + T(-1, 1) + T(1, 1); o = vec4(e * .125 + s * .03125 + c * .0625 + i * .125, 1); if (uK > .5) o.rgb /= 1. + luma(o.rgb) * .004;
#else
    vec3 s = vec3(0); for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) s += textureLod(tC, vUv + vec2(x, y) * p, 0.).rgb * float((2 - abs(x)) * (2 - abs(y))); o = vec4(s / 16. * uK, 1);
#endif
}
