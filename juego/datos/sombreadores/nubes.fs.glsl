// Nubes: volumen (cumulos, estratos y tormentas), altocumulos a 5.4 km y cirros a 10 km; de muy lejos, una sola capa con relieve. Salida: radiancia premultiplicada por unidad de Sol y transmitancia; distancia media.
#include "comun.glsl"
#include "atm.glsl"
#include "nube.glsl"
#include "aurora.glsl"
#include "ciudad.glsl"
layout(binding = 12) uniform sampler2D gz; layout(binding = 18) uniform samplerCube tIrr;
in vec2 vUv; layout(location = 0) out vec4 o; layout(location = 1) out float oD; layout(location = 2) out vec3 oA; uniform int uPasos;
float hg(float c, float g) { return .0795775 * (1. - g * g) / pow(1. + g * g - 2. * g * c, 1.5); }
vec3 cielo(vec3 u, float h) { return mix(texture(tIrr, -u).rgb * vec3(.84, .90, .98), texture(tIrr, u).rgb, .38 + .62 * h) * .66; }
float fina(float c) { return hg(c, .74) * .55 + hg(c, -.12) * .55 + .085; }
// Manto delgado a la altura A: 0 cirros en hebras que siguen las bandas del clima, 1 altocumulos en celdas.
vec4 manto(vec3 ck, vec3 d, float r, float A, int tipo, float fin, float px, float c, out float t) {
    vec2 e = esfera(ck, d, RB + A); t = r < RB + A ? e.y : e.x; if (t <= 0. || t > fin) return vec4(0); vec3 p = ck + d * t, u = normalize(p), Q = giraN(p); float fp = t * px, mu = max(abs(dot(d, u)), .10), tau; vec4 w = clima(u, fp); Q.x += uNube.z * 1.7;
    if (tipo == 0) {
        vec3 es = normalize(vec3(-u.y, u.x, 1e-5)), no = cross(u, es); vec2 b = w.ba * 2. - 1.; float an = .5 * atan(b.y, b.x + 1e-4) + (textureLod(tRuido, Q / 611., 0.).g - .48) * 2.2 * (1. - length(b)); vec3 B = giraN(es * cos(an) + no * sin(an)); float v = 0., f = 0., l1 = lodR(fp, 14.3), l2 = lodR(fp, 4.2);
        for (int k = -3; k <= 3; k++) { float g = 1. - abs(float(k)) * .22; v += textureLod(tRuido, (Q + B * float(k) * 3.1) / 14.3, l1).g * g; f += textureLod(tRuido, (Q + B * float(k) * .95) / 4.2, l2).b * g; } v /= 4.36; f /= 4.36;
        float masa = textureLod(tRuido, Q / 233. + .2, 0.).g * .62 + textureLod(tRuido, Q / 71., 0.).b * .38; masa = smoothstep(.44, .66, masa + w.g * .22) * smoothstep(0., .10, w.g); tau = masa * smoothstep(.36, .68, v * .68 + f * .32) * (.30 + .75 * w.g); tau = mix(tau, masa * .22, smoothstep(2., 9., fp));
    } else { float masa = textureLod(tRuido, Q / 119. + .55, 0.).g * .6 + textureLod(tRuido, Q / 37., 0.).b * .4; masa = smoothstep(.50, .64, masa + w.g * .06) * (1. - smoothstep(.45, .8, w.r)) * smoothstep(0., .10, w.g); if (masa <= 0.) return vec4(0); float v = textureLod(tRuido, Q / 5.3, lodR(fp, 5.3)).b * .72 + textureLod(tRuido, Q / 2.1 + .3, lodR(fp, 2.1)).b * .28; tau = mix(smoothstep(.43, .60, v) * 1.7, .5, smoothstep(.5, 2.5, fp)) * masa; }
    if (tau < .003) return vec4(0); float a = 1. - exp(-tau / mu); vec3 E = transSol(p, uSol.xyz); return vec4((E * fina(c) + cielo(u, 1.) * .9) * a, a);
}
void main() {
    float z = texture(gz, vUv).r; vec3 d = rayo(vUv), ck = uCam.xyz, s = uSol.xyz; float fin = z > 0. ? length(posDe(vUv, z)) * .001 : 1e7; oD = 1e4; o = vec4(0, 0, 0, 1); oA = vec3(0); float r = length(ck), rb = RB + NUB_B, rt = RB + NUB_T, c = dot(d, s), jit = ignT(gl_FragCoord.xy); vec2 g = esfera(ck, d, RB - .4); if (g.x > 0.) fin = min(fin, g.x);
    if (esfera(ck, d, RB + 275.).y > 0.) oA = aurora(ck, d, fin, jit) + luzAire(ck, d, fin); if (uPasos < 1 || esfera(ck, d, RB + NUB_B + 9.4).y <= 0.) return;
    float px = 2. / (uRes.y * length(vec3(uVPn[0][1], uVPn[1][1], uVPn[2][1]))), alt = r - RB, lejos = smoothstep(900., 2400., alt); vec3 L = vec3(0); float T = 1., dm = 0., wm = 0.; vec3 noche = vec3(.42, .58, 1.) * uNube.w / max(uSolE.g, 1e-6);
    if (lejos < 1.) { // ---------- volumen ----------
        vec2 a = esfera(ck, d, rb), b = esfera(ck, d, rt); float t0 = 0., t1 = 0.; if (r < rb) { t0 = a.y; t1 = b.y; } else if (r > rt) { if (b.x > 0.) { t0 = b.x; t1 = a.x > 0. ? a.x : b.y; } } else t1 = a.x > 0. ? a.x : b.y; t1 = min(t1, fin); if (r < rb) t1 = min(t1, t0 + 190.);
        if (t1 > t0) {
            int N = uPasos; float cal = 84. / float(N), tj = mix(1., jit, .98), t = t0, ult = 0.; bool den = false; int vac = 0; vec3 urb = vec3(-1); float rel = -1., gro = 1.; float sn = dot(normalize(ck + d * mix(t0, t1, .5)), uSolReal.xyz), tenue = mix(1., .16, smoothstep(.03, -.14, sn)); // de noche se vuelven casi transparentes: dejan ver ciudades y estrellas
            float f1 = mix(hg(c, .80), hg(c, -.22), .34), f2 = mix(hg(c, .42), hg(c, -.12), .42) * .55; // dispersion directa, mas una segunda vuelta ya repartida; la difusa cae como 1 / (1 + tau)
            for (int i = 0; i < N && t < t1; i++) { // K: extincion por km; de lejos baja, porque lo que no se llega a ver son huecos y bordes
                vec3 p = ck + d * t; float R = length(p), H = R - RB, fp = max(t * px, .002); vec3 u = p / R; vec4 w = clima(u, fp); float T1 = techo(w), pa = max(.09, min(.06 / max(abs(dot(d, u)), .02), clamp(.09 + t * .014, .11, 3.)) * cal), df = min(max(pa * .36, .024 + fp * 1.1), pa); if (i == 0) { t += pa * jit; ult = pa * jit; continue; } // pasos cortos donde puede haber nube: por altura si se mira de arriba, por distancia si se mira de costado
                float q = w.r < .008 || H > T1 ? 0. : densidad(giraN(p), H, w, fp, true);
                if (q > .004) {
                    if (!den) { den = true; vac = -int(ult / df) - 1; if (ult > df * 1.5) { t = max(t - ult + df, t0); ult = df; continue; } }
                    float K = clamp(2.4 / df, 2.6, NUB_K), od = 0., st = max(.075, .55 / K), tt = 0., h = clamp((H - NUB_B) / (techo(w) - NUB_B), 0., 1.); vec3 S = noche * (.18 + .82 * h * h), E = transSol(p, s); if (rel < 0.) { rel = 1.; if (fp > .12) { vec3 Q = giraN(u) * RB; float tx = textureLod(tRuido, Q / 83., lodR(fp, 83.)).r * .42 + textureLod(tRuido, Q / 29. + .2, lodR(fp, 29.)).g * .36 + textureLod(tRuido, Q / 9.7 + .6, lodR(fp, 9.7)).g * .22, lj = smoothstep(.12, .45, fp); tx = clamp((tx - .5) * 2.4 + .5, 0., 1.); rel = mix(1., clamp(.80 + .24 * w.r + (w.r - climaL(normalize(u + (s - u * dot(s, u)) * .0022), fp).r) * 1.3, .55, 1.25) * (.66 + .62 * tx), lj); gro = mix(1., .16 + 2.2 * tx * tx, lj); } } /* de lejos, el relieve grande de los frentes y las celdas de cada manto: lo fino es mas gris, lo gordo mas blanco */
                    if (E.r > .002) { for (int k = 0; k < 6; k++) { tt += st * .5; vec3 ps = p + s * tt; od += densidad(giraN(ps), length(ps) - RB, w, fp + st * .22, false) * st; tt += st * .5; st *= 1.9; if (tt > 1. && od * K > 30.) break; } od *= K; float mu0 = clamp(dot(u, s), 0., 1.), borde = 1. - .5 * exp(-q * K * df * 2.5);
                        S += E * ((f1 * exp(-od) + f2 * exp(-od * .36)) * 1.2 * borde + .235 * (.38 + .62 * mu0) / (1. + .11 * od) * (.60 + .40 * h)) * rel; }
                    if (sn < .06) { if (urb.r < 0.) { vec2 uv = vec2(atan(u.y, u.x) / (2. * PI) + .5, .5 - asin(clamp(u.z, -1., 1.)) / PI); float l = textureLod(tLuces, uv, max(1., log2(fp / 19.5) + 1.)).r; urb = vec3(1., .60, .27) * l * l * .30 * smoothstep(.045, -.10, sn) * uEspacio.z / max(uSolE.g, 1e-6); } S += urb * (1. - h * .75); } // de noche, la ciudad de abajo las tine
                    S += cielo(u, h) * mix(1., .58, q * (1. - h)); float ex = exp(-q * K * df * tenue * gro), k = T * (1. - ex); L += k * S; dm += t * k; wm += k; T *= ex; if (T < .012) { T = 0.; break; } t += df; ult = df; vac = 0;
                } else if (den && ++vac < 3) { t += df; ult = df; } else { den = false; ult = pa * (w.r < .008 ? 3. : H > T1 ? 1. + min(3., (H - T1) * 2.) : 1.); t += ult; }
            }
        }
        // ---------- mantos altos: detras o delante segun de que lado se miren ----------
        float ta, tb, hA = NUB_B + 4.35, hC = NUB_B + 8.95; vec4 m = manto(ck, d, r, hA, 1, fin, px, c, ta), n = manto(ck, d, r, hC, 0, fin, px, c, tb); m.rgb += noche * m.a * .8; n.rgb += noche * n.a * .8;
        if (r < RB + hA) { L += T * m.rgb; dm += T * m.a * ta; wm += T * m.a; T *= 1. - m.a; } else { L = m.rgb + L * (1. - m.a); dm = m.a * ta + dm * (1. - m.a); wm = m.a + wm * (1. - m.a); T *= 1. - m.a; }
        if (r < RB + hC) { L += T * n.rgb; dm += T * n.a * tb; wm += T * n.a; T *= 1. - n.a; } else { L = n.rgb + L * (1. - n.a); dm = n.a * tb + dm * (1. - n.a); wm = n.a + wm * (1. - n.a); T *= 1. - n.a; }
    }
    if (lejos > 0.) { // ---------- de lejos: una capa ----------
        float t = esfera(ck, d, RB + 6.).x; vec4 k = vec4(0, 0, 0, 1); if (t > 0. && t < fin + 60.) { vec3 p = ck + d * t, u = normalize(p), Q = giraN(p); float fp = t * px; vec4 w = clima(u, fp); vec3 q = u + (s - u * dot(s, u)) * .0032; vec4 v = clima(normalize(q), fp); float n1 = textureLod(tRuido, Q / 151., lodR(fp, 151.)).g, n2 = textureLod(tRuido, Q / 41., lodR(fp, 41.)).g, x = w.r * (.62 + .50 * n1 + .32 * n2), al = smoothstep(.015, .62, x), rel = clamp(1. + (w.r - v.r) * 1.5, .55, 1.3) * clamp(.42 + .72 * n1 + .48 * n2, .6, 1.25); vec3 E = transSol(u * (RB + 6.), s); al *= mix(1., .93, al); k = vec4((E * .215 * rel * (.35 + .65 * smoothstep(0., .5, dot(u, s))) + cielo(u, 1.) * .8 + noche) * al, 1. - al); }
        L = mix(L, k.rgb, lejos); T = mix(T, k.a, lejos); if (wm > 0. || k.a < 1.) { dm = mix(wm > 0. ? dm / wm : t, t, lejos); wm = 1.; }
    }
    if (wm > 0.) oD = dm / wm; o = vec4(L, T); if (r < RB + 60.) oA *= T; // desde abajo, las nubes la tapan
}
