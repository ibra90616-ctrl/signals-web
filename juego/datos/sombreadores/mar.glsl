// Mar: olas al azar sumadas a todas las escalas (src/gfx/mar.cpp). Va despues de comun.glsl.
layout(binding = 36) uniform sampler2DArray tOla; layout(binding = 15) uniform sampler3D tRuido; // rg: pendiente, b: altura, a: filo de la cresta; todo en desvios, de -4 a 4
uniform vec4 uOlaM[18], uOlaB[9], uOlaL[8], uOlaR; // por muestra: matriz entera y corrimiento; por octava: largo (m) y pendiente cuadratica; ondas largas: numero de onda, fase, pendiente; resto sin dibujar y viento
// Lo liso y lo rizado: rachas, remolinos y manchas de aceite, de 100 km a 400 m. Es lo que se le ve al mar en el brillo del Sol desde orbita. Multiplica la pendiente cuadratica. fp: lado del pixel (km). El corrimiento grande (w) se achica en las manchas chicas: con el ruido en 8 bits salta de a 235 m y se verian escalones.
float rizado(vec3 u, float fp) {
    float S = float(textureSize(tRuido, 0).x); vec3 q = u * uUp.w; vec4 A = textureLod(tRuido, q / 151., log2(max(fp / 151. * S, 1.))); vec3 w = (A.rgb - .5) * vec3(60., 60., 40.), w1 = vec3(0); float s = (A.g - .48) * 1.9, a = 1., l = 47.;
    for (int i = 0; i < 4; i++) { float k = 1. - smoothstep(l * .02, l * .08, fp); if (k <= 0.) break; vec4 B = textureLod(tRuido, (q + w * min(1., l * .08) + w1) / l + .37 * float(i), log2(max(fp / l * S, 1.))); float f = 1. - abs(B.r * 2. - 1.); f *= f; s += k * a * ((B.g - .48) * 1.7 - (f * f * f * f - .16) * 1.1); w1 += (B.gbr - .5) * l * .30; l *= .29; a *= .78; } return exp2(clamp(s, -2.6, 1.8));
}
// m: metros en el plano; dx, dy: sus derivadas; cal: cuanto se mueve (1 mar abierto, menos en lagunas); prof: hondo (m); riz: rizado. Devuelve pendiente (xy), cresta en desvios (z) y la pendiente cuadratica que no llega a verse (w).
vec4 olas(vec2 m, vec2 dx, vec2 dy, float cal, float prof, float riz) {
    float A = length(dx), B = length(dy), hu = max(min(A, B), max(A, B) / 7.); vec2 g = vec2(0); float rest = uOlaR.x * cal * riz, cr = 0., cn = 1e-9;
    for (int i = 0; i < 8; i++) { vec4 w = uOlaL[i]; float K = length(w.xy), s = w.w * sqrt(cal * tanh(K * prof)), l = 6.2832 / K; vec2 d = w.xy / K; float f = abs(dot(dx, d)) + abs(dot(dy, d)), fa = 1. - smoothstep(l * .05, l * .20, f); rest += .5 * s * s * (1. - fa * fa); if (fa <= 0.) continue; float p = dot(m, w.xy) + w.z; g += d * cos(p) * exp(.5 * sin(p) - .13) * s * fa; }
    for (int j = 0; j < 9; j++) { float l = uOlaB[j].x, ms = uOlaB[j].y * cal * tanh(6.2832 / l * prof) * mix(1., riz, smoothstep(12., 2., l)), fa = 1. - smoothstep(l * .22, l * .75, hu); rest += ms * (1. - fa * fa); if (fa <= 0.) continue; float s = sqrt(ms * .5) * fa * 4.;
        for (int q = 0; q < 2; q++) { vec4 M = uOlaM[j * 2 + q]; vec2 a = M.xy / 1024.; mat2 T = mat2(a.x, -a.y, a.y, a.x); vec4 w = textureGrad(tOla, vec3(T * m + M.zw, float((j + q * 2) % 3)), T * dx, T * dy); g += vec2(M.x * w.x - M.y * w.y, M.y * w.x + M.x * w.y) / length(M.xy) * s; if (j < 5) { cr += (w.z * .65 + w.w * .5) * s; cn += s * s / 16.; } } }
    return vec4(g, cr / sqrt(cn), rest);
}
