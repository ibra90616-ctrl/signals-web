// Mar: olas al azar sumadas a todas las escalas (src/gfx/mar.cpp). Va despues de comun.glsl.
layout(binding = 36) uniform sampler2DArray tOla; layout(binding = 15) uniform sampler3D tRuido; // rg: pendiente, b: altura, a: filo de la cresta; todo en desvios, de -4 a 4
uniform vec4 uOlaM[18], uOlaB[9], uOlaL[8], uOlaR; // por muestra: matriz entera y corrimiento; por octava: largo (m) y pendiente cuadratica; ondas largas: numero de onda, fase, pendiente; resto sin dibujar, viento, y altura de las olas que llegan a una costa abierta (m)
// Lo liso y lo rizado: rachas, remolinos y manchas de aceite, de 100 km a 400 m. Es lo que se le ve al mar en el brillo del Sol desde orbita. Multiplica la pendiente cuadratica. fp: lado del pixel (km). El corrimiento grande (w) se achica en las manchas chicas: con el ruido en 8 bits salta de a 235 m y se verian escalones.
float rizado(vec3 u, float fp) {
    float S = float(textureSize(tRuido, 0).x); vec3 q = u * uUp.w; vec4 A = textureLod(tRuido, q / 151., log2(max(fp / 151. * S, 1.))); vec3 w = (A.rgb - .5) * vec3(60., 60., 40.), w1 = vec3(0); float s = (A.g - .48) * 1.9, a = 1., l = 47.;
    for (int i = 0; i < 4; i++) { float k = 1. - smoothstep(l * .02, l * .08, fp); if (k <= 0.) break; vec4 B = textureLod(tRuido, (q + w * min(1., l * .08) + w1) / l + .37 * float(i), log2(max(fp / l * S, 1.))); float f = 1. - abs(B.r * 2. - 1.); f *= f; s += k * a * ((B.g - .48) * 1.7 - (f * f * f * f - .16) * 1.1); w1 += (B.gbr - .5) * l * .30; l *= .29; a *= .78; } return exp2(clamp(s, -2.6, 1.8));
}
// m: metros en el plano; dx, dy: sus derivadas; cal: cuanto se mueve (1 mar abierto, menos en lagunas); prof: hondo (m); riz: rizado; lar: que parte de las ondas largas llega hasta aca. Devuelve pendiente (xy), cresta en desvios (z) y la pendiente cuadratica que no llega a verse (w).
vec4 olas(vec2 m, vec2 dx, vec2 dy, float cal, float prof, float riz, float lar) {
    float A = length(dx), B = length(dy), hu = max(min(A, B), max(A, B) / 7.); vec2 g = vec2(0); float rest = uOlaR.x * cal * riz, cr = 0., cn = 1e-9;
    for (int i = 0; i < 8; i++) { vec4 w = uOlaL[i]; float K = length(w.xy), s = w.w * lar * sqrt(cal * tanh(K * prof)), l = 6.2832 / K; vec2 d = w.xy / K; float f = abs(dot(dx, d)) + abs(dot(dy, d)), fa = 1. - smoothstep(l * .05, l * .20, f); rest += .5 * s * s * (1. - fa * fa); if (fa <= 0.) continue; float p = dot(m, w.xy) + w.z; g += d * cos(p) * exp(.5 * sin(p) - .13) * s * fa; }
    for (int j = 0; j < 9; j++) { float l = uOlaB[j].x, ms = uOlaB[j].y * cal * tanh(6.2832 / l * prof) * mix(1., riz, smoothstep(12., 2., l)) * mix(1., lar * lar, smoothstep(4., 20., l)), fa = 1. - smoothstep(l * .22, l * .75, hu); rest += ms * (1. - fa * fa); if (fa <= 0.) continue; float s = sqrt(ms * .5) * fa * 4.;
        for (int q = 0; q < 2; q++) { vec4 M = uOlaM[j * 2 + q]; vec2 a = M.xy / 1024.; mat2 T = mat2(a.x, -a.y, a.y, a.x); vec4 w = textureGrad(tOla, vec3(T * m + M.zw, float((j + q * 2) % 3)), T * dx, T * dy); g += vec2(M.x * w.x - M.y * w.y, M.y * w.x + M.x * w.y) / length(M.xy) * s; if (j < 5) { cr += (w.z * .65 + w.w * .5) * s; cn += s * s / 16.; } } }
    return vec4(g, cr / sqrt(cn), rest);
}
// ---------- Olas con relieve ----------
// Lo que comparten la malla (terreno.vs.glsl) y el dibujo (terreno.fs.glsl). x: metros hasta la orilla; h: hondo (m); mue: cuanto oleaje entra (0 darsena cerrada, 1 costa abierta); H: altura de las olas antes de romper (m).
#define OLA_S 8.
float rq(vec2 p, float per) { vec2 i = floor(p), f = fract(p), a = mod(i, per), b = mod(i + 1., per); f = f * f * (3. - 2. * f); return mix(mix(hash2(a), hash2(vec2(b.x, a.y)), f.x), mix(hash2(vec2(a.x, b.y)), hash2(b), f.x), f.y); }
float entra(float mue, float x) { return mue * mix(.12, 1., smoothstep(4., 75., x)); } // las ondas largas se van apagando donde ya manda la rompiente
// Altura de las olas de mar abierto en un vertice; d: separacion entre vertices. La misma suma que olas(), con lo que la malla puede dibujar
float alturaOlas(vec2 m, float h, float cal, float lar, float d) {
    float z = 0.; for (int i = 0; i < 8; i++) { vec4 w = uOlaL[i]; float K = length(w.xy), fa = smoothstep(4.5, 9., 6.2832 / (K * d)); if (fa <= 0.) continue; z += 2. * fa * w.w * lar * sqrt(cal * tanh(K * h)) / K * (exp(.5 * sin(dot(m, w.xy) + w.z) - .13) - .934); }
    for (int j = 0; j < 3; j++) { float l = uOlaB[j].x, fa = smoothstep(4.5, 9., l / d); if (fa <= 0.) break; float s = sqrt(uOlaB[j].y * .5 * cal * tanh(6.2832 / l * h) * mix(1., lar * lar, smoothstep(4., 20., l))) * fa * 4.; for (int q = 0; q < 2; q++) { vec4 M = uOlaM[j * 2 + q]; vec2 a = M.xy / 1024.; float L = length(M.xy); z += textureLod(tOla, vec3(mat2(a.x, -a.y, a.y, a.x) * m + M.zw, float((j + q * 2) % 3)), max(log2(d * L / 4.) - .6, 0.)).b * s * 15.43 / L; } }
    return z;
}
// La fase, en vueltas: cada entero es una cresta. Sube con el tiempo y mar adentro, segun lo que tarda la ola en llegar por un fondo de arena (1,64 s por m^2/3): a cada linea le sigue otra 8 s despues, y se juntan al acercarse
float faseOla(vec2 m) { return uT.x / OLA_S + ((rq(m / 256. + 3., 4.) - .5) * 4.2 + (rq(m / 64., 16.) - .5) * 1.9 + (rq(m / 16. + 5., 64.) - .5) * .7) * .1591549; }
float tamOla(vec2 m, float n) { n = mod(n, 16.); return .45 + 1.1 * rq(m / 64. + 9. + vec2(n * 7., n * 3.), 16.); } // ninguna es igual a otra, ni pareja de punta a punta
struct Romp { float z, p, a, b, ka, kb, fr; }; // altura del agua; cuanto paso desde la ultima cresta (0..1); alto de la que paso y de la que viene; que tan rotas estan; cara de la que viene
Romp rompe(vec2 m, float f0, float x, float h, float H, float an) { // an: ancho de la cara (m)
    Romp r; x = max(x, .02); float f = f0 + .2054 * pow(x, .6667), n = floor(f), l = max(.62 * h, .004), A = tamOla(m, n) * H, B = tamOla(m, n + 1.) * H, en = smoothstep(90., 62., x); r.p = f - n; r.a = l * tanh(A / l) * en; r.b = l * tanh(B / l) * en; r.ka = smoothstep(.62, 1.05, A / max(h, .01)); r.kb = smoothstep(.62, 1.05, B / max(h, .01));
    float de = clamp(an * .137 / pow(x, .3333), .05, .42), u = .5 + .5 * cos(6.2832 * r.p); u *= u * u; r.fr = smoothstep(1. - de, 1., r.p); r.z = r.a * mix(r.p < .5 ? u : 0., exp(-2.6 * r.p) * (1. - r.fr), r.ka) + r.b * mix(r.p > .5 ? u : 0., r.fr, r.kb) - .28 * mix(r.a, r.b, r.p); return r;
}
// El agua que trepa por la arena cuando la ola llega: sube de golpe, frena y vuelve (tiro vertical sobre el plano inclinado). Alturas sobre el nivel del mar (m)
struct Trepa { float z, R, Ra, q, s; }; // la punta ahora; hasta donde llega esta y hasta donde llego la anterior; en que parte del ida y vuelta va (0..1); segundos desde que llego
Trepa trepa(vec2 m, float f0, float H) { Trepa t; float n = floor(f0), lo = .74 + .52 * rq(m / 4. + 3. + mod(n, 16.) * 5., 256.); t.s = (f0 - n) * OLA_S; t.R = .52 * H * tamOla(m, n) * lo; t.Ra = .52 * H * tamOla(m, n - 1.) * (.74 + .52 * rq(m / 4. + 3. + mod(n - 1., 16.) * 5., 256.)); t.q = t.s / (9.03 * sqrt(max(t.R, .01))); t.z = t.q < 1. ? t.R * 4. * t.q * (1. - t.q) : -.02; return t; }
float lamina(Trepa t, float e) { float d = t.z - e; return d <= 0. ? 0. : d * mix(.30, .11, smoothstep(.35, .65, t.q)) + .022 * smoothstep(0., .04, d) * smoothstep(.75, .2, t.q); } // cuanto mide el agua arriba de la arena; al subir trae un borde
float alturaMar(vec2 m, float h, float x, float mue, float d) { float lar = entra(mue, x), z = alturaOlas(m, h, mix(.30, 1., mue), lar, d); if (x < 90. && mue > .02) { float f0 = faseOla(m), H = uOlaR.z * mue; z += rompe(m, f0, x, h, H, max(2.2, d * 3.)).z * (1. - smoothstep(5., 11., d)) + lamina(trepa(m, f0, H), 0.) * exp(-h * 9.); } return z; }
