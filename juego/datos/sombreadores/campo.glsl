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
// La luz que anda suelta en el aire de un lugar, viniendo de todos lados (media, kcd/m2); w: cuanto creerle. Para la bruma: de noche toma el color de los carteles.
vec4 campoAire(vec3 P) {
    vec4 o = vec4(0); for (int l = 0; l < 3; l++) {
        vec4 A = uCampo[l * 4], B = uCampo[l * 4 + 1], U = uCampo[l * 4 + 2], C = uCampo[l * 4 + 3]; if (C.w < .5) continue; vec3 q = P - C.xyz; q = vec3(dot(q, A.xyz), dot(q, B.xyz), dot(q, U.xyz)); vec2 a = abs(q.xy) / A.w; float w = (1. - smoothstep(.86, .98, max(a.x, a.y))) * (1. - o.w); if (w <= 0.) continue;
        vec2 uv = q.xy / (2. * A.w) + .5; float h = q.z - texture(tPiso, vec3(uv, float(l))).r, k = 3. * log2(1. + max(h, 0.) / B.w); w *= 1. - smoothstep(14., 17., k); if (w <= 0.) continue; o += vec4(max(vec3(campoT(uv, k, l, 0).x, campoT(uv, k, l, 1).x, campoT(uv, k, l, 2).x), 0.), 1.) * w; if (o.w > .98) break; }
    return o;
}
