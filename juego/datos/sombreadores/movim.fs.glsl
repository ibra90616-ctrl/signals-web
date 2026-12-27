// variantes: | PREPARA 1 | CELDA 1 | CELDA 2
// Desenfoque de movimiento: lo que una camara de verdad ve borroso porque se movio mientras el obturador estaba abierto (McGuire 2012, Guertin 2014). Cuatro pasadas: cuanto se corre cada pixel, el que mas corre de cada celda, el mayor de las celdas vecinas, y la suma a lo largo de ese camino.
// Lo que viaja con la camara (el auto propio, el tablero) no se corre en la pantalla y queda nitido.
#include "comun.glsl"
in vec2 vUv; uniform vec4 uMov; // que parte del cuadro dura la toma, largo maximo (pixeles, de medio recorrido), muestras, lado de la celda
#ifdef PREPARA
layout(binding = 10) uniform sampler2D tV; layout(binding = 12) uniform sampler2D gz; layout(binding = 14) uniform sampler2D tNub; layout(binding = 15) uniform sampler2D tNubD; uniform float uNub; out vec4 o; // rg: medio recorrido en pixeles, b: a que distancia (m)
void main() {
    float z = textureLod(gz, vUv, 0.).r, D = 6e4; vec2 v; if (z > 0.) { v = textureLod(tV, vUv, 0.).rg; D = min(uLuces.w / z, 6e4); } else { vec4 P = vec4(rayo(vUv), 0.); if (uNub > .5 && textureLod(tNub, vUv, 0.).a < .75) { float d = textureLod(tNubD, vUv, 0.).r * 1000.; if (d < 2e6) P = vec4(P.xyz * d, 1.); } vec4 q = uPVP * P, n = uVPn * P; v = q.w > 0. ? (n.xy / n.w - q.xy / q.w) * .5 : vec2(0); }
    v *= uRes.xy * uMov.x * .5; float l = length(v); o = vec4(v * min(1., uMov.y / max(l, 1e-4)), D, 0.);
}
#elif defined(CELDA) && CELDA == 1
layout(binding = 8) uniform sampler2D tMv; out vec2 o;
void main() { ivec2 a = ivec2(gl_FragCoord.xy) * int(uMov.w), n = textureSize(tMv, 0) - 1; vec2 m = vec2(0); float k = -1.; for (int y = 0; y < int(uMov.w); y++) for (int x = 0; x < int(uMov.w); x++) { vec2 v = texelFetch(tMv, min(a + ivec2(x, y), n), 0).rg; float l = dot(v, v); if (l > k) k = l, m = v; } o = m; }
#elif defined(CELDA)
layout(binding = 8) uniform sampler2D tMv; out vec2 o;
void main() { ivec2 a = ivec2(gl_FragCoord.xy), n = textureSize(tMv, 0) - 1; vec2 m = vec2(0); float k = -1.; for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) { vec2 v = texelFetch(tMv, clamp(a + ivec2(x, y), ivec2(0), n), 0).rg; float l = dot(v, v); if (x != 0 && y != 0 && l > 0.) { vec2 d = abs(v) / sqrt(l); if (abs(float(x) * v.x + float(y) * v.y) < .5 * (d.x + d.y) * sqrt(l) * .9) continue; } /* la de la esquina solo cuenta si apunta para aca */ if (l > k) k = l, m = v; } o = m; }
#else
layout(binding = 8) uniform sampler2D tC; layout(binding = 9) uniform sampler2D tMv; layout(binding = 10) uniform sampler2D tCel; out vec4 o;
float delante(float a, float b) { return clamp(1. - (a - b) / (.03 * min(a, b) + .02), 0., 1.); } // 1 si a esta mas cerca que b, o a la par
float cono(float t, float v) { return clamp(1. - t / max(v, 1e-3), 0., 1.); }
float cili(float t, float v) { return 1. - smoothstep(.95 * v, 1.05 * v + .01, t); }
void main() {
    vec3 c0 = textureLod(tC, vUv, 0.).rgb; float g = hash2(gl_FragCoord.xy + fract(uT.z * .61803) * 173.) - .5; vec2 vN = textureLod(tCel, vUv + vec2(g, hash2(gl_FragCoord.yx + 31.) - .5) * uMov.w * .5 * uRes.zw, 0.).rg; float lN = length(vN); if (lN < .5) { o = vec4(c0, 1.); return; } // el borde entre celdas se disimula tirando un dado
    vec3 m = textureLod(tMv, vUv, 0.).rgb; float lC = length(m.xy), zC = m.z; vec2 dN = vN / lN, dC = lC > .5 ? m.xy / lC : dN; int N = int(uMov.z); N = clamp(int(ceil(lN * 1.1)) | 1, 5, N); float w0 = float(N) / (40. * max(lC, .5)) * 1.6, W = w0; vec3 s = c0 * w0; float j = ign(gl_FragCoord.xy + 5.588238 * mod(uT.z, 64.)) - .5;
    for (int i = 0; i < N; i++) {
        float t = mix(-1., 1., (float(i) + j + 1.) / float(N + 1)); vec2 d = (i & 1) == 1 ? dC : dN; float T = abs(t) * lN; vec2 u = vUv + d * (t * lN) * uRes.zw; if (min(u.x, u.y) < 0. || max(u.x, u.y) > 1.) continue; vec3 q = textureLod(tMv, u, 0.).rgb; float lS = length(q.xy);
        float w = delante(q.z, zC) * cono(T, lS) * abs(dot(lS > .5 ? q.xy / lS : d, d)) + delante(zC, q.z) * cono(T, lC) * abs(dot(dC, d)) + cili(T, min(lS, lC)) * 2. * max(abs(dot(lS > .5 ? q.xy / lS : d, d)), abs(dot(dC, d)));
        W += w; s += w * min(textureLod(tC, u, 0.).rgb, vec3(3e4));
    }
    o = vec4(s / W, 1.);
}
#endif
