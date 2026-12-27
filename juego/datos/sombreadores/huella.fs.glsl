#include "comun.glsl"
in vec4 vH; in vec3 vP; flat in int vTi;
layout(location = 0) out vec4 o0; layout(location = 1) out vec4 o1; layout(location = 2) out vec4 o2; layout(location = 3) out vec4 o3; layout(location = 4) out vec4 o4;
void main() {
    float u = vH.x, s = vH.y, f = clamp(vH.z, 0., 1.), an = max(fwidth(u), 1e-4), bo = smoothstep(0., .10 + an, u) * smoothstep(1., .90 - an, u); vec3 n0 = vec3(u * 3.1, s * 1.3, 1.7), n1 = vec3(u * 26., s * 7., 4.); float a = ruido(n0), b = ruido(n1), c = ruido(vec3(u * 9., s * 55., 9.)), le = 1. - smoothstep(.02, .10, an);
    vec3 col; float al, rug;
    if (vTi == 0) { // caucho: mas negro en los bordes de la banda, cortado por el grano del asfalto
        float ca = .72 + .28 * smoothstep(.28, .05, min(u, 1. - u)), su = mix(1., .72 + .28 * smoothstep(.30, .42, abs(fract(u * 4.) - .5)), le); col = vec3(.017); al = f * bo * ca * su * (.55 + .45 * a) * mix(1., .55 + .75 * b, le * .8) * .86; rug = .62; }
    else if (vTi == 1) { float d = mix(.5, abs(fract(s * 9. + (u > .5 ? .5 : 0.)) - .5) * 2., le); col = mix(vec3(.115, .078, .048), vec3(.21, .155, .10), d * .6 + a * .3); al = f * bo * (.45 + .35 * a + .2 * c * le); rug = .95; }
    else if (vTi == 2) { col = mix(vec3(.060, .062, .026), vec3(.13, .10, .055), a * .7); al = f * bo * (.40 + .45 * a); rug = .92; }
    else if (vTi == 3) { float d = mix(.5, abs(fract(s * 11. + (u > .5 ? .5 : 0.)) - .5) * 2., le); col = mix(vec3(.44, .47, .52), vec3(.70, .73, .78), d * .5 + a * .3); al = f * bo * (.55 + .35 * a); rug = .7; }
    else { col = vec3(.030); al = f * bo * (.35 + .25 * a); rug = .52; } // sobre lo mojado la goma barre el agua: queda una huella mas opaca
    al = clamp(al, 0., .95); if (al < .004) discard; o0 = vec4(sqrt(col), al * (vTi == 4 ? .10 : 1.)); o1 = vec4(0); o2 = vec4(rug, 0., 0., al * (vTi == 4 ? .9 : .6)); o3 = vec4(0); o4 = vec4(0);
}
