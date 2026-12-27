#include "comun.glsl"
#ifdef HORNO
struct Mat { vec4 t, p, e; }; layout(std430, binding = 1) readonly buffer Mats { Mat mats[]; };
layout(binding = 0) uniform sampler2DArray tAlb; layout(binding = 1) uniform sampler2DArray tNrm; layout(binding = 2) uniform sampler2DArray tOrm;
in vec3 vN, vT; in vec2 vUv; in float vAO; flat in uint vMat; flat in float vSg; layout(location = 0) out vec4 o0; layout(location = 1) out vec4 o1;
void main() {
    Mat M = mats[vMat]; uint fl = floatBitsToUint(M.e.z); vec3 u = vec3(vUv * M.p.z, M.t.w), O = texture(tOrm, u).rgb; if ((fl & 8u) != 0u) { if (O.b * (1. + .24 * max(textureQueryLod(tOrm, u.xy).y, 0.)) < .5) discard; O.b = 1.; }
    vec2 nm = (texture(tNrm, u).rg * 2. - 1.) * M.p.w * .7; vec3 n = normalize(vN), t = normalize(vT - n * dot(n, vT)), b = cross(n, t) * vSg; if (!gl_FrontFacing && (fl & 4u) == 0u) n = -n; n = normalize(t * nm.x + b * nm.y + n * sqrt(max(1. - dot(nm, nm), .05))); o0 = vec4(texture(tAlb, u).rgb * M.t.rgb, 1.); o1 = vec4(n * .5 + .5, vAO * mix(1., O.b, .8));
}
#else
vec3 gira(vec4 q, vec3 v) { return v + 2. * cross(q.xyz, cross(q.xyz, v) + q.w * v); }
layout(binding = 3) uniform sampler2DArray tFA; layout(binding = 4) uniform sampler2DArray tFN; // color y normal premultiplicados por la cobertura
#ifdef SOMBRA
in vec2 vUv; flat in float vCapa; void main() { if (texture(tFA, vec3(vUv, vCapa)).a * (1. + .22 * max(textureQueryLod(tFA, vUv).y, 0.)) < .42) discard; }
#else
in vec3 vPos; in vec2 vUv; in vec4 vCl, vPr; flat in vec4 vQ; flat in float vCapa, vSem; flat in vec4 vTin;
#include "hoja.glsl"
layout(location = 0) out vec4 o0; layout(location = 1) out vec2 o1; layout(location = 2) out vec4 o2; layout(location = 3) out vec3 o3; layout(location = 4) out vec2 o4;
void main() {
    vec3 u = vec3(vUv, vCapa); vec4 A = texture(tFA, u); if (A.a * (1. + .22 * max(textureQueryLod(tFA, vUv).y, 0.)) < .42) discard; vec4 B = texture(tFN, u) / A.a; vec3 c = A.rgb / A.a * mix(vec3(.84, .91, .80), vec3(1.16, 1.08, 1.02), fract(vSem * 7.77)), n = normalize(gira(vQ, B.rgb * 2. - 1.)); vec4 K = textureLod(tFA, vec3((floor(vUv * vec2(6, 3)) + .5) / vec2(6, 3), vCapa), 4.); c = tonoHoja(c, K.rgb / max(K.a, .05), vTin.rgb);
    o0 = vec4(sqrt(clamp(c, 0., 1.)), clamp(B.a, 0., 1.)); o1 = octE(n); o2 = vec4(.96, 0., .125, 0.); o3 = vec3(0); o4 = (vCl.xy / vCl.w - vPr.xy / vPr.w) * .5;
}
#endif
#endif
