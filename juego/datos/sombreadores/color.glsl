// Gradacion de color (src/gfx/color.h): contraste, saturacion y un tinte para las sombras, otro para los medios y otro para las luces. Trabaja sobre la imagen ya revelada, de 0 a 1. Ni el negro ni el blanco puros se tinen: una nube al Sol sigue blanca.
uniform vec4 uGrA, uGrB; uniform vec3 uGrS, uGrM, uGrL; // A: contraste, saturacion, viveza, si hay algo que hacer; B: negro, blanco, claridad, blanco y negro
vec3 gradua(vec3 c) {
    if (uGrA.w < .5) return c; c = clamp(c, 0., 1.); if (uGrB.w > 0.) c = mix(c, vec3(dot(c, vec3(.34, .52, .14))), uGrB.w); if (uGrB.z != 1.) c = pow(max(c, vec3(1e-5)), vec3(1. / uGrB.z));
    vec3 s = c * c * (3. - 2. * c); c = uGrA.x >= 0. ? mix(c, s, uGrA.x) : c + (s - c) * uGrA.x; float l = luma(c), mx = max(c.r, max(c.g, c.b)), mn = min(c.r, min(c.g, c.b)), q = mx > 1e-4 ? (mx - mn) / mx : 0.; c = max(l + (c - l) * uGrA.y * (1. + uGrA.z * (1. - q) * (1. - q)), 0.);
    float a = (1. - l) * (1. - l), b = l * l; vec3 t = uGrS * a + uGrM * (1. - a - b) + uGrL * b; t = (t - luma(t)) * smoothstep(0., .14, l) * (1. - smoothstep(.86, 1., l)); c = clamp(c + t, 0., 1.); return uGrB.x + c * (1. - uGrB.x - uGrB.y);
}
