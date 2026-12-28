// Vidrio, plastico transparente y agua dentro de botellas: refraccion en pantalla + reflejos.
#include "comun.glsl"
#include "atm.glsl"
#include "malla.glsl"
#include "pbr.glsl"
#include "superficie.glsl"
layout(binding = 8) uniform sampler2D tFondo; layout(binding = 12) uniform sampler2D gz;
#include "reflejo.glsl"
#include "trazo.glsl"
out vec4 o;
// Vidrio laminado golpeado: estrella de rajas que sale del golpe (c), anillos rectos de raja a raja y polvo blanco en el centro. f: 0..1, cuanto se rompio; gi: cuanto se torcio cada pedazo.
float rajas(vec3 q, vec3 c, float f, out vec2 gi) {
    vec2 p = vec2(q.x - c.x, (q.y - c.y) * 1.11); float r = max(length(p), 1e-4), a = atan(p.y, p.x) * .15915494 + .5, an = max(fwidth(p.x) + fwidth(p.y), 3e-4), gr = .0011, li = 0., al = mix(.22, 1.3, f); gi = vec2(0);
    for (int k = 0; k < 2; k++) {
        float N = k == 0 ? 13. : 29., u = a * N + (ruido(vec3(p * 7., 3. + float(k) * 9.)) - .5) * 1.1 * smoothstep(.03, .5, r), i = floor(u), w = fract(u), j = mod(w < .5 ? i : i + 1., N), h = hash3(vec3(j, float(k) * 7., 1.)), se = mod(i, N), an2 = max(an, gr);
        float d = min(w, 1. - w) * r * 6.2831853 / N, la = al * (k == 0 ? .5 + .8 * h : .15 + .75 * h * h), de = k == 0 ? 0. : .05 + .12 * h; li = max(li, (1. - smoothstep(an2 * .4, an2 * 1.1, d)) * min(gr / an, 1.) * smoothstep(de, de + .02, r) * (1. - smoothstep(la * .7, la, r)));
        if (k == 0) { float cu = r * cos((w - .5) * 6.2831853 / N) / cos(3.14159265 / N), g = log2(cu / .02) * 1.9 + hash3(vec3(se, 2., 5.)) * .8, e = abs(fract(g + .5) - .5) * cu * .6931 / 1.9, id = floor(g + .5), hay = step(hash3(vec3(se, id, 3.)), (.25 + .75 * f) * exp(-r * 2.6 / al)); li = max(li, (1. - smoothstep(an2 * .4, an2 * 1.1, e)) * min(gr / an, 1.) * hay * .8); vec2 z = vec2(hash3(vec3(se, floor(g), 11.)), hash3(vec3(se, floor(g), 12.))) - .5; gi = z * (1. - smoothstep(al * .3, al * .9, r)) * .10 * f; }
    }
    return clamp(li + (1. - smoothstep(.006, .02 + .05 * f, r)) * (.45 + .5 * ruido(vec3(p * 160., 1.))), 0., 1.);
}
#include "helice.glsl"
uniform vec4 uHe[8]; uniform int uHeN; // las helices que se ven a traves del vidrio
// La taza de una fuente: el agua que cae la tiene siempre revuelta. Olitas cortas para todos lados y anillos que salen del medio
vec3 revuelta(vec3 n) {
    float es = inst[vI].par.x, T = uT.x; vec2 p = vLoc.xy * es, g = vec2(0); float pie = max(length(dFdx(p)), length(dFdy(p))), R = length(p);
    for (int k = 0; k < 2; k++) { float f = k == 0 ? 6.5 : 17., am = (k == 0 ? .030 : .011) * (1. - smoothstep(.35, 1., pie * f)); if (am <= 0.) continue; vec3 q = vec3(p * f, T * (k == 0 ? 2.3 : 4.1)); float e = .12, c = ruido(q); g += vec2(ruido(q + vec3(e, 0, 0)) - c, ruido(q + vec3(0, e, 0)) - c) / e * f * am; }
    g += p / max(R, .05) * cos(R * 39.3 - T * 19.6) * .07 * smoothstep(.2, .6, R) * exp(-R * .22) * (1. - smoothstep(.02, .07, pie)); vec3 h = vec3(g, 0); h = vec3(dot(inst[vI].m0.xyz, h), dot(inst[vI].m1.xyz, h), dot(inst[vI].m2.xyz, h)) / es; return normalize(n - h);
}
void main() {
    uint fl = floatBitsToUint(mats[vMat.x].e.z); if ((fl & 130u) == 0u) discard; if (inst[vI].ext.y < -.5 && vLoc.z > -inst[vI].ext.y - 1.) discard; Sup S = superficie(gl_FrontFacing); vec3 v = normalize(-vPos), n = S.n; float ra = 0.; if (inst[vI].ext.y > 1.5) { vec2 gi; ra = rajas(vLoc, inst[vI].c1.rgb, inst[vI].ext.y - 2., gi); vec3 T = normalize(vT); n = normalize(n + T * gi.x + cross(n, T) * gi.y); } if (dot(n, v) < 0.) n = -n; bool agua = (fl & 128u) != 0u; if (agua && mats[vMat.x].e.y > .9) n = revuelta(n);
    float nv = max(dot(n, v), .02), F = .04 + .96 * pow(1. - nv, 5.); float r = clamp(S.rug * (agua ? .3 : 1.), .03, 1.); vec2 uv = gl_FragCoord.xy * uRes.zw; vec3 nc = mat3(uV) * n; float dist = length(vPos); float k = clamp(inst[vI].ext2.x / max(dist, .05), 0., 1.) * (agua ? .22 : mats[vMat.x].e.y < .06 ? .003 : .07); /* una hoja fina no corre la imagen; una botella si */
    vec3 t = pow(clamp(mats[vMat.x].t.rgb, .02, 1.), vec3(agua ? 1.2 : .55 / max(nv, .3))); vec3 fon = textureLod(tFondo, clamp(uv - nc.xy * k, .002, .998), r * 4.).rgb * t; for (int i = 0; i < uHeN; i++) { vec4 A = uHe[i * 4], B = uHe[i * 4 + 1], C = uHe[i * 4 + 2], D = uHe[i * 4 + 3]; vec3 ej = cross(C.xyz, B.xyz), d = vPos / dist; float dn = dot(d, ej), q = dot(A.xyz, ej) / (abs(dn) < 1e-4 ? 1e-4 : dn); if (q > dist + .02) { vec3 P = d * q, e = P - A.xyz; vec4 h = helice(vec2(dot(e, B.xyz), dot(e, C.xyz)), vec3(B.w, C.w, D.x), vec3(A.w, D.yz), ej, P); fon = fon * (1. - h.a) + h.rgb; } } /* por el parabrisas tambien se ve la helice */ float su = inst[vI].ext.x * .30 * texture(tDesA, vUv * inst[vI].par.x / .18).g + (1. - S.ao) * .12; su = max(su, ra * .85); // suciedad y rajas
    float sm = sombra(vPos, n, gl_FragCoord.xy); vec3 dif = mix(vec3(.55, .53, .48), vec3(.86, .90, .90), ra) * su; vec3 c = fon * (1. - F) * (1. - su); vec3 Rf = reflect(-v, n), es = entorno(vPos, Rf, r * 5.) * uAmb.x; vec4 rf = reflejo(vPos, n, Rf, r, ignT(gl_FragCoord.xy)); { float cre; vec4 tr = trazo(vPos, n, Rf, r, ignT(gl_FragCoord.xy + 23.1), cre); es = mix(es, es * (1. - tr.a) + tr.rgb, cre); } if (uCubo[1].y > .5 && dist < 2.4) es *= .10, rf.a = 0.; /* desde el asiento, el vidrio espeja la cabina, que esta oscura */ c += mix(es, rf.rgb, rf.a) * F + texture(tIrr, n).rgb * dif * uAmb.x; vec3 sol = uSolE.rgb * sm; if (uAmb.y < .5) sol *= solEn(uCam.xyz + vPos * .001, uSol.xyz); c += brdf(n, v, uSol.xyz, dif, vec3(.04), max(r, .06)) * sol; c += lucesLocales(vPos, n, v, dif, vec3(.04), max(r, .08)); c += S.emi * uT.w * .22; o = vec4(c, 1.);
}
