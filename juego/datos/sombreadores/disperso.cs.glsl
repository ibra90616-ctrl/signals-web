// Descarte y nivel de detalle del esparcido: cada grupo de trabajo mira una pagina de 64 instancias y reparte las visibles en listas por malla y nivel.
#include "disperso.glsl"
#define SPB 248u // especies x 4
layout(local_size_x = 64) in;
layout(std430, binding = 1) readonly buffer Lista { uvec2 lis[]; };  // pagina, cantidad
struct Cmd { uint n, inst, ini; int bv; uint bi; };
layout(std430, binding = 3) buffer Cmds { Cmd cmd[]; };
layout(std430, binding = 4) writeonly buffer Vis { uint vis[]; };
uniform float uImp[64]; // por especie: tamano en pixeles por debajo del cual se dibuja la tarjeta (0: nunca)
uniform vec4 uPl[6]; uniform int uNP; uniform vec4 uQui[24]; uniform int uNQui; uniform vec2 uPx;             // pixeles por radian (camara) o metros por texel (sombra)
void main() {
    uvec2 L = lis[gl_WorkGroupID.x]; uint i = gl_LocalInvocationIndex; if (i >= L.y) return; uint k = L.x * 64u + i; Dis D = dis[k]; vec4 O = pag[L.x]; uint sp = D.d & 63u; vec4 E = uEsp[sp]; vec3 P = O.xyz + D.p.xyz; float d = length(P), s = abs(D.p.w) * encoge(d, O.w, unpackUnorm2x16(D.e).x, E); if (s <= .01) return; for (int j = 0; j < uNQui; j++) if (distance(uQui[j].xyz, P) < uQui[j].w) return; /* los que alguien volteo */
    float al = poda(D) * .5, r = E.x * s + al; P += gira(cuat(D.q), vec3(0, 0, E.y * s + al)); for (int j = 0; j < uNP; j++) if (dot(uPl[j].xyz, P) + uPl[j].w < -r) return;
    float px = uPx.y > 0. ? 2. * r / uPx.y : 2. * r * uPx.x / max(length(P) - r * .5, .05); if (px < (uPx.y > 0. ? 4. : 1.6)) return; vec3 t = E.z > 1.5 && E.z < 2.5 ? vec3(460, 200, 76) : vec3(320, 120, 42); if (uPx.y > 0.) t *= vec3(1e9, 2.2, 1.6); // en las sombras nunca hace falta el nivel fino
    if (px < uImp[sp] * (uPx.y > 0. ? 1.7 : 1.)) { uint n = atomicAdd(cmd[SPB].inst, 1u); vis[cmd[SPB].bi + n] = k; return; }
    uint l = px > t.x ? 0u : px > t.y ? 1u : px > t.z ? 2u : 3u, c = sp * 4u + l; uint n = atomicAdd(cmd[c].inst, 1u); vis[cmd[c].bi + n] = k;
}
