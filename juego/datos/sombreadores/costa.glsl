// La costa entre punto y punto del mapa del agua: recortada donde el terreno es aspero, lisa donde es llano y arenoso. Misma cuenta que Terrain::waterBase (src/sim/terrain.cpp): lo que se ve es donde se pisa.
uint azar3(ivec3 p, uint s) { uint h = s * 0x9E3779B1u ^ uint(p.x) * 0x85EBCA77u ^ uint(p.y) * 0xC2B2AE3Du ^ uint(p.z) * 0x27D4EB2Fu; h ^= h >> 15; h *= 0x2C1B3C6Du; h ^= h >> 12; h *= 0x297A2D39u; h ^= h >> 15; return h; } // = hash3 de core.h
const vec3 G3[16] = vec3[16](vec3(1, 1, 0), vec3(-1, 1, 0), vec3(1, -1, 0), vec3(-1, -1, 0), vec3(1, 0, 1), vec3(-1, 0, 1), vec3(1, 0, -1), vec3(-1, 0, -1), vec3(0, 1, 1), vec3(0, -1, 1), vec3(0, 1, -1), vec3(0, -1, -1), vec3(1, 1, 0), vec3(-1, 1, 0), vec3(0, -1, 1), vec3(0, -1, -1));
float ruidoG(vec3 p, uint s) { // = noise3 de core.cpp
    vec3 f = floor(p), r = p - f, u = r * r * r * (r * (r * 6. - 15.) + 10.); ivec3 i = ivec3(f); vec4 a, b; for (int k = 0; k < 4; k++) { ivec3 o = ivec3(k & 1, k >> 1, 0); a[k] = dot(G3[azar3(i + o, s) >> 28], r - vec3(o)); o.z = 1; b[k] = dot(G3[azar3(i + o, s) >> 28], r - vec3(o)); }
    vec4 m = mix(a, b, u.z); return mix(mix(m.x, m.y, u.x), mix(m.z, m.w, u.x), u.y);
}
// w: agua del mapa (0..1); rel: aspereza del lugar (m); fp: lado del pixel (km)
float costa(float w, vec3 d, float rel, float fp) {
    if (w < .04 || w > .96) return w; float n = 0., a = 1., wl = 2.6; for (int o = 0; o < 4; o++) { float k = 1. - smoothstep(wl * .25, wl * .6, fp); if (k <= 0.) break; n += a * k * ruidoG(d * uUp.w / wl, 1500u + uint(o)); wl *= .5; a *= .55; } return clamp(w + n * 4. * w * (1. - w) * (.06 + .22 * smoothstep(8., 160., rel)), 0., 1.);
}
