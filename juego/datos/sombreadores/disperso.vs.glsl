#include "comun.glsl"
#include "disperso.glsl"
struct Mat { vec4 t, p, e; }; layout(std430, binding = 1) readonly buffer Mats { Mat mats[]; };
layout(location = 0) in vec3 aPos; layout(location = 1) in vec2 aNrm; layout(location = 2) in vec2 aTan; layout(location = 3) in vec2 aUv; layout(location = 4) in vec4 aCol; layout(location = 5) in uvec4 aMat; layout(location = 6) in uint aInst;
#define MATID (aMat.x | aMat.w << 8u)
#ifdef SOMBRA
uniform mat4 uLuz; out vec2 vUv; flat out uint vMat;
#else
out vec3 vPos, vN, vT; out vec2 vUv; out vec4 vCl, vPr; out float vAlto; flat out uvec2 vMat; flat out vec4 vTin; flat out float vSg, vBos; out float vAO; flat out float vChica; // vChica: piedrita suelta de unos centimetros
#endif
// Viento: el tronco se inclina y vuelve, las puntas tiemblan. z: flexion del vertice (0 base, 1 punta); H: altura sobre la base.
vec3 mece(vec3 v, float z, float H, float sem, float cl, float t) {
    float W = uViento.w, f = sem * 40. + dot(v, vec3(.05)), g = .62 + .38 * sin(t * .53 + sem * 9.) * sin(t * .29 + sem * 23.); vec3 d = uViento.xyz / max(W, .01); if (cl > 2.5) return vec3(0);
    if (cl > 1.5) return d * z * z * W * (.030 * g + .020 * sin(t * 1.35 + f)) + vec3(sin(t * 6.1 + f * 3. + v.x * 1.7), sin(t * 7.3 + f * 5. + v.y * 2.1), sin(t * 5.7 + f + v.z * 1.9)) * z * .0035 * min(W, 14.);
    float k = W / (W + 9.); return (d * k * (.42 * g + .16 * sin(t * 2.3 + f * 2.)) - vec3(0)) * z * z * max(H, .1) * (cl < .5 ? 1. : .35) + vec3(sin(t * 8.1 + f * 3.), sin(t * 9.7 + f * 5.), 0.) * z * k * .02 * max(H, .1);
}
void main() {
    Dis D = dis[aInst]; vec4 O = pag[aInst >> 6u], q = cuat(D.q), E = uEsp[D.d & 63u]; vec3 b = O.xyz + D.p.xyz; vec2 os = unpackUnorm2x16(D.e); float s = abs(D.p.w) * encoge(length(b), O.w, os.x, E), z = float(aMat.y) / 255.; float al = poda(D) * smoothstep(.15, 2.1, aPos.z); vec3 v = gira(q, aPos * s + vec3(0, 0, al)); float H = aPos.z * s + al, t = uT.x; vec3 P = b + v + mece(v, z, H, os.y, E.z, t);
#ifdef SOMBRA
    vUv = (floatBitsToUint(mats[MATID].e.z) & 4u) != 0u ? aUv : aUv * s; vMat = MATID; gl_Position = uLuz * vec4(P, 1);
#else
    vPos = P; vN = gira(q, octD(aNrm)); vT = gira(q, octD(aTan)); vSg = (aMat.z & 1u) != 0u ? -1. : 1.; vUv = (floatBitsToUint(mats[MATID].e.z) & 4u) != 0u ? aUv : aUv * s + os.y * vec2(7.31, 3.17); vMat = uvec2(MATID, uint(E.z + .5)); vTin = vec4(unpackUnorm4x8(D.d).yzw, os.y); vTin.rgb *= vTin.rgb; vChica = E.z > 2.5 && E.z < 3.5 ? 1. - smoothstep(.06, .20, 2. * E.y * s) : 0.; vAlto = H * mix(1., .16 / max(2. * E.y * s, .01), vChica); vAO = aCol.r; vBos = float(D.d >> 6u & 3u) / 3.;
    vCl = uVPn * vec4(P, 1); vPr = uPVP * vec4(b + v + mece(v, z, H, os.y, E.z, t - uT.y), 1); gl_Position = uVP * vec4(P, 1); gl_ClipDistance[0] = dot(uFilo, vec4(P, 1));
#endif
}
