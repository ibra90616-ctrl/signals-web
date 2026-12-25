// Nubes volumetricas en una cascara entre 1.6 y 6.5 km. Salida: radiancia premultiplicada (sin exponer aun a E) y transmitancia; distancia media.
#include "comun.glsl"
#include "atm.glsl"
layout(binding = 12) uniform sampler2D gz; layout(binding = 14) uniform samplerCube tClima; layout(binding = 15) uniform sampler3D tRuido; layout(binding = 18) uniform samplerCube tIrr;
in vec2 vUv; layout(location = 0) out vec4 o; layout(location = 1) out float oD; uniform vec2 uCapa; uniform int uPasos;
float densidad(vec3 p, bool fino) {
    float r = length(p), h = (r - RB - uCapa.x) / (uCapa.y - uCapa.x); if (h < 0. || h > 1.) return 0.; vec3 d = p / r; float cb = texture(tClima, d).r, th = 1. - uAtm.w; float cov = smoothstep(th, th + .30, cb); if (cov <= .01) return 0.; float alto = mix(.35, 1., smoothstep(.3, .9, cov)); float perf = smoothstep(0., .10, h) * smoothstep(alto, alto * .45, h);
    vec3 w = uViento.xyz * uT.x * .001; vec4 n = texture(tRuido, (p + w) / 7.3); float s = n.r * .62 + n.g * .24 + n.b * .14; float q = clamp((s * perf - (1. - cov * .95) * .72) / .28, 0., 1.); if (q <= 0. || !fino) return q; vec4 e = texture(tRuido, (p + w * 1.4) / 1.1); float er = e.g * .6 + e.b * .4; q = clamp(q - (1. - q) * er * .42 * mix(1., .4, h), 0., 1.); return q;
}
float hg(float c, float g) { return .0795775 * (1. - g * g) / pow(1. + g * g - 2. * g * c, 1.5); }
void main() {
    float z = texture(gz, vUv).r; vec3 d = rayo(vUv), ck = uCam.xyz; float fin = z > 0. ? length(posDe(vUv, z)) * .001 : 1e6; oD = 1e4; o = vec4(0, 0, 0, 1); float r = length(ck), rb = RB + uCapa.x, rt = RB + uCapa.y; vec2 a = esfera(ck, d, rb), b = esfera(ck, d, rt); if (b.y <= 0.) return; vec2 g = esfera(ck, d, RB - .5); float t0, t1;
    if (r < rb) { t0 = a.y; t1 = b.y; if (g.x > 0.) return; } else if (r > rt) { t0 = b.x; t1 = a.x > 0. ? a.x : b.y; } else { t0 = 0.; t1 = a.x > 0. ? a.x : b.y; } t1 = min(t1, fin); if (t1 <= t0 || t0 > 400. && r < rt) return; t1 = min(t1, t0 + (r > rt + 60. ? 400. : 70.));
    int N = uPasos; float dt = (t1 - t0) / float(N); float t = t0 + dt * ignT(gl_FragCoord.xy); float T = 1.; vec3 L = vec3(0); float dm = 0., wm = 0.; vec3 s = uSol.xyz; float c = dot(d, s); float ph = mix(hg(c, .82), hg(c, -.25), .42) * .85 + .03; vec3 pm = ck + d * (t0 + t1) * .5; vec3 up = normalize(pm); vec3 E = transSol(up * (RB + uCapa.y * .8), s); vec3 amb = texture(tIrr, up).rgb, amb2 = texture(tIrr, -up).rgb;
    const float K = 22.; // extincion por km
    for (int i = 0; i < N && T > .02; i++, t += dt) { vec3 p = ck + d * t; float q = densidad(p, true); if (q <= .003) continue; float od = 0.; float st = .09; vec3 ps = p; for (int k = 0; k < 5; k++) { ps += s * st; od += densidad(ps, k < 2) * st; st *= 1.9; } od *= K; float h = clamp((length(p) - RB - uCapa.x) / (uCapa.y - uCapa.x), 0., 1.); float li = exp(-od) * ph + exp(-od * .38) * .5 * .11 + exp(-od * .12) * .25 * .10; li *= 1. - .6 * exp(-q * K * .09); vec3 S = E * li * 3.1 + mix(amb2 * .8, amb, .35 + .65 * h) * .34; float e = exp(-q * K * dt); L += T * (1. - e) * S; dm += t * T * (1. - e); wm += T * (1. - e); T *= e; }
    if (wm > 0.) oD = dm / wm; o = vec4(L, T < .03 ? 0. : T);
}
