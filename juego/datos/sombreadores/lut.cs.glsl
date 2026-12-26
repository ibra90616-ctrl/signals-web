// Tablas de la atmosfera: MODO 0 transmitancia, 1 dispersion multiple, 2 cielo visto desde la camara.
#include "comun.glsl"
#if MODO < 2
#define OZONO_VISTA vec3(1)
#endif
#include "atm.glsl"
layout(local_size_x = 8, local_size_y = 8) in;
#if MODO >= 1
layout(rgba32f, binding = 0) writeonly uniform image2D oImg;
#else
layout(rgba16f, binding = 0) writeonly uniform image2D oImg;
#endif
void main() {
    ivec2 sz = imageSize(oImg), px = ivec2(gl_GlobalInvocationID.xy); vec2 uv = (vec2(px) + .5) / vec2(sz);
#if MODO == 0
    float H = sqrt(RT * RT - RB * RB), rho = H * uv.y, r = sqrt(rho * rho + RB * RB), a = RT - r, b = rho + H, d = a + uv.x * (b - a); float mu = d == 0. ? 1. : clamp((H * H - rho * rho - d * d) / (2. * r * d), -1., 1.);
    vec3 od = vec3(0); vec3 o = vec3(0, 0, r), dir = vec3(sqrt(1. - mu * mu), 0, mu); const int N = 48; for (int i = 0; i < N; i++) { vec3 p = o + dir * d * (float(i) + .5) / float(N), sR, sM, ex; medio(length(p) - RB, sR, sM, ex); od += ex; } imageStore(oImg, px, vec4(exp(-od * d / float(N)), 1));
#elif MODO == 1
    float r = RB + .02 + uv.y * (RT - RB - .04), mu = uv.x * 2. - 1.; vec3 s = vec3(sqrt(1. - mu * mu), 0, mu), o = vec3(0, 0, r); vec3 L2 = vec3(0), F = vec3(0); const int K = 8;
    for (int i = 0; i < K; i++) for (int j = 0; j < K; j++) {
        float th = 2. * PI * (float(i) + .5) / float(K), cz = 1. - 2. * (float(j) + .5) / float(K), sz2 = sqrt(1. - cz * cz); vec3 d = vec3(cos(th) * sz2, sin(th) * sz2, cz); vec2 e = esfera(o, d, RB); bool su = e.x > 0.; float tm = su ? e.x : esfera(o, d, RT).y;
        vec3 T = vec3(1), l = vec3(0), f = vec3(0); const int N = 20; float dt = tm / float(N); for (int k = 0; k < N; k++) { vec3 p = o + d * (float(k) + .5) * dt, sR, sM, ex; medio(length(p) - RB, sR, sM, ex); vec3 sc = sR + sM, tr = exp(-ex * dt), q = (1. - tr) / max(ex, vec3(1e-7)); l += T * sc * transSol(p, s) * q / (4. * PI); f += T * sc * q / (4. * PI); T *= tr; }
        if (su) { vec3 p = o + d * tm; l += T * transSol(p * 1.00001, s) * max(dot(normalize(p), s), 0.) * aExt.w / PI; } L2 += l; F += f; }
    float w = 4. * PI / float(K * K); L2 *= w / (4. * PI) ; F *= w; imageStore(oImg, px, vec4(L2 / (1. - min(F, vec3(.98))), 1));
#else
    vec3 up = normalize(uCam.xyz), s = VENUS ? uSolReal.xyz : uSol.xyz; float r = clamp(length(uCam.xyz), RB + .002, RT - .01); float mh = -sqrt(max(0., 1. - RB * RB / (r * r))), h = asin(mh); float v = uv.y; float e = v >= .5 ? (v - .5) * (v - .5) * 4. * (PI * .5 - h) : -(.5 - v) * (.5 - v) * 4. * (PI * .5 + h); float el = e + h, az = uv.x * uv.x * PI;
    vec3 x = s - up * dot(s, up); x = length(x) < 1e-4 ? normalize(cross(up, abs(up.z) < .9 ? vec3(0, 0, 1) : vec3(1, 0, 0))) : normalize(x); vec3 y = cross(up, x); vec3 d = up * sin(el) + (x * cos(az) + y * sin(az)) * cos(el); vec3 o = up * r; float t0 = 0., t1 = 1e6; vec2 g = esfera(o, d, RB); if (g.x > 0.) t1 = g.x; tramo(o, d, t0, t1); vec3 T; vec3 L = marchar(o, d, t0, t1, VENUS ? 48 : 32, s, VENUS ? .5 : .4, T); imageStore(oImg, px, vec4(L, luma(T)));
#endif
}
