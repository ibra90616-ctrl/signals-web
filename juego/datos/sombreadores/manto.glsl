// Mantos delgados de nube, compartidos entre la imagen (nubes.fs.glsl) y la sonda de reflejos. Va despues de atm.glsl y nube.glsl. sol: luz principal; am: luz del cielo que reciben, en las mismas unidades.
float hg(float c, float g) { return .0795775 * (1. - g * g) / pow(1. + g * g - 2. * g * c, 1.5); }
float fina(float c) { return hg(c, .74) * .55 + hg(c, -.12) * .55 + .085; }
// Manto delgado a la altura A: 0 cirros en hebras que siguen las bandas del clima, 1 altocumulos en celdas.
vec4 manto(vec3 ck, vec3 d, float r, float A, int tipo, float fin, float px, float c, vec3 sol, vec3 am, out float t) {
    vec2 e = esfera(ck, d, RB + A); t = r < RB + A ? e.y : e.x; if (t <= 0. || t > fin) return vec4(0); vec3 p = ck + d * t, u = normalize(p), Q = giraN(p); float fp = t * px, mu = max(abs(dot(d, u)), .10), tau; vec4 w = clima(u, fp); Q.x += uNube.z * 1.7;
    if (tipo == 0) {
        vec3 es = normalize(vec3(-u.y, u.x, 1e-5)), no = cross(u, es); vec2 b = w.ba * 2. - 1.; float an = .5 * atan(b.y, b.x + 1e-4) + (textureLod(tRuido, Q / 611., 0.).g - .48) * 2.2 * (1. - length(b)); vec3 B = giraN(es * cos(an) + no * sin(an)); float v = 0., f = 0., l1 = lodR(fp, 14.3), l2 = lodR(fp, 4.2);
        for (int k = -3; k <= 3; k++) { float g = 1. - abs(float(k)) * .22; v += textureLod(tRuido, (Q + B * float(k) * 3.1) / 14.3, l1).g * g; f += textureLod(tRuido, (Q + B * float(k) * .95) / 4.2, l2).b * g; } v /= 4.36; f /= 4.36;
        float masa = textureLod(tRuido, Q / 233. + .2, 0.).g * .62 + textureLod(tRuido, Q / 71., 0.).b * .38; masa = smoothstep(.44, .66, masa + w.g * .22) * smoothstep(0., .10, w.g); tau = masa * smoothstep(.36, .68, v * .68 + f * .32) * (.30 + .75 * w.g); tau = mix(tau, masa * .22, smoothstep(2., 9., fp));
    } else { float masa = textureLod(tRuido, Q / 119. + .55, 0.).g * .6 + textureLod(tRuido, Q / 37., 0.).b * .4; masa = smoothstep(.50, .64, masa + w.g * .06) * (1. - smoothstep(.45, .8, w.r)) * smoothstep(0., .10, w.g); if (masa <= 0.) return vec4(0); float v = textureLod(tRuido, Q / 5.3, lodR(fp, 5.3)).b * .72 + textureLod(tRuido, Q / 2.1 + .3, lodR(fp, 2.1)).b * .28; tau = mix(smoothstep(.43, .60, v) * 1.7, .5, smoothstep(.5, 2.5, fp)) * masa; }
    if (tau < .003) return vec4(0); float a = 1. - exp(-tau / mu); vec3 E = transSol(p, uSol.xyz) * sol; return vec4((E * fina(c) + am) * a, a);
}
