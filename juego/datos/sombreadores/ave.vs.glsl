// variantes: | FINO 1 | SOMBRA 1
// Palomas, gaviotas y zanates. De lejos son 26 triangulos; de cerca (FINO) 276: cuerpo torneado, alas curvas, cola y patas que caminan. Caminan y picotean con las alas plegadas, o vuelan aleteando.
#include "comun.glsl"
struct Ave { vec4 p, q, v; uvec4 c; }; layout(std430, binding = 0) readonly buffer Aves { Ave av[]; }; // p: lugar y rumbo; q: cabeceo, inclinacion, aleteo o fase del paso (rad), tamano; v: velocidad y cuanto abre las alas; c: color del cuerpo (y tipo), de la cabeza (y azar), de las alas, de las puntas
uniform vec4 uEj[3]; uniform int uDesde;
#ifdef SOMBRA
uniform mat4 uLuz;
#else
out vec3 vPos, vN; out vec4 vCl, vPr; out vec3 vC, vL; out vec2 vW; flat out int vZ; flat out vec2 vT; // vL: lugar en el cuerpo; vZ: 0 cuerpo, 1 ala, 2 cola, 3 muslo, 4 pata; vT: tipo y azar
#endif
const vec3 B[16] = vec3[16](vec3(0, .15, .035), vec3(0, -.15, .012), vec3(0, .02, .062), vec3(0, .03, -.052), vec3(-.056, .03, .004), vec3(.056, .03, .004), vec3(0, .215, .078), vec3(0, .115, .07), vec3(0, .152, .118), vec3(0, .15, .045), vec3(-.031, .152, .083), vec3(.031, .152, .083), vec3(-.030, -.12, .018), vec3(.030, -.12, .018), vec3(.052, -.255, .0), vec3(-.052, -.255, .0));
const int T[54] = int[54](0, 2, 4, 0, 5, 2, 0, 4, 3, 0, 3, 5, 1, 4, 2, 1, 2, 5, 1, 3, 4, 1, 5, 3, 6, 8, 10, 6, 11, 8, 6, 10, 9, 6, 9, 11, 7, 10, 8, 7, 8, 11, 7, 9, 10, 7, 11, 9, 12, 13, 14, 12, 14, 15);
const ivec3 W[4] = ivec3[4](ivec3(0, 1, 2), ivec3(1, 3, 2), ivec3(2, 3, 4), ivec3(3, 5, 4));
vec3 ala(int i, float s, float a, float ab) { float a2 = a * 1.55 - .18; vec2 m = vec2(cos(a), sin(a)) * .14, u = m + vec2(cos(a2), sin(a2)) * .20; vec3 v = i == 0 ? vec3(.035, .095, .038) : i == 1 ? vec3(.040, -.045, .034) : i == 2 ? vec3(.035 + m.x, .125, .038 + m.y) : i == 3 ? vec3(.035 + m.x, -.040, .032 + m.y) : i == 4 ? vec3(.035 + u.x, .055, .038 + u.y) : vec3(.035 + u.x * .88, -.030, .034 + u.y * .88); vec3 p = i == 0 ? vec3(.040, .10, .045) : i == 1 ? vec3(.060, .03, .012) : i == 2 ? vec3(.050, .02, .055) : i == 3 ? vec3(.058, -.07, .012) : i == 4 ? vec3(.022, -.12, .036) : vec3(.026, -.20, .012); v = mix(p, v, ab); v.x *= s; return v; }
const vec4 PF[12] = vec4[12](vec4(-.150, .018, .012, .007), vec4(-.110, .012, .032, .024), vec4(-.055, .006, .050, .043), vec4(.005, .004, .058, .055), vec4(.060, .008, .055, .056), vec4(.102, .024, .043, .045), vec4(.128, .052, .029, .030), vec4(.146, .080, .022, .023), vec4(.160, .104, .0225, .0215), vec4(.180, .108, .0165, .0155), vec4(.193, .104, .0060, .0060), vec4(.212, .098, .0010, .0010)); // perfil de la cola al pico: y, z, medio ancho, medio alto
const vec2 ES[6] = vec2[6](vec2(0, 0), vec2(1, 0), vec2(1, 1), vec2(0, 0), vec2(1, 1), vec2(0, 1));
vec3 aro(int i, int j) { i = clamp(i, 0, 11); vec4 r = PF[i]; vec2 t = normalize(PF[min(i + 1, 11)].xy - PF[max(i - 1, 0)].xy); float a = float(j) * .78539816; vec2 q = vec2(cos(a), sin(a)); return vec3(q.x * r.z, r.x - t.y * q.y * r.w, r.y + t.x * q.y * r.w); }
vec3 alaF(vec2 w, float s, float a, float ab) { // w.x: del hombro a la punta; w.y: del borde de adelante al de atras
    float u = w.x, v = w.y, k = sin(PI * min(1., u * 1.1 + .06)), g = 1. - .62 * u * u; vec3 p = vec3(mix((.051 + .012 * k) * g, mix(.030, .007, u) + .012 * sin(PI * u), v), mix(.096, -.192, u) + .014 * v * (1. - u), mix(mix(.004, .016, u) - .020 * sin(PI * min(1., u * 1.25)), mix(.053, .025, u) + .006 * sin(PI * u), v)); p.x += .008 * sin(PI * v) * (1. - u);
    float a2 = a * 1.55 - .18, b = min(1., u / .4), m = max(0., (u - .4) / .6); vec2 q = vec2(cos(a), sin(a)) * .15 * b + vec2(cos(a2), sin(a2)) * .21 * m; vec3 o = vec3(.034 + q.x, mix(.095 + .034 * smoothstep(0., 1., b) - .085 * pow(m, 1.5), -.062 + .010 * b + .046 * m * m, v), .040 + q.y + .010 * sin(PI * min(1., v * 1.3)) * (1. - u)); p = mix(p, o, ab); p.x *= s; return p;
}
void main() {
    Ave A = av[gl_InstanceID + uDesde]; int k = gl_VertexID, z = 0; vec3 a = vec3(0), n = vec3(0, 0, 1), l; vec2 w = vec2(0); uint c = A.c.x; float ab = A.v.w; bool pie = false; float ca = cos(A.q.x), sa = sin(A.q.x), cr = cos(A.q.y), sr = sin(A.q.y), cy = cos(A.p.w), sy = sin(A.p.w); mat3 R = mat3(vec3(1, 0, 0), vec3(0, ca, sa), vec3(0, -sa, ca)) * mat3(vec3(cr, 0, -sr), vec3(0, 1, 0), vec3(sr, 0, cr));
#ifdef FINO
    if (k < 528) { int q = k / 6; vec2 e = ES[k % 6]; int i = q / 8 + int(e.x), j = q % 8 + int(e.y); a = aro(i, j); n = cross(aro(i, j + 1) - aro(i, j - 1), aro(i + 1, j) - aro(i - 1, j)); vec3 o = a - vec3(0, PF[i].xy); n = normalize(n * (dot(n, o) < 0. ? -1. : 1.)); if (ab < .5) a.y += .014 * sin(2. * A.q.z) * smoothstep(5., 8., float(i)); w = vec2(float(i) / 11., 0); c = i > 6 ? A.c.y : A.c.x; }
    else if (k < 672) { k -= 528; float s = k < 72 ? -1. : 1.; k %= 72; int q = k / 6; vec2 e = ES[k % 6]; w = vec2((float(q / 2) + e.x) / 6., (float(q % 2) + e.y) / 2.); a = alaF(w, s, A.q.z, ab); vec3 du = alaF(w + vec2(.04, 0), s, A.q.z, ab) - alaF(w - vec2(.04, 0), s, A.q.z, ab), dv = alaF(w + vec2(0, .05), s, A.q.z, ab) - alaF(w - vec2(0, .05), s, A.q.z, ab); n = normalize(cross(du, dv)); if (dot(n, vec3(s * .6, 0, .8)) < 0.) n = -n; z = 1; c = A.c.z; }
    else if (k < 684) { k -= 672; float s = k < 6 ? -1. : 1.; vec2 e = ES[k % 6]; w = e; a = vec3(s * e.x * mix(.026, mix(.034, .078, ab), e.y), mix(-.112, -.262, e.y), .020 - .006 * e.x - .016 * e.y); n = normalize(vec3(s * .2, -.1, 1)); z = 2; }
    else { k -= 684; float s = k < 72 ? -1. : 1.; k %= 72; float f = A.q.z + (s > 0. ? PI : 0.), an = A.q.z != 0. ? 1. : 0.; vec3 H = R * vec3(s * .019, -.010, -.034), P = vec3(s * .020, .004 + .034 * sin(f) * an, -.115 + .016 * max(0., cos(f)) * an), K = mix(H, P, .46) + vec3(0, -.013, 0); pie = true; z = 4; if (ab > .5) H = P = K = vec3(0);
        if (k < 48) { int q = k / 6; vec2 e = ES[k % 6]; bool mu = q < 4; float t = (float(q % 4) + e.y) * 1.5707963; vec3 o0 = mu ? H : K, o1 = mu ? K : P, d = normalize(o1 - o0 + vec3(0, 0, -1e-5)), x = normalize(cross(d, vec3(0, 1, .2))), y = cross(x, d); n = x * cos(t) + y * sin(t); a = mix(o0, o1, e.x) + n * (mu ? mix(.012, .0044, e.x) : mix(.0036, .0030, e.x)) * (ab > .5 ? 0. : 1.); z = mu ? 3 : 4; }
        else { k -= 48; int q = k / 6; vec2 e = ES[k % 6]; float t = q == 3 ? PI : (float(q) - 1.) * .62; vec2 d = vec2(sin(t), cos(t)) * (q == 3 ? .016 : .030); a = P + vec3(d * e.x + vec2(d.y, -d.x) * (e.y - .5) * mix(.20, .10, e.x), .0022 * (1. - e.x) + .0012); if (ab > .5) a = vec3(0); n = vec3(0, 0, 1); }
        c = A.c.x; }
#else
    if (k < 54) { int i = T[k]; a = B[i]; n = i < 6 ? normalize(vec3(a.x * 3., a.y * .5, a.z)) : i < 12 ? normalize(a - vec3(0, .155, .082)) : vec3(0, 0, 1); c = i < 6 ? A.c.x : i < 12 ? A.c.y : A.c.w; if (i >= 12) a.x *= 1. + ab * .9; }
    else { k -= 54; float s = k < 12 ? -1. : 1.; int t = k % 12 / 3; ivec3 w3 = W[t]; int i = w3[k % 3]; a = ala(i, s, A.q.z, ab); vec3 p0 = ala(w3.x, s, A.q.z, ab), p1 = ala(w3.y, s, A.q.z, ab), p2 = ala(w3.z, s, A.q.z, ab); n = normalize(cross(p1 - p0, p2 - p0)); n *= sign(n.z + n.x * s * .01); c = t < 2 ? A.c.z : A.c.w; }
#endif
    l = a; mat3 G = mat3(vec3(sy, -cy, 0), vec3(cy, sy, 0), vec3(0, 0, 1)); if (!pie) G = G * R; mat3 E = mat3(uEj[0].xyz, uEj[1].xyz, uEj[2].xyz); vec3 P = A.p.xyz + E * (G * (a * A.q.w));
#ifdef SOMBRA
    gl_Position = uLuz * vec4(P, 1);
#else
    vN = E * (G * n); vPos = P; vC = pow(unpackUnorm4x8(c).rgb, vec3(2.2)); vL = l; vW = w; vZ = z; vT = vec2(float(A.c.x >> 24u), float(A.c.y >> 24u) / 255.); vCl = uVPn * vec4(P, 1); vPr = uPVP * vec4(P - A.v.xyz * uT.y, 1); gl_Position = uVP * vec4(P, 1); gl_ClipDistance[0] = dot(uFilo, vec4(P, 1));
#endif
}
