// variantes: | SOMBRA 1
// La multitud: cada vertice sigue a dos huesos (A y B, con el peso de A), y cada hueso sale de una tabla con todas las poses ya resueltas.
#include "comun.glsl"
struct Pers { vec4 p, q, a, b; uvec4 c, d; }; layout(std430, binding = 0) readonly buffer Perss { Pers pe[]; }; // p: lugar (desde la camara) y rumbo; q: tamano, fase, fase de la otra pose, cuanto queda de la otra; a, b: lo mismo en el cuadro anterior; c: donde empiezan las dos poses, colores de arriba y de abajo; d: pelo, piel, calzado, abrigo
layout(std430, binding = 2) readonly buffer Huesos { vec4 hu[]; };
layout(location = 0) in vec3 aPos; layout(location = 1) in vec2 aNrm; layout(location = 2) in vec2 aTan; layout(location = 3) in vec2 aUv; layout(location = 4) in vec4 aCol; layout(location = 5) in uvec4 aMat; layout(location = 6) in uint aInst;
uniform vec4 uEj[3]; // este, norte y arriba
#ifdef SOMBRA
uniform mat4 uLuz;
#else
uniform float uLejos, uCerca; // uCerca: a menos de esto de la camara no se dibuja a nadie, para que no tape todo
out vec3 vPos, vN, vT; out vec2 vUv; out vec4 vCl, vPr; out float vAo; flat out vec4 vTinte; flat out uint vMat; flat out float vVe, vSg; // vVe: cuanto se ve (se esfuma al borde de donde hay gente)
#endif
void hueso(uint base, float f, out vec4 r0, out vec4 r1, out vec4 r2) {
    float x = fract(f) * 32., k = fract(x); uint i = uint(x) & 31u, j = (i + 1u) & 31u, A = (aMat.y & 15u) * 3u, B = (aMat.y >> 4u) * 3u; uvec2 a = base + uvec2(i, j) * 45u + A, b = base + uvec2(i, j) * 45u + B; float w = aCol.a;
    r0 = mix(mix(hu[b.x], hu[b.y], k), mix(hu[a.x], hu[a.y], k), w); r1 = mix(mix(hu[b.x + 1u], hu[b.y + 1u], k), mix(hu[a.x + 1u], hu[a.y + 1u], k), w); r2 = mix(mix(hu[b.x + 2u], hu[b.y + 2u], k), mix(hu[a.x + 2u], hu[a.y + 2u], k), w);
}
void postura(uvec2 cual, vec3 q, out vec4 r0, out vec4 r1, out vec4 r2) { hueso(cual.x, q.x, r0, r1, r2); if (q.z > .002) { vec4 s0, s1, s2; hueso(cual.y, q.y, s0, s1, s2); r0 = mix(r0, s0, q.z); r1 = mix(r1, s1, q.z); r2 = mix(r2, s2, q.z); } }
vec3 gira(vec3 v, float yaw) { float s = sin(yaw), c = cos(yaw); return (uEj[0].xyz * s - uEj[1].xyz * c) * v.x + (uEj[0].xyz * c + uEj[1].xyz * s) * v.y + uEj[2].xyz * v.z; }
vec3 color(uint c) { vec3 q = vec3(c & 1023u, c >> 10u & 1023u, c >> 20u & 1023u) / 1023.; return q * q; }
void main() {
    Pers I = pe[aInst]; vec4 r0, r1, r2, v = vec4(aPos, 1); postura(I.c.xy, I.q.yzw, r0, r1, r2); vec3 P = I.p.xyz + gira(vec3(dot(r0, v), dot(r1, v), dot(r2, v)) * I.q.x, I.p.w);
#ifdef SOMBRA
    gl_Position = uLuz * vec4(P, 1);
#else
    vec3 n = octD(aNrm), t = octD(aTan); vN = gira(vec3(dot(r0.xyz, n), dot(r1.xyz, n), dot(r2.xyz, n)), I.p.w); vT = gira(vec3(dot(r0.xyz, t), dot(r1.xyz, t), dot(r2.xyz, t)), I.p.w); vPos = P; vUv = aUv; vAo = aCol.r; vMat = aMat.x | aMat.w << 8u; vSg = (aMat.z & 1u) != 0u ? -1. : 1.;
    uint r = uint(aCol.b * 6.375 + .5), c = r == 1u ? I.c.z : r == 2u ? I.c.w : r == 3u ? I.d.x : r == 4u ? I.d.y : r == 5u ? I.d.z : r == 6u ? I.d.w : 0u; vTinte = vec4(color(c), r == 0u ? 0. : r == 4u ? 2. : 1.); float d = length(I.p.xyz); vVe = 1. - smoothstep(uLejos * .86, uLejos * .98, d); { vec3 e = I.p.xyz; e += uEj[2].xyz * clamp(-dot(e, uEj[2].xyz), 0., 1.75 * I.q.x); vVe *= smoothstep(uCerca * .90, uCerca, length(e)); /* franja angosta: si no, el que se queda parado al lado de la camara parece un fantasma */ }
    vec3 Q; if (d < 60.) { postura(I.c.xy, I.b.xyz, r0, r1, r2); Q = I.a.xyz + gira(vec3(dot(r0, v), dot(r1, v), dot(r2, v)) * I.q.x, I.a.w); } else Q = P + I.a.xyz - I.p.xyz; vCl = uVPn * vec4(P, 1); vPr = uPVP * vec4(Q, 1); gl_Position = uVP * vec4(P, 1); gl_ClipDistance[0] = dot(uFilo, vec4(P, 1));
#endif
}
