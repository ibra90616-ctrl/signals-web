#include "comun.glsl"
#include "part.glsl"
layout(binding = 12) uniform sampler2D gz; layout(binding = 15) uniform sampler3D tRuido; layout(binding = 18) uniform samplerCube tIrr;
in vec2 vQ, vR; flat in uint vI; in vec3 vP; flat in vec3 vSolC, vX, vY; flat in float vL; in float vVis; out vec4 o;
void main() {
    Par P = par[vI]; float tipo = floor(P.v.w), sem = fract(P.v.w) * 37.; float z = texelFetch(gz, ivec2(gl_FragCoord.xy), 0).r;
    if (tipo == 4.) { // mancha en el piso: espuma, charco, quemado, anillo de la onda
        if (z <= 0.) discard; vec3 p = posDe(gl_FragCoord.xy * uRes.zw, z) - P.p.xyz, up = uUp.xyz; float h = dot(p, up), R = P.p.w; vec3 e = normalize(cross(up, vec3(.31, .52, .79))), t = p - up * h; vec2 q = vec2(dot(t, e), dot(t, cross(up, e))) / R; float r2 = dot(q, q); vec3 dn_ = cross(dFdx(p), dFdy(p)); float up_ = abs(dot(dn_, up)) / max(length(dn_), 1e-9); if (r2 > 1. || abs(h) > R * .12 + .05 || up_ < .55) discard;
        vec4 n = texture(tRuido, vec3(q * .45 + sem, sem * .37 + uT.x * .003)), m = texture(tRuido, vec3(q * 1.9 + sem, sem * .13)); float ns = n.r * .5 + n.g * .25 + m.g * .25, k = sqrt(r2) * (1. + (n.g - .5) * .45 + (m.r - .5) * .20), ri = P.a.w, b = ri > 0. ? smoothstep(ri - .25, ri, k) * smoothstep(1., ri + (1. - ri) * .3, k) : 1. - smoothstep(.45, .98, k); ns = clamp((ns - .5) * 2.4 + .5, 0., 1.); float th = 1. - P.c.a * 1.25, a = smoothstep(th, th + .5, ns + (b - 1.) * 1.1) * min(P.c.a * 1.5, 1.); if (a < .004) discard;
        vec3 l = vSolC / PI * max(dot(up, uSol.xyz), 0.) + texture(tIrr, up).rgb * uAmb.x; o = vec4((P.c.rgb * l + P.e.rgb * uT.w) * a, a); return; }
    vec2 g0 = vec2(vQ.x - clamp(vQ.x, -vL, vL), vQ.y); float r2 = dot(g0, g0); if (r2 > 1.) discard; float prof = length(vP), su = 1.; if (z > 0.) su = clamp((length(posDe(gl_FragCoord.xy * uRes.zw, z)) - prof) / max(P.p.w * .6, .01), 0., 1.);
    if (tipo == 1.) { float b = exp(-r2 * 4.) * (1. - r2 * r2); o = vec4(P.e.rgb * b * uT.w * P.c.a, 0.); return; } // chispa
    if (tipo == 2.) { float a = (1. - r2) * P.c.a * su * vVis, bk = pow(clamp(dot(normalize(vP), uSol.xyz), 0., 1.), 8.); vec3 l = (vSolC * (.30 + bk * 1.2) + texture(tIrr, uUp.xyz).rgb * uAmb.x * .9) * P.c.rgb + P.e.rgb * uT.w; o = vec4(l * a, a * .85); return; } // gota
    // humo: dos octavas de ruido que comen el borde (mas nitido cuanto mas densa) y tuercen la normal de la bocha
    float vt = tipo == 3. ? 6. : 1.; vec4 n = texture(tRuido, vec3(vR * .33 + sem * .37, sem * .173 + uT.x * .004 * vt)), m = texture(tRuido, vec3(vR * 1.03 + sem * .71, sem * .41 + uT.x * .01 * vt)); float ns = clamp((n.r * .42 + n.g * .26 + n.b * .10 + m.r * .10 + m.g * .12 - .5) * 1.7 + .5, 0., 1.), den = smoothstep(.45, .92, P.c.a);
    float dn = clamp((1. - r2) * 1.7 - (1. - ns) * 1.35, 0., 1.), bl = tipo == 0. ? P.a.w : 0.; float a = mix(clamp(dn * mix(1.7, 4.2, den), 0., 1.), (1. - r2) * (1. - r2) * (.25 + 1.3 * ns), bl) * P.c.a * su * vVis; if (a < .003) discard;
    vec3 F = normalize(vP); vec2 g = g0 + (n.gb - .5) * .8 + (m.gb - .5) * .7; vec3 N = normalize(vX * g.x + vY * g.y - F * sqrt(max(1. - dot(g, g), .1))); float nl = dot(N, uSol.xyz), w = mix(clamp(nl * .60 + .40, 0., 1.), .55, bl * .7), hue = mix(.50 + .50 * ns * (.6 + .8 * m.g), .85, bl * .7); float bk = pow(clamp(dot(F, uSol.xyz), 0., 1.), 6.) * .9 * (1. - a * .7);
    vec3 l = vSolC / PI * (w * hue + bk) * 1.25 + texture(tIrr, N).rgb * uAmb.x * (.65 + .35 * ns) * P.x.y; float kl = length(P.v.xyz), gl = kl > .001 ? mix(1., (dot(N, P.v.xyz / kl) * .38 + .62) * 1.35, min(kl, 1.) * .85) : 1.; vec3 c = P.c.rgb * l;
    if (tipo == 3.) { // fuego: el calor baja hacia el borde y en los huecos del ruido; al enfriarse quedan vetas y despues solo humo
        float H = P.a.w, T = clamp(H * 1.25 + (ns - .55) * (1.1 - .3 * H) + (m.g - .5) * .5 - (1. - dn) * .45, 0., 1.35); vec3 f = vec3(1., .60 * T, .24 * T * T * T) * pow(T, 3.2); c += P.e.rgb * f * uT.w; a *= mix(1., .80, clamp(T, 0., 1.)); }
    c += (tipo == 3. ? vec3(1., .62, .30) * P.x.z * .5 : P.e.rgb) * gl * uT.w * dn; o = vec4(c * a, a);
}
