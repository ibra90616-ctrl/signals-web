#include "comun.glsl"
#include "part.glsl"
layout(binding = 12) uniform sampler2D gz; layout(binding = 15) uniform sampler3D tRuido; layout(binding = 18) uniform samplerCube tIrr; in vec2 vQ; flat in uint vI; in vec3 vP; flat in vec3 vSolC; in float vVis; out vec4 o;
void main() {
    Par P = par[vI]; float tipo = floor(P.v.w), sem = fract(P.v.w) * 37.; float r2 = dot(vQ, vQ); if (r2 > 1.) discard; float z = texelFetch(gz, ivec2(gl_FragCoord.xy), 0).r; float prof = length(vP); float su = 1.; if (z > 0.) su = clamp((length(posDe(gl_FragCoord.xy * uRes.zw, z)) - prof) / max(P.p.w * .6, .01), 0., 1.);
    if (tipo == 1.) { float b = exp(-r2 * 4.); o = vec4(P.e.rgb * b * uT.w * P.c.a, 0.); return; } // chispa
    if (tipo == 2.) { float a = (1. - r2) * P.c.a * su * vVis; vec3 l = (vSolC * .35 + texture(tIrr, uUp.xyz).rgb * uAmb.x * .9) * P.c.rgb; o = vec4(l * a, a * .85); return; } // gota
    // humo: dos octavas de ruido que comen el borde (mas nitido cuanto mas densa) y tuercen la normal de la bocha
    vec4 n = texture(tRuido, vec3(vQ * .33 + sem * .37, sem * .173 + uT.x * .004)), m = texture(tRuido, vec3(vQ * 1.03 + sem * .71, sem * .41 + uT.x * .01)); float ns = clamp((n.r * .42 + n.g * .26 + n.b * .10 + m.r * .10 + m.g * .12 - .5) * 1.7 + .5, 0., 1.), den = smoothstep(.45, .92, P.c.a);
    float dn = clamp((1. - r2) * 1.7 - (1. - ns) * 1.35, 0., 1.); float a = clamp(dn * mix(1.7, 4.2, den), 0., 1.) * P.c.a * su * vVis; if (a < .003) discard;
    vec3 R = vec3(uV[0][0], uV[1][0], uV[2][0]), U = vec3(uV[0][1], uV[1][1], uV[2][1]), F = vec3(uV[0][2], uV[1][2], uV[2][2]); vec2 g = vQ + (n.gb - .5) * .8 + (m.gb - .5) * .7; vec3 N = normalize(R * g.x + U * g.y + F * sqrt(max(1. - dot(g, g), .1))); float nl = dot(N, uSol.xyz), w = clamp(nl * .60 + .40, 0., 1.), hue = .50 + .50 * ns * (.6 + .8 * m.g); float bk = pow(clamp(dot(normalize(vP), uSol.xyz), 0., 1.), 6.) * .9 * (1. - a * .7);
    vec3 l = vSolC / PI * (w * hue + bk) * 1.25 + texture(tIrr, N).rgb * uAmb.x * (.65 + .35 * ns) * P.x.y; float kl = length(P.v.xyz), gl = kl > .001 ? mix(1., (dot(N, P.v.xyz / kl) * .38 + .62) * 1.35, min(kl, 1.) * .85) : 1.; vec3 c = P.c.rgb * l; c += P.e.rgb * gl * uT.w * (tipo == 3. ? pow(dn, 1.6) * (.4 + ns) * 2. : dn); o = vec4(c * a, tipo == 3. ? a * .8 : a);
}
