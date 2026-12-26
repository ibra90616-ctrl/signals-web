// Destello: nucleo, halo, seis puntas de diafragma y unos reflejos tenues entre lentes. En brillo de pantalla; se divide por la parte del brillo que se suma al final.
#include "comun.glsl"
in vec2 vUv; flat in vec4 vK; out vec4 o; uniform vec2 uPos;
void main() {
    if (max(vK.r, max(vK.g, vK.b)) < .003) discard; float as = uRes.x * uRes.w; vec2 p = (vUv - uPos) * vec2(as, 1.); float r = length(p), a = atan(p.y, p.x); vec3 c = vec3(1., .97, .92) * (.00125 / (r * r + .0011) + .060 / (1. + r * r * 60.) + .020 / (1. + r * r * 6.));
    float ra = 0.; for (int k = 0; k < 3; k++) { float g = float(k) * 1.0472 + .22; vec2 q = vec2(cos(g) * p.x + sin(g) * p.y, cos(g) * p.y - sin(g) * p.x); ra += exp(-abs(q.y) * (260. / (1. + abs(q.x) * 6.))) * (.55 * exp(-abs(q.x) * 9.) + .10 * exp(-abs(q.x) * 2.6)); } float fi = pow(.5 + .5 * sin(a * 41. + sin(a * 13.) * 3.), 4.) * exp(-r * 13.) * .16; c += vec3(1., .96, .90) * (ra + fi);
    float an = exp(-pow((r - .235) / .012, 2.)) * .010; c += vec3(.8 + .4 * sin((r - .235) * 160.), 1., .8 - .4 * sin((r - .235) * 160.)) * an;
    vec2 e = (uPos - .5) * vec2(as, 1.), m = (vUv - .5) * vec2(as, 1.); const vec4 G[6] = vec4[6](vec4(-.35, .045, .55, 0), vec4(-.62, .085, .28, 1), vec4(-.95, .030, .60, 2), vec4(-1.25, .150, .16, 0), vec4(.42, .035, .35, 1), vec4(-.18, .016, .8, 2)); vec3 gh = vec3(0);
    for (int i = 0; i < 6; i++) { float d = length(m - e * G[i].x) / G[i].y; vec3 co = G[i].w < .5 ? vec3(.35, .75, 1.) : G[i].w < 1.5 ? vec3(1., .6, .3) : vec3(.5, 1., .55); gh += co * G[i].z * smoothstep(1., .82, d) * (.35 + .65 * d * d); } c += gh * .010 * smoothstep(.05, .35, length(e)); o = vec4(c * vK.rgb * vK.a * 22., 0.);
}
