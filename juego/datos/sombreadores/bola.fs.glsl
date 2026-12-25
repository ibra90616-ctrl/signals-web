// Bola de actitud: esfera con cielo, suelo, paralelos y meridianos. uM: ejes de la nave (x derecha, y arriba, z hacia el que mira) -> este, norte, arriba.
in vec2 vUv, vP; in vec4 vC; flat in vec4 vR, vK; out vec4 o; uniform mat3 uM;
float raya(float d, float w) { float f = fwidth(d); return 1. - smoothstep(w, w + 1.3, d / max(f, 1e-6)); }
void main() {
    vec2 q = (vP - vR.xy) / vR.z; q.y = -q.y; float r2 = dot(q, q); float r = sqrt(r2), px = 1. / vR.z; float al = clamp((1. - r) / px + .5, 0., 1.); if (al <= 0.) discard; float R = .955;
    if (r > R) { vec3 m = mix(vec3(.16, .18, .2), vec3(.30, .33, .36), smoothstep(-1., 1., q.y)); o = vec4(m * (1. - .5 * smoothstep(.97, 1., r)), al); return; }
    vec2 s = q / R; vec3 n = vec3(s, sqrt(max(0., 1. - dot(s, s)))); vec3 w = uM * n; float el = asin(clamp(w.z, -1., 1.)), az = atan(w.x, w.y);
    vec3 sky = mix(vec3(.16, .42, .72), vec3(.05, .13, .30), smoothstep(0., 1.5, el)), gnd = mix(vec3(.45, .29, .15), vec3(.20, .12, .07), smoothstep(0., -1.5, el)); vec3 c = w.z > 0. ? sky : gnd;
    float g = 57.29578, e = el * g, a = az * g, ce = cos(el); vec3 L = vec3(.92);
    float d10 = abs(e - round(e / 10.) * 10.), d30 = abs(e - round(e / 30.) * 30.); c = mix(c, L, .30 * raya(d10, .4) * step(abs(e), 85.)); c = mix(c, L, .65 * raya(d30, .8) * step(abs(e), 85.));
    float m30 = abs(a - round(a / 30.) * 30.), m90 = abs(a - round(a / 90.) * 90.); float ok = step(.12, ce); vec2 da = vec2(dFdx(w.x), dFdy(w.x)); float fa = length(vec2(length(dFdx(w)), length(dFdy(w)))) * g * .75 / max(ce, .05); c = mix(c, L, ok * .28 * (1. - smoothstep(.4, 1.7, m30 / fa))); c = mix(c, L, ok * .6 * (1. - smoothstep(.8, 2.1, m90 / fa)));
    float n0 = abs(a); c = mix(c, vec3(1., .35, .22), ok * step(0., el) * .9 * (1. - smoothstep(.9, 2.2, n0 / fa)));
    c = mix(c, vec3(1.), raya(abs(e), 1.3)); float lz = .72 + .28 * dot(n, normalize(vec3(-.3, .5, .8))); c *= lz * (1. - .45 * smoothstep(.80, 1., r / R)); c += .10 * pow(max(0., dot(n, normalize(vec3(-.35, .55, .75)))), 24.);
    o = vec4(c, al);
}
