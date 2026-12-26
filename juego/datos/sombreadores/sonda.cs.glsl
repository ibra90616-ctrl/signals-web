// variantes: MODO 0 | MODO 1 | MODO 2
// Sonda de ambiente: 0 captura cielo+suelo analiticos, 1 prefiltrado GGX, 2 irradiancia/pi. Radiancia por unidad de iluminancia principal.
#include "comun.glsl"
#include "atm.glsl"
layout(local_size_x = 8, local_size_y = 8) in;
layout(rgba16f, binding = 0) writeonly uniform imageCube oImg; uniform float uRug; uniform vec4 uSuelo; uniform float uNivel;
layout(binding = 7) uniform samplerCube tColor; layout(binding = 8) uniform samplerCube tFte;
vec3 dirCubo(ivec3 p, vec2 s) { vec2 u = (vec2(p.xy) + .5) / s * 2. - 1.; vec3 d = p.z == 0 ? vec3(1, -u.y, -u.x) : p.z == 1 ? vec3(-1, -u.y, u.x) : p.z == 2 ? vec3(u.x, 1, u.y) : p.z == 3 ? vec3(u.x, -1, -u.y) : p.z == 4 ? vec3(u.x, -u.y, 1) : vec3(-u.x, -u.y, -1); return normalize(d); }
vec2 ham(int i, int n) { uint b = uint(i); b = (b << 16u) | (b >> 16u); b = ((b & 0x55555555u) << 1u) | ((b & 0xAAAAAAAAu) >> 1u); b = ((b & 0x33333333u) << 2u) | ((b & 0xCCCCCCCCu) >> 2u); b = ((b & 0x0F0F0F0Fu) << 4u) | ((b & 0xF0F0F0F0u) >> 4u); b = ((b & 0x00FF00FFu) << 8u) | ((b & 0xFF00FF00u) >> 8u); return vec2(float(i) / float(n), float(b) * 2.3283064365386963e-10); }
void main() {
    ivec3 px = ivec3(gl_GlobalInvocationID); vec2 sz = vec2(imageSize(oImg)); if (any(greaterThanEqual(vec2(px.xy), sz))) return; vec3 d = dirCubo(px, sz); vec3 c = vec3(0);
#if MODO == 0
    vec3 o = uCam.xyz, s = VENUS ? uSolReal.xyz : uSol.xyz; float r = length(o); vec3 up = o / r; float Rs = VENUS ? RB + aAbs.w + aOz.x : RB; vec2 g = esfera(o, d, Rs); bool su = g.x > 0. || (r <= Rs && dot(d, up) < 0.); float tg = su ? max(g.x, .001) : 1e7; bool atm = uAtm.y > .5;
    vec3 T = vec3(1); if (atm) { float t0 = 0., t1 = min(tg, 1e6); if (r < RT - 1.) { if (!su) c = texture(tCielo, uvCielo(up, d, s, r)).rgb; else if (tramo(o, d, t0, t1)) c = marchar(o, d, t0, t1, 8, s, .5, T); } else if (tramo(o, d, t0, t1)) c = marchar(o, d, t0, t1, 10, s, .5, T); }
    if (su) { vec3 p = r <= Rs + .002 ? up * Rs : o + d * tg; vec3 n = normalize(p); vec3 al = uCam.w < 3000. ? uSuelo.rgb : textureLod(tColor, n, 6.).rgb; if (atm && uAtm.z < 1.5 && r > RB + 6.) al = mix(al, vec3(.55, .56, .58), clamp(uAtm.w * 1.5, 0., .8) * smoothstep(6., 20., r - RB)); /* desde arriba, la mitad de lo que devuelve la Tierra son nubes */ float nl = max(dot(n, s), 0.); vec3 sol = atm ? transSol(n * (Rs + .01), s) : vec3(1); vec3 amb = atm ? multi(n * (Rs + .01), s) * .9 + sol * .06 : vec3(0); c += T * al * (nl * sol / PI + amb); }
    c += vec3(uSuelo.w); // luz minima de la noche
    float cov = uAtm.w; if (atm && uAtm.z < 1.5 && !su && r < RB + 5.) { float mu = max(dot(up, s), 0.); vec3 nb = transSol(up * (RB + 2.), s) * .15 * (.45 + .55 * mu) * (1. - .55 * cov * cov) + c * .5; c = mix(c, nb, cov * .85 * smoothstep(0., .12, dot(d, up))); } // las nubes con sol devuelven mucha luz: a la sombra no queda todo negro
#elif MODO == 1
    float a = uRug * uRug, wS = 0.; vec3 up = abs(d.z) < .9 ? vec3(0, 0, 1) : vec3(1, 0, 0), x = normalize(cross(up, d)), y = cross(d, x); const int N = 48; for (int i = 0; i < N; i++) { vec2 h = ham(i, N); float ph = 6.2831853 * h.x, ct = sqrt((1. - h.y) / (1. + (a * a - 1.) * h.y)), st = sqrt(1. - ct * ct); vec3 H = x * cos(ph) * st + y * sin(ph) * st + d * ct, L = reflect(-d, H); float nl = dot(d, L); if (nl <= 0.) continue; c += textureLod(tFte, L, uNivel).rgb * nl; wS += nl; } c /= max(wS, 1e-4);
#else
    vec3 up = abs(d.z) < .9 ? vec3(0, 0, 1) : vec3(1, 0, 0), x = normalize(cross(up, d)), y = cross(d, x); const int N = 96; for (int i = 0; i < N; i++) { vec2 h = ham(i, N); float ph = 6.2831853 * h.x, r = sqrt(h.y); vec3 L = x * cos(ph) * r + y * sin(ph) * r + d * sqrt(1. - h.y); c += textureLod(tFte, L, 3.).rgb; } c /= float(N);
#endif
    imageStore(oImg, px, vec4(min(c, vec3(6e4)), 1));
}
