#include "comun.glsl"
in vec3 vPos, vN, vC; in vec4 vCl, vPr;
layout(location = 0) out vec4 o0; layout(location = 1) out vec2 o1; layout(location = 2) out vec4 o2; layout(location = 3) out vec3 o3; layout(location = 4) out vec2 o4;
void main() { vec3 n = normalize(vN); if (dot(n, vPos) > 0.) n = -n; o0 = vec4(sqrt(vC), 1.); o1 = octE(n); o2 = vec4(.62, 0., 0., 0.); o3 = vec3(0); o4 = (vCl.xy / vCl.w - vPr.xy / vPr.w) * .5; }
