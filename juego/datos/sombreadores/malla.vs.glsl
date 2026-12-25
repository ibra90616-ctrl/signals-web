#include "comun.glsl"
#include "malla.glsl"
layout(location = 0) in vec3 aPos; layout(location = 1) in vec2 aNrm; layout(location = 2) in vec2 aTan; layout(location = 3) in vec2 aUv; layout(location = 4) in vec4 aCol; layout(location = 5) in uvec4 aMat; layout(location = 6) in uint aInst;
#ifdef SOMBRA
uniform mat4 uLuz;
out vec2 vUv; flat out uint vMat;
#else
out vec3 vPos, vN, vT, vLoc, vNl; out vec2 vUv; out vec4 vCol, vCl, vPr; flat out uvec2 vMat; flat out uint vI; flat out float vSg;
#endif
void main() {
    uint k = aInst + uBase; Inst I = inst[k]; float z = float(aMat.y) / 255.; vec3 p = aPos * I.par.x; vec3 n = octD(aNrm); float w = mix(1., I.par.z, z); p.xy *= w; p.z += z * I.par.y;
    if (I.par.w > 0.) n = normalize(vec3(n.xy, n.z * I.par.w)); // conos estirados
#ifdef CAPA
    bool cal = (floatBitsToUint(mats[aMat.x].e.z) & 512u) != 0u; if (cal != (CAPA == 1)) { gl_Position = vec4(2, 2, 2, 1); return; }
#endif
    vec4 q = vec4(p, 1); vec3 P = vec3(dot(I.m0, q), dot(I.m1, q), dot(I.m2, q));
#ifdef ABOMBA
    P += vec3(dot(I.m0.xyz, n), dot(I.m1.xyz, n), dot(I.m2.xyz, n)) * I.ext2.w;
#endif
#ifdef SOMBRA
    vUv = aUv * I.par.x; vMat = aMat.x; gl_Position = uLuz * vec4(P, 1);
#else
    vec3 t = octD(aTan); vPos = P; vN = vec3(dot(I.m0.xyz, n), dot(I.m1.xyz, n), dot(I.m2.xyz, n)); vT = vec3(dot(I.m0.xyz, t), dot(I.m1.xyz, t), dot(I.m2.xyz, t)); vNl = n; vSg = ((aMat.z & 1u) != 0u ? -1. : 1.) * I.ext2.z;
    vLoc = p; vUv = aUv; vCol = aCol; vMat = aMat.xy; vI = k; vCl = uVPn * vec4(P, 1); vec3 Q = vec3(dot(I.p0, q), dot(I.p1, q), dot(I.p2, q)); vPr = uPVP * vec4(Q, 1); gl_Position = uVP * vec4(P, 1);
#if defined(CAPA) && CAPA == 1
    gl_Position.z += 2e-5 * gl_Position.w * 0. + 1.5e-7 * gl_Position.w; gl_Position.z *= 1.00035; // calcomanias: apenas hacia la camara (z invertida)
#endif
#endif
}
