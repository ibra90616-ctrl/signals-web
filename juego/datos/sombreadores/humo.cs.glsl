// Humo de volumen, en la placa. MODO 0: junta en cada celda las bochas que la tocan (un grupo por bloque de 8x8x8). MODO 1: cuanta luz del sol, del cielo, de las llamas y de los focos llega a cada celda, a mitad de resolucion.
#include "comun.glsl"
#if MODO == 0
layout(local_size_x = 8, local_size_y = 8, local_size_z = 8) in;
struct Bo { vec4 p, c, v, e; }; // centro y radio (celdas); color y espesor por metro en el centro; velocidad y radio de la bocanada (m); brillo propio y espesor de la bocanada entera
layout(std430, binding = 4) readonly buffer Bos { Bo bo[]; }; layout(std430, binding = 5) readonly buffer Ini { uint ini[]; }; layout(std430, binding = 6) readonly buffer Idx { uint idx[]; }; layout(std430, binding = 7) readonly buffer Lis { uint lis[]; };
layout(binding = 0, rgba16f) writeonly uniform image3D oA; layout(binding = 1, rgba16f) writeonly uniform image3D oV; layout(binding = 2, rgba16f) writeonly uniform image3D oG; layout(binding = 3, rg16f) writeonly uniform image3D oD; uniform vec3 uNB; uniform float uH;
void main() {
    uint b = lis[gl_WorkGroupID.x]; ivec3 nb = ivec3(uNB + .5); int ib = int(b); ivec3 c = ivec3(ib % nb.x, (ib / nb.x) % nb.y, ib / (nb.x * nb.y)) * 8 + ivec3(gl_LocalInvocationID); vec3 x = vec3(c) + .5; vec4 A = vec4(0), V = vec4(0), G = vec4(0); vec2 D = vec2(0); uint fin = ini[b + 1u];
    for (uint i = ini[b]; i < fin; i++) { uint k = idx[i]; vec4 p = bo[k].p; vec3 d = x - p.xyz; float u = dot(d, d) / (p.w * p.w); if (u >= 1.) continue; vec4 q = bo[k].c, e = bo[k].e; float w = (1. - u) * (1. - u) * q.w, tup = smoothstep(.1, .9, e.w); A += vec4(q.rgb, 1.) * w; V += bo[k].v * w; G += e * w; D = vec2(max(D.x, (1. - sqrt(u)) * p.w * tup), D.y + w * (1. - tup)); }
    imageStore(oA, c, A); imageStore(oV, c, V); imageStore(oG, c, G); imageStore(oD, c, vec4(D.x * uH, D.y, 0., 0.));
}
#else
#define HUMO_FORMA
#include "humo.glsl"
layout(local_size_x = 4, local_size_y = 4, local_size_z = 4) in;
struct LuzG { vec4 p, c, d; }; layout(std430, binding = 3) readonly buffer Luces { LuzG luces[]; }; layout(std430, binding = 5) readonly buffer Ini { uint ini[]; };
layout(binding = 16) uniform sampler2DArrayShadow tSombra; layout(binding = 0, rgba16f) writeonly uniform image3D oL; layout(binding = 1, rgba16f) writeonly uniform image3D oP; layout(binding = 2, rgba16f) writeonly uniform image3D oR; uniform vec3 uS; uniform int uNL;
vec3 N; float sg(vec3 c) { vec3 q = c / N; vec2 D = textureLod(tHD, q, 0.).rg; if (D.x + D.y < 1e-7) return 0.; float ro = textureLod(tHA, q, 0.).a; if (ro < 1e-7) return 0.; return humoForma(D, max(textureLod(tHV, q, 0.).a / ro, uHumo[3].x), textureLod(tHG, q, 0.).a / ro, .56); }
float suma(vec3 c, vec3 d, float t, float dt, float k, int n) { float s = 0.; for (int i = 0; i < n; i++) { vec3 q = c + d * (t + dt * .5); if (any(lessThan(q, vec3(0))) || any(greaterThan(q, N))) break; s += sg(q) * dt; t += dt; dt *= k; } return s * uHumo[3].x; }
float llegaH(LuzG L, vec3 p, float h, out vec3 l) { // como llega() de pbr.glsl, sin el pico al lado de la luz
    l = L.p.xyz - p; float d2 = dot(l, l), R2 = L.p.w * L.p.w; if (d2 > R2) return 0.; l /= sqrt(max(d2, 1e-8)); float w = 1. - d2 * d2 / (R2 * R2), t = L.c.w; w *= w;
    if (t > 1.5) { float c = dot(l, L.d.xyz), g = t - 2.; w /= d2 + .03 * g * g + 4. * h * h; return L.d.w > 0. && c > 0. ? w * mix(.015, 1., smoothstep(.75, 1.6, sqrt(max(1. - c * c, 0.)) / (max(c, 1e-3) * L.d.w))) : w; }
    w /= d2 + 4. * h * h; return t > .5 ? w * smoothstep(L.d.w, mix(L.d.w, 1., uAmb.y > .5 ? .35 : .85), dot(-l, L.d.xyz)) : w;
}
void main() {
    N = vec3(textureSize(tHA, 0)); ivec3 g = ivec3(gl_GlobalInvocationID), nb = ivec3(N) / 8, b = ivec3(gl_WorkGroupID); vec3 x = (vec3(g) + .5) * 2.; float h = uHumo[3].x; vec4 L = vec4(0, 1, 1, 0); L.r = suma(x, uS, .6, 1.4, 1.22, 17);
    bool cerca = false; for (int k = 0; k < 27 && !cerca; k++) { ivec3 q = b + ivec3(k % 3, (k / 3) % 3, k / 9) - 1; if (any(lessThan(q, ivec3(0))) || any(greaterThanEqual(q, nb))) continue; int i = (q.z * nb.y + q.y) * nb.x + q.x; cerca = ini[i + 1] > ini[i]; }
    vec3 P = ((x.x - uHumo[0].w) * uHumo[0].xyz + (x.y - uHumo[1].w) * uHumo[1].xyz + (x.z - uHumo[2].w) * uHumo[2].xyz) * h * h, loc = vec3(0); vec4 dir = vec4(0);
    const vec3 K[5] = vec3[5](vec3(0, 0, 1), vec3(.80, 0, .60), vec3(-.80, 0, .60), vec3(0, .80, .60), vec3(0, -.80, .60)); float v = 0.; for (int i = 0; i < 5; i++) { float od = suma(x, K[i], .8, i == 0 ? 2. : 2.6, 1.75, i == 0 ? 6 : 5); v += (.72 * exp(-od * .30) + .28 * exp(-od * .035)) * (i == 0 ? .30 : .175); } L.b = v;
    if (uLuces.y > .5) for (int k = 0; k < 4; k++) { if (uSombK[k].y <= 0.) continue; vec4 q = uSomb[k] * vec4(P, 1.); vec3 u = q.xyz; u.xy = u.xy * .5 + .5; if (any(lessThan(u.xy, vec2(.01))) || any(greaterThan(u.xy, vec2(.99))) || u.z < 0. || u.z > 1.) continue; float e = max(h / uSombK[k].y * .5, 0.); L.g = 0.; for (int i = 0; i < 4; i++) L.g += texture(tSombra, vec4(u.xy + (vec2(i & 1, i >> 1) - .5) * e, float(k), u.z + .0004)) * .25; break; }
    if (cerca) for (int i = 0; i < uNL; i++) { LuzG Z = luces[i]; vec3 l; float at = llegaH(Z, P, h, l); if (at * luma(Z.c.rgb) * uT.w < 2e-4) continue; float d = length(Z.p.xyz - P) / h; vec3 u = humoGira(l) * h; float od = suma(x, u, .5, max(d / 14., .8), 1.35, 6); vec3 ap = Z.c.rgb * at * (.11 * exp(-od * .45) + .045 * exp(-od * .07)); loc += ap; dir += vec4(u, 1.) * luma(ap); }
    imageStore(oL, g, L); imageStore(oP, g, vec4(loc, 0.)); imageStore(oR, g, dir);
}
#endif
