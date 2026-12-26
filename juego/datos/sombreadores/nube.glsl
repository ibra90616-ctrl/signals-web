// Nubes de la Tierra: la misma forma sirve para el volumen, para las sombras en el suelo y para verlas de lejos. Alturas y distancias en km.
// uNube = (coseno y seno del giro del mapa del clima, reloj de la evolucion en km, brillo minimo de la noche ya expuesto); uLocal = (direccion del lugar donde manda el tiempo elegido, cuanto se nubla ahi)
layout(binding = 14) uniform samplerCube tClima; layout(binding = 15) uniform sampler3D tRuido;
#define NUB_B uCapa.x
#define NUB_T (uCapa.x + 8.55)
#define NUB_K 24.
vec3 giraN(vec3 d) { return vec3(uNube.x * d.x + uNube.y * d.y, uNube.x * d.y - uNube.y * d.x, d.z); }
float lodR(float fp, float tile) { return log2(max(fp / tile * float(textureSize(tRuido, 0).x), 1.)); }
vec4 climaL(vec3 d, float fp) { // de lejos o para lo grueso: sin deshilachar
    vec4 w = textureLod(tClima, giraN(d), max(0., log2(max(fp, 1e-4) * float(textureSize(tClima, 0).x) / 10008.))); float k = 1. - smoothstep(.016, .070, length(d - uLocal.xyz)); if (k > 0.) { float m = textureLod(tRuido, giraN(d) * RB / 131., lodR(fp, 131.)).g; w.rg = mix(w.rg, clamp(uLocal.w * vec2(1. + (m - .48) * 3.2, 1.), 0., 1.), k); } return w;
}
vec4 clima(vec3 d, float fp) { // el mapa real tiene una celda cada 10 km: el ruido le deshilacha los bordes
    if (fp < 6.) { vec4 q = textureLod(tRuido, giraN(d) * RB / 43., lodR(fp, 43.)), q2 = textureLod(tRuido, giraN(d) * RB / 11.7 + .3, lodR(fp, 11.7)); d = normalize(d + ((q.gba - .478) * .0052 + (q2.gba - .478) * .0016) * (1. - smoothstep(2., 6., fp))); } return climaL(d, fp);
}
float cubre(float M) { return 1. - exp(-M * 2.7); }
float techo(vec4 w) { return NUB_B + .90 + 1.5 * w.r + 5.6 * smoothstep(.50, .95, w.r * .6 + w.g * .5); }
// q: punto ya girado; H: altura; fp: lado del pixel a esa distancia; fino: con los bordes comidos en coliflor
float densidad(vec3 q, float H, vec4 w, float fp, bool fino) {
    float c = cubre(w.r); if (c < .02) return 0.; float T = techo(w), h = (H - NUB_B) / (T - NUB_B); if (h < -.12 || h > 1.) return 0.; q.x += uNube.z;
    vec3 qa = q * (1. - .18 * max(H - NUB_B, 0.) / (RB + H)); vec4 A = textureLod(tRuido, qa / 17.9 + .37, lodR(fp, 17.9)), B = textureLod(tRuido, qa / 4.7, lodR(fp, 4.7)); /* en vertical cambia un poco mas despacio */ float s = (A.r * .19 + A.g * .19 + B.r * .384 + B.g * .149 + B.b * .087 - .43) / .327; // 0..1 con media .54
    h += ((A.b - .48) * .55 + (B.g - .48) * .45) / (T - NUB_B) * (1. - h); if (h < 0.) return 0.; // la base sube y baja un poco
    float T0 = .90 - .70 * c, x = clamp((s - T0 + .10 * (1. - h) * (1. - h) - (1. - T0) * .62 * h * h) / .30, 0., 1.), lej = smoothstep(.5, 3., fp); x = mix(x, c * .55 * (1. - h * h), lej) * smoothstep(0., .07, h);
    if (!fino || x <= 0. || fp > .35) return x; vec4 C = textureLod(tRuido, q / 2.13 + .6, lodR(fp, 2.13)); float er = C.g * .50 + C.b * .32 + C.a * .18; if (fp < .03) { vec4 D = textureLod(tRuido, q / .47, lodR(fp, .47)); er = mix(er, D.g * .5 + D.b * .3 + D.a * .2, .30 * smoothstep(.03, .012, fp)); }
    er = clamp((mix(er, 1. - er, smoothstep(.40, .05, h) * .8) - .32) / .32, 0., 1.); return clamp((x - er * .80 * (1. - x * .70)) * 1.7, 0., 1.);
}
// Cuanto Sol deja pasar la columna de nube que hay hacia el (pk en km): para las sombras en el suelo.
float sombraNube(vec3 pk, vec3 s, float fp) {
    float r = length(pk); if (r > RB + NUB_B + 2.1) return 1.; float hs = max(NUB_B + .7, r - RB + .05); vec2 e = esfera(pk, s, RB + hs); if (e.y <= 0.) return 1.; vec3 p = pk + s * e.y; vec4 w = clima(p / length(p), fp); float c = cubre(w.r); if (c < .02) return 1.;
    float f = max(fp, .03 + e.y * .009), d = densidad(giraN(p), hs, w, f, false), T = techo(w) - NUB_B; float od = d * NUB_K * T * .5; return mix(1., .16 + .84 * exp(-od * .5), smoothstep(-.02, .10, dot(p, s) / length(p)));
}
