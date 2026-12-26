// Vidrio, plastico transparente y agua dentro de botellas: refraccion en pantalla + reflejos.
#include "comun.glsl"
#include "atm.glsl"
#include "malla.glsl"
#include "pbr.glsl"
#include "superficie.glsl"
layout(binding = 8) uniform sampler2D tFondo; layout(binding = 12) uniform sampler2D gz;
#include "reflejo.glsl"
out vec4 o;
void main() {
    uint fl = floatBitsToUint(mats[vMat.x].e.z); if ((fl & 130u) == 0u) discard; if (inst[vI].ext.y < -.5 && vLoc.z > -inst[vI].ext.y - 1.) discard; Sup S = superficie(gl_FrontFacing); vec3 v = normalize(-vPos), n = S.n; if (dot(n, v) < 0.) n = -n; bool agua = (fl & 128u) != 0u;
    float nv = max(dot(n, v), .02), F = .04 + .96 * pow(1. - nv, 5.); float r = clamp(S.rug * (agua ? .3 : 1.), .03, 1.); vec2 uv = gl_FragCoord.xy * uRes.zw; vec3 nc = mat3(uV) * n; float dist = length(vPos); float k = clamp(inst[vI].ext2.x / max(dist, .05), 0., 1.) * (agua ? .22 : .07);
    vec3 t = pow(clamp(mats[vMat.x].t.rgb, .02, 1.), vec3(agua ? 1.2 : .55 / max(nv, .3))); vec3 fon = textureLod(tFondo, clamp(uv - nc.xy * k, .002, .998), r * 4.).rgb * t; float su = inst[vI].ext.x * .30 * texture(tDesA, vUv * inst[vI].par.x / .18).g + (1. - S.ao) * .12; // suciedad
    float sm = sombra(vPos, n, gl_FragCoord.xy); vec3 dif = vec3(.55, .53, .48) * su; vec3 c = fon * (1. - F) * (1. - su); vec4 rf = reflejo(vPos, n, reflect(-v, n), r, ignT(gl_FragCoord.xy)); c += mix(entorno(vPos, reflect(-v, n), r * 5.) * uAmb.x, rf.rgb, rf.a) * F + texture(tIrr, n).rgb * dif * uAmb.x; vec3 sol = uSolE.rgb * sm; if (uAmb.y < .5) sol *= solEn(uCam.xyz + vPos * .001, uSol.xyz); c += brdf(n, v, uSol.xyz, dif, vec3(.04), max(r, .06)) * sol; c += lucesLocales(vPos, n, v, dif, vec3(.04), max(r, .08)); c += S.emi * uT.w * .22; o = vec4(c, 1.);
}
