// Cubo del clima a partir del mapa real de nubes: r = nubes, g = lo mismo alisado a unos 150 km, ba = hacia donde corren las bandas (angulo doble, por su coherencia).
#include "comun.glsl"
layout(local_size_x = 8, local_size_y = 8) in;
layout(rgba8, binding = 0) writeonly uniform imageCube oImg; layout(binding = 8) uniform sampler2D tMapa; uniform int uCara;
vec3 dirCubo(ivec3 p, vec2 s) { vec2 u = (vec2(p.xy) + .5) / s * 2. - 1.; vec3 d = p.z == 0 ? vec3(1, -u.y, -u.x) : p.z == 1 ? vec3(-1, -u.y, u.x) : p.z == 2 ? vec3(u.x, 1, u.y) : p.z == 3 ? vec3(u.x, -1, -u.y) : p.z == 4 ? vec3(u.x, -u.y, 1) : vec3(-u.x, -u.y, -1); return normalize(d); }
vec2 uvDe(vec3 d) { return vec2(atan(d.y, d.x) / (2. * PI) + .5, .5 - asin(clamp(d.z, -1., 1.)) / PI); }
void main() {
    ivec3 px = ivec3(gl_GlobalInvocationID.xy, uCara); vec2 sz = vec2(imageSize(oImg)); if (any(greaterThanEqual(vec2(px.xy), sz))) return; vec3 d = dirCubo(px, sz); vec2 u = uvDe(d); float cl = max(sqrt(1. - d.z * d.z), .05);
    float M = textureLod(tMapa, u, 0.).r, S = textureLod(tMapa, u, 4.).r; const float e = .0034; vec3 J = vec3(0);   // e: unos 70 km en v
    for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) { vec2 q = u + vec2(float(x) / cl * .5, y) * e * 1.6; vec2 g = vec2(textureLod(tMapa, q + vec2(e * .5 / cl, 0), 3.).r - textureLod(tMapa, q - vec2(e * .5 / cl, 0), 3.).r, textureLod(tMapa, q - vec2(0, e), 3.).r - textureLod(tMapa, q + vec2(0, e), 3.).r); J += vec3(g.x * g.x, g.y * g.y, g.x * g.y); }
    vec2 b = -vec2(J.x - J.y, 2. * J.z); float n = length(b); b *= min(1., n * 400.) / max(J.x + J.y, 1e-6);   // direccion perpendicular a la pendiente: a lo largo de la banda
    imageStore(oImg, px, vec4(M, S, clamp(b * .5 + .5, 0., 1.)));
}
