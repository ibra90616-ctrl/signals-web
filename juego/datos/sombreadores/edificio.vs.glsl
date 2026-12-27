// variantes: | SOMBRA 1 | SOMBRA 1;BAJOS 1 | SOMBRA 1;CALADO 1
#include "comun.glsl"
#include "edificio.glsl"
struct Blo { vec4 o, s; }; layout(std430, binding = 1) readonly buffer Blos { Blo blo[]; }; // donde empieza y cuanto mide el bloque; o.w: tesela; s.w: donde empiezan los datos
struct Tes { vec4 e, n, u, c; }; layout(std430, binding = 2) readonly buffer Teses { Tes tes[]; }; // ejes en el centro de la tesela; e.w: curvatura de los meridianos; c: centro (altitud 0) desde la camara, 1 / radio
layout(location = 6) in uint aInst;
uniform vec4 uQui[24]; uniform int uNQui; // cercos volteados: el medio de cada tramo, desde la camara
#ifdef SOMBRA
uniform mat4 uLuz;
#ifdef CALADO
out vec4 vW; flat out uvec4 vI;
#endif
#else
out vec3 vPos, vN; flat out vec3 vT; out vec4 vW, vCl, vPr; flat out uvec4 vI; // vT: a lo largo de la cara; vW: metros por la cara, altura sobre el piso, tope, largo de la fachada (en los carteles: 0..1, 0..1, alto y ancho); vI: datos, tipo, cual cartel, cara
#endif
vec3 punta(uvec4 a, uvec4 b, uint i) { uvec3 j = uvec3(0, 1, 2) + i * 3u, r; for (int k = 0; k < 3; k++) { uint w = j[k] >> 1u, v = w < 4u ? a[w] : b[w - 4u]; r[k] = (j[k] & 1u) == 1u ? v >> 16u : v & 65535u; } return vec3(r) / 65535.; }
float ang(uint v) { int s = int(v & 127u); if (s > 63) s -= 128; return float(s) * (.5235988 / 63.); }
void main() {
    Blo B = blo[aInst]; Tes T = tes[int(B.o.w)]; uint id = uint(gl_VertexID), k = id >> 2u, i = id & 3u; uvec4 a = cara[k * 2u], b = cara[k * 2u + 1u]; vec3 q0 = punta(a, b, i) * B.s.xyz, q = B.o.xyz + q0;
    float E = q.x * (1. - T.e.w * q.y), N = q.y + .5 * T.e.w * (q.x * q.x - q.y * q.y), f = 1. + q.z * T.c.w; vec3 P = T.c.xyz + (T.e.xyz * E + T.n.xyz * N) * f + T.u.xyz * (q.z - (E * E + N * N) * .5 * T.c.w);
    if (uNQui > 0) { uint tq = b.w & 31u; if (tq == 12u || tq == 21u || tq == 22u) { vec3 m0 = B.o.xyz + (punta(a, b, 0u) + punta(a, b, 1u) + punta(a, b, 2u) + punta(a, b, 3u)) * .25 * B.s.xyz; float e = m0.x * (1. - T.e.w * m0.y), l = m0.y + .5 * T.e.w * (m0.x * m0.x - m0.y * m0.y); vec3 c = T.c.xyz + (T.e.xyz * e + T.n.xyz * l) * (1. + m0.z * T.c.w) + T.u.xyz * (m0.z - (e * e + l * l) * .5 * T.c.w); for (int j = 0; j < uNQui; j++) { vec3 d = c - uQui[j].xyz; float h = dot(d, T.u.xyz); if (abs(h) < 3.5 && dot(d, d) - h * h < .02) { gl_Position = vec4(0, 0, -1, 1); return; } } } }
#ifdef SOMBRA
    gl_Position = uLuz * vec4(P, 1);
#ifdef CALADO
    { vec3 p0 = punta(a, b, 0u) * B.s.xyz, p1 = punta(a, b, 1u) * B.s.xyz, p3 = punta(a, b, 3u) * B.s.xyz; uint ti = b.w & 31u; bool fin = i == 1u || i == 2u; vI = uvec4(0u, ti, b.w >> 18u, k); vW = ti == 12u ? vec4(float(b.z >> 16u) * .05 + (fin ? length(p1.xy - p0.xy) : 0.), q0.z, 0, 0) : vec4(fin ? 1. : 0., i >= 2u ? 1. : 0., length(p3 - p0), length(p1 - p0)); }
#endif
#ifdef BAJOS
    { uint t = b.w & 31u; if (t != 1u && t != 4u && t != 7u && t != 8u && t != 14u && t != 18u) gl_Position = vec4(0, 0, -1, 1); } // solo lo que puede tener aire abajo
#endif
#else
    vec3 p0 = punta(a, b, 0u) * B.s.xyz, p1 = punta(a, b, 1u) * B.s.xyz, p2 = punta(a, b, 2u) * B.s.xyz, p3 = punta(a, b, 3u) * B.s.xyz, n = cross(p2 - p0, p3 - p1); n = normalize(n + vec3(0, 0, 1e-9)); uint ti = b.w & 31u, d = uint(B.s.w) + (b.z & 65535u); uvec4 D = cara[d * 2u + 1u]; float piso = uintBitsToFloat(D.z) - B.o.z, lar = float(b.w >> 5u & 8191u) * .1, u0 = float(b.z >> 16u) * .05; bool fin = i == 1u || i == 2u;
    vec3 t = length(n.xy) > .02 ? normalize(vec3(-n.y, n.x, 0)) : vec3(1, 0, 0), m = n; bool cartel = ti == 14u || ti >= 16u; float da = cartel ? 0. : ang(b.w >> 18u), db = cartel ? 0. : ang(b.w >> 25u);
    if (ti == 15u) { float h = fin ? da : -da, v = i < 2u ? -db : db; m.xy = mat2(cos(h), sin(h), -sin(h), cos(h)) * m.xy; float r = length(m.xy), z = m.z; m = vec3(m.xy / max(r, 1e-4) * (r * cos(v) - z * sin(v)), z * cos(v) + r * sin(v)); }
    else if (abs(da) + abs(db) > 0.) { float h = fin ? db : da; m.xy = mat2(cos(h), sin(h), -sin(h), cos(h)) * m.xy; }
    if (ti == 1u || ti == 2u || ti == 5u && abs(n.z) > .7) { if (abs(n.z) > .995) { float r = (float(cara[d * 2u].w >> 16u) / 65535. - .5) * 6.2831853; t = vec3(cos(r), sin(r), 0); } vW = vec4(dot(q0, t), dot(q0, cross(n, t)), u0, lar); }
    else if (cartel) vW = vec4(fin ? 1. : 0., i >= 2u ? 1. : 0., length(p3 - p0), length(p1 - p0));
    else if (ti == 7u) vW = vec4(u0 + (fin ? length(p1.xy - p0.xy) : 0.), (i < 2u ? -.5 : .5) * (fin ? length(p2.xy - p1.xy) : length(p3.xy - p0.xy)), (fin ? length(p2.xy - p1.xy) : length(p3.xy - p0.xy)) * .5, lar);
    else if (abs(n.z) > .7) vW = vec4(dot(q0, t), dot(q0, cross(n, t)), 0., lar);
    else vW = vec4(u0 + (fin ? length(p1.xy - p0.xy) : 0.), q0.z - (ti > 7u && ti < 13u ? 0. : piso), (fin ? p2.z : p3.z) - piso, lar);
    vPos = P; vN = T.e.xyz * m.x + T.n.xyz * m.y + T.u.xyz * m.z; vT = T.e.xyz * t.x + T.n.xyz * t.y + T.u.xyz * t.z; vI = uvec4(d, ti, b.w >> 18u, k); vCl = uVPn * vec4(P, 1); vPr = uPVP * vec4(P, 1); gl_Position = uVP * vec4(P, 1); gl_ClipDistance[0] = dot(uFilo, vec4(P, 1));
#endif
}
