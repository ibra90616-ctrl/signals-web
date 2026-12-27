// Lee el campo de luz de la ciudad (campo.cs.glsl): tres cajas, una dentro de otra, cada una cuatro veces mas grande. Radiancia en kcd/m2, sin exponer.
layout(binding = 49) uniform sampler3D tCampo; layout(binding = 50) uniform sampler2DArray tPiso; uniform vec4 uCampo[12]; // por caja: este y media medida, norte y escala de alturas, arriba y lado de la celda, centro desde la camara y si esta lista
struct Campo { vec3 irr, esp; float cielo, w; }; // irradiancia / pi hacia n, lo que se ve hacia R, cuanto de eso es cielo (1: como en campo abierto) y cuanto creerle
vec4 campoT(vec2 uv, float k, int l, int m) { return texture(tCampo, vec3(uv, (float(l * 64 + m * 16) + clamp(k + .5, .5, 15.5)) / 192.)); }
Campo campo(vec3 P, vec3 n, vec3 R) {
    Campo o; o.irr = o.esp = vec3(0); o.cielo = 0.; o.w = 0.; if (uCampo[3].w < .5 && uCampo[11].w < .5) return o;
    for (int l = 0; l < 3; l++) {
        vec4 A = uCampo[l * 4], B = uCampo[l * 4 + 1], U = uCampo[l * 4 + 2], C = uCampo[l * 4 + 3]; if (C.w < .5) continue; vec3 q = P - C.xyz; q = vec3(dot(q, A.xyz), dot(q, B.xyz), dot(q, U.xyz)); vec2 a = abs(q.xy) / A.w; float w = (1. - smoothstep(.86, .98, max(a.x, a.y))) * (1. - o.w); if (w <= 0.) continue; vec3 N = vec3(dot(n, A.xyz), dot(n, B.xyz), dot(n, U.xyz)), S = vec3(dot(R, A.xyz), dot(R, B.xyz), dot(R, U.xyz));
        q += N * U.w * .75; vec2 uv = q.xy / (2. * A.w) + .5; float h = q.z - texture(tPiso, vec3(uv, float(l))).r - .35, k = 3. * log2(1. + max(h, 0.) / B.w); w *= 1. - smoothstep(15., 17.5, k); if (w <= 0.) continue;
        vec4 r = campoT(uv, k, l, 0), g = campoT(uv, k, l, 1), b = campoT(uv, k, l, 2), v = campoT(uv, k, l, 3); vec3 c0 = max(vec3(r.x, g.x, b.x), 0.), d = .2126 * r.yzw + .7152 * g.yzw + .0722 * b.yzw; float l0 = max(luma(c0), 1e-12), ld = length(d), x = clamp(ld / (3. * l0), 0., 1.);
        vec3 li = max(c0 + .6667 * vec3(dot(r.yzw, N), dot(g.yzw, N), dot(b.yzw, N)), c0 * .06); float e = 1. + 2. * x, aa = (1. - x) / (1. + x), t = .5 + .5 * dot(N, d) / max(ld, 1e-12); vec3 nl = c0 * (aa + (1. - aa) * (e + 1.) * pow(clamp(t, 0., 1.), e)); // si la luz viene de un solo lado (un farol) la cuenta recta se queda corta
        o.irr += w * mix(li, nl, smoothstep(.50, .80, x)); o.esp += w * max(c0 + vec3(dot(r.yzw, S), dot(g.yzw, S), dot(b.yzw, S)), c0 * .10); o.cielo += w * clamp((v.x + dot(v.yzw, S)) / (.5 + .75 * max(S.z, 0.)), 0., 1.) * smoothstep(-.12, .06, S.z); o.w += w; }
    return o;
}
// Los carteles, las pantallas, las vidrieras y las luces chicas de alrededor (gfx/campo.cpp, cerca()), con su forma: el charco de luz en la vereda, el color de un anuncio en un auto. Lo que el campo ya cuenta de ellas se descuenta.
struct LuzR { vec4 p, n, u, c, m; }; layout(std430, binding = 7) readonly buffer Cercanas { LuzR cer[]; }; uniform int uCerca;
struct Cerca { vec3 irr, esp, k, a; float d; }; // irradiancia / pi y brillo que se suman (kcd/m2, sin exponer); de la mas fuerte: lo que aporta, hacia donde esta y a que distancia, para su sombra
float lado(vec3 a, vec3 b, vec3 n) { float c = clamp(dot(a, b), -.99999, .99999); vec3 x = cross(a, b); return acos(c) * dot(x, n) / max(length(x), 1e-6); }
Cerca cercanas(vec3 P, vec3 n, vec3 v, vec3 R, vec3 f0, float r, float az) {
    Cerca o; o.irr = o.esp = o.k = vec3(0); o.a = n; o.d = 0.; float mejor = 0., ke = smoothstep(.26, .42, r);
    for (int i = 0; i < uCerca; i++) {
        LuzR L = cer[i]; vec3 q = L.p.xyz - P; float D2 = dot(q, q), R2 = L.p.w * L.p.w; if (D2 > R2) continue; float D = sqrt(D2), w = 1. - D2 * D2 / (R2 * R2); w *= w; vec3 l = q / max(D, 1e-3), E, a = l; float nl = max(dot(n, l), 0.);
        if (L.c.w > .5) { // un punto: letras de neon, un farol trasero, una baliza
            float at = w / (D2 + .02 + L.m.w * .3) / PI, ce = L.c.w < 1.5 ? .06 + .94 * pow(max(-dot(l, L.n.xyz), 0.), L.n.w) : 1.; E = L.c.rgb * (at * ce * nl); o.irr += E - L.m.rgb * (nl * w / (D2 + L.m.w * .32 + 7.5) / PI); if (ke > 0. && nl > 0.) o.esp += brdf(n, v, l, vec3(0), f0, max(r, .3)) * L.c.rgb * (at * PI * ce * ke); }
        else { float ce = -dot(q, L.n.xyz); if (ce <= .01) continue; vec3 X = L.u.xyz * L.n.w, Y = cross(L.n.xyz, L.u.xyz) * L.u.w, A = normalize(q - X - Y), B = normalize(q + X - Y), C = normalize(q + X + Y), F = normalize(q - X + Y); float ff = max(-(lado(A, B, n) + lado(B, C, n) + lado(C, F, n) + lado(F, A, n)) * .5, 0.) / PI; E = L.c.rgb * (ff * w); o.irr += E - L.m.rgb * (L.m.w * (ce / max(D, 1e-3)) * nl * w / (D2 + L.m.w * .32 + 7.5) / PI);
            vec2 z = (vec2(az, fract(az * 7.31 + .37)) - .5) * 1.7; vec3 H = q + X * z.x + Y * z.y; a = normalize(H);
            if (ke > 0.) { float t = dot(R, L.n.xyz); vec3 h = t < -1e-3 ? R * (ce / -t) - q : R * 1e3 - q; h = q + L.u.xyz * clamp(dot(h, L.u.xyz), -L.n.w, L.n.w) + Y / max(L.u.w, 1e-3) * clamp(dot(h, Y) / max(L.u.w, 1e-3), -L.u.w, L.u.w); float h2 = dot(h, h); vec3 e = h / sqrt(h2); if (dot(n, e) > 0.) { float al = r * r, a2 = clamp(al + .35 * sqrt(L.m.w / h2), al, 1.); o.esp += brdf(n, v, e, vec3(0), f0, r) * (al * al / (a2 * a2)) * L.c.rgb * (min(4. * L.n.w * L.u.w * max(-dot(e, L.n.xyz), 0.) / h2, 12.57 * a2 * a2 * max(dot(n, v), .04)) /* lo reflejado nunca es mas fuerte que la vidriera */ * w * ke); } } }
        float y = luma(E); if (y > mejor) { mejor = y; o.k = E; o.a = a; o.d = D; } }
    return o;
}
// La luz que anda suelta en el aire de un lugar, viniendo de todos lados (media, kcd/m2); w: cuanto creerle. Para la bruma: de noche toma el color de los carteles.
vec4 campoAire(vec3 P) {
    vec4 o = vec4(0); for (int l = 0; l < 3; l++) {
        vec4 A = uCampo[l * 4], B = uCampo[l * 4 + 1], U = uCampo[l * 4 + 2], C = uCampo[l * 4 + 3]; if (C.w < .5) continue; vec3 q = P - C.xyz; q = vec3(dot(q, A.xyz), dot(q, B.xyz), dot(q, U.xyz)); vec2 a = abs(q.xy) / A.w; float w = (1. - smoothstep(.86, .98, max(a.x, a.y))) * (1. - o.w); if (w <= 0.) continue;
        vec2 uv = q.xy / (2. * A.w) + .5; float h = q.z - texture(tPiso, vec3(uv, float(l))).r, k = 3. * log2(1. + max(h, 0.) / B.w); w *= 1. - smoothstep(14., 17., k); if (w <= 0.) continue; o += vec4(max(vec3(campoT(uv, k, l, 0).x, campoT(uv, k, l, 1).x, campoT(uv, k, l, 2).x), 0.), 1.) * w; if (o.w > .98) break; }
    return o;
}
