// Reparte la esfera en celdas: los vertices de un icosaedro subdividido n veces. No hay costuras ni polos, y cada celda tiene su plano, su giro y su corrimiento: una foto de unos cientos de kilometros cubre el planeta entero sin que se note que se repite.
// Misma cuenta que mosaico() en src/sim/terrain.cpp. Con n = 36 las celdas miden entre 150 y 235 km en la Tierra.
#define ORO 1.61803399
struct Celdas { vec3 c[3]; vec3 w; uvec3 h[3]; }; // direccion de cada vertice, peso (suman 1) y numeros al azar propios
uvec3 pcg3(uvec3 v) { v = v * 1664525u + 1013904223u; v.x += v.y * v.z; v.y += v.z * v.x; v.z += v.x * v.y; v ^= v >> 16u; v.x += v.y * v.z; v.y += v.z * v.x; v.z += v.x * v.y; return v; }
Celdas mosaico(vec3 d, float n) {
    vec3 s = vec3(d.x < 0. ? -1. : 1., d.y < 0. ? -1. : 1., d.z < 0. ? -1. : 1.), q = abs(d); float m = dot(q, vec3(.57735027)), b = dot(q, vec3(.35682209, 0., .93417236)), e = dot(q, vec3(.93417236, .35682209, 0.)), f = dot(q, vec3(0., .93417236, .35682209)); mat3 U, V; // vertices de la cara = U + ORO * V, con U y V enteros: el numero de cada celda sale exacto desde cualquiera de sus caras
    if (m >= max(b, max(e, f))) { U = mat3(0, 1, 0, 0, 0, 1, 1, 0, 0); V = mat3(0, 0, 1, 1, 0, 0, 0, 1, 0); } else if (b >= max(e, f)) { U = mat3(0, 1, 0, 0, -1, 0, 0, 0, 1); V = mat3(0, 0, 1, 0, 0, 1, 1, 0, 0); } else if (e >= f) { U = mat3(0, 0, 1, 0, 0, -1, 1, 0, 0); V = mat3(1, 0, 0, 1, 0, 0, 0, 1, 0); } else { U = mat3(1, 0, 0, -1, 0, 0, 0, 1, 0); V = mat3(0, 1, 0, 0, 1, 0, 0, 0, 1); }
    mat3 A = U + ORO * V; vec3 l = vec3(dot(q, cross(A[1], A[2])), dot(q, cross(A[2], A[0])), dot(q, cross(A[0], A[1]))); l *= n / (l.x + l.y + l.z); vec3 i = floor(l), r = l - i; bool u = r.x + r.y + r.z < 1.5; Celdas k; k.w = clamp(u ? r : 1. - r, 0., 1.);
    for (int j = 0; j < 3; j++) { vec3 o = vec3(j == 0 ? 1. : 0., j == 1 ? 1. : 0., j == 2 ? 1. : 0.), g = i + (u ? o : 1. - o), P = U * g * s, Q = V * g * s; k.c[j] = normalize(P + ORO * Q); k.h[j] = pcg3(uvec3(ivec3(P) + 512 * ivec3(Q) + 400000)); } return k;
}
vec3 azarC(uvec3 h) { return vec3(h >> 8u) / 16777216.; }
// Posicion en la foto de la celda c: su eje x apunta a an radianes del este; esc: fotos por radio del planeta.
vec2 uvCelda(vec3 g, vec3 c, float an, vec2 de, float esc) { vec3 e = normalize(abs(c.z) < .985 ? vec3(-c.y, c.x, 0.) : vec3(0., -c.z, c.y)), n = cross(c, e); vec2 p = vec2(dot(g, e), dot(g, n)) * esc; float ca = cos(an), sa = sin(an); return vec2(ca * p.x + sa * p.y, sa * p.x - ca * p.y) + de; }
