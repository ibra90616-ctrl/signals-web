// Plantas y piedras sueltas (gfx/scatter). Cada instancia ocupa 32 bytes y su posicion es respecto del origen de su pagina de 64.
struct Dis { vec4 p; uvec2 q; uint d, e; };                         // posicion + escala (negativa: arbol de la vereda); cuaternion (snorm16); especie (6 bits) y cuanto bosque hay (2 bits) | tinte RGB (raiz del albedo); orden de poda, semilla (unorm16)
layout(std430, binding = 0) readonly buffer Diss { Dis dis[]; };
layout(std430, binding = 2) readonly buffer Pags { vec4 pag[]; };    // origen relativo a la camara, alcance (m)
uniform vec4 uEsp[64];                                              // por especie: radio, altura del centro, clase (0 pasto, 1 mata, 2 arbol, 3 piedra), distancia donde empieza la poda
vec4 cuat(uvec2 q) { return vec4(unpackSnorm2x16(q.x), unpackSnorm2x16(q.y)); }
// A los arboles de la vereda se les podan las ramas bajas: la copa (que en la malla empieza a unos 2,2 m) sube hasta pasar por encima de la gente y de los autos. Metros que sube
float poda(Dis D) { return D.p.w < 0. ? max(2.9 + 2.2 * D.p.w, 0.) : 0.; }
vec3 gira(vec4 q, vec3 v) { return v + 2. * cross(q.xyz, cross(q.xyz, v) + q.w * v); }
// Cuanto se achica segun la distancia; 0 = no se dibuja. La poda saca primero las de orden alto y las que quedan crecen un poco.
float encoge(float d, float V, float ord, vec4 E) { float w = 1. - smoothstep(V * (E.z < .5 ? .45 : .86), V, d); if (E.z < 2.5) { float f = clamp(E.w / max(d, .1), .28, 1.); w *= clamp((f * 1.07 - ord) / .07, 0., 1.); if (E.z < .5) w *= 1. + .6 * (1. - f); else if (E.z > 1.5) w *= mix(1., inversesqrt(f), .85); } return w; } // los arboles que quedan tapan casi lo mismo que tapaban todos
