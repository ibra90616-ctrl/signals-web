#include "comun.glsl"
in vec3 vPos, vN; in vec4 vC, vCl, vPr; in float vR; /* de lejos cada hoja vale por varias, y entre ellas no se ve el cielo reflejado */
layout(location = 0) out vec4 o0; layout(location = 1) out vec2 o1; layout(location = 2) out vec4 o2; layout(location = 3) out vec3 o3; layout(location = 4) out vec2 o4;
void main() { o0 = vec4(sqrt(clamp(vC.rgb, 0., 1.)), vC.a); o1 = octE(normalize(vN)); o2 = vec4(vR, 0., .125, 0.); o3 = vec3(0); o4 = (vCl.xy / vCl.w - vPr.xy / vPr.w) * .5; }
