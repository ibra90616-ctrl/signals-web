// variantes: | HORNO 1 | SOMBRA 1
// Arboles y matas lejanos: tarjeta que mira a la camara con el modelo ya fotografiado desde 18 lados (6 rumbos x 3 alturas). HORNO saca esas fotos.
#include "comun.glsl"
#ifdef HORNO
struct Mat { vec4 t, p, e; }; layout(std430, binding = 1) readonly buffer Mats { Mat mats[]; };
layout(location = 0) in vec3 aPos; layout(location = 1) in vec2 aNrm; layout(location = 2) in vec2 aTan; layout(location = 3) in vec2 aUv; layout(location = 4) in vec4 aCol; layout(location = 5) in uvec4 aMat;
#define MATID (aMat.x | aMat.w << 8u)
uniform vec4 uCen; uniform vec3 uDir; out vec3 vN, vT; out vec2 vUv; out float vAO; flat out uint vMat; flat out float vSg; // uCen: centro y radio
void main() { vec3 r = normalize(cross(vec3(0, 0, 1), uDir)), u = cross(uDir, r), p = (aPos - uCen.xyz) / uCen.w; gl_Position = vec4(dot(p, r), dot(p, u), .5 + .49 * dot(p, uDir), 1); vN = octD(aNrm); vT = octD(aTan); vSg = (aMat.z & 1u) != 0u ? -1. : 1.; vUv = aUv; vAO = aCol.r; vMat = MATID; }
#else
#include "disperso.glsl"
layout(location = 6) in uint aInst; uniform vec4 uCen[64]; uniform vec4 uCapaI[64]; uniform mat4 uLuz; out vec3 vPos; out vec2 vUv; out vec4 vCl, vPr; flat out vec4 vQ; flat out float vCapa, vSem; flat out vec4 vTin;
void main() {
    Dis D = dis[aInst]; vec4 O = pag[aInst >> 6u], q = cuat(D.q); uint sp = D.d & 63u; vec4 E = uEsp[sp], C = uCen[sp]; vec3 b = O.xyz + D.p.xyz; vec2 os = unpackUnorm2x16(D.e); float s = abs(D.p.w) * encoge(length(b), O.w, os.x, E); float al = poda(D); vec3 c = b + gira(q, C.xyz * s + vec3(0, 0, al * .5)), v =
#ifdef SOMBRA
        uSol.xyz,
#else
        -normalize(c),
#endif
        m = gira(vec4(-q.xyz, q.w), v);
    float el = degrees(asin(clamp(m.z, -1., 1.))), az = atan(m.y, m.x) / (PI / 3.); int ia = int(floor(az + 6.5)) % 6, ie = el < 22. ? 0 : el < 55. ? 1 : 2; vec3 r = abs(m.z) > .9995 ? vec3(0, 1, 0) : normalize(cross(vec3(0, 0, 1), m)), u = cross(m, r); const vec2 K[6] = vec2[](vec2(-1, -1), vec2(1, -1), vec2(1, 1), vec2(-1, -1), vec2(1, 1), vec2(-1, 1)); vec2 k = K[gl_VertexID];
    vUv = (vec2(ia, ie) + k * .5 + .5) / vec2(6, 3); vCapa = uCapaI[sp].x; vTin = vec4(unpackUnorm4x8(D.d).yzw, E.z); vTin.rgb *= vTin.rgb;
#ifdef SOMBRA
    gl_Position = uLuz * vec4(c + (gira(q, r) * k.x + gira(q, u) * k.y) * C.w * s + gira(q, vec3(0, 0, al * .5 * k.y * u.z)), 1);
#else
    vec3 P = c + (gira(q, r) * k.x + gira(q, u) * k.y + v * .5) * C.w * s + gira(q, vec3(0, 0, al * .5 * k.y * u.z)); /* la tarjeta se estira: el pie no se despega del suelo */ vPos = P; vQ = q; vSem = os.y; vCl = uVPn * vec4(P, 1); vPr = uPVP * vec4(P, 1); gl_Position = uVP * vec4(P, 1); gl_ClipDistance[0] = dot(uFilo, vec4(P, 1));
#endif
}
#endif
