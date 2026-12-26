// Cuanto del Sol asoma (terreno, naves, nubes, aire) se mide una sola vez, en los vertices.
#include "comun.glsl"
#include "atm.glsl"
layout(binding = 9) uniform sampler2D tN; layout(binding = 12) uniform sampler2D gz; uniform vec2 uPos; uniform float uNub; out vec2 vUv; flat out vec4 vK;
void main() {
    vec2 p = vec2((gl_VertexID << 1) & 2, gl_VertexID & 2); vUv = p; gl_Position = vec4(p * 2. - 1., 0., 1.); vec3 s = uSolReal.xyz, c = uCam.xyz, T = vec3(1); float v = 0., n = 0., as = tan(max(uSol.w, .003)) * length(vec3(uVPn[0][1], uVPn[1][1], uVPn[2][1])) * .5;
    for (int i = 0; i < 20; i++) { float a = float(i) * 2.39996, r = sqrt((float(i) + .5) / 20.) * as * 1.15; vec2 u = uPos + vec2(cos(a) * uRes.y * uRes.z, sin(a)) * r; vec2 k = clamp(u, vec2(.002), vec2(.998)); if (distance(k, u) > .05) { v += .6; n += 1.; continue; } float w = textureLod(gz, k, 0.).r <= 0. ? 1. : 0.; if (uNub > .5) w *= textureLod(tN, k, 0.).a; v += w; n += 1.; } v /= n;
    float r = length(c); if (uAtm.y > .5) { T = r < RT ? transSol(c, s) : vec3(1); if (VENUS && r < RB + 90.) T = vec3(0); } if (esfera(c, s, uAtm.y > .5 ? RB : length(uUp.w) * 1.).x > 0.) T = vec3(0); float en = smoothstep(.62, .5, max(abs(uPos.x - .5), abs(uPos.y - .5)) * .8); vK = vec4(T * v * en * vec3(1., .95, .88), uAtm.y > .5 && r < RB + 60. ? .55 : 1.);
}
