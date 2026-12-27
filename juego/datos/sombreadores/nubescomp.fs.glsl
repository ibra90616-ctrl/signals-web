// Lleva las nubes a la imagen. Desde muy arriba se dibujan aca mismo, a resolucion completa; las de cerca vienen en media resolucion: junta solo muestras de la misma profundidad (sin halos en el borde del cohete). Ya traen el aire que tienen delante.
#include "comun.glsl"
#include "atm.glsl"
#include "nube.glsl"
#include "nubelejos.glsl"
layout(binding = 8) uniform sampler2D tN; layout(binding = 10) uniform sampler2D tA; layout(binding = 12) uniform sampler2D gz; layout(binding = 18) uniform samplerCube tIrr; in vec2 vUv; out vec4 o;
void main() {
    vec2 h = vec2(textureSize(tN, 0)), q = vUv * h - .5, b = floor(q), f = q - b; float z = textureLod(gz, vUv, 0.).r, S = 0.; vec4 n = vec4(0); vec3 A = vec3(0);
    for (int i = 0; i < 4; i++) { vec2 k = vec2(i & 1, i >> 1), u = (b + k + .5) / h; float y = textureLod(gz, u, 0.).r, w = mix(1. - f.x, f.x, k.x) * mix(1. - f.y, f.y, k.y) * (z <= 0. ? y <= 0. ? 1. : .0005 : y > 0. && abs(log2(y / z)) < .35 ? 1. : .0005) + 1e-6; vec4 m = textureLod(tN, u, 0.); n += m * w; A += textureLod(tA, u, 0.).rgb * w; S += w; }
    n /= S; A /= S; float lejos = smoothstep(NUB_CERCA, NUB_LEJOS, length(uCam.xyz) - RB);
    if (lejos > 0.) { vec3 d = rayo(vUv), T = vec3(1), L = vec3(0); float t, t0 = 0.; vec4 k = nubeLejos(uCam.xyz, d, z > 0. ? length(posDe(vUv, z)) * .001 : 1e7, 2. / (uRes.y * length(vec3(uVPn[0][1], uVPn[1][1], uVPn[2][1]))), uSolE.rgb, vec3(.42, .58, 1.) * uNube.w, t); float a = 1. - k.a; if (a > .002 && tramo(uCam.xyz, d, t0, t)) L = marchar(uCam.xyz, d, t0, t, 11, uSol.xyz, .5, T); L *= velo(T) * uSolE.rgb; T = limpio(T); k.rgb = k.rgb * T + L * a; k.g *= verdeAire(T, L, 1.); n = mix(n, k, lejos); }
    if (z <= 0. && uLluvia.x > 0.) { vec3 d = rayo(vUv); float k = cortina(clamp((uCapa.x + .3 - uCam.w * .001) / max(dot(d, uUp.xyz), .03), 0., 18.) * .40); n = vec4(n.rgb * k + brilloLluvia(texture(tIrr, normalize(d + uUp.xyz * .25)).rgb * uAmb.x) * (1. - k), n.a * k); } // la lluvia que hay de aca a la base de las nubes
    if (n.a > .998 && luma(A) < 1e-5) discard; o = vec4(n.rgb + A, n.a);
}
