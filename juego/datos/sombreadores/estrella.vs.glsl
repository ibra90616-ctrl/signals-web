#include "comun.glsl"
#include "atm.glsl"
layout(location = 0) in vec4 aP; layout(location = 1) in float aB; uniform mat3 uInert; uniform float uGanancia; out vec3 vC; // aP: direccion inercial + magnitud, aB: indice B-V
void main() {
    vec3 d = uInert * aP.xyz; vec4 q = uVP * vec4(d, 0.); q.z = 0.; gl_Position = q; float I = pow(10., -.4 * aP.w) * 2.1e-9; float t = 4600. * (1. / (.92 * aB + 1.7) + 1. / (.92 * aB + .62)); vec3 T = vec3(1); vec3 c = uCam.xyz; if (VENUS && uAtm.y > .5) { float r = length(c), R = RB + aAbs.w; if (r < RT - 1.) T = max(ven(2., filaV(r - R), colV(dot(c, d) / r)).rgb - 2e-4, 0.); if (esfera(c, d, R + 78.).x > 0.) T = vec3(0); } // las nubes tapan todo
    else if (uAtm.y > .5 && length(c) < RT) { float r = length(c), mu = dot(c, d) / r; T = texture(tTrans, uvTrans(max(r, RB + .001), mu)).rgb; float mh = -sqrt(max(0., 1. - RB * RB / (r * r))); if (mu < mh) T = vec3(0); float ti = .85 + .3 * sin(uT.x * (7. + aB * 5.) + aP.x * 900.) * (1. - clamp(mu, 0., 1.)); T *= ti; }
    float pix = 2. * atan(1. / abs(uVPn[1][1] + 1e-9)) ; float area = pow(uRes.w * 1.2, 2.); vC = negro(clamp(t, 2400., 20000.)) * T * I / area * uT.w * uGanancia; gl_PointSize = clamp(1.3 + (1.5 - aP.w) * .45, 1.3, 4.5) * max(1., uRes.y / 1080.); vC /= gl_PointSize * gl_PointSize * .35;
}
