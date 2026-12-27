// Lineas pintadas de las calles: la misma cuenta para el suelo (calles.glsl) y para los puentes (edificio.fs.glsl). Los bits de es son los de Est en sim/mundo.h.
uniform float uMuIz; // 1: aca se maneja por la izquierda
float cob(float x, float w, float fp) { return clamp((w * .5 - abs(x)) / fp + .5, 0., 1.) * min(1., w / fp); } // cuanto de un pixel de lado fp tapa una raya de ancho w a distancia x
float trazo(float s, float per, float on, float fp) { float f = mod(s, per); return mix(clamp((on * .5 - abs(f - on * .5)) / fp + .5, 0., 1.), on / per, smoothstep(.35 * per, .8 * per, fp)); }
// s: metros desde el principio de la calle; lat: hacia la izquierda del eje; hw: medio ancho; L: largo; co: donde se cortan las lineas en cada punta. Devuelve cuanto tapa la pintura y si es amarilla.
vec2 pinta(uint es, float s, float lat, float hw, float L, vec2 co, float fp) {
    int v = int(es >> 21u & 31u); float nd = float(es >> 6u & 7u), ni = float(es >> 9u & 7u), n = nd + ni; if (v > 6 || n < .5 || fp > 1.2) return vec2(0); if (uMuIz > .5) lat = -lat;
    uint ej = es >> 3u & 3u; bool am = (es & 32u) != 0u, cA = (es & 32768u) != 0u, cB = (es & 65536u) != 0u, pA = (es & 131072u) != 0u, pB = (es & 262144u) != 0u; float a = s - co.x, b = L - co.y - s, W = 2. * hw, x = lat + hw, lw = W / n, an = v <= 1 ? .16 : .12, per = v <= 1 ? 12. : v <= 3 ? 9. : 7.5, on = v <= 1 ? 4. : 3.;
    float en = clamp((a - (cA ? 4.7 : pA ? 1.3 : 0.)) / fp + .5, 0., 1.) * clamp((b - (cB ? 4.7 : pB ? 1.3 : 0.)) / fp + .5, 0., 1.), bl = 0., ama = 0.; // bl: blanca; ama: amarilla
    if (en > 0.) {
        if (ni > .5 && ej > 0u) { float d = x - nd * lw, c = ej == 2u ? max(cob(d - .11, .11, fp), cob(d + .11, .11, fp)) : cob(d, an, fp) * (ej == 1u ? trazo(a, per, on, fp) : 1.); if (am) ama = c; else bl = c; }
        float i = floor(x / lw + .5); if (i > .5 && i < n - .5 && (ni < .5 || abs(i - nd) > .5)) bl = max(bl, cob(x - i * lw, an, fp) * trazo(a, per, on, fp));
        if ((es & 4096u) != 0u) { float d = cob(x - .30, .14, fp), z = cob(W - x - .30, .14, fp); bl = max(bl, d); if (am && ni < .5) ama = max(ama, z); else bl = max(bl, z); } bl *= en; ama *= en; }
    float bo = clamp((hw - .35 - abs(lat)) / fp + .5, 0., 1.); if (bo > 0.) { // sendas peatonales y lineas de detencion
        for (int k = 0; k < 2; k++) { bool c = k == 0 ? cA : cB, p = k == 0 ? pA : pB; if (!c && !p) continue; float q = k == 0 ? a : b; if (q < -.5 || q > 5.) continue; if (c) bl = max(bl, clamp((1.3 - abs(q - 1.4)) / fp + .5, 0., 1.) * mix(clamp((.25 - abs(mod(x - .1, 1.) - .5)) / fp + .5, 0., 1.), .5, smoothstep(.3, .8, fp)) * bo); if (p) { float y = c ? 3.75 : .55; float lado = ni < .5 ? 1. : clamp((k == 0 ? x - nd * lw : nd * lw - x) / fp + .5, 0., 1.); bl = max(bl, cob(q - y, .42, fp) * lado * bo); } } }
    return vec2(max(bl, ama), step(bl, ama) * step(1e-4, ama));
}
