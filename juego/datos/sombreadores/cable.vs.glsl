// Cables entre postes: una cinta de 16 tramos que siempre mira a la camara, con la caida de su propio peso. La cinta lleva medio pixel de mas a cada lado y el sombreador calcula que parte del pixel tapa el cable.
#include "comun.glsl"
#include "atm.glsl"
layout(binding = 18) uniform samplerCube tIrr;
struct Cab { vec4 a, b; }; layout(std430, binding = 0) readonly buffer Cabs { Cab ca[]; }; // a: punta (desde la camara) y cuanto cuelga en el medio; b: la otra y el grosor (m)
uniform float uPx; // metros por pixel a un metro
out vec3 vL; noperspective out float vX; flat out vec2 vW;
void main() {
    Cab C = ca[gl_InstanceID]; int s = gl_VertexID / 6, k = gl_VertexID % 6; float t = (float(s) + (k == 1 || k == 2 || k == 4 ? 1. : 0.)) / 16., l = k == 2 || k == 4 || k == 5 ? 1. : -1.; vec3 d = C.b.xyz - C.a.xyz, P = C.a.xyz + d * t - uUp.xyz * (C.a.w * 4. * t * (1. - t)), g = normalize(d - uUp.xyz * (C.a.w * 4. * (1. - 2. * t)));
    float r = max(length(P), .05), w = C.b.w * .5, px = uPx * r, m = w + .75 * px; vec3 v = P / r, x = normalize(cross(g, v)), S = uSol.xyz; P += x * (l * m); vX = l * m / px; vW = vec2(w / (uPx * max(length(C.a.xyz + d * .5), .05)), 0.);
    // Un cilindro de goma negra: la luz media de la mitad que se ve, y el brillo largo que corre por el cable
    vec3 nm = normalize(cross(x, g)); if (dot(nm, v) > 0.) nm = -nm; vec3 E = uAmb.y < .5 ? uSolE.rgb * solEn(uCam.xyz + P * .001, S) : vec3(0); float cs = sqrt(max(1. - dot(g, S) * dot(g, S), 0.)), av = clamp(.32 + .5 * dot(nm, S) / max(cs, .05), 0., 1.) * cs; vec3 h = normalize(S - v); float th = dot(g, h);
    vL = .021 * (texture(tIrr, normalize(nm + uUp.xyz * .3)).rgb * uAmb.x + E * av / PI) + E * .030 * pow(max(1. - th * th, 0.), 24.) * step(0., dot(nm, S) + .6); gl_Position = uVP * vec4(P, 1);
}
