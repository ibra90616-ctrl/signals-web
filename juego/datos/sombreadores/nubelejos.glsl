// Las nubes vistas desde muy arriba: una capa con relieve, a resolucion completa. Radiancia premultiplicada y transmitancia. sol: luz principal en las unidades que pide quien llama; noche: minimo de noche, en esas mismas unidades. Va despues de atm.glsl y nube.glsl. d: rayo; fin: hasta donde se ve (km); px: radianes por pixel.
// Devuelve el espesor optico; H: techo en km sobre la base (las tormentas llegan mucho mas arriba).
float capaL(vec3 u, float fp, out float H) {
    vec4 w = climaL(u, fp); vec3 g = giraN(u); nubeFina(w, g, fp); float x = nubX, D = nubD; if (x < .002) { H = 0.; return 0.; }
    if (fp < .5) { float k = smoothstep(.5, .12, fp), r = textureLod(tRuido, g * RB / 7.3, lodR(fp, 7.3)).g * .6 + textureLod(tRuido, g * RB / 2.6 + .4, lodR(fp, 2.6)).b * .4 - .46; x = clamp(x + (1.12 - x) * min(x * 3., 1.) * r * 3. * k, 0., 1.); D = clamp(D + r * k, 0., 1.); } // mas cerca, coliflor de menos de medio kilometro
    float G = smoothstep(.10, .92, w.r), t = smoothstep(.35, .80, w.r * .45 + w.g * .7); H = pow(x, .6) * (.55 + 1.1 * D + t * (2. + 3.5 * D)); return mix(7., 46., G) * pow(x, 2.4) * exp(mix(3.6, 2.4, G) * (D - .70));
}
vec4 nubeLejos(vec3 ck, vec3 d, float fin, float px, vec3 sol, vec3 noche, out float t) {
    vec3 s = uSol.xyz; t = esfera(ck, d, RB + NUB_B + 1.4).x; if (t <= 0. || t > fin + 60.) return vec4(0, 0, 0, 1); vec3 u = normalize(ck + d * t); float fp = t * px, dv = max(abs(dot(d, u)), .10), H, od = capaL(u, fp / sqrt(dv), H), ve = veloL(climaL(u, fp), giraN(u), fp) / dv; if (od + ve < .01) return vec4(0, 0, 0, 1);
    float mu = dot(u, s), se = sqrt(max(1. - mu * mu, 1e-4)), ta = max(mu, .01) / se, gr = 0., so = 1.; vec3 h = (s - u * mu) / se;
    for (int i = 0; i < 2; i++) { float q = max(fp * (i == 0 ? 1.4 : 4.), i == 0 ? .9 : 3.6), Y; capaL(normalize(u + h * q / RB), fp, Y); Y -= H; if (i == 0) gr = clamp(Y / q, -2., 2.); so *= 1. - .70 * smoothstep(0., .8, Y - q * ta); } // pendiente hacia el Sol y sombra de lo que tiene delante
    od *= mix(1., 1.9, smoothstep(.75, .15, dv)); float R = .93 * od / (od + 8.5), nl = clamp((mu - gr * se) / sqrt(1. + gr * gr), 0., 1.); vec3 E = transSol(u * (RB + NUB_B + H), s) * sol; // dos corrientes, con g = .85
    vec4 o = vec4((E / PI * mix(max(mu, 0.), nl, .30 + .45 * R) * so + vec3(.022, .034, .054) * smoothstep(-.12, .40, mu) * sol + noche) * R, (1. - R) * exp(-.07 * od));
    if (ve > .004) { float q = .93 * ve / (ve + 9.); o.rgb = o.rgb * (1. - q) * exp(-.05 * ve) + (transSol(u * (RB + 10.), s) * sol * (max(mu, 0.) * .85 + .03) / PI + noche) * q; o.a *= (1. - q) * exp(-.05 * ve); } return o; // los cirros van por encima
}
