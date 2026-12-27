// Nubes de la Tierra: la misma forma sirve para el volumen, para las sombras en el suelo y para verlas de lejos. Alturas y distancias en km.
// uNube = (coseno y seno del giro del mapa del clima, reloj de la evolucion en km, brillo minimo de la noche ya expuesto); uLocal = (direccion del lugar donde manda el tiempo elegido, cuanto se nubla ahi)
#include "mosaico.glsl"
layout(binding = 14) uniform samplerCube tClima; layout(binding = 15) uniform sampler3D tRuido; layout(binding = 30) uniform sampler2DArray tNubD; // detalle fino, de fotos de satelite (herramientas/planetas/nubes_detalle.py)
#define NUB_B uCapa.x
#define NUB_T (uCapa.x + 8.55)
#define NUB_K 24.
#define NUB_CERCA 16.
#define NUB_LEJOS 48. // desde esta altura (km) solo queda la capa de lejos, que sale de fotos de satelite; entra de a poco desde NUB_CERCA: mas arriba el volumen parece pochoclo
vec3 giraN(vec3 d) { return vec3(uNube.x * d.x + uNube.y * d.y, uNube.x * d.y - uNube.y * d.x, d.z); }
float lodR(float fp, float tile) { return log2(max(fp / tile * float(textureSize(tRuido, 0).x), 1.)); }
vec4 climaL(vec3 d, float fp) { // de lejos o para lo grueso: sin deshilachar
    vec4 w = textureLod(tClima, giraN(d), max(0., log2(max(fp, 1e-4) * float(textureSize(tClima, 0).x) / 10008.))); float k = 1. - smoothstep(.016, .070, length(d - uLocal.xyz)); if (k > 0.) { float m = textureLod(tRuido, giraN(d) * RB / 131., lodR(fp, 131.)).g; float ce = max(uLocal.w - 1., 0.); vec2 q = clamp(min(uLocal.w, 1.) * vec2(1. + (m - .48) * 3.2, 1.), 0., 1.); q.x = mix(q.x, 1., min(ce * 2., 1.)) + ce; /* w.r pasa de 1 cuando el manto esta cerrado */ w.rg = mix(w.rg, q, k); } return w;
}
// El mapa real tiene una celda cada 10 km: la forma fina (hileras, celdas, yunques, hebras) sale de fotos de satelite. En cada zona la foto se corta en un umbral: queda tapada la misma fraccion que dice el mapa. g: direccion ya girada.
float nubD = .5, nubX = 0.; // lo ultimo que leyo nubeFina: 0 lo mas ralo del campo, 1 lo mas tupido; y cuanto paso del umbral
float nubeFina(vec4 w, vec3 g, float fp) {
    float M = min(w.r, 1.), ce = clamp(w.r - 1., 0., 1.); nubX = 0.; if (M < .004) return 0.; const float SU[6] = float[6](.22, .22, .26, .24, .36, .40); Celdas k = mosaico(g, 36.); vec3 p = k.w * k.w; p /= p.x + p.y + p.z; float D = 0., su = 0., l = max(0., log2(max(fp, 1e-4) * 2.));
    for (int j = 0; j < 3; j++) { if (p[j] < .004) continue; vec3 c = k.c[j], h = azarC(k.h[j]); vec4 q = textureLod(tClima, c, 3.); float la = abs(c.z), z = float(k.h[j].x & 255u) / 255.; int t = q.g > .40 ? la < .40 ? z < .7 ? 4 : 3 : z < .62 ? 5 : 2 : q.g > .15 ? la < .60 ? z < .4 ? 2 : z < .7 ? 3 : 0 : z < .5 ? 2 : z < .8 ? 5 : 3 : z < .5 ? 0 : z < .8 ? 1 : 3; vec2 b = q.ba * 2. - 1.;
        D += p[j] * textureLod(tNubD, vec3(uvCelda(g, c, t == 5 ? .5 * atan(b.y, b.x + 1e-4) + (h.x - .5) * .5 : h.x * 6.2832, h.yz, RB / 512.), float(t)), l).r; su += p[j] * SU[t]; }
    D = clamp(.5 + (D - .5) / length(p), 0., 1.); nubD = D; float pi = mix(.62, 1., smoothstep(.12, .75, M)), c = clamp(M / pi, 0., 1.), s = mix(su, .5, smoothstep(2., 14., fp)), e = mix(1. + s, -.3 * s, c); nubX = mix(smoothstep(e - s, e + s, D), 1., min(ce * 2.5, 1.) * .92); return nubX * pi + ce; // pi: lo mas tapado que llega a estar; de muy lejos vuelve a ser el promedio
}
// Velo de cirros: las hebras de la foto estiradas a lo largo de las bandas del clima. Devuelve su espesor optico.
float veloL(vec4 w, vec3 g, float fp) {
    float m = smoothstep(.02, .34, w.g + (textureLod(tRuido, g * RB / 611., 0.).g - .48) * .55); if (m <= 0.) return 0.; Celdas k = mosaico(g, 20.); vec3 p = k.w * k.w; p /= p.x + p.y + p.z; float D = 0., l = max(0., log2(max(fp, 1e-4) * 1.05));
    for (int j = 0; j < 3; j++) { if (p[j] < .004) continue; vec3 c = k.c[j], h = azarC(k.h[j]); vec2 b = textureLod(tClima, c, 4.).ba * 2. - 1.; D += p[j] * textureLod(tNubD, vec3(uvCelda(g, c, .5 * atan(b.y, b.x + 1e-4) + (h.x - .5) * .35, h.yz, RB / 960.), 5.), l).r; }
    D = clamp(.5 + (D - .5) / length(p), 0., 1.); return m * pow(clamp((D - .92 + .72 * m) / .95, 0., 1.), 1.5) * 5.5;
}
// Lo que hay en un lugar. b queda con lo nublado que esta el dia en toda la zona: con poco son cumulos sueltos, con mucho un manto
vec4 clima(vec3 d, float fp) { vec4 w = climaL(d, fp); w.b = w.r; w.r = nubeFina(w, giraN(d), fp); return w; }
float cubre(float M) { return 1. - exp(-min(M, 1.) * 2.7); }
float cumulo(vec4 w) { return 1. - smoothstep(.42, .80, w.b); }
float techo(vec4 w) { float M = min(w.r, 1.); return NUB_B + mix(.90 + 1.5 * M, .50 + 3.6 * M * M, cumulo(w)) + 5.6 * smoothstep(.50, .95, M * .6 + w.g * .5); }
// q: punto ya girado; H: altura; fp: lado del pixel a esa distancia; fino: con los bordes en coliflor
float densidad(vec3 q, float H, vec4 w, float fp, bool fino) {
    float c = cubre(w.r); if (c < .02) return 0.; float T = techo(w), h = (H - NUB_B) / (T - NUB_B); if (h < -.12 || h > 1.2) return 0.; q.x += uNube.z;
    float lej = smoothstep(.5, 3., fp), cum = cumulo(w) * (1. - lej); // cum: cumulos sueltos, que son columnas de aire que sube: la forma cambia poco con la altura y se va angostando, asi terminan en cupula. Un manto cerrado, en cambio, es parejo
    vec3 a = vec3(0);
    if (fp < .03) { // de cerca el contorno se arruga en dos escalas, bultos de cien metros y de treinta: sin esto las nubes de arriba parecen globos
        vec4 W = textureLod(tRuido, q / 1.31 + .21, lodR(fp, 1.31)); a = (W.gba - .47) * .42 * (1. - smoothstep(.006, .03, fp)); if (fino && fp < .012) { W = textureLod(tRuido, (q + a) / .33 + .53, lodR(fp, .33)); a += (W.bga - .47) * .13 * (1. - smoothstep(.004, .012, fp)); }
        h += dot(a, q) / ((RB + H) * (T - NUB_B)) * smoothstep(.04, .35, h);
    }
    vec3 qa = q * (1. - mix(.18, .66, cum) * max(H - NUB_B, 0.) / (RB + H)) + a;
    vec4 A = textureLod(tRuido, qa / 17.9 + .37, lodR(fp, 17.9)), B = textureLod(tRuido, qa / 4.7, lodR(fp, 4.7)); /* en vertical cambia mas despacio */ float s = (A.r * .19 + A.g * .19 + B.r * .384 + B.g * .149 + B.b * .087 - .43) / .327; // 0..1 con media .54
    h += ((A.b - .48) * .55 + (B.g - .48) * .45) / (T - NUB_B) * (1. - h); if (h < 0.) return 0.; float cima = max(h - .72, 0.) * 3.6; // la base sube y baja un poco
    float T0 = .90 - .70 * c - 1.1 * clamp(w.r - 1., 0., .8), x = clamp((s - T0 + .10 * (1. - h) * (1. - h) - mix((1. - T0) * .62 * h * h, .92 * h * sqrt(h), cum) - (1. - T0) * 2.2 * cima * cima) / .30, 0., 1.); x = mix(x, c * .55 * (1. - h * h), lej) * smoothstep(0., .07, h);
    if (!fino || x <= 0. || fp > .35) return x; vec4 C = textureLod(tRuido, q / 2.13 + .6, lodR(fp, 2.13)); float er = C.g * .50 + C.b * .32 + C.a * .18, cer = 1. - smoothstep(.004, .026, fp); if (fp < .03) { vec4 D = textureLod(tRuido, q / .47, lodR(fp, .47)); er = mix(er, D.g * .5 + D.b * .3 + D.a * .2, mix(.30, .46, cer) * smoothstep(.03, .012, fp)); }
    er = clamp((mix(er, 1. - er, smoothstep(.02, .20, h) * .9) - .30) / .36, 0., 1.); return clamp((x - er * .95 * (1. - x * .70) - .06 * cer) * mix(1.7, 6., cer), 0., 1.); // de cerca el borde es nitido: en una nube real pasa de nada a blanco en pocos metros
}
// Cuanto Sol deja pasar la columna de nube que hay hacia el (pk en km): para las sombras en el suelo.
float sombraNube(vec3 pk, vec3 s, float fp) {
    float r = length(pk); if (r > RB + NUB_B + 2.1) return 1.; float hs = max(NUB_B + .7, r - RB + .05); vec2 e = esfera(pk, s, RB + hs); if (e.y <= 0.) return 1.; vec3 p = pk + s * e.y; vec4 w = clima(p / length(p), fp); float c = cubre(w.r); if (c < .02) return 1.;
    float T = techo(w) - NUB_B, f = max(fp, .012 + e.y * .0055), od = 0.; const float A[3] = float[3](.17, .40, .70); // tres alturas de la nube sobre el mismo rayo: el borde sale rasgado y mas claro donde la nube es fina
    for (int i = 0; i < 3; i++) { float h = NUB_B + T * A[i]; if (h < r - RB + .02) continue; vec2 g = esfera(pk, s, RB + h); if (g.y <= 0.) continue; vec3 x = pk + s * g.y; od += densidad(giraN(x), h, w, f, i == 1); }
    od *= NUB_K * T / 3.; float lo = .23 * (1. - clamp(w.r * 2. - 2., 0., 1.)); return mix(1., lo + (1. - lo) * exp(-od * .45), smoothstep(-.02, .10, dot(p, s) / length(p)));
}
