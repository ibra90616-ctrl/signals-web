#include "comun.glsl"
in vec3 vPos, vN, vUv; in vec4 vCl, vPr; flat in vec4 vC; layout(binding = 0) uniform sampler2DArray tBan;
layout(location = 0) out vec4 o0; layout(location = 1) out vec2 o1; layout(location = 2) out vec4 o2; layout(location = 3) out vec3 o3; layout(location = 4) out vec2 o4;
void main() { vec3 n = normalize(vN); if (dot(n, vPos) > 0.) n = -n; vec3 c = vUv.z < 0. ? vC.rgb : texture(tBan, vUv).rgb * .86; bool te = vC.w > .5; o0 = vec4(sqrt(c), 1.); o1 = octE(n); o2 = vec4(te ? .82 : .38, te ? 0. : .85, te ? 2. / 8. : 0., 0.); o3 = vec3(0); o4 = (vCl.xy / vCl.w - vPr.xy / vPr.w) * .5; }
