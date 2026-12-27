// Mantos delgados de nube, compartidos entre la imagen (nubes.fs.glsl) y la sonda de reflejos. Va despues de atm.glsl y nube.glsl. sol: luz principal; am: luz del cielo que reciben, en las mismas unidades.
float hg(float c, float g) { return .0795775 * (1. - g * g) / pow(1. + g * g - 2. * g * c, 1.5); }
float fina(float c) { return hg(c, .74) * .55 + hg(c, -.12) * .55 + .085; }
// Foto de cirros en celdas, girada segun las bandas del clima: 0 lo mas ralo, 1 lo mas tupido. g: direccion ya girada; n: celdas; esc: fotos por radio del planeta.
float hebras(vec3 g, float n, float esc, float fp) {
    Celdas k = mosaico(g, n); vec3 p = k.w * k.w; p /= p.x + p.y + p.z; float D = 0., l = max(0., log2(max(fp, 1e-4) * 1024. * esc / RB)); for (int j = 0; j < 3; j++) { if (p[j] < .004) continue; vec3 c = k.c[j], h = azarC(k.h[j]); vec2 b = textureLod(tClima, c, 4.).ba * 2. - 1.; D += p[j] * textureLod(tNubD, vec3(uvCelda(g, c, .5 * atan(b.y, b.x + 1e-4) + (h.x - .5) * .35, h.yz, esc), 5.), l).r; }
    return clamp(.5 + (D - .5) / length(p), 0., 1.);
}
// Manto delgado a la altura A: 0 cirros en hebras que siguen las bandas del clima, 1 altocumulos en celdas.
vec4 manto(vec3 ck, vec3 d, float r, float A, int tipo, float fin, float px, float c, vec3 sol, vec3 am, out float t) {
    vec2 e = esfera(ck, d, RB + A); t = r < RB + A ? e.y : e.x; if (t <= 0. || t > fin) return vec4(0); float lu = 1.; vec3 p = ck + d * t, u = normalize(p), Q = giraN(p); float fp = t * px, mu = max(abs(dot(d, u)), .10), tau; vec4 w = clima(u, fp); Q.x += uNube.z * 1.7;
    if (tipo == 0) {
        // cuanto cielo tapan depende del dia; la forma sale de una foto de cirros a tres escalas, con las hebras a lo largo de las bandas del clima
        float n = textureLod(tRuido, Q / 233. + .2, 0.).g * .62 + textureLod(tRuido, Q / 71., 0.).b * .38, T0 = mix(.62, .34, sqrt(clamp(w.g, 0., 1.))), masa = smoothstep(T0, T0 + .20, n) * smoothstep(0., .08, w.g); if (masa <= 0.) return vec4(0); vec3 g = Q / (RB + A); float h = hebras(g, 48., RB / 380., fp), pe = 1.;
        if (fp < .30) { float k = 1. - smoothstep(.12, .30, fp); h += (hebras(g, 230., RB / 78., fp) - .5) * .75 * k; pe += .45 * k; } if (fp < .06) { float k = 1. - smoothstep(.022, .06, fp); h += (hebras(g, 1150., RB / 15., fp) - .5) * .50 * k; pe += .20 * k; } h = .5 + (h - .5) / sqrt(pe);
        tau = masa * pow(clamp((h - .62 + .50 * masa) / .92, 0., 1.), 1.6) * (.42 + 1.1 * w.g); tau = mix(tau, masa * (.06 + .16 * w.g), smoothstep(3., 12., fp));
    } else { float masa = textureLod(tRuido, Q / 119. + .55, 0.).g * .6 + textureLod(tRuido, Q / 37., 0.).b * .4; masa = smoothstep(.50, .64, masa + w.g * .06) * (1. - smoothstep(.45, .8, w.r)) * smoothstep(0., .10, w.g); if (masa <= 0.) return vec4(0); float v = textureLod(tRuido, Q / 5.3, lodR(fp, 5.3)).b * .72 + textureLod(tRuido, Q / 2.1 + .3, lodR(fp, 2.1)).b * .28; float lj = smoothstep(.5, 2.5, fp); tau = mix(smoothstep(.43, .60, v) * 1.7, .5, lj) * masa;
        if (lj < 1. && masa > .02) { // cada copo tiene bulto: del lado del Sol brilla, del otro y en el medio, donde es gordo, queda gris
            vec3 su = uSol.xyz - u * dot(uSol.xyz, u); su = giraN(su / max(length(su), .15)); vec3 q1 = Q + su * .13, q2 = Q + su * .34; float a1 = smoothstep(.40, .64, textureLod(tRuido, q1 / 5.3, lodR(fp, 5.3)).b * .72 + textureLod(tRuido, q1 / 2.1 + .3, lodR(fp, 2.1)).b * .28), a2 = smoothstep(.40, .64, textureLod(tRuido, q2 / 5.3, lodR(fp, 5.3)).b * .72 + textureLod(tRuido, q2 / 2.1 + .3, lodR(fp, 2.1)).b * .28), a0 = smoothstep(.40, .64, v);
            lu = mix(1., clamp(1.18 + (a0 - a1) * .85 + (a0 - a2) * .55 - a0 * a0 * .62, .34, 1.45), 1. - lj); } }
    tau *= smoothstep(.2, tipo == 0 ? 4.5 : 2.2, t); if (tau < .003) return vec4(0); /* al lado de la camara no hay lamina: el manto tiene su espesor y se lo atraviesa de a poco */ float a = 1. - exp(-tau / mu); vec3 E = transSol(p, uSol.xyz) * sol; return vec4((E * fina(c) * lu + am * (.35 + .65 * min(lu, 1.))) * a, a);
}
