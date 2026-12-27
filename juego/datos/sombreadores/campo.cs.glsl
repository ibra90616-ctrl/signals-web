// variantes: PASO 0 | PASO 1 | PASO 2
// Campo de luz de la ciudad: una caja de aire alrededor de la camara partida en celdas. En cada una se guarda de donde viene la luz que no es Sol directo: el pedazo de cielo que se ve entre los edificios, lo que rebota de las paredes y del suelo al sol, y de noche los faroles, las vidrieras y las pantallas. Lo usa luz.fs.glsl (con campo.glsl).
#include "comun.glsl"
layout(local_size_x = 8, local_size_y = 8) in;
uniform vec4 uNv; // media medida del cuadrado (m), lado de una celda (m), escala de las capas de altura (m), alcance vertical del mapa (m)
#if PASO == 0
// Junta lo que se dibujo desde arriba: techo de lo macizo, piso de lo que esta en el aire (puentes, aleros), copa de los arboles y donde empieza
layout(binding = 0) uniform sampler2D tSue; layout(binding = 1) uniform sampler2D tMac; layout(binding = 2) uniform sampler2D tBaj; layout(binding = 3) uniform sampler2D tCop; layout(binding = 4) uniform sampler2D tCob;
layout(rgba32f, binding = 0) writeonly uniform image2D oMapa; layout(r32f, binding = 1) writeonly uniform image2D oPiso; uniform float uPisoC;
float m(float d) { return (d - .5) * 2. * uNv.w; }
void main() {
    ivec2 p = ivec2(gl_GlobalInvocationID.xy); float s = texelFetch(tSue, p, 0).r, a = texelFetch(tMac, p, 0).r, b = texelFetch(tBaj, p, 0).r, c = texelFetch(tCop, p, 0).r, e = texelFetch(tCob, p, 0).r; float T = s > 0. ? m(s) : uPisoC, A = a > 0. ? max(m(a), T) : T, B = T - 60.; if (b < 1. && m(b) > T + 2.1) B = m(b);
    float C = c > 0. ? m(c) : T, D = e < 1. ? m(e) : T; if (C - max(D, T) < .8 || C < T + 1.6) C = D = T; imageStore(oMapa, p, vec4(A, B, C, max(D, T))); imageStore(oPiso, p, vec4(T));
}
#elif PASO == 1
#include "atm.glsl"
#include "nube.glsl"
layout(binding = 0) uniform sampler2D tMapa; layout(binding = 1) uniform sampler2D tPisoN; layout(binding = 17) uniform samplerCube tAmb; layout(binding = 18) uniform samplerCube tIrr;
layout(rgba16f, binding = 0) writeonly uniform image3D oC;
struct LuzC { vec4 p, n, c; }; layout(std430, binding = 0) readonly buffer LucesC { LuzC lc[]; }; // posicion en la caja y alcance; hacia donde y m2 (0: farol o punto); intensidad en kcd
uniform int uNL, uNR, uZ0; uniform vec4 uDir[48]; uniform vec3 uEE, uEN, uEU, uCC; // rayos (direccion y peso); ejes de la caja en el marco del planeta; centro desde la camara
uniform vec3 uSue, uPar, uTec, uVen; uniform float uAmbE; // color medio del suelo, las paredes y los techos; ventanas prendidas; unidad de la sonda
shared uint gN; shared uint gL[160];
vec4 mapa(vec2 p, float lod) { return textureLod(tMapa, p / (2. * uNv.x) + .5, lod); }
vec3 cielo(vec3 d) { return textureLod(tAmb, uEE * d.x + uEN * d.y + uEU * d.z, 4.).rgb * uAmbE; }
// Cuanta luz del Sol llega a p: 0 si un edificio la tapa, a medias si pasa por una copa
float alSol(vec3 p, vec3 s, float c) {
    float T = 1., t = c * .5, kt = float(textureSize(tMapa, 0).x) / (2. * uNv.x); for (int i = 0; i < 9; i++) { float dt = max(c * .8, t * .55); vec3 q = p + s * (t + dt * .5); if (abs(q.x) > uNv.x || abs(q.y) > uNv.x) break; vec4 m = mapa(q.xy, max(log2(dt * kt * .45), 0.)); if (q.z < m.r && q.z > m.g) return 0.; if (q.z < m.b && q.z > m.a) T *= exp(-.22 * dt); t += dt; } return T;
}
void main() {
    float c = uNv.y, a = uNv.z, kt = float(textureSize(tMapa, 0).x) / (2. * uNv.x); ivec3 v = ivec3(gl_GlobalInvocationID) + ivec3(0, 0, uZ0); vec2 xy = (vec2(v.xy) + .5) * c - uNv.x; float h = a * (exp2(float(v.z) / 3.) - 1.) + .35;
    // Las luces que llegan a este grupo de celdas
    if (gl_LocalInvocationIndex == 0u) gN = 0u; memoryBarrierShared(); barrier(); vec2 gc = (vec2(gl_WorkGroupID.xy) * 8. + 4.) * c - uNv.x; for (uint i = gl_LocalInvocationIndex; i < uint(uNL); i += 64u) { vec2 d = max(abs(lc[i].p.xy - gc) - 4. * c, 0.); if (dot(d, d) < lc[i].p.w * lc[i].p.w) { uint k = atomicAdd(gN, 1u); if (k < 160u) gL[k] = i; } } memoryBarrierShared(); barrier();
    vec4 m0 = texelFetch(tMapa, ivec2((xy / (2. * uNv.x) + .5) * vec2(textureSize(tMapa, 0))), 0); float g = textureLod(tPisoN, xy / (2. * uNv.x) + .5, 0.).r; vec3 p = vec3(xy, g + h);
    if (p.z < m0.r && p.z > m0.g) { for (int k = 0; k < 4; k++) imageStore(oC, v + ivec3(0, 0, 16 * k), vec4(-1)); return; } // adentro de algo
    vec3 s = vec3(dot(uSol.xyz, uEE), dot(uSol.xyz, uEN), dot(uSol.xyz, uEU)), ck = uCam.xyz + (uCC + uEE * p.x + uEN * p.y + uEU * p.z) * .001, E = uSolE.rgb / uT.w * solEn(ck, uSol.xyz); if (luma(E) > 0. && uAtm.w >= 0.) E *= sombraNube(ck, uSol.xyz, max(c * .004, .05)); bool sol = luma(E) > 1e-7 && s.z > -.05;
    vec3 ci = plomo(texture(tIrr, uEU).rgb) * uAmbE, L0 = vec3(0), Lx = vec3(0), Ly = vec3(0), Lz = vec3(0); vec4 V = vec4(0);
    for (int i = 0; i < uNR; i++) {
        vec3 d = uDir[i].xyz, L = vec3(0); float w = uDir[i].w, T = 1., t = c * .35, za = p.z; bool toco = false;
        for (int k = 0; k < 16; k++) {
            float dt = max(c * .7, t * .42); vec3 q = p + d * (t + dt * .5); if (abs(q.x) > uNv.x || abs(q.y) > uNv.x || d.z > 0. && q.z > g + 420.) break; vec4 m = mapa(q.xy, max(log2(dt * kt * .5), 0.));
            if (q.z < m.r && q.z > m.g) { // pared, techo o suelo: su color por la luz que le llega
                float pi = textureLod(tPisoN, q.xy / (2. * uNv.x) + .5, 1.).r; bool techo = za > m.r - .2 || d.z < -.75, sue = m.r - pi < 1.2; vec3 n = vec3(0, 0, 1); if (!techo && !sue) { float e = max(dt, 1.5 / kt), le = max(log2(e * kt), 0.); vec2 gr = vec2(mapa(q.xy + vec2(e, 0), le).r - mapa(q.xy - vec2(e, 0), le).r, mapa(q.xy + vec2(0, e), le).r - mapa(q.xy - vec2(0, e), le).r); n = normalize(vec3(-gr - d.xy * .3 * max(length(gr), 1.), 0.)); }
                vec3 al = sue ? uSue : techo ? uTec : uPar, I = ci * (sue || techo ? .75 : .38); if (sol) { float nl = dot(n, s); if (nl > 0.) { vec3 o = p + d * max(t - c * .3, 0.) + n * c * .6; if (techo || sue) o.z = max(o.z, m.r + .3); I += E * (nl * alSol(o, s, c)) / PI; } } L += T * (al * I + (sue || techo ? vec3(0) : uVen)); toco = true; break; }
            if (q.z < m.b && q.z > m.a) { float x = exp(-.22 * dt); L += T * (1. - x) * vec3(.055, .085, .025) * (ci + E * .14); T *= x; } // copas
            za = q.z; t += dt; }
        if (!toco) { L += T * cielo(d); if (d.z > 0.) V += w * T * vec4(1., 3. * d); } L *= w; L0 += L; Lx += L * (3. * d.x); Ly += L * (3. * d.y); Lz += L * (3. * d.z); }
    for (uint j = 0u; j < min(gN, 160u); j++) { // luces de la ciudad
        LuzC q = lc[gL[j]]; vec3 l = q.p.xyz - p; float d2 = dot(l, l), R2 = q.p.w * q.p.w; if (d2 > R2) continue; float d = sqrt(d2); l /= max(d, 1e-3); float ce = -dot(q.n.xyz, l), k = q.n.w > 0. ? max(ce, 0.) : dot(q.n.xyz, q.n.xyz) > .5 ? mix(.06, 1., smoothstep(-.05, .75, ce)) : 1., w = 1. - d2 * d2 / (R2 * R2); k *= w * w / (d2 + q.n.w * .32 + c * c * .20 + .3); if (k <= 0.) continue; vec3 I = q.c.rgb * k;
        if (luma(I) > 3e-4) { float fin = d - max(1.4 / kt, .5); for (int i = 1; i <= 6; i++) { float t = fin * float(i) / 6.5; if (t < c * .4) continue; vec3 e = p + l * t; vec4 m = mapa(e.xy, max(log2(fin * kt * .06), 0.)); if (e.z < m.r - .2 && e.z > m.g) { I *= .04; break; } if (e.z < m.b && e.z > m.a) I *= exp(-.16 * fin / 6.5); } }
        I *= .0795775; L0 += I; Lx += I * (3. * l.x); Ly += I * (3. * l.y); Lz += I * (3. * l.z); }
    imageStore(oC, v, vec4(L0.r, Lx.r, Ly.r, Lz.r)); imageStore(oC, v + ivec3(0, 0, 16), vec4(L0.g, Lx.g, Ly.g, Lz.g)); imageStore(oC, v + ivec3(0, 0, 32), vec4(L0.b, Lx.b, Ly.b, Lz.b)); imageStore(oC, v + ivec3(0, 0, 48), V);
}
#else
// Rellena las celdas que cayeron adentro de un edificio con lo de sus vecinas, para que al mezclar cerca de una pared no se cuele la oscuridad de adentro
layout(binding = 0) uniform sampler3D tCrudo; layout(rgba16f, binding = 0) writeonly uniform image3D oC; uniform int uNivelC;
vec4 q(ivec3 p, int m) { return texelFetch(tCrudo, p + ivec3(0, 0, 16 * m), 0); }
void main() {
    ivec3 p = ivec3(gl_GlobalInvocationID); int N = textureSize(tCrudo, 0).x; bool ok = q(p, 0).x >= 0.; ivec3 v[24]; int n = 0; if (!ok) { for (int r = 1; r <= 2 && n == 0; r++) for (int y = -r; y <= r; y++) for (int x = -r; x <= r; x++) { if (max(abs(x), abs(y)) != r) continue; ivec3 u = p + ivec3(x, y, 0); if (min(u.x, u.y) < 0 || max(u.x, u.y) >= N) continue; if (q(u, 0).x >= 0.) v[n++] = u; } for (int z = p.z + 1; z < 16 && n == 0; z++) { ivec3 u = ivec3(p.xy, z); if (q(u, 0).x >= 0.) v[n++] = u; } }
    for (int m = 0; m < 4; m++) { vec4 c = vec4(0); if (ok) c = q(p, m); else if (n > 0) { for (int i = 0; i < n; i++) c += q(v[i], m); c /= float(n); } imageStore(oC, p + ivec3(0, 0, uNivelC * 64 + 16 * m), c); }
}
#endif
