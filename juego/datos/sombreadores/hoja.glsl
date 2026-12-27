// Color de las hojas segun el lugar: la textura pone las variaciones y la foto del suelo el tono, asi un bosque visto de lejos (solo suelo) y de cerca (arboles) tienen el mismo color.
// c: color de la hoja; m: color medio de su textura; T: albedo del suelo donde crece. Una planta sola en un campo claro sigue siendo oscura.
vec3 tonoHoja(vec3 c, vec3 m, vec3 T) {
    float l = max(luma(T), .004); vec3 h = max(mix(vec3(l), T, 1.15) * clamp(.062 / l, .55, 1.75), vec3(.004)); return mix(c, c / max(m, vec3(.012)) * h, .72 * (1. - smoothstep(.86, 1.05, max(c.r, c.b) / max(c.g, .004))));
}
