// Lo calado de los edificios: barandas, escaleras de incendio, alambrados y ropa tendida. Lo usan el dibujo y la sombra, para que la sombra tenga los mismos agujeros.
uint mz(uint a, uint b) { uint h = a * 0x9E3779B1u ^ b * 0x85EBCA77u; h ^= h >> 15; h *= 0x2C1B3C6Du; h ^= h >> 12; h *= 0x297A2D39u; return h ^ h >> 15; }
float al(uint h, uint k) { return float(mz(h, k) & 0xffffu) / 65535.; }
float barra(float x, float hw, float f) { return clamp((hw - abs(x)) / f + .5, 0., 1.) * min(1., 2. * hw / f); }
float barras(float x, float p, float hw, float f) { return mix(barra((fract(x / p) - .5) * p, hw, f), 2. * hw / p, smoothstep(.35, .9, f / p)); } // de lejos: lo que tapan en promedio
// Cuanto tapa una reja (0..1). q: dibujo (los mismos numeros que en sim/mundo_fachadas.cpp); m: metros desde abajo a la izquierda; tam: ancho y alto; f: metros por punto
float reja(uint q, vec2 m, vec2 tam, vec2 f) {
    uint p = q & 15u; f = max(f, vec2(1e-4)); if (p == 4u) return max(max(barras(m.x, .034, .0045, f.x), barras(m.y, .10, .005, f.y)), .22); // piso de rejilla
    if (p == 5u) { if (tam.y > tam.x) { m = m.yx; tam = tam.yx; f = f.yx; } float bo = min(m.y, tam.y - m.y); return max(barras(m.x, .25, tam.y < .45 ? .014 : .085, f.x), clamp((.03 - bo) / f.y + .5, 0., 1.) * min(1., .06 / f.y)); } // peldanos, o escalera de mano
    float c = max(barra(tam.y - .024 - m.y, .024, f.y), barra(m.y - .07, .016, f.y)), s = tam.x / max(1., floor(tam.x / 1.6 + .5)); c = max(c, barra((fract(m.x / s + .5) - .5) * s, .022, f.x)); if (p == 1u) return max(c, .30); // vidrio
    if (p == 2u) return max(c, barras(m.y, .15, .008, f.y)); float n = max(1., floor(tam.x / (p == 6u ? .13 : .115) + .5)), px = tam.x / n, v = barras(m.x, px, p == 6u ? .024 : .0085, f.x);
    if (p == 3u) { float fm = max(f.x, f.y), k = 1. - smoothstep(.03, .10, fm), r = px * .82; vec2 z = vec2((fract(m.x / (2. * px)) - .5) * 2. * px, m.y); vec2 a = z - vec2(0, tam.y * .72), b = z - vec2(0, tam.y * .30); float d = min(abs(length(a) - r), min(abs(length(b) - r), abs(length(b) - r * .45))); v = max(v * (abs(m.y - tam.y * .72) < r || abs(m.y - tam.y * .30) < r ? .35 : 1.), mix(.30, clamp((.009 - d) / fm + .5, 0., 1.), k)); } // forja
    return max(c, v); }
// Ropa en una soga. c: color de la prenda
float ropa(uint q, vec2 m, vec2 tam, float f, out vec3 c) {
    float n = max(1., floor(tam.x / .50 + .5)), an = tam.x / n, i = floor(clamp(m.x / an, 0., n - 1.)), x = m.x - (i + .5) * an, y = tam.y - m.y; uint h = mz(q * 97u + 13u, uint(i)); float t = al(h, 1u), d; vec3 k = vec3(al(h, 2u), al(h, 3u), al(h, 4u)); float g = dot(k, vec3(.33)); c = al(h, 5u) < .35 ? vec3(.68, .67, .64) : clamp(mix(vec3(g), k, .95) * .52, .02, .7); c *= .86 + .14 * sin(x * 60. + g * 9.);
    if (t < .42) d = min(max(abs(x) - .18, y - .56), max(abs(x) - .23 + y * .3, y - .19)); else if (t < .70) d = max(abs(x) - .20, y - .72); else if (t < .90) d = max(max(abs(x) - .15, y - .78), y > .24 ? .012 - abs(x) : -1.); else d = 1.; d = max(d, -y); return max(clamp(.5 - d / max(f, 1e-4), 0., 1.), barra(y - .006, .005, f)); }
