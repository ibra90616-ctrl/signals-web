#include "comun.glsl"
#include "penacho.glsl"
layout(binding = 12) uniform sampler2D gz; layout(binding = 15) uniform sampler3D tRuido; in vec3 vP; flat in uint vI; out vec4 o;
void main() {
    Pen P = pen[vI]; vec3 D = P.d.xyz, d = normalize(vP); float re = P.p.w, Lg = P.d.w, R = P.q.x; vec3 c = -P.p.xyz; // camara relativa a la salida
    // interseccion con el cilindro envolvente
    float dd = dot(d, D), cd = dot(c, D); vec3 dp = d - D * dd, cp = c - D * cd; float A = dot(dp, dp), B = dot(cp, dp), C = dot(cp, cp) - R * R, h = B * B - A * C; if (h < 0. && A > 1e-7) discard; float t0 = 0., t1 = 1e9; if (A > 1e-7) { h = sqrt(max(h, 0.)); t0 = (-B - h) / A; t1 = (-B + h) / A; } if (abs(dd) > 1e-6) { float a = (-re * .1 - cd) / dd, b = (Lg - cd) / dd; t0 = max(t0, min(a, b)); t1 = min(t1, max(a, b)); } t0 = max(t0, 0.); float z = texelFetch(gz, ivec2(gl_FragCoord.xy), 0).r; float fin = z > 0. ? length(posDe(gl_FragCoord.xy * uRes.zw, z)) : 1e9; t1 = min(t1, fin); if (t1 <= t0) discard;
    int N = uLuces.z > .5 ? 26 : 14; float dt = (t1 - t0) / float(N); float t = t0 + dt * ignT(gl_FragCoord.xy); vec3 E = vec3(0); float T = 1.; float pr = P.q.y, vac = smoothstep(4., 60., pr); float cel = 1.25 * 2. * re * sqrt(clamp(pr, .25, 12.)) + .2 * re; vec3 X = normalize(abs(D.z) < .9 ? cross(D, vec3(0, 0, 1)) : cross(D, vec3(1, 0, 0))), Y = cross(D, X);
    for (int i = 0; i < N; i++, t += dt) {
        vec3 q = c + d * t; float x = dot(q, D); float ra = length(q - D * x); float s = x / Lg; float xr = max(x, 0.) / re; float bor = re * (1. + (pow(clamp(pr, .3, 400.), .42) - 1.) * (1. - exp(-xr / (1.5 + pr * .15))) ) + x * mix(.045, .30, vac); bor = min(bor, R); float u = ra / bor;
        vec3 nq = vec3(dot(q, X), dot(q, Y), x) / (re * (1.6 + .10 * xr)); nq.z -= uT.x * P.r.x / re * .05; vec4 n = texture(tRuido, nq * .11 + P.q.w); float tu = (n.r * .6 + n.g * .4) - .45; float ub = u + tu * smoothstep(0., 10., xr) * .9 * (1. - vac * .6); float f = exp(-ub * ub * mix(3.2, 2.2, vac)); f *= smoothstep(1.35, .8, ub);
        float ax = pow(clamp(1. - s, 0., 1.), P.r.z); float di = pow(.5 + .5 * cos(6.28318 * (x / cel - .42)), 5.) * exp(-xr * .085) * exp(-pow(ra / (re * (.52 + .2 * sin(x / cel * 6.283))), 2.) * 1.6) * P.q.z * (1. - vac); float nuc = exp(-pow(ra / (re * (1. + xr * .012)), 2.) * 3.) * exp(-xr * .11); float exd = 1. / (1. + vac * xr * xr * .05);
        vec3 col = mix(P.c2.rgb, P.c1.rgb, clamp(nuc * 1.1 + di * .8 + exp(-xr * .05) * .15, 0., 1.)); float em = (f * ax * exd * (.35 + .65 * exp(-xr * .02)) + di * 2.6 + nuc * .8) * P.c1.w; float ab = f * ax * P.c2.w * exd; float dl = dt / (re * 2.); E += T * col * em * dl; float a = exp(-ab * dl * 2.2); T *= a;
    }
    o = vec4(E * uT.w, 1. - T);
}
