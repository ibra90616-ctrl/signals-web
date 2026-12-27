#include "comun.glsl"
#include "malla.glsl"
layout(location = 0) in vec3 aPos; layout(location = 1) in vec2 aNrm; layout(location = 2) in vec2 aTan; layout(location = 3) in vec2 aUv; layout(location = 4) in vec4 aCol; layout(location = 5) in uvec4 aMat;
#define MATID (aMat.x | aMat.w << 8u)
 layout(location = 6) in uint aInst;
#if defined(SOMBRA) || defined(VIVO)
uniform mat4 uLuz;
#endif
#ifdef SOMBRA
out vec2 vUv; flat out uint vMat;
#else
out float vAb; out vec3 vPos, vN, vT, vLoc, vNl; out vec2 vUv; out vec4 vCol, vCl, vPr; flat out uvec2 vMat; flat out uint vI; flat out float vSg;
#endif
// Chapa golpeada: cada abolladura es un lugar con su alcance, y hacia donde y cuanto se hundio; en w, cuanta pintura salto. Donde se juntan varias vale el promedio, no la suma.
layout(std140, binding = 2) uniform Abollas { vec4 uBollo[512]; };
float golpea(int c, inout vec3 p, inout vec3 n) {
    vec3 p0 = p, dn = vec3(0), sd = vec3(0); float sw = 0., ab = 0.; int i0 = c >> 4, i1 = i0 + (c & 15);
    for (int i = i0; i <= i1; i++) { vec4 A = uBollo[i * 2], D = uBollo[i * 2 + 1]; vec3 r = p0 - A.xyz; float q = dot(r, r) / (A.w * A.w); if (q >= 1.) continue; float w = (1. - q) * (1. - q); sw += w; sd += D.xyz * w; dn += r * (-4. * (1. - q) / (A.w * A.w) * dot(D.xyz, n)); ab = max(ab, min(w * 1.6, 1.) * D.w); }
    if (sw <= 0.) return 0.; float z = 1. / max(1., sw); sd *= z; dn *= z; p += sd; float l = length(sd);
    if (l > .004) { vec3 u = sd / l, k = p0 * 5.3 + 3.7; float a0 = ruido(k), e = .3, am = min(.42 * l, .16); vec3 g = vec3(ruido(k + vec3(e, 0, 0)), ruido(k + vec3(0, e, 0)), ruido(k + vec3(0, 0, e))) - a0; p += u * (a0 - .5) * am; dn += g * (5.3 / e * am * dot(u, n)); } // arrugas de un palmo
    float ln = length(dn); n = normalize(n - dn * min(1., 1.3 / max(ln, 1e-4))); return ab;
}
// Paracaidas: la forma sale de cuanto se inflo (par.y), el largo de cuerdas (par.z, en diametros) y el tiempo. Unidades: un diametro nominal. Origen donde se juntan las cuerdas, +Z hacia la copa.
float ECH = 0.; // 1: la tela ya cayo y quedo desparramada en el suelo (local: x hacia arriba, z a lo largo)
vec3 copa(float u, float v, float g, float Ll, float t) {
    float a = u * 6.2831853, b = abs(sin(a * 12.)), fi = v * 1.70, am = mix(.050, .0055, g) * (1. - .94 * ECH), g1 = clamp(g * 1.6 - v * .6 * (1. - g), 0., 1.);
    float rF = .35 * sin(fi) * (.955 + .085 * b * sin(fi)), rS = .030 + .020 * b + .012 * v, zF = .235 * cos(fi), zS = (1. - v) * .46; float r = mix(rS, rF * (1. + .025 * sin(t * 3.1)), g1), z = mix(zS, zF, g1);
    float o = sin(a * 3. + t * 8.7) * .6 + sin(a * 5. - t * 13.1 + v * 7.) * .4, o2 = sin(a * 2. - t * 6.3 + v * 9.) * .6 + sin(a * 7. + t * 15.) * .4; r += am * v * o * (.4 + b); z += am * .7 * v * o2; float sk = mix(.05, .345, g); vec3 q = vec3(r * cos(a), r * sin(a), sqrt(max(Ll * Ll - sk * sk, .01)) + z);
    if (ECH > 0.) q = mix(q, vec3(.006 + .034 * smoothstep(-.22, .22, cos(a)) + .015 * abs(sin(a * 6. + v * 7.)) * v, q.y * 4.4 + .05 * sin(v * 5. + a * 2.) * v, q.z + .05 * sin(a * 3.) * v), ECH); return q;
}
void main() {
    uint k = aInst + uBase; Inst I = inst[k]; float z = float(aMat.y) / 255.; vec3 p = aPos * I.par.x; vec3 n = octD(aNrm); float w = mix(1., I.par.z, z); if ((aMat.z & 4u) != 0u) p.x += z * I.par.y; else { p.xy *= w; p.z += z * I.par.y; }
    float k2 = I.m0.z * I.m0.z + I.m1.z * I.m1.z + I.m2.z * I.m2.z; n.z /= max(k2, 1e-4); // achatado: la normal va al reves que la forma
    if (I.par.w != 0.) n = normalize(vec3(n.xy, n.z + I.par.w * length(n.xy))); // conos estirados
    if ((aMat.z & 8u) != 0u) { // tela y cuerdas de paracaidas
        float g = I.par.y, L = I.par.z, t = uT.x + I.ext.w * 17.; ECH = I.par.w; if (aPos.z > 4.) { float h = aPos.y, w1 = sin(h * 9. - t * 11.) * .10 * h + sin(h * 23. - t * 19.) * .03 * h; p = vec3((aPos.x - .5) * .09, w1, h) * vec3(1); float th = sin(h * 5. - t * 4.) * .8 * h; p.xy = mat2(cos(th), -sin(th), sin(th), cos(th)) * p.xy; p *= I.par.x * L; n = normalize(vec3(sin(th), cos(th), .3)); }
        else if (aPos.z < .5) { p = copa(aPos.x, aPos.y, g, L, t); vec3 e1 = copa(aPos.x + .004, aPos.y, g, L, t) - p, e2 = copa(aPos.x, aPos.y + .02, g, L, t) - p; n = normalize(cross(e2, e1) + vec3(0, 0, 1e-6)); if (dot(n, vec3(p.xy, p.z - sqrt(max(L * L - .1, .01)) + .05)) < 0.) n = -n; p *= I.par.x; }
        else { vec3 s = copa(aPos.x, 1., g, L, t); float h = aPos.y - 1.; p = s * (1. - h); p.xy += .006 * sin(h * 3.1416) * vec2(sin(t * 5. + aPos.x * 40.), cos(t * 4. + aPos.x * 31.)); p *= I.par.x; float di = length(vec3(dot(I.m0, vec4(p, 1)), dot(I.m1, vec4(p, 1)), dot(I.m2, vec4(p, 1)))), q = (aPos.z - 1.) * 6.2831853; n = vec3(cos(q), sin(q), 0); p += n * max(.00045 * I.par.x, di * .00042); }
    }
    float ab = I.ext2.y >= 8. ? golpea(int(I.ext2.y + .5) - 8, p, n) : 0.;
#ifdef CAPA
    bool cal = (floatBitsToUint(mats[MATID].e.z) & 512u) != 0u; if (cal != (CAPA == 1)) { gl_Position = vec4(2, 2, 2, 1); return; }
#endif
    vec4 q = vec4(p, 1); vec3 P = vec3(dot(I.m0, q), dot(I.m1, q), dot(I.m2, q));
#ifdef ABOMBA
#endif
#ifdef SOMBRA
    vUv = (floatBitsToUint(mats[MATID].e.z) & 4u) != 0u ? aUv : aUv * I.par.x; vMat = MATID; gl_Position = uLuz * vec4(P, 1);
#else
    vec3 t = octD(aTan); vPos = P; vN = vec3(dot(I.m0.xyz, n), dot(I.m1.xyz, n), dot(I.m2.xyz, n)); vT = vec3(dot(I.m0.xyz, t), dot(I.m1.xyz, t), dot(I.m2.xyz, t)); vNl = n; vSg = ((aMat.z & 1u) != 0u ? -1. : 1.) * I.ext2.z;
    vAb = ab; vLoc = p; vUv = aUv; vCol = aCol; vMat = uvec2(MATID, aMat.y); vI = k; vCl = uVPn * vec4(P, 1); vec3 Q = vec3(dot(I.p0, q), dot(I.p1, q), dot(I.p2, q)); vPr = uPVP * vec4(Q, 1); gl_Position = uVP * vec4(P, 1); gl_ClipDistance[0] = dot(uFilo, vec4(P, 1));
#ifdef VIVO
    gl_Position = uLuz * vec4(P, 1);
#endif
#if defined(CAPA) && CAPA == 1
    gl_Position.z += 2e-5 * gl_Position.w * 0. + 1.5e-7 * gl_Position.w; gl_Position.z *= 1.00035; // calcomanias: apenas hacia la camara (z invertida)
#endif
#endif
}
