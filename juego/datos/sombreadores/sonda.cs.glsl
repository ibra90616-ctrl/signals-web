// variantes: MODO 0 | MODO 1 | MODO 2
// Sonda de ambiente: 0 captura cielo+suelo analiticos, 1 prefiltrado GGX, 2 irradiancia/pi. Radiancia por unidad de uRef (la iluminancia que toca a esa hora, ya expuesta): asi de noche entra en medio flotante.
#include "comun.glsl"
#include "atm.glsl"
layout(local_size_x = 8, local_size_y = 8) in;
layout(rgba16f, binding = 0) writeonly uniform imageCube oImg; uniform float uRug; uniform vec4 uSuelo; uniform float uNivel;
layout(binding = 7) uniform samplerCube tColor; layout(binding = 8) uniform samplerCube tFte;
#if MODO == 0
#include "nube.glsl"
#include "nubelejos.glsl"
#include "manto.glsl"
#include "ciudad.glsl"
#include "agua.glsl"
uniform int uCara; uniform float uMar, uRef; // cara que se rehace (las seis de a una por cuadro); cuanto es agua lo que hay justo abajo
// Las nubes desde abajo o desde adentro: pocas muestras y sin bordes finos. Radiancia premultiplicada y transmitancia; dm: distancia media.
vec4 nubeCerca(vec3 ck, vec3 d, float fin, float az, vec3 sol, vec3 cie, out float dm) {
    float r = length(ck), rb = RB + NUB_B, rt = rb + 6.5; vec2 a = esfera(ck, d, rb), b = esfera(ck, d, rt); float t0 = r < rb ? a.y : r > rt ? b.x : 0., t1 = r < rb ? b.y : a.x > 0. ? a.x : b.y; dm = 1e4; if (r > rt && b.x <= 0.) return vec4(0, 0, 0, 1); t1 = min(min(t1, fin), t0 + 45.); if (t1 <= t0) return vec4(0, 0, 0, 1);
    vec3 s = uSol.xyz, L = vec3(0); float T = 1., W = 0., dt = (t1 - t0) / 14., c = dot(d, s), f1 = .0795775 * (.36 / pow(max(1.64 - 1.6 * c, .02), 1.5) * .66 + .9516 / pow(1.0484 + .44 * c, 1.5) * .34); dm = 0.;
    for (int i = 0; i < 14; i++) { float t = t0 + (float(i) + az) * dt; vec3 p = ck + d * t; float R = length(p), H = R - RB, fp = max(t * .012, dt * .25); vec3 u = p / R; vec4 w = clima(u, fp); float q = w.r < .008 ? 0. : densidad(giraN(p), H, w, fp, false); if (q < .004) continue;
        float od = 0., st = .3, tt = 0., h = clamp((H - NUB_B) / (techo(w) - NUB_B), 0., 1.); for (int k = 0; k < 3; k++) { tt += st * .5; vec3 e = p + s * tt; od += densidad(giraN(e), length(e) - RB, w, fp + st * .2, false) * st; tt += st * .5; st *= 2.2; } od *= NUB_K;
        vec3 S = transSol(p, s) * sol * ((f1 * exp(-od) + .045 * exp(-od * .36)) * 1.2 + .235 * (.38 + .62 * max(dot(u, s), 0.)) / (1. + .11 * od) * (.60 + .40 * h)) + cie * (.38 + .62 * h); float ex = exp(-q * clamp(2.4 / dt, 1.6, NUB_K) * dt), k = T * (1. - ex); L += S * k; dm += t * k; W += k; T *= ex; if (T < .02) break; }
    dm = W > 0. ? dm / W : 1e4; return vec4(L, T);
}
#endif
vec3 dirCubo(ivec3 p, vec2 s) { vec2 u = (vec2(p.xy) + .5) / s * 2. - 1.; vec3 d = p.z == 0 ? vec3(1, -u.y, -u.x) : p.z == 1 ? vec3(-1, -u.y, u.x) : p.z == 2 ? vec3(u.x, 1, u.y) : p.z == 3 ? vec3(u.x, -1, -u.y) : p.z == 4 ? vec3(u.x, -u.y, 1) : vec3(-u.x, -u.y, -1); return normalize(d); }
vec2 ham(int i, int n) { uint b = uint(i); b = (b << 16u) | (b >> 16u); b = ((b & 0x55555555u) << 1u) | ((b & 0xAAAAAAAAu) >> 1u); b = ((b & 0x33333333u) << 2u) | ((b & 0xCCCCCCCCu) >> 2u); b = ((b & 0x0F0F0F0Fu) << 4u) | ((b & 0xF0F0F0F0u) >> 4u); b = ((b & 0x00FF00FFu) << 8u) | ((b & 0xFF00FF00u) >> 8u); return vec2(float(i) / float(n), float(b) * 2.3283064365386963e-10); }
void main() {
    ivec3 px = ivec3(gl_GlobalInvocationID); vec2 sz = vec2(imageSize(oImg)); if (any(greaterThanEqual(vec2(px.xy), sz))) return; vec3 c = vec3(0); float op = 1.;
#if MODO == 0
    px.z += uCara; vec3 d = dirCubo(px, sz);
#define TIERRA (uAtm.y > .5 && uAtm.z < 1.5)
    vec3 o = uCam.xyz, s = VENUS ? uSolReal.xyz : uSol.xyz; float r = length(o); vec3 up = o / r; float Rs = VENUS ? RB + aAbs.w + aOz.x : RB; vec2 g = esfera(o, d, Rs); bool su = g.x > 0. || (r <= Rs && dot(d, up) < 0.); float tg = su ? max(g.x, .001) : 1e7; bool atm = uAtm.y > .5; vec3 kE = uSolE.rgb / uRef;
    vec3 T = vec3(1); if (atm) { float t0 = 0., t1 = min(tg, 1e6); if (r < RT - 1.) { if (!su) c = texture(tCielo, uvCielo(up, d, s, r)).rgb; else if (tramo(o, d, t0, t1)) c = marchar(o, d, t0, t1, 8, s, .5, T); } else if (tramo(o, d, t0, t1)) c = marchar(o, d, t0, t1, 10, s, .5, T); } c *= kE;
    if (su) { vec3 p = r <= Rs + .002 ? up * Rs : o + d * tg, n = normalize(p); float nl = max(dot(n, s), 0.); vec3 sol = atm ? transSol(n * (Rs + .01), s) * kE : kE, amb = atm ? multi(n * (Rs + .01), s) * .9 * kE + sol * .06 : vec3(0);
        float fp = tg * .0123 / max(abs(dot(d, n)), .06), ce = 1. - smoothstep(.8, 7., tg); vec4 mc = textureLod(tColor, n, max(0., log2(max(fp, 1e-3) * float(textureSize(tColor, 0).x) / 10008.))); vec3 al = mix(mc.rgb, uSuelo.rgb, ce); // cerca, el color medio de lo que rodea a la camara; mas lejos, el mapa: se ve la costa, la nieve, el desierto
        if (!TIERRA) c += T * al * (nl * sol / PI + amb); else { float ag = mix(smoothstep(.3, .7, mc.a), uMar, ce), so = uAtm.w < 0. ? 1. : sombraNube(n * RB, s, max(fp, .3)); vec3 g = al * (nl * sol * so / PI + amb), ci = multi(n * (RB + .5), s) * 1.1 * kE + sol * .035; if (ag > .01) { float a2 = .030; g = mix(g, al * .7 * (nl * sol * so / PI + amb) + ci * fresnelAgua(max(-dot(d, n), 0.), a2) + brilloAgua(n, -d, s, a2) * sol * so, ag); } // el mar: refleja el cielo y lleva el brillo del Sol
            float sn = dot(n, uSolReal.xyz); if (sn < .06) { float l = luzN(n, max(0., log2(max(fp, .05) / 1.9))); g += vec3(1., .66, .34) * pow(l / 260., .72) * (1. - exp(-l * .35)) * 1.35 * smoothstep(.045, -.10, sn) * uEspacio.z / uRef; } c = c * (r > RB + 15. ? velo(T) : 1.) + T * g; } }
    if (TIERRA && uAtm.w >= 0.) { // las mismas nubes que se ven en pantalla
        float dm, fin = su ? tg : 1e7; vec4 k; vec3 noche = vec3(.42, .58, 1.) * uNube.w / uRef; if (r > RB + NUB_B + 9.) { k = nubeLejos(o, d, fin, .0123, kE, noche, dm); if (k.a < .999) { vec3 T1 = pow(T, vec3(.70)); c = mix(c * .72, c, k.a) + k.rgb * T1; } }
        else { vec3 cie = multi(up * (RB + 3.), s) * 1.25 * kE + noche; k = nubeCerca(o, d, fin, fract(52.98 * fract(dot(vec2(px.xy), vec2(.0671, .00584)))), kE, cie, dm); float q = exp(-max(dm - 4., 0.) / 48.), hA = RB + NUB_B + 4.35, hC = RB + NUB_B + 8.95, t, mu = dot(d, s);
            if (r < hC) { vec4 m = manto(o, d, r, hC - RB, 0, fin, .0123, mu, kE, cie * .8, t); float z = exp(-max(t - 9., 0.) / 90.); c = c * (1. - m.a * z) + m.rgb * z; } if (r < hA) { vec4 m = manto(o, d, r, hA - RB, 1, fin, .0123, mu, kE, cie * .8, t); float z = exp(-max(t - 5., 0.) / 60.); c = c * (1. - m.a * z) + m.rgb * z; } c = c * mix(1., k.a, q) + k.rgb * q; } }
    c += vec3(uSuelo.w); // luz minima de la noche
#elif MODO == 1
    vec3 d = dirCubo(px, sz); float a = uRug * uRug, wS = 0.; vec3 up = abs(d.z) < .9 ? vec3(0, 0, 1) : vec3(1, 0, 0), x = normalize(cross(up, d)), y = cross(d, x); const int N = 48; for (int i = 0; i < N; i++) { vec2 h = ham(i, N); float ph = 6.2831853 * h.x, ct = sqrt((1. - h.y) / (1. + (a * a - 1.) * h.y)), st = sqrt(1. - ct * ct); vec3 H = x * cos(ph) * st + y * sin(ph) * st + d * ct, L = reflect(-d, H); float nl = dot(d, L); if (nl <= 0.) continue; vec4 q = textureLod(tFte, L, uNivel); c += q.rgb * nl; op += q.a * nl; wS += nl; } c /= max(wS, 1e-4); op = (op - 1.) / max(wS, 1e-4); // la sonda viva guarda en alfa cuanto tapa
#else
    vec3 d = dirCubo(px, sz), up = abs(d.z) < .9 ? vec3(0, 0, 1) : vec3(1, 0, 0), x = normalize(cross(up, d)), y = cross(d, x); const int N = 96; for (int i = 0; i < N; i++) { vec2 h = ham(i, N); float ph = 6.2831853 * h.x, r = sqrt(h.y); vec3 L = x * cos(ph) * r + y * sin(ph) * r + d * sqrt(1. - h.y); c += textureLod(tFte, L, 3.).rgb; } c /= float(N);
#endif
    imageStore(oImg, px, vec4(min(c, vec3(6e4)), op));
}
