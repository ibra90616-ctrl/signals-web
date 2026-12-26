#include "comun.glsl"
#include "atm.glsl"
layout(location = 0) in vec4 aP; layout(location = 1) in float aB; uniform mat3 uInert; uniform float uGanancia; out vec3 vC; out float vR; // aP: direccion inercial + magnitud, aB: indice B-V
// El brillo se elige en pantalla (con una curva mas suave que la real) para que siempre haya estrellas; el aire, el cielo claro y el resplandor del Sol las apagan.
void main() {
    vec3 d = uInert * aP.xyz; vec4 q = uVP * vec4(d, 0.); q.z = 0.; gl_Position = q; float m = aP.w, t = 4600. * (1. / (.92 * aB + 1.7) + 1. / (.92 * aB + .62)); vec3 T = vec3(1), c = uCam.xyz; float vis = 1.; if (VENUS && uAtm.y > .5) { float r = length(c), R = RB + aAbs.w; if (r < RT - 1.) T = max(ven(2., filaV(r - R), colV(dot(c, d) / r)).rgb - 2e-4, 0.); if (esfera(c, d, R + 78.).x > 0.) T = vec3(0); } // las nubes tapan todo
    else if (uAtm.y > .5 && length(c) < RT) { float r = length(c), mu = dot(c, d) / r; T = texture(tTrans, uvTrans(max(r, RB + .001), mu)).rgb; float mh = -sqrt(max(0., 1. - RB * RB / (r * r))); if (mu < mh) T = vec3(0); T *= .82 + .36 * sin(uT.x * (7. + aB * 5.) + aP.x * 900.) * (1. - clamp(mu, 0., 1.)); if (r < RT - 1.) { float bs = luma(texture(tCielo, uvCielo(c / r, d, uSol.xyz, r)).rgb * uSolE.rgb), br = bs / max(uT.w, 1e-9); vis = clamp(1. - (log2(max(br, 1e-9)) * .30103 + 7.) / 3.6 - max(m - 2., 0.) * .03, 0., 1.); vis = mix(vis * vis, exp(-bs * 30.), smoothstep(2e4, 6e4, uCam.w)); } }
    else if (esfera(c, d, RB).x > 0.) T = vec3(0);
    float cs = dot(d, uSolReal.xyz); vis *= 1. - .96 * uEspacio.w * smoothstep(.80, .985, cs); // el resplandor del Sol
    float b = pow(10., -.215 * (m - 1.6)), esc = max(1., uRes.y / 1080.), s = clamp(1.25 + (3.2 - m) * .52, 1.25, 5.2); vec3 k = negro(clamp(t, 2300., 22000.)); k = max(mix(vec3(luma(k)), k, 1.35), 0.); vC = k * T * b * vis * uGanancia * uEspacio.x / (s * s * .30); vR = s * 2.; gl_PointSize = s * 2. * esc; if (luma(vC) < 2e-5) gl_Position = vec4(2, 2, 0, 1);
}
