// Cintas que dejan las gomas: cada tramo son cuatro puntas.
#include "comun.glsl"
struct Q { vec4 a, b, c, d; }; layout(std430, binding = 0) readonly buffer Qs { Q q[]; };
uniform vec3 uO; uniform int uSig, uTot;
out vec4 vH; out vec3 vP; flat out int vTi; // vH: de borde a borde (0..1), metros a lo largo, fuerza
void main() {
    int i = gl_VertexID / 6, k = gl_VertexID % 6; ivec2 e = ivec2[](ivec2(0, 0), ivec2(1, 0), ivec2(1, 1), ivec2(0, 0), ivec2(1, 1), ivec2(0, 1))[k]; Q h = q[i]; vec4 A = e.y == 0 ? (e.x == 0 ? h.a : h.b) : (e.x == 0 ? h.c : h.d);
    float ed = float((uSig - i + uTot) % uTot) / float(uTot), le = fract(h.d.w) * 4.; vH = vec4(e.x, h.b.w + (e.y == 1 ? le : 0.), (e.y == 0 ? h.a.w : h.c.w) * (1. - smoothstep(.86, .99, ed)), 0.); vTi = int(h.d.w);
    vec3 P = A.xyz + uO; float D = length(P); vP = P; gl_Position = uVP * vec4(P, 1); gl_ClipDistance[0] = dot(uFilo, vec4(P, 1)); gl_Position.z *= 1. + (.035 + .0035 * D) / max(D, .3); // apenas por encima del piso
}
