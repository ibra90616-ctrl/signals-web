#include "comun.glsl"
in vec2 vZ; in vec4 vCl, vPr; flat in vec3 vL;
layout(location = 0) out vec4 o0; layout(location = 1) out vec2 o1; layout(location = 2) out vec4 o2; layout(location = 3) out vec3 o3; layout(location = 4) out vec2 o4;
void main() { float q = dot(vZ, vZ); if (q > 1.) discard; o0 = vec4(vec3(.1), 1.); o1 = octE(uUp.xyz); o2 = vec4(.6, 0., 0., 0.); o3 = vL * (2. * (1. - q)) * uT.w; o4 = (vCl.xy / vCl.w - vPr.xy / vPr.w) * .5; }
