// Luces vistas de lejos: faros de autos, faroles, balizas, luces de pista. Un disco que mira a la camara y que nunca es mas chico que un pixel y medio: entonces brilla menos, y manda siempre la misma luz.
#include "comun.glsl"
struct Luz { vec4 p, v; uvec4 k; }; layout(std430, binding = 0) readonly buffer Luces { Luz lu[]; }; // p: lugar y radio (m); v: velocidad (m/s); k: color (raiz) y modo << 24, intensidad (kcd), hacia donde alumbra, cono (minimo, coseno donde empieza, coseno donde ya es todo)
uniform vec4 uOrg; // desde la camara; w: metros por pixel a un metro
out vec2 vZ; out vec4 vCl, vPr; flat out vec3 vL;
void main() {
    Luz L = lu[gl_InstanceID]; vec3 P = uOrg.xyz + L.p.xyz; float d = max(length(P), .1), I = uintBitsToFloat(L.k.y), t = uT.x; vec3 v = P / d; vec4 c = unpackUnorm4x8(L.k.x), q = unpackSnorm4x8(L.k.w); uint mo = L.k.x >> 24u, ti = mo >> 5u; float fa = float(mo & 31u) / 32.;
    if (q.z > -.98) I *= mix(q.x, 1., smoothstep(q.y, q.z, dot(octD(unpackSnorm2x16(L.k.z)), -v)));
    if (ti == 1u) I *= step(.5, fract(t * 1.45 + fa)); else if (ti == 2u) I *= pow(.5 + .5 * sin(6.2832 * (t * .66 + fa)), 3.); else if (ti == 3u) { float f = fract(t * 1.7 + fa); I *= f < .07 || (f > .14 && f < .21) || (f > .28 && f < .35) ? 1. : 0.; } else if (ti == 4u) I *= step(fract(t * .9 + fa), .07); else if (ti == 5u) I *= step(fract(t * 2. + fa), .06);
    float r = max(L.p.w, uOrg.w * d * .78); vL = c.rgb * c.rgb * (I / (PI * r * r)); vec2 z = vec2[6](vec2(-1, -1), vec2(1, -1), vec2(1, 1), vec2(-1, -1), vec2(1, 1), vec2(-1, 1))[gl_VertexID]; vZ = z;
    if (max(vL.r, max(vL.g, vL.b)) * uT.w < .0035) { gl_Position = vec4(2, 2, 2, 1); vCl = vPr = vec4(1); return; }
    vec3 x = normalize(cross(v, uUp.xyz + vec3(1e-3, 2e-3, 0))), y = cross(x, v); P += (x * z.x + y * z.y) * r - v * min(.16, d * .2); vCl = uVPn * vec4(P, 1); vPr = uPVP * vec4(P - L.v.xyz * uT.y, 1); gl_Position = uVP * vec4(P, 1); gl_ClipDistance[0] = dot(uFilo, vec4(P, 1));
}
