// variantes: | FINO 1
#include "comun.glsl"
in vec3 vPos, vN, vC, vL; in vec4 vCl, vPr; in vec2 vW; flat in int vZ; flat in vec2 vT;
layout(location = 0) out vec4 o0; layout(location = 1) out vec2 o1; layout(location = 2) out vec4 o2; layout(location = 3) out vec3 o3; layout(location = 4) out vec2 o4;
void main() {
    vec3 n = normalize(vN), c = vC; float r = .62, ao = 1.; if (dot(n, vPos) > 0.) n = -n;
#ifdef FINO
    float nv = clamp(dot(n, -normalize(vPos)), 0., 1.), x = abs(vL.x), y = vL.y, z = vL.z; bool pal = vT.x < .5, gav = vT.x > .5 && vT.x < 1.5; float fp = fwidth(y) + 1e-5; ao = .52 + .48 * smoothstep(-.06, .025, z);
    c *= .90 + .20 * ruido(vec3(vL.x * 210., y * 90., z * 210.) + vT.y * 50.);
    if (vZ == 0) { // cuerpo: pecho mas oscuro, rabadilla clara, cuello tornasolado, pico y ojo
        float cu = smoothstep(.086, .108, y) * (1. - smoothstep(.074, .094, z)); vec3 iris = .5 + .5 * cos(vec3(.3, 2.3, 4.0) + nv * 6.5 + z * 34.); if (pal) { c = mix(c, vec3(.42, .45, .47), smoothstep(-.045, -.09, y) * smoothstep(-.01, .02, z) * .65); c = mix(c, mix(vec3(.05, .19, .13), vec3(.22, .08, .20), iris.x), cu * .80); r = mix(r, .34, cu); } else if (!gav) { c += iris * vec3(.012, .012, .035); r = .30; }
        float pi = smoothstep(.1885, .1905, y); vec3 cp = gav ? vec3(.70, .42, .03) : vec3(.035, .034, .036); c = mix(c, cp, pi); if (pal) c = mix(c, vec3(.62, .60, .58), smoothstep(.0062, .0045, length(vec2(y - .1925, z - .1085)))); r = mix(r, .38, pi);
        float d = length(vec2(y - .1690, z - .1105)), o = smoothstep(.0056 + fp, .0056 - fp, d) * step(.012, x); c = mix(c, pal ? vec3(.62, .16, .03) : vec3(.75, .62, .20), o); c = mix(c, vec3(.004), smoothstep(.0030 + fp, .0030 - fp, d) * step(.012, x)); r = mix(r, .10, o); }
    else if (vZ == 1) { float u = vW.x, v = vW.y; if (pal && vT.y < .72) { float b = max(smoothstep(.022, .010, abs(u - .60 + .05 * v)), smoothstep(.022, .010, abs(u - .74 + .05 * v))) * smoothstep(.02, .15, v) * smoothstep(1., .82, v); c = mix(c, vec3(.022, .022, .026), b * .92); } else if (pal) c *= mix(.45, .95, smoothstep(.35, .65, hash2(floor(vec2(u * 26., v * 7.))).x)); vec3 pu = gav ? vec3(.02) : c * .30; c = mix(c, pu, smoothstep(.84, .93, u)); c *= .93 + .07 * sin(v * 60. + u * 9.); }
    else if (vZ == 2) { float t = vW.y; c = mix(c * .82, gav ? c : vec3(.030, .032, .036), smoothstep(.74, .80, t)); c *= .92 + .08 * cos(vW.x * 26.); }
    else if (vZ == 4) { c = pal ? vec3(.36, .075, .065) : gav ? vec3(.60, .33, .06) : vec3(.018); r = .55; ao = .9; }
#endif
    o0 = vec4(sqrt(c), ao); o1 = octE(n); o2 = vec4(r, 0., 0., 0.); o3 = vec3(0); o4 = (vCl.xy / vCl.w - vPr.xy / vPr.w) * .5;
}
