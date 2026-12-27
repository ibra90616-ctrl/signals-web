#include "comun.glsl"
struct Mat { vec4 t, p, e; }; layout(std430, binding = 1) readonly buffer Mats { Mat mats[]; };
layout(binding = 0) uniform sampler2DArray tAlb; layout(binding = 1) uniform sampler2DArray tNrm; layout(binding = 2) uniform sampler2DArray tOrm;
in vec3 vPos, vN, vT; in vec2 vUv; in vec4 vCl, vPr; in float vAo; flat in vec4 vTinte; flat in uint vMat; flat in float vVe, vSg;
layout(location = 0) out vec4 o0; layout(location = 1) out vec2 o1; layout(location = 2) out vec4 o2; layout(location = 3) out vec3 o3; layout(location = 4) out vec2 o4;
void main() {
    if (vVe < .999 && ignT(gl_FragCoord.xy) > vVe) discard; Mat M = mats[vMat]; uint fl = floatBitsToUint(M.e.z); vec2 uv = vUv * M.p.z; float cap = M.t.w; vec3 A = texture(tAlb, vec3(uv, cap)).rgb, O = texture(tOrm, vec3(uv, cap)).rgb; vec2 nm = (texture(tNrm, vec3(uv, cap)).rg * 2. - 1.) * M.p.w;
    vec3 alb = vTinte.a > .5 ? vTinte.rgb * clamp(A / max(textureLod(tAlb, vec3(.5, .5, cap), 12.).rgb, .02), .4, 1.7) : A * M.t.rgb; vec3 n = normalize(vN); if (!gl_FrontFacing) n = -n; vec3 t = normalize(vT - n * dot(n, vT)), b = cross(n, t) * vSg; n = normalize(t * nm.x + b * nm.y + n * sqrt(max(1. - dot(nm, nm), .05)));
    float r = clamp(O.r * M.p.x, .05, 1.); if (vTinte.a > 1.5) r = .50; vec3 dx = dFdx(n), dy = dFdy(n); float vr = min(.18, .5 * (dot(dx, dx) + dot(dy, dy))); r = sqrt(sqrt(clamp(r * r * r * r + vr * vr, 0., 1.))); float laca = (fl & 64u) != 0u ? 1. : 0.;
    o0 = vec4(sqrt(clamp(alb, 0., 1.)), vAo * mix(1., O.b, .8)); o1 = octE(n); o2 = vec4(r, max(M.p.y, 0.), (vTinte.a > 1.5 ? 7. : (fl & 256u) != 0u ? 2. : laca > .3 ? 3. : 0.) / 8., laca); o3 = vec3(0); o4 = (vCl.xy / vCl.w - vPr.xy / vPr.w) * .5;
}
