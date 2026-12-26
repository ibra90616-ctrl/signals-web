// Detalle real del suelo de la Tierra (herramientas/planetas/suelo_detalle.py, src/gfx/suelodet.cpp). El planeta se reparte en celdas de unos 50 km y cada una muestra un pedazo de la foto y del relieve del paisaje que le toca; el detalle de cerca usa sus propias celdas, de 12 km.
// Las celdas y los relieves son los mismos que usa la fisica (soilH() en src/sim/terrain.cpp): lo que se ve es lo que se pisa.
#include "mosaico.glsl"
layout(binding = 31) uniform sampler2DArray tSueL; layout(binding = 32) uniform sampler2DArray tSueC; layout(binding = 33) uniform sampler2DArray tSueP; layout(binding = 34) uniform samplerCube tPend; layout(binding = 35) uniform samplerCube tPais;
uniform float uSueOk; uniform vec4 uSue[16]; // de cada paisaje: rango del color de lejos y de cerca, pendiente maxima de su relieve y aspereza del lugar de donde salio
struct Fino { vec3 col; float agua; vec3 pend; float nieve; }; // col: por cuanto se multiplica el color del mapa (en logaritmo); agua: rios y lagos que el mapa no llega a tener; pend: lo que le falta a la malla (metros por metro); nieve: altura desde la que hay nieve todo el ano (m)
void ejesCelda(vec3 c, float an, out vec3 u, out vec3 v) { vec3 e = normalize(abs(c.z) < .985 ? vec3(-c.y, c.x, 0.) : vec3(0., -c.z, c.y)), n = cross(c, e); float ca = cos(an), sa = sin(an); u = e * ca + n * sa; v = e * sa - n * ca; }
vec2 pendP(vec2 t) { t = t * 2. - 1.0039; return t * abs(t); }
// g: direccion; gx, gy: cuanto cambia de un pixel al de al lado; asp: aspereza del relieve grueso aca (m); paso: distancia entre vertices de la malla (m); urb: cuanto hay de ciudad
Fino sueloFino(vec3 g, vec3 gx, vec3 gy, float asp, float paso, float urb) {
    Fino o = Fino(vec3(0), 0., vec3(0), 0.); float fp = max(length(gx), length(gy)) * uUp.w, lm = log2(max(paso, 1.) * .014), lg = log2(max(paso, 1.) * 1.4 * float(textureSize(tPend, 0).x) / 1.00075e7); // fp: lado del pixel en km
    if (lg > -.6) { vec2 s = pendP(textureGrad(tPend, g, gx, gy).rg) - pendP(textureLod(tPend, g, max(lg, 0.)).rg); vec3 e = normalize(vec3(-g.y, g.x, 0.) + vec3(1e-7, 0., 0.)); o.pend = (e * s.x + cross(g, e) * s.y) * smoothstep(-.6, .4, lg); }
    Celdas k = mosaico(g, 140.); vec3 p = k.w * k.w; p /= p.x + p.y + p.z; for (int j = 0; j < 3; j++) o.nieve += textureLod(tPais, k.c[j], 0.).b * 8160. * p[j]; float fl = 1. - smoothstep(6., 24., fp); if (fl <= 0.) return o; float nl = fl / length(p); bool re = lm > .02; float K = uUp.w / 102.4;
    for (int j = 0; j < 3; j++) { if (p[j] < .004) continue; vec3 c = k.c[j], h = azarC(k.h[j]), u, v; vec4 q = textureLod(tPais, c, 0.); int t = int(q.r * 255. + .5); ejesCelda(c, h.x * 6.2832, u, v); vec2 x = vec2(dot(g, u), dot(g, v)) * K + h.yz, dx = vec2(dot(gx, u), dot(gx, v)) * K, dy = vec2(dot(gy, u), dot(gy, v)) * K; vec4 a = textureGrad(tSueL, vec3(x, float(t)), dx, dy); vec3 b = (a.rgb * 2. - 1.) * uSue[t].x * q.g * 1.35;
        if (urb > .01) { vec4 z = textureGrad(tSueL, vec3(x, 15.), dx, dy); b = mix(b, (z.rgb * 2. - 1.) * uSue[15].x, urb); a.a = mix(a.a, z.a, urb); } o.col += b * p[j] * nl; o.agua += a.a * p[j];
        if (re) { vec2 s = (textureGrad(tSueP, vec3(x, float(t)), dx, dy).rg - textureLod(tSueP, vec3(x, float(t)), lm).rg) * 2. * uSue[t].z * min(asp / uSue[t].w, 1.5) * p[j] * nl; o.pend += u * s.x + v * s.y; } }
    float fc = 1. - smoothstep(.05, .16, fp); if (fc <= 0.) return o; k = mosaico(g, 1120.); p = k.w * k.w; p /= p.x + p.y + p.z; nl = fc / length(p); K = uUp.w / 12.8; float ag = 0.;
    for (int j = 0; j < 3; j++) { if (p[j] < .004) continue; vec3 c = k.c[j], h = azarC(k.h[j]), u, v; vec4 q = textureLod(tPais, c, 0.); int t = int(q.r * 255. + .5); ejesCelda(c, h.x * 6.2832, u, v); vec2 x = vec2(dot(g, u), dot(g, v)) * K + h.yz, dx = vec2(dot(gx, u), dot(gx, v)) * K, dy = vec2(dot(gy, u), dot(gy, v)) * K; vec4 a = textureGrad(tSueC, vec3(x, float(t)), dx, dy); vec3 b = (a.rgb * 2. - 1.) * uSue[t].y * q.g * 1.35;
        if (urb > .01) { vec4 z = textureGrad(tSueC, vec3(x, 15.), dx, dy); b = mix(b, (z.rgb * 2. - 1.) * uSue[15].y, urb); a.a = mix(a.a, z.a, urb); } o.col += b * p[j] * nl; ag += a.a * p[j]; }
    o.agua = max(o.agua, ag * fc); return o;
}
