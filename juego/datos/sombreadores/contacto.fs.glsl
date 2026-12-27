#include "comun.glsl"
#include "contacto.glsl"
layout(binding = 9) uniform sampler2D g1; layout(binding = 12) uniform sampler2D gz; flat in int vI; out float o;
float lado(vec3 a, vec3 b, vec3 n) { vec3 c = cross(a, b); float s = length(c); return s < 1e-6 ? 0. : dot(n, c) / s * atan(s, dot(a, b)); }
float tapa(vec3 p, vec3 n, vec3 h) { // las caras que se ven desde p (de una a tres), cada una por su contorno
    float f = 0.; for (int a = 0; a < 3; a++) {
        float s = p[a] > h[a] ? 1. : p[a] < -h[a] ? -1. : 0.; if (s == 0.) continue; int u = (a + 1) % 3, v = (a + 2) % 3; vec3 c[4]; for (int k = 0; k < 4; k++) { vec3 q; q[a] = s * h[a] - p[a]; q[u] = (k == 1 || k == 2 ? h[u] : -h[u]) - p[u]; q[v] = (k >= 2 ? h[v] : -h[v]) - p[v]; c[k] = normalize(q); }
        f -= s * (lado(c[0], c[1], n) + lado(c[1], c[2], n) + lado(c[2], c[3], n) + lado(c[3], c[0], n)); } return clamp(f / 6.2831853, 0., 1.); }
void main() {
    ivec2 t = ivec2(gl_FragCoord.xy); float z = texelFetch(gz, t, 0).r; if (z <= 0.) discard; Con C = co[vI]; vec3 P = posDe(gl_FragCoord.xy * uRes.zw, z) - C.p.xyz, p = vec3(dot(P, C.x.xyz), dot(P, C.y.xyz), dot(P, C.z.xyz)), h = vec3(C.x.w, C.y.w, C.z.w), e = abs(p) - h; float d = length(max(e, 0.));
    if (d >= C.d.x || max(e.x, max(e.y, e.z)) < 0.) discard; vec3 N = octD(texelFetch(g1, t, 0).rg); o = 1. - C.p.w * (1. - smoothstep(C.d.x * .4, C.d.x, d)) * (1. - smoothstep(C.d.y * .6, C.d.y, p.z + h.z)) * tapa(p, vec3(dot(N, C.x.xyz), dot(N, C.y.xyz), dot(N, C.z.xyz)), h);
}
