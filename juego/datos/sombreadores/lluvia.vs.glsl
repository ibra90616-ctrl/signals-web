// Lluvia: cada gota es una raya que mira a la camara, tan larga como lo que recorre mientras el obturador esta abierto. Hay dos cajas alrededor de la camara, una chica y tupida y otra grande; las gotas estan quietas en el mundo y dan la vuelta al salir de la caja.
#include "comun.glsl"
#include "pbr.glsl"
#include "campo.glsl"
uniform vec4 uEj[3];  // este, norte y arriba de la caja; w: por donde va la camara en cada eje (partes de caja grande, 0 a 1)
uniform vec4 uCh;     // lo mismo en la caja chica (xyz); w: metros por pixel a un metro
uniform vec4 uBaja, uGr; // cuanto llevan caido las cuatro velocidades (partes de la caja chica y de la grande)
uniform vec4 uDer;    // corrimiento por el viento: chica (xy) y grande (zw)
uniform vec4 uVa;     // viento que las arrastra (m/s, mundo); w: a menos de esto de la camara no hay gotas (la cabina)
uniform vec3 uVc;     // velocidad de la camara (m/s, mundo)
out vec3 vL; out vec2 vQ; flat out float vA;
const vec3 CH = vec3(15., 15., 11.), GR = vec3(60., 60., 33.);
void main() {
    int i = gl_InstanceID; bool ch = (i & 1) == 0; vec3 h = hash32(vec2(float(i & 1023), float(i >> 10) + 3.)); float h2 = hash2(vec2(float(i >> 10) + 9., float(i & 1023))); int j = (i >> 1) & 3; vec3 B = ch ? CH : GR; float ve = 7.4 + .9 * float(j); vec3 c = ch ? uCh.xyz : vec3(uEj[0].w, uEj[1].w, uEj[2].w), p = fract(h - c + vec3(ch ? uDer.xy : uDer.zw, 0.) - vec3(0., 0., ch ? uBaja[j] : uGr[j])) - .5; p *= B;
    vec3 P = uEj[0].xyz * p.x + uEj[1].xyz * p.y + uEj[2].xyz * p.z, U = uEj[2].xyz, S = (uVa.xyz - U * ve - uVc) * (1. / 60.); float D = length(P); vec2 q = vec2[](vec2(-1, -1), vec2(1, -1), vec2(-1, 1), vec2(1, 1))[gl_VertexID]; vQ = q; vec3 d = P / max(D, .01);
    float w = .00045 + .00055 * h2 * h2, px = uCh.w * D * .62, m = max(w, px); vec3 sd = normalize(cross(S, d) + 1e-6); P += S * q.y * .5 + sd * (q.x * m); vA = min(w / px, 1.) * 1.5 * smoothstep(uVa.w, uVa.w + .25, D) * (1. - smoothstep(.40, .5, length(p.xy) / B.x)) * smoothstep(.02, .10, .5 - abs(p.z) / B.z); vA = min(vA, .75);
    vec3 l, irr = texture(tIrr, normalize(U + d * .6)).rgb * uAmb.x; Campo k = campo(P, normalize(U * .4 - d), d); if (k.w > 0.) irr = mix(irr, k.irr * uT.w * 1.15, k.w); vL = irr * .95; int N = int(uLuces.x); for (int n = 0; n < N; n++) { LuzG L = luces[n]; float a = llega(L, P, l); if (a <= 0.) continue; float co = max(dot(d, l), 0.); co *= co; co *= co; vL += L.c.rgb * a * uT.w * (.05 + .75 * co * co * co); }
    gl_Position = vA < .004 ? vec4(0, 0, -1, 1) : uVP * vec4(P, 1.);
}
