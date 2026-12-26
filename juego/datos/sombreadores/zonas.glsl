// Fotos de satelite de las zonas donde hay bases (herramientas/planetas/sitios.py, src/gfx/zonas.cpp): planos tangentes de grueso a fino, con el agua en el cuarto canal. La misma cuenta esta en src/sim/terrain_zonas.cpp.
layout(binding = 37) uniform sampler2DArray tZonA; layout(binding = 38) uniform sampler2DArray tZonB; layout(binding = 39) uniform sampler2DArray tZonD; // D: pendiente del relieve real (este, norte) y cuanto le llega el oleaje del mar abierto
uniform int uNRec; uniform vec4 uRec[24], uRecD[6]; // por recorte: este, norte y arriba con lo que mide la camara sobre cada uno (m); medio lado (m), capa, archivo, radio del planeta (m). D: capa en tZonD (-1: no tiene), con relieve, con oleaje, metros por punto
struct Zona { vec4 c; vec3 k; float ola, kh; vec3 pend; }; // c: color y agua; k: cuanto manda cada fineza (200, 25 y 12,5 m por punto); pend: lo que le falta a la malla (metros por metro); kh: cuanto manda el relieve real
vec2 pendZ(vec2 t) { t = t * 2. - 1.0039; return t * abs(t); }
// P: punto (rel. a la camara); qx, qy: cuanto cambia de un pixel al de al lado; mc: color del mapa del planeta; paso: distancia entre vertices de la malla (m)
Zona zonaReal(vec3 P, vec3 qx, vec3 qy, vec4 mc, float paso) {
    Zona z = Zona(mc, vec3(0), 1., 0., vec3(0)); for (int i = 0; i < uNRec; i++) {
        vec4 E = uRec[i * 4], N = uRec[i * 4 + 1], U = uRec[i * 4 + 2], d = uRec[i * 4 + 3], D = uRecD[i]; float h = dot(P, U.xyz) + U.w; if (h < .9 * d.w) continue; float q = d.w / h / d.x; vec2 x = vec2(dot(P, E.xyz) + E.w, dot(P, N.xyz) + N.w) * q; float m = max(abs(x.x), abs(x.y)); if (m >= .98) continue;
        float w = 1. - smoothstep(.84, .98, m); vec2 t = x * .5 + .5, a = vec2(dot(qx, E.xyz), dot(qx, N.xyz)) * q * .5, b = vec2(dot(qy, E.xyz), dot(qy, N.xyz)) * q * .5; z.c = mix(z.c, d.z < .5 ? textureGrad(tZonA, vec3(t, d.y), a, b) : textureGrad(tZonB, vec3(t, d.y), a, b), w);
        if (d.x > 1e5) z.k.x = w; else if (d.x > 1e4) z.k.y = w; else z.k.z = max(z.k.z, w);
        if (D.x >= 0.) { vec4 g = textureGrad(tZonD, vec3(t, D.x), a, b); if (D.z > .5) z.ola = mix(z.ola, g.b, w); if (D.y > .5) { float l = log2(max(paso, .1) * 1.4 / D.w); vec2 s = (pendZ(g.rg) - pendZ(textureLod(tZonD, vec3(t, D.x), max(l, 0.)).rg)) * smoothstep(-.6, .4, l); z.pend = mix(z.pend, E.xyz * s.x + N.xyz * s.y, w); z.kh = max(z.kh, w); } } }
    return z;
}
