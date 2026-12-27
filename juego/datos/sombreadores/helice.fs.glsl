// Disco de una helice que gira, mezclado sobre lo que hay detras.
#include "comun.glsl"
#include "atm.glsl"
#include "pbr.glsl"
#include "helice.glsl"
uniform vec4 uH[4]; in vec3 vP; in vec2 vQ; out vec4 o;
void main() { o = helice(vQ, vec3(uH[1].w, uH[2].w, uH[3].x), vec3(uH[0].w, uH[3].yz), cross(uH[2].xyz, uH[1].xyz), vP); if (o.a <= 0.) discard; }
