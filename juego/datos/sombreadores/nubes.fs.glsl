// Nubes de cerca: volumen (cumulos, estratos y tormentas), altocumulos a 5.4 km y cirros a 10 km. Lo que se ve desde muy arriba lo dibuja nubescomp.fs.glsl. Salida: radiancia premultiplicada, ya expuesta y con el aire que hay delante, y transmitancia; distancia media.
#include "comun.glsl"
#include "atm.glsl"
#include "nube.glsl"
#include "manto.glsl"
#include "aurora.glsl"
#include "ciudad.glsl"
layout(binding = 12) uniform sampler2D gz; layout(binding = 18) uniform samplerCube tIrr;
in vec2 vUv; layout(location = 0) out vec4 o; layout(location = 1) out float oD; layout(location = 2) out vec3 oA; uniform int uPasos;
vec3 cielo(vec3 u, float h) { return plomo(mix(texture(tIrr, -u).rgb * vec3(.84, .90, .98), texture(tIrr, u).rgb, .38 + .62 * h) * .66 * uAmb.x); }
// Cada capa lleva el aire de su propia distancia: con una sola distancia promedio, las nubes cercanas quedaban envueltas en la bruma de las que se ven atras, y sobre el horizonte se notaba un corte.
vec4 aire(vec4 m, vec3 d, float D, int n) { float t0 = 0., t1 = D; vec3 T = vec3(1), L = vec3(0); if (m.a > .002 && tramo(uCam.xyz, d, t0, t1)) L = marchar(uCam.xyz, d, t0, t1, n, uSol.xyz, .5, T); L *= velo(T) * uSolE.rgb; T = limpio(T); vec3 c = m.rgb * T + L * m.a; c.g *= verdeAire(T, L, 1.); return vec4(c, m.a); }
// La llama de un cohete, de noche: alumbra el vapor que tiene cerca y, ya difundida, el de mas alla. K: extincion (1/km).
vec3 llamaN(vec3 p, float K) { vec3 q = p - uLlama[0].xyz; float r2 = dot(q, q), r = sqrt(r2); return uLlama[1].rgb / (r2 + 4e-4) * (.10 * exp(-K * r * .45) + .035 * exp(-K * r * .08)); }
// Lo mismo para el volumen, midiendo lo que de verdad hay en el camino: la base de la nube que tiene encima se enciende, los huecos quedan oscuros.
vec3 llamaV(vec3 p, vec4 w, float K, float fp) {
    vec3 q = uLlama[0].xyz - p; float r2 = dot(q, q), r = sqrt(r2); vec3 I = uLlama[1].rgb / (r2 + 4e-4); if (luma(I) < 2e-4) return vec3(0); vec3 l = q / r; float a = min(.10, r), b = clamp(r - .10, 0., .30), c = max(r - .40, 0.), od = 0.; vec3 x = p + l * a * .5; od += densidad(giraN(x), length(x) - RB, w, fp + .02, false) * a; if (b > 0.) { x = p + l * (a + b * .5); od += densidad(giraN(x), length(x) - RB, w, fp + .06, false) * b; } if (c > 0.) { x = p + l * (.40 + c * .5); od += densidad(giraN(x), length(x) - RB, clima(normalize(x), fp + .1), fp + .1, false) * c * .6; }
    od *= K; return I * (.10 * exp(-od * .45) + .035 * exp(-od * .08));
}
void main() {
    float z = texture(gz, vUv).r; vec3 d = rayo(vUv), ck = uCam.xyz, s = uSol.xyz; float fin = z > 0. ? length(posDe(vUv, z)) * .001 : 1e7; oD = 1e4; o = vec4(0, 0, 0, 1); oA = vec3(0); float r = length(ck), rb = RB + NUB_B, rt = RB + NUB_T, c = dot(d, s), jit = ignT(gl_FragCoord.xy); vec2 g = esfera(ck, d, RB - .4); if (g.x > 0.) fin = min(fin, g.x);
    if (esfera(ck, d, RB + 275.).y > 0.) oA = (aurora(ck, d, fin, jit) + luzAire(ck, d, fin)) * uEspacio.z; if (uPasos < 1 || esfera(ck, d, RB + NUB_B + 9.4).y <= 0.) return;
    float px = 2. / (uRes.y * length(vec3(uVPn[0][1], uVPn[1][1], uVPn[2][1]))), alt = r - RB; vec3 L = vec3(0); float T = 1., dm = 0., wm = 0.; vec3 noche = vec3(.42, .58, 1.) * uNube.w;
    if (alt < NUB_LEJOS) { // ---------- volumen ----------
        vec2 a = esfera(ck, d, rb), b = esfera(ck, d, rt); float t0 = 0., t1 = 0.; if (r < rb) { t0 = a.y; t1 = b.y; } else if (r > rt) { if (b.x > 0.) { t0 = b.x; t1 = a.x > 0. ? a.x : b.y; } } else t1 = a.x > 0. ? a.x : b.y; t1 = min(t1, fin); if (r < rb) t1 = min(t1, t0 + 190.);
        if (t1 > t0) {
            int N = uPasos; float cal = 84. / float(N), tj = mix(1., jit, .98), t = t0, ult = 0.; bool den = false, dentro = r > rb - .05 && r < rt; int vac = 0; vec3 urb = vec3(-1); float rel = -1., gro = 1., tU = 0.; float sn = dot(normalize(ck + d * mix(t0, t1, .5)), uSolReal.xyz), tenue = mix(1., .16, smoothstep(.03, -.14, sn)); // de noche se vuelven casi transparentes: dejan ver ciudades y estrellas
            float f1 = mix(hg(c, .80), hg(c, -.22), .34), f2 = mix(hg(c, .42), hg(c, -.12), .42) * .55; // dispersion directa, mas una segunda vuelta ya repartida; la difusa cae como 1 / (1 + tau)
            for (int i = 0; i < N && t < t1; i++) { // K: extincion por km; de lejos baja, porque lo que no se llega a ver son huecos y bordes
                vec3 p = ck + d * t; float R = length(p), H = R - RB, fp = max(t * px, .002); vec3 u = p / R; vec4 w = clima(u, fp); float T1 = techo(w), pa = max(.09, min(.06 / max(abs(dot(d, u)), .02), clamp(.09 + t * .014, .11, 3.)) * cal); if (dentro) pa = min(pa, .010 + t * .30); /* metido en la nube, los primeros metros pesan mas que nada */ float df = min(max(pa * .36, .024 + fp * 1.1), pa); if (i == 0) { t += pa * jit; ult = pa * jit; continue; } // pasos cortos donde puede haber nube: por altura si se mira de arriba, por distancia si se mira de costado
                float q = w.r < .008 || H > T1 + .15 ? 0. : densidad(giraN(p), H, w, fp, true);
                if (q > .004) {
                    if (!den) { den = true; vac = -int(ult / df) - 1; if (ult > df * 1.5) { t = max(t - ult + df, t0); ult = df; continue; } }
                    float K = clamp(2.4 / df, 2.6, NUB_K), od = 0., st = max(.075, .55 / K), tt = 0., h = clamp((H - NUB_B) / (techo(w) - NUB_B), 0., 1.); vec3 S = noche * (.18 + .82 * h * h), E = transSol(p, s) * uSolE.rgb; if (rel < 0.) { rel = 1.; if (fp > .12) { vec3 Q = giraN(u) * RB; float tx = textureLod(tRuido, Q / 83., lodR(fp, 83.)).r * .42 + textureLod(tRuido, Q / 29. + .2, lodR(fp, 29.)).g * .36 + textureLod(tRuido, Q / 9.7 + .6, lodR(fp, 9.7)).g * .22, lj = smoothstep(.12, .45, fp); tx = clamp((tx - .5) * 2.4 + .5, 0., 1.); rel = mix(1., clamp(.80 + .24 * w.r + (w.r - climaL(normalize(u + (s - u * dot(s, u)) * .0022), fp).r) * 1.3, .55, 1.25) * (.66 + .62 * tx), lj); gro = mix(1., .16 + 2.2 * tx * tx, lj); } } /* de lejos, el relieve grande de los frentes y las celdas de cada manto: lo fino es mas gris, lo gordo mas blanco */
                    if (E.r > .002 * uSolE.r) { for (int k = 0; k < 6; k++) { tt += st * .5; vec3 ps = p + s * tt; od += densidad(giraN(ps), length(ps) - RB, w, fp + st * .22, false) * st; tt += st * .5; st *= 1.9; if (tt > 1. && od * K > 30.) break; } od *= K; float mu0 = clamp(dot(u, s), 0., 1.), borde = 1. - .5 * exp(-q * K * df * 2.5);
                        S += E * ((f1 * exp(-od) + f2 * exp(-od * .36)) * 1.2 * borde + .245 * (.38 + .62 * mu0) / (1. + .15 * od) * (.50 + .50 * h)) * rel; }
                    if (sn < .06) { if (urb.r < 0. || t > tU) { tU = t + max(4., t * .12); float l = luzN(u, max(1.6, log2(fp / 1.9) + 1.)); urb = vec3(1., .60, .27) * min(pow(l / 260., .72), 1.6) * .22 * smoothstep(.045, -.10, sn) * uEspacio.z; } vec3 y = p - u * .06, y2 = p - u * .24; float ob = (densidad(giraN(y), H - .06, w, fp + .02, false) * .12 + densidad(giraN(y2), H - .24, w, fp + .06, false) * .24) * K; S += urb * (1. - h * .75) * (.16 + .84 * exp(-ob * .55)); } // de noche, la ciudad de abajo las tine: los bultos que cuelgan, mas claros que los huecos
                    if (uLlama[0].w > .5) S += llamaV(p, w, K, fp); S += cielo(u, h) * mix(1., .46, q * (1. - h)); float ex = exp(-q * K * df * tenue * gro), k = T * (1. - ex); L += k * S; dm += t * k; wm += k; T *= ex; if (T < .012) { T = 0.; break; } t += df; ult = df; vac = 0;
                } else if (den && ++vac < 3) { t += df; ult = df; } else { den = false; ult = pa * (w.r < .008 ? 3. : H > T1 + .15 ? 1. + min(3., (H - T1 - .15) * 2.) : 1.); t += ult; }
            }
        }
        if (wm > 0.) L = aire(vec4(L, 1. - T), d, dm / wm, 9).rgb;
        // ---------- mantos altos: detras o delante segun de que lado se miren ----------
        float ta, tb, hA = NUB_B + 4.35, hC = NUB_B + 8.95; vec3 am = cielo(normalize(ck), 1.) * .9; vec4 m = manto(ck, d, r, hA, 1, fin, px, c, uSolE.rgb, am, ta), n = manto(ck, d, r, hC, 0, fin, px, c, uSolE.rgb, am, tb); m.rgb += noche * m.a * .8; n.rgb += noche * n.a * .8; if (uLlama[0].w > .5) { m.rgb += llamaN(ck + d * ta, .5) * m.a; n.rgb += llamaN(ck + d * tb, .3) * n.a; } m = aire(m, d, ta, 9); n = aire(n, d, tb, 9);
        if (r < RB + hA) { L += T * m.rgb; dm += T * m.a * ta; wm += T * m.a; T *= 1. - m.a; } else { L = m.rgb + L * (1. - m.a); dm = m.a * ta + dm * (1. - m.a); wm = m.a + wm * (1. - m.a); T *= 1. - m.a; }
        if (r < RB + hC) { L += T * n.rgb; dm += T * n.a * tb; wm += T * n.a; T *= 1. - n.a; } else { L = n.rgb + L * (1. - n.a); dm = n.a * tb + dm * (1. - n.a); wm = n.a + wm * (1. - n.a); T *= 1. - n.a; }
    }
    if (wm > 0.) oD = dm / wm; o = vec4(L, T); if (r < RB + 60.) oA *= T; // desde abajo, las nubes la tapan
}
