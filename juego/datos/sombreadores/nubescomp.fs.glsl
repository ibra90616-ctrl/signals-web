// Lleva las nubes de media resolucion a la imagen: junta solo muestras de la misma profundidad (sin halos en el borde del cohete) y les pone el aire que tienen delante.
#include "comun.glsl"
#include "atm.glsl"
layout(binding = 8) uniform sampler2D tN; layout(binding = 9) uniform sampler2D tD; layout(binding = 10) uniform sampler2D tA; layout(binding = 12) uniform sampler2D gz; in vec2 vUv; out vec4 o;
void main() {
    vec2 h = vec2(textureSize(tN, 0)), q = vUv * h - .5, b = floor(q), f = q - b; float z = textureLod(gz, vUv, 0.).r, S = 0., W = 0., D = 0.; vec4 n = vec4(0); vec3 A = vec3(0);
    for (int i = 0; i < 4; i++) { vec2 k = vec2(i & 1, i >> 1), u = (b + k + .5) / h; float y = textureLod(gz, u, 0.).r, w = mix(1. - f.x, f.x, k.x) * mix(1. - f.y, f.y, k.y) * (z <= 0. ? y <= 0. ? 1. : .0005 : y > 0. && abs(log2(y / z)) < .35 ? 1. : .0005) + 1e-6; vec4 m = textureLod(tN, u, 0.); float wd = w * (1. - m.a + 1e-4); n += m * w; A += textureLod(tA, u, 0.).rgb * w; S += w; D += min(textureLod(tD, u, 0.).r, 1e4) * wd; W += wd; }
    n /= S; A /= S; D /= W; if (n.a > .998 && luma(A) < 1e-5) discard; vec3 d = rayo(vUv), T = vec3(1), L = vec3(0); float t0 = 0., t1 = D, a = 1. - n.a; if (a > .002 && tramo(uCam.xyz, d, t0, t1)) L = marchar(uCam.xyz, d, t0, t1, 11, uSol.xyz, .5, T); o = vec4((n.rgb * T + L * a) * uSolE.rgb + A, n.a);
}
