// Cables entre postes: una cinta de 16 tramos que siempre mira a la camara, con la caida de su propio peso. De lejos nunca es mas fina que un pixel: tapa solo una parte de el.
#include "comun.glsl"
struct Cab { vec4 a, b; }; layout(std430, binding = 0) readonly buffer Cabs { Cab ca[]; }; // a: punta (desde la camara) y cuanto cuelga en el medio; b: la otra y el grosor (m)
uniform float uPx; // metros por pixel a un metro
out vec3 vPos, vN; out vec4 vCl, vPr; flat out float vTapa;
void main() {
    Cab C = ca[gl_InstanceID]; int s = gl_VertexID / 6, k = gl_VertexID % 6; float t = (float(s) + (k == 1 || k == 2 || k == 4 ? 1. : 0.)) / 16., l = k == 2 || k == 4 || k == 5 ? 1. : -1.; vec3 d = C.b.xyz - C.a.xyz, P = C.a.xyz + d * t - uUp.xyz * (C.a.w * 4. * t * (1. - t)), g = normalize(d - uUp.xyz * (C.a.w * 4. * (1. - 2. * t)));
    float r = max(length(P), .05), w = C.b.w * .5, m = max(w, .55 * uPx * r); vec3 v = P / r, x = normalize(cross(g, v)); P += x * (l * m); vTapa = min(1., w / m); vPos = P; vN = normalize(x * l * .8 - v * .6); vCl = uVPn * vec4(P, 1); vPr = uPVP * vec4(P, 1); gl_Position = uVP * vec4(P, 1);
}
