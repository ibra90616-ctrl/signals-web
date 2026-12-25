#include "comun.glsl"
#include "part.glsl"
layout(binding = 12) uniform sampler2D gz; layout(binding = 15) uniform sampler3D tRuido; layout(binding = 18) uniform samplerCube tIrr; in vec2 vQ; flat in uint vI; in vec3 vP; flat in vec3 vSolC; in float vVis; out vec4 o;
void main() {
    Par P = par[vI]; float tipo = floor(P.v.w), sem = fract(P.v.w) * 37.; float r2 = dot(vQ, vQ); if (r2 > 1.) discard; float z = texelFetch(gz, ivec2(gl_FragCoord.xy), 0).r; float prof = length(vP); float su = 1.; if (z > 0.) su = clamp((length(posDe(gl_FragCoord.xy * uRes.zw, z)) - prof) / max(P.p.w * .6, .01), 0., 1.);
    if (tipo == 1.) { float b = exp(-r2 * 4.); o = vec4(P.e.rgb * b * uT.w * P.c.a, 0.); return; } // chispa
    if (tipo == 2.) { float a = (1. - r2) * P.c.a * su * vVis; vec3 l = (vSolC * .35 + texture(tIrr, uUp.xyz).rgb * uAmb.x * .9) * P.c.rgb; o = vec4(l * a, a * .85); return; } // gota
    vec3 q = vec3(vQ * .5, sem); vec4 n = texture(tRuido, vec3(vQ * .33 + sem * .37, sem * .173 + uT.x * .004)); float ns = n.r * .55 + n.g * .3 + n.b * .15; float dn = clamp((1. - r2) * 1.7 - (1. - ns) * 1.35, 0., 1.); float a = clamp(dn * 1.8, 0., 1.) * P.c.a * su * vVis; if (a < .003) discard;
    vec3 R = vec3(uV[0][0], uV[1][0], uV[2][0]), U = vec3(uV[0][1], uV[1][1], uV[2][1]), F = vec3(uV[0][2], uV[1][2], uV[2][2]); vec2 g = vQ + (vec2(n.g, n.b) - .5) * .8; vec3 N = normalize(R * g.x + U * g.y + F * sqrt(max(1. - dot(g, g), .1))); float nl = dot(N, uSol.xyz); float w = clamp(nl * .55 + .45, 0., 1.); float bk = pow(clamp(dot(normalize(vP), uSol.xyz), 0., 1.), 6.) * .9 * (1. - a * .7); vec3 l = vSolC / PI * (w * (.55 + .45 * ns) + bk) * 1.1 + texture(tIrr, N).rgb * uAmb.x * (.75 + .25 * ns); vec3 c = P.c.rgb * l; c += P.e.rgb * uT.w * (tipo == 3. ? pow(dn, 1.6) * (.4 + ns) * 2. : dn); o = vec4(c * a, tipo == 3. ? a * .8 : a);
}
