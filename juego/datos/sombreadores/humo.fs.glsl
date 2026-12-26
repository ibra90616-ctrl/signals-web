// Humo de volumen en pantalla, a media resolucion: cada rayo cruza la grilla y junta luz. Dos capas, lo que esta delante del penacho y lo que esta detras, para dibujar la llama entre medio. Cada salida: luz ya multiplicada por lo que tapa, y cuanto deja pasar.
#include "comun.glsl"
#include "atm.glsl"
#define HUMO_FORMA
#include "humo.glsl"
layout(binding = 12) uniform sampler2D gz; layout(binding = 15) uniform sampler3D tRuido; layout(binding = 18) uniform samplerCube tIrr; layout(binding = 35) uniform sampler3D tHP; layout(binding = 41) uniform sampler3D tHR; // luces locales: cuanta llega, y desde donde (pesada por lo que aporta cada una)
layout(std430, binding = 5) readonly buffer Ini { uint ini[]; };
in vec2 vUv; layout(location = 0) out vec4 o; layout(location = 1) out vec4 oB; uniform int uPasos; uniform vec4 uEje[2]; uniform vec3 uFijo; // eje del penacho (punto y largo; sentido y si hay)
vec3 N; float h, Tf;
float hg(float c, float g) { return .0795775 * (1. - g * g) / pow(1. + g * g - 2. * g * c, 1.5); }
vec3 azar3(float n) { return fract(vec3(.7548777, .5698403, .3247180) * (n + 7.)); }
float muestra(vec3 m, float L, float fp) { vec4 q = textureLod(tRuido, m / L, max(log2(fp / L * 128.), 0.)); return q.g * .54 + q.b * .30 + q.a * .16; }
// Relieve de coliflor: 1 en la cima de los bultos, 0 en las grietas. Los tamanos van atados al de la bocanada y crecen con ella; el dibujo viaja con el humo y se renueva de a mitades, sin saltos.
float relieve(vec3 m, vec3 V, float r, float fp) {
    float l = log2(max(r, 1e-4) * 1.7), k = floor(l), f = l - k, L = exp2(k), v = length(V); V *= Tf * min(1., 1.5 * r / max(v * Tf, 1e-6)); float u = uHumo[3].w, a = fract(u), b = fract(u + .5), w = abs(2. * a - 1.); vec3 ma = m - V * (a - .5), mb = m - V * (b - .5), ja = azar3(mod(floor(u), 61.)), jb = azar3(mod(floor(u + .5), 61.) + 31.); float n = 0.;
    if (w < .98) n += (1. - w) * mix(muestra(ma + ja * L, L, fp), muestra(ma + ja * L * 2., L * 2., fp), f); if (w > .02) n += w * mix(muestra(mb + jb * L, L, fp), muestra(mb + jb * L * 2., L * 2., fp), f);
    n = .47 + (n - .47) / sqrt((w * w + (1. - w) * (1. - w)) * (f * f + (1. - f) * (1. - f))); n = clamp((n - .26) / .42, 0., 1.); return 1. - (1. - n) * (1. - n);
}
float humo(vec3 c, float fp, out vec4 A, out float r) {
    vec3 q = c / N; vec2 P = textureLod(tHD, q, 0.).rg; r = h; A = vec4(0); if (P.x + P.y < 1e-6) return 0.; A = textureLod(tHA, q, 0.); if (A.a < 1e-7) return 0.; vec4 V = textureLod(tHV, q, 0.) / A.a; float ta = textureLod(tHG, q, 0.).a / A.a; r = max(V.w, h); if (humoForma(P, r, ta, 1.) < 1e-6) return 0.; return humoForma(P, r, ta, P.x > (.09 + HUMO_AMP) * r && P.y * r < .05 ? 1. : relieve(c * h + uFijo, V.xyz, r, fp));
}
vec4 aire(vec4 m, vec3 d, float D) { float t0 = 0., t1 = D; vec3 T = vec3(1), L = vec3(0); if (m.a > .002 && uAmb.y < .5 && uAtm.y > .5 && tramo(uCam.xyz, d, t0, t1)) L = marchar(uCam.xyz, d, t0, t1, 5, uSol.xyz, .5, T); L *= velo(T) * uSolE.rgb; T = limpio(T); vec3 c = m.rgb * T + L * m.a; c.g *= verdeAire(T, L, 1.); return vec4(c, m.a); }
void main() {
    o = oB = vec4(0, 0, 0, 1); N = vec3(textureSize(tHA, 0)); h = uHumo[3].x; Tf = clamp(uHumo[3].y * .2, .12, 2.5); float z = textureLod(gz, vUv, 0.).r, t0, t1, jit = ignT(gl_FragCoord.xy); vec3 d = rayo(vUv), c0 = vec3(uHumo[0].w, uHumo[1].w, uHumo[2].w), D = humoGira(d), S = humoGira(uSol.xyz); if (!humoCaja(c0, D, N, t0, t1)) return; if (z > 0.) t1 = min(t1, length(posDe(vUv, z))); if (t1 <= t0) return; vec3 Dd = mix(D, vec3(1e-7), lessThan(abs(D), vec3(1e-7)));
    float tc = 1e9; if (uEje[1].w > .5) { vec3 a = uEje[0].xyz, u = uEje[1].xyz; float k = dot(d, u), da = dot(d, a), s = clamp((k * da - dot(u, a)) / max(1. - k * k, 1e-3), 0., uEje[0].w); tc = max(dot(d, a + u * s), 0.); }
    float px = 2. / (uRes.y * length(vec3(uVPn[0][1], uVPn[1][1], uVPn[2][1]))), ct = dot(d, uSol.xyz), t = t0, T = 1., dm = 0., wm = 0., mu0 = clamp(dot(uUp.xyz, uSol.xyz), 0., 1.); vec3 L = vec3(0), E = uSolE.rgb; if (uAmb.y < .5) E *= solEn(uCam.xyz + (d * mix(t0, t1, .3) + uUp.xyz * h * 8.) * .001, uSol.xyz); ivec3 nb = ivec3(N) / 8; bool sal = true, tras = false; int fino = 0;
    float f1 = mix(hg(ct, .80), hg(ct, -.22), .34), f2 = mix(hg(ct, .42), hg(ct, -.12), .42) * .55; vec3 arr = texture(tIrr, uUp.xyz).rgb * uAmb.x, aba = texture(tIrr, -uUp.xyz).rgb * uAmb.x;
    for (int i = 0; i < uPasos && t < t1; i++) {
        if (!tras && t > tc) { tras = true; o = vec4(L, T); if (wm > 0. && dm / wm > 150.) o.rgb = aire(vec4(L, 1. - T), d, dm / wm * .001).rgb; L = vec3(0); T = 1.; dm = wm = 0.; }
        vec3 c = c0 + D * t; ivec3 b = clamp(ivec3(c) >> 3, ivec3(0), nb - 1); int id = (b.z * nb.y + b.y) * nb.x + b.x; float ds = max(h * .80, t * px * 1.5); if (ini[id + 1] == ini[id]) { vec3 s = (vec3(b * 8) + 8. * step(vec3(0), D) - c) / Dd; t += max(min(s.x, min(s.y, s.z)), 0.) + h * .02; sal = true; fino = 0; continue; } if (sal) { t += ds * jit; sal = false; continue; }
        float fp = t * px, r; vec4 A; float sg = humo(c, fp, A, r) * smoothstep(0., .25 * r, t); if (fino > 0) ds *= .30; else if (sg * ds > .02 && T > .5) { fino = 14; t = max(t - ds * .85, t0); continue; } /* recien toco la nube: vuelve un poco y sigue a pasos cortos, que es donde se ve el relieve */ fino--; ds = min(ds, t1 - t + ds * .1); if (sg * ds > .002) {
            vec3 al = A.rgb / A.a; float a1 = max(r * .10, h * .35), a2 = r * .30, rr; vec4 B; vec4 lz = textureLod(tHL, (c + S * a2) / N, 0.), dl = textureLod(tHR, c / N, 0.); float od = lz.r, dd = 0.; vec3 lo = vec3(0); if (dl.w > 0.) { vec3 Sl = dl.xyz / dl.w; dd = length(Sl); Sl /= max(dd, 1e-4); lo = textureLod(tHP, (c + Sl * a2 * dd) / N, 0.).rgb * uT.w; if (dd > .15 && luma(lo) > .03 * luma(E) * lz.g) { float ol = humo(c + Sl * a1 * .6, fp, B, rr) * a1 + humo(c + Sl * a2 * .72, fp * 2., B, rr) * (a2 - a1 * .8); lo *= mix(1., .08 + 1.12 * exp(-ol * .55), dd); } } if (luma(E) * lz.g > .03 * luma(lo)) od += humo(c + S * a1 * .6, fp, B, rr) * a1 + humo(c + S * a2 * .72, fp * 2., B, rr) * (a2 - a1 * .8); /* el relieve fino se busca hacia la luz que manda: el sol, la llama, o las dos */ float cie = textureLod(tHL, (c + vec3(0, 0, r * .16 / h)) / N, 0.).b, bo = 1. - .45 * exp(-sg * ds * 2.5);
            vec3 I = E * lz.g * ((f1 * exp(-od) + f2 * exp(-od * .36)) * 1.2 * bo * al + .235 * (.38 + .62 * mu0) / (1. + .13 * od) * (.55 + .45 * cie) * al * al); I += mix(aba * vec3(.95, .93, .90), arr, .30 + .70 * cie) * .72 * (.20 + .80 * cie) * al; I += lo * al + textureLod(tHG, c / N, 0.).rgb / A.a * uT.w;
            float ex = exp(-sg * ds), k = T * (1. - ex); L += k * I; dm += k * t; wm += k; T *= ex; if (T < .012) { T = 0.; break; }
        } t += ds;
    }
    vec4 R = vec4(L, T); if (wm > 0. && dm / wm > 150.) R.rgb = aire(vec4(L, 1. - T), d, dm / wm * .001).rgb; if (tras) oB = R; else o = R;
}
