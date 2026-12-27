// variantes: | GUIRNALDA 1
// Banderas en su asta, con la tela que ondea y se cae cuando no hay viento, y guirnaldas de banderines de lado a lado de la calle.
#include "comun.glsl"
struct Tela { vec4 a, b, c; }; layout(std430, binding = 0) readonly buffer Telas { Tela te[]; }; // a: pie del asta y alto de la tela (en la guirnalda, una punta y cuanto cuelga); b: punta del asta (la otra punta) y cual bandera; c: viento de ese lugar (m/s) y al azar
uniform float uPx; // metros por pixel a un metro
out vec3 vPos, vN, vUv; out vec4 vCl, vPr; flat out vec4 vC; // vUv.z: capa, -1 = asta; vC: color liso y si es tela
const vec2 E6[6] = vec2[6](vec2(0, 0), vec2(1, 0), vec2(1, 1), vec2(0, 0), vec2(1, 1), vec2(0, 1));
#ifdef GUIRNALDA
uniform vec4 uCol[8];
vec3 punto(Tela T, float s, float t, float ab) { vec3 d = T.b.xyz - T.a.xyz, P = T.a.xyz + d * s - uUp.xyz * (T.a.w * 4. * s * (1. - s)); vec3 n = normalize(cross(d, uUp.xyz)); float w = dot(T.c.xyz, n); float m = clamp(w * .09, -.8, .8) + (.10 + .05 * abs(w)) * sin(t * 3.1 + s * 40. + T.c.w * 50.) + .05 * sin(t * 7.3 + s * 71.); return P + n * (m * .1 * sin(3.14159 * s)) + (-uUp.xyz * cos(m) + n * sin(m)) * ab; }
void main() {
    Tela T = te[gl_InstanceID]; int j = gl_VertexID / 6; vec2 e = E6[gl_VertexID % 6]; float L = length(T.b.xyz - T.a.xyz), pa = max(.34, L / 28.), n = floor(L / pa), s = (float(j) + .5) * pa / L; bool papel = fract(T.c.w * 7.) < .4; float an = min(papel ? .30 : .24, pa * .9), al = papel ? .24 : .30; if (float(j) >= n) { gl_Position = vec4(2, 2, 2, 1); vCl = vPr = vec4(1); vPos = vN = vUv = vec3(0); vC = vec4(0); return; }
    float x = (e.x - .5) * an * (papel ? 1. : 1. - e.y) / L; vec3 P = punto(T, s + x, uT.x, e.y * al), Q = punto(T, s + x, uT.x - uT.y, e.y * al), A = punto(T, s, uT.x, 0.), B = punto(T, s, uT.x, al), C = punto(T, s + .01, uT.x, 0.); vN = normalize(cross(B - A, C - A)); vPos = P; vUv = vec3(e, -1); vC = vec4(uCol[(j * 5 + int(T.c.w * 97.)) & 7].rgb, 1); vCl = uVPn * vec4(P, 1); vPr = uPVP * vec4(Q, 1); gl_Position = uVP * vec4(P, 1); gl_ClipDistance[0] = dot(uFilo, vec4(P, 1));
}
#else
vec3 tela(Tela T, float s, float t, float ti) { // s: desde el asta hasta la punta suelta; t: de arriba a abajo
    vec3 d = T.b.xyz - T.a.xyz, up = uUp.xyz, h = -normalize(d), w = T.c.xyz - up * dot(T.c.xyz, up); float H = T.a.w, L = H * 1.5, v = length(w), fu = clamp((v * (.80 + .35 * sin(ti * .41 + T.c.w * 30.)) - .4) / 6.5, .03, 1.), az = T.c.w * 60.; vec3 f = v > .01 ? w / v : vec3(0); bool incl = dot(h, up) > -.93; vec3 top = T.b.xyz + h * .06, fd; vec2 q;
    if (incl) { vec3 u2 = -up; fd = normalize(u2 + f * (.10 + .55 * fu)); q = vec2(s, 0.); } else { fd = normalize(f + cross(up, f) * .16 * sin(ti * .7 + az)); float th = mix(1.45, .10, sqrt(fu)); q = vec2(sin(th * s) / th, (1. - cos(th * s)) / th); }
    vec3 n = normalize(cross(h, fd)); float am = L * mix(.055, .10, fu) * s * (incl ? .7 : 1.), fr = 1.1 + 1.5 * fu, o = am * (sin(6.2832 * (s * 1.15 - ti * fr) + t * 1.5 + az) + .42 * sin(6.2832 * (s * 2.4 - ti * fr * 1.6) + t * 2.6 + az * 3.)); return top + h * (t * H) + fd * (q.x * L) - up * (q.y * L) + n * o;
}
void main() {
    Tela T = te[gl_InstanceID]; int k = gl_VertexID; vec2 e; vec3 P, Q, d = T.b.xyz - T.a.xyz; if (k < 36) { int c = k / 6; e = E6[k % 6]; float a = (float(c) + e.x) * 1.0472, La = length(d), r = max(mix(.022, .012, e.y) * (1. + La * .12), .5 * uPx * length(T.a.xyz)); vec3 z = d / La, x = normalize(cross(z, abs(z.x) < .8 ? vec3(1, 0, 0) : vec3(0, 1, 0))), y = cross(z, x); vN = x * cos(a) + y * sin(a); P = Q = T.a.xyz + d * e.y + vN * r; vUv = vec3(e, -1); vC = vec4(.62, .63, .64, 0); }
    else { k -= 36; int c = k / 6; e = (vec2(c % 14, c / 14) + E6[k % 6]) / vec2(14, 7); float t = uT.x; P = tela(T, e.x, e.y, t); Q = tela(T, e.x, e.y, t - uT.y); vec3 dx = tela(T, e.x + .02, e.y, t) - P, dy = tela(T, e.x, e.y + .02, t) - P; vN = normalize(cross(dx, dy)); vUv = vec3(e, floor(T.b.w)); vC = vec4(0, 0, 0, 1); }
    vPos = P; vCl = uVPn * vec4(P, 1); vPr = uPVP * vec4(Q, 1); gl_Position = uVP * vec4(P, 1); gl_ClipDistance[0] = dot(uFilo, vec4(P, 1));
}
#endif
