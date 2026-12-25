#include "comun.glsl"
#include "penacho.glsl"
// Chorro recorrido en pasos dentro de un cilindro. Modos: 0 llama o gas, 1 plasma de reentrada (frente y estela), 2 cono de vapor cerca de Mach 1, 3 haz de iones.
layout(binding = 12) uniform sampler2D gz; layout(binding = 15) uniform sampler3D tRuido; layout(binding = 18) uniform samplerCube tIrr; in vec3 vP; flat in uint vI; flat in vec3 vSolC; out vec4 o;
void main() {
    Pen P = pen[vI]; int modo = int(P.r.w + .5); vec3 D = P.d.xyz, d = normalize(vP); float re = P.p.w, Lg = P.d.w, R = P.q.x, at0 = P.s.y * re; vec3 c = -P.p.xyz; // camara relativa a la salida
    // interseccion con el cilindro envolvente
    float dd = dot(d, D), cd = dot(c, D); vec3 dp = d - D * dd, cp = c - D * cd; float A = dot(dp, dp), B = dot(cp, dp), C = dot(cp, cp) - R * R, h = B * B - A * C; if (h < 0. && A > 1e-7) discard; float t0 = 0., t1 = 1e9; if (A > 1e-7) { h = sqrt(max(h, 0.)); t0 = (-B - h) / A; t1 = (-B + h) / A; } if (abs(dd) > 1e-6) { float a = (-at0 - cd) / dd, b = (Lg - cd) / dd; t0 = max(t0, min(a, b)); t1 = min(t1, max(a, b)); } t0 = max(t0, 0.); float z = texelFetch(gz, ivec2(gl_FragCoord.xy), 0).r; float fin = z > 0. ? length(posDe(gl_FragCoord.xy * uRes.zw, z)) : 1e9; t1 = min(t1, fin); if (t1 <= t0) discard;
    int N = uLuces.z > .5 ? 26 : 14; float jit = ignT(gl_FragCoord.xy); vec3 E = vec3(0); float T = 1.; float pr = P.q.y, vac = smoothstep(4., 60., pr);
    // los pasos se juntan donde el rayo pasa mas cerca del eje, a la medida del ancho del chorro en ese lugar: sin esto la salida, angosta, se pierde dentro de un penacho enorme
    float tc = A > 1e-7 ? clamp(-B / A, t0, t1) : t0, xc = max(dot(c + d * tc, D), 0.), wc = (modo == 1 || modo == 2 ? R : min(re * (1. + (pow(clamp(pr, .3, 400.), .42) - 1.) * (1. - exp(-xc / re / (1.5 + pr * .15)))) + xc * mix(P.s.z, .30, vac), R)) * .8 / sqrt(max(A, 1e-3)), an0 = atan((t0 - tc) / wc), an1 = atan((t1 - tc) / wc); float cel = 1.25 * 2. * re * sqrt(clamp(pr, .25, 12.)) + .2 * re; vec3 X = normalize(abs(D.z) < .9 ? cross(D, vec3(0, 0, 1)) : cross(D, vec3(1, 0, 0))), Y = cross(D, X);
    float sc = P.s.x; vec3 luz = vec3(0); if (sc > 0.) { float mu = max(dot(d, uSol.xyz), 0.); luz = (vSolC / PI * (.55 + 1.6 * pow(mu, 8.)) + texture(tIrr, uUp.xyz).rgb * uAmb.x) * P.c1.rgb; }
    for (int i = 0; i < N; i++) {
        float tn = tan(mix(an0, an1, (float(i) + jit) / float(N))), t = tc + wc * tn, dt = wc * (1. + tn * tn) * (an1 - an0) / float(N); vec3 q = c + d * t; float x = dot(q, D); float ra = length(q - D * x); float s = x / Lg; float xr = max(x, 0.) / re, dl = dt / (re * 2.), em, ab, sv = 0.; vec3 col;
        if (modo == 0) {
            float bor = re * (1. + (pow(clamp(pr, .3, 400.), .42) - 1.) * (1. - exp(-xr / (1.5 + pr * .15)))) + x * mix(P.s.z, .30, vac); bor = min(bor, R); float u = ra / bor;
            // dos escalas de remolinos: la grande, lenta, ondula el borde y lo rompe hacia la cola; la chica viaja rapido y da la textura
            float es = re * (1.6 + .10 * xr); vec3 b0 = vec3(dot(q, X), dot(q, Y), x) / es * .11, nq = b0; nq.z -= P.r.x; vec4 n = texture(tRuido, nq + P.q.w), g = texture(tRuido, vec3(b0.xy * .6, b0.z * .45 - P.r.x) + P.q.w * 1.7); float tu = (n.r * .6 + n.g * .4) - .45, tg = g.r * .65 + g.g * .35 - .45;
            float ub = u + (tu * 1.3 + tg * 1.7 * smoothstep(4., 26., xr)) * smoothstep(0., 9., xr) * (1. - vac * .6); float f = exp(-ub * ub * mix(3.2, 2.2, vac)); f *= smoothstep(1.35, .8, ub);
            f *= mix(1. - smoothstep(.42, 1., s - tu * .55 - tg * .75), 1., vac); // el final se deshace en lenguas, no termina en una tapa
            float ax = exp(-P.r.z * 3.4 * s * s) * sqrt(clamp(1. - s, 0., 1.)); // cae parejo en la escala del ojo: el contorno queda redondeado y no cortado
            // celdas de choque: huso brillante que nace en el disco de Mach y se afina; antes, el cono que converge hacia el disco
            float ph = x / cel - .42, k = fract(ph), kb = 1. - k, w1 = re * max(.60 * (1. - k * 1.35), .04), di = (exp(-ra * ra / (w1 * w1) * 1.8) * exp(-k * 1.7) * smoothstep(-.02, .12, k) * smoothstep(.74, .5, k) * 1.7 + .22 * exp(-pow((ra / re - .12 - .85 * kb) / .17, 2.)) * smoothstep(.62, .05, kb)) * exp(-max(floor(ph), 0.) * .30) * P.q.z * (1. - vac);
            float nuc = exp(-pow(ra / (re * (1. + xr * .012)), 2.) * 3.) * exp(-xr * .11);
            if (vac > 0.) { float xv = x + re * 1.3, fv = pow(max(cos(min(atan(ra, max(xv, 1e-4)) * 1.35, 1.5708)), 0.), 5.) / (1. + xr * xr * .10); f = mix(f, fv * (.8 + .4 * n.r) * smoothstep(1., .45, ra / R), vac); }
            float os = P.r.y * exp(-xr * .55) * smoothstep(.35, .95, u); // gas rico y oscuro pegado a la salida
            col = mix(P.c2.rgb, P.c1.rgb, clamp(nuc * 1.1 + di * .8 + exp(-xr * .05) * .15, 0., 1.)); em = ((f * ax * (.35 + .65 * exp(-xr * .02)) * (1. + (tu * 1.6 + tg * 1.3) * smoothstep(3., 20., xr)) + nuc * .8) * (1. - .75 * os) + di * 2.6) * P.c1.w; ab = f * ax * (P.c2.w + P.r.y * .22 * smoothstep(5., 40., xr)); sv = f * ax * sc;
        } else if (modo == 1) {
            float xb = x / re, rs = re * (1.45 * (1. - exp(-(xb + .16) * 1.7)) + .035 * max(xb, 0.)); vec3 nq = vec3(dot(q, X) / re * .20, dot(q, Y) / re * .20, xb * .035 - P.r.x); vec4 n = texture(tRuido, nq + P.q.w); float u = ra / max(rs, re * .02), cap = exp(-pow((u - .90) / .16, 2.)) * exp(-max(xb, 0.) * .55) * step(-.16, xb), llen = exp(-u * u * 1.4) * exp(-max(xb, 0.) * 1.1);
            float ve = clamp(n.r * 1.5 + n.g * .5 - .75, 0., 1.), rw = re * (1.05 - .45 * smoothstep(0., .5, s)) + x * .03, wk = exp(-pow(ra / rw, 2.) * 1.6) * smoothstep(-.1, 1.2, xb) * pow(clamp(1. - s, 0., 1.), P.r.z) * (.25 + 1.5 * ve) * exp(-s * 2.5);
            col = mix(P.c2.rgb, P.c1.rgb, clamp(cap + llen, 0., 1.)); em = (cap * (1. + .8 * ve) + llen * .55 + wk * .40) * P.c1.w; ab = (cap + wk) * P.c2.w;
        } else if (modo == 2) {
            vec3 nq = vec3(q - D * x) / re * .16 + D * (x / re * .05); vec4 n = texture(tRuido, nq + P.q.w + D * P.r.x); float y = ra - re, fr = x - y * .32, k = smoothstep(0., .10 * Lg, fr) * (1. - smoothstep(.70, 1., s + (n.r - .5) * .35)) * (1. - smoothstep(.45, 1., (ra - re) / (R - re) + (n.g - .5) * .5)) * smoothstep(-.12, .05, y / re); col = vec3(0); em = 0.; ab = 0.; sv = k * (.35 + .9 * n.r) * sc * exp(-fr / Lg * 1.4);
        } else { float bor = re * .92 + x * .05, f = exp(-pow(ra / bor, 2.) * 2.6) * smoothstep(-.02, .01, x / re); col = mix(P.c2.rgb, P.c1.rgb, exp(-xr * 1.6)); em = f * (exp(-xr * .22) + .9 * exp(-xr * 3.)) * pow(clamp(1. - s, 0., 1.), P.r.z) * P.c1.w; ab = 0.; }
        E += T * (col * em + luz * sv * 2.2) * dl; T *= exp(-(ab + sv) * dl * 2.2);
    }
    o = vec4(E * uT.w, 1. - T);
}
