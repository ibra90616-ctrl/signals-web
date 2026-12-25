#include "comun.glsl"
#include "atm.glsl"
layout(binding = 8) uniform sampler2D tN; layout(binding = 9) uniform sampler2D tD; in vec2 vUv; out vec4 o;
void main() { vec4 n = texture(tN, vUv); if (n.a > .998) discard; float D = min(textureLod(tD, vUv, 0.).r, 900.); vec3 d = rayo(vUv), T = vec3(1), L = vec3(0); float t0 = 0., t1 = D; if (tramo(uCam.xyz, d, t0, t1)) L = marchar(uCam.xyz, d, t0, t1, 8, uSol.xyz, .5, T); float a = 1. - n.a; o = vec4((n.rgb * T + L * a) * uSolE.rgb, n.a); }
