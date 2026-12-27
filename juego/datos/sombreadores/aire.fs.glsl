// variantes: | JUNTA 1
// El aire que se ve. La atmosfera limpia ya esta en atm.glsl; aca va lo que hay cerca del piso: bruma (polvo, humo y gotitas que flotan en los primeros cientos de metros), los rayos de Sol que cortan los edificios, los arboles y las nubes, y de noche el halo de los faroles. A media resolucion; JUNTA la lleva a la imagen.
// La luz que se saca donde hay sombra es la que la atmosfera limpia habia puesto como si nada tapara al Sol.
#include "comun.glsl"
layout(binding = 12) uniform sampler2D gz; in vec2 vUv; out vec4 o;
#ifdef JUNTA
layout(binding = 8) uniform sampler2D tA;
void main() { // nueve muestras de media resolucion: pesan las que estan a la misma distancia que el pixel, asi el borde de un edificio no se lleva la bruma de atras
    ivec2 H = textureSize(tA, 0), G = textureSize(gz, 0) - 1, p = ivec2(gl_FragCoord.xy); float z = texelFetch(gz, p, 0).r, Z = z > 0. ? log2(uLuces.w / z) : 17., S = 0.; vec2 q = vec2(p) * .5; ivec2 b = ivec2(q + .5); vec4 a = vec4(0);
    for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) { ivec2 c = clamp(b + ivec2(x, y), ivec2(0), H - 1); float k = texelFetch(gz, min(c * 2, G), 0).r, Y = k > 0. ? log2(uLuces.w / k) : 17.; vec2 e = max(1.5 - abs(q - vec2(c)), 0.); float w = e.x * e.y * (exp(-abs(Y - Z) * 9.) + 2e-5) + 1e-7; a += texelFetch(tA, c, 0) * w; S += w; }
    o = a / S;
}
#else
#include "atm.glsl"
#include "pbr.glsl"
#include "nube.glsl"
#include "campo.glsl"
uniform vec4 uAire;  // cuanto tapa junto al piso (1/m), 1 / altura en que cae a un tercio (1/m), altitud del piso (m), hasta donde se suma (m): mas lejos ya la pone la atmosfera
uniform float uLejos; // lo que flota hasta la altura de las nubes (1/m): poco, pero son kilometros; es lo que dibuja los haces que bajan por los huecos
uniform float uPolvo; // cuanto suma el polvo y la humedad que flotan aca cerca (1/m): son los que dibujan los rayos entre las ramas
uniform vec4 uAireB; // pasos de cerca, pasos de lejos, cuanto alumbran los faroles, hasta donde llegan las sombras (m)
float solAire(vec3 P) { // si a este punto del aire le da el Sol
    for (int c = 0; c < 4; c++) { if (uSombK[c].y <= 0.) continue; vec4 h = uSomb[c] * vec4(P, 1.); vec3 u = vec3(h.xy * .5 + .5, h.z); vec2 m = abs(u.xy - .5); if (max(m.x, m.y) > .485 || u.z < 0. || u.z > 1.) continue; return texture(tSombra, vec4(u.xy, float(c), u.z)); }
    return 1.;
}
float bruma(float h, float t) { return exp(-max(h, 0.) * uAire.y) * (uAire.x * exp(-t / uAire.w) + uPolvo * exp(-t / 110.)); }
// Halo de cada farol: la luz que las gotitas mandan hacia la camara a lo largo del rayo. Las muestras se reparten por angulo visto desde el farol: casi todas caen donde brilla mas.
vec3 halos(vec3 d, float D, float j, float a0, float mu) {
    vec3 s = vec3(0), l; int N = int(uLuces.x); for (int i = 0; i < N; i++) {
        LuzG L = luces[i]; float ty = L.c.w, R = L.p.w; if (ty < 1.5 && fract(ty) > .2) continue; float b = dot(L.p.xyz, d), h2 = dot(L.p.xyz, L.p.xyz) - b * b; if (h2 > R * R) continue; float q = sqrt(R * R - h2), t0 = max(b - q, 0.), t1 = min(b + q, D); if (t1 <= t0) continue;
        if (ty > .5 && ty < 1.5) { /* un foco: solo el tramo del rayo que pasa por adentro del haz; repartidas en todo el rayo, las muestras casi nunca caian ahi y el haz salia a puntitos */
            float C2 = L.d.w * L.d.w, m = dot(d, L.d.xyz), n = -dot(L.p.xyz, L.d.xyz), A2 = m * m - C2, B2 = m * n + C2 * b, K; if (abs(A2) < 1e-6) A2 = 1e-6; K = B2 * B2 - A2 * (n * n - C2 * dot(L.p.xyz, L.p.xyz));
            if (K <= 0.) { if (A2 < 0.) continue; } else { float r = sqrt(K), r0 = (-B2 - r) / A2, r1 = (-B2 + r) / A2; if (A2 < 0.) { if (m * .5 * (r0 + r1) + n < 0.) continue; t0 = max(t0, r1); t1 = min(t1, r0); } else if (m > 0.) t0 = max(t0, r1); else t1 = min(t1, r0); } if (t1 <= t0) continue; }
        float h = sqrt(max(h2, .01)), A = atan((t0 - b) / h), B = atan((t1 - b) / h); for (int k = 0; k < 3; k++) { float x = (float(k) + fract(j + float(i) * .618034)) / 3., w = h * tan(mix(A, B, x)), t = b + w; float at = llega(L, d * t, l); if (ty > .5 && ty < 1.5) at *= smoothstep(.4, 3.5, t); /* del propio faro, visto desde el capot, no se ve la punta del haz */ if (at <= 0.) continue; float c = dot(l, d); s += L.c.rgb * (at * (.6 * hg1(c, .70) + .4 * .0796) * bruma(a0 + mu * t, t) * (B - A) * (h * h + w * w) / h / 3.); } }
    return s;
}
void main() {
    ivec2 px = min(ivec2(gl_FragCoord.xy) * 2, textureSize(gz, 0) - 1); float z = texelFetch(gz, px, 0).r; vec2 u = (vec2(px) + .5) * uRes.zw; vec3 d = rayo(u), ck = uCam.xyz, s = uSol.xyz, up = uUp.xyz; float D = z > 0. ? length(posDe(u, z)) : 1e6, mu = dot(d, up), a0 = uCam.w - uAire.z, c = dot(d, s), j = ignT(gl_FragCoord.xy + 7.1);
    vec3 sR, sM, ex; medio(max(uCam.w, 0.) * .001, sR, sM, ex); const vec3 ALB = vec3(.955, .945, .925); vec3 claro = (sR * faseR(c) + sM * faseM(c)) * .001 * step(30., D), E = uSolE.rgb * solEn(ck, s) * bajoManto(uCam.w * .001), Cs = plomo(.5 * (texture(tIrr, up).rgb + texture(tIrr, -up).rgb) * uAmb.x);
    float fb = .74 * hg1(c, .76) + .26 * hg1(c, -.10), T = 1., ant = 0., A = min(D, uAireB.w), nb = uAtm.w > .02 && uLocal.w <= 1. ? sombraNube(ck + d * (min(D, 300.) * .0005), s, .02) : 1.; vec3 L = vec3(0); bool sol = luma(E) > 1e-7 && uLuces.y > .5; int N = int(uAireB.x);
    vec3 am = Cs; if (A > 1.) for (int i = 0; i < N; i++) {
        float f = (float(i) + 1.) / float(N), t = A * pow(f, 1.6), dt = t - ant, tm = ant + dt * j; ant = t; vec3 P = d * tm; float b = bruma(a0 + mu * tm, tm), k = exp(-b * dt), v = sol ? solAire(P) * nb : 1.; if ((i & 1) == 0) { vec4 q = campoAire(P); am = mix(Cs, q.rgb * uT.w, q.w); }
        L += T * ((1. - k) * ALB * (E * (fb * v) + am) - E * claro * ((1. - v) * dt)); T *= k; }
    if (D > uAireB.w && uAireB.y > .5) { // mas lejos: solo las nubes hacen sombra; son los haces que se abren debajo de un cielo con huecos
        float t0 = max(uAireB.w, 1.), F = min(D, 26e3); if (mu > .01) F = min(F, max((uCapa.x * 1000. + 250. - uCam.w) / mu, t0)); if (F > t0 * 1.02) { int M = int(uAireB.y); float g = max(t0, 220.), r0 = t0; bool nu = sol && uAtm.w > .02 && uLocal.w <= 1.;
            for (int i = 0; i < M; i++) { float f = (float(i) + 1.) / float(M), t = max(t0 + (g * pow(F / g, f) - g) * (F - t0) / max(F - g, 1.), r0), dt = t - r0, tm = r0 + dt * j; r0 = t; vec3 pk = ck + d * (tm * .001); float hk = length(pk) - RB, b = bruma(hk * 1000. - uAire.z, tm) + uLejos * exp(-max(hk * 1000. - uAire.z, 0.) / 1400.), k = exp(-b * dt), v = nu ? sombraNube(pk, s, .05 + tm * 1e-5) : 1.; vec3 Ta = exp(-ex * (tm * .001)); L += T * Ta * ((1. - k) * ALB * (E * (fb * v) + Cs) - E * claro * ((1. - v) * dt * exp(-max(hk - max(uCam.w, 0.) * .001, 0.) / 2.5))); T *= k; } } }
    if (uAireB.z > 0. && uLuces.x > .5) L += halos(d, min(D, 900.), j, a0, mu) * (uT.w * uAireB.z);
    o = vec4(clamp(L, vec3(-6e4), vec3(6e4)), T);
}
#endif
