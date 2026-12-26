// Agua: cada pixel promedia miles de olitas. al2: pendiente cuadratica que no se llega a ver.
vec3 brilloAgua(vec3 n, vec3 v, vec3 l, float al2) { // facetas de Beckmann: el brillo del Sol se corta de golpe, sin el halo de un metal
    float nl = dot(n, l); if (nl <= 0.) return vec3(0); vec3 h = normalize(v + l); float nv = max(dot(n, v), .02), c2 = max(dot(n, h), 1e-3); c2 *= c2; float vh = max(dot(v, h), 0.), D = exp((c2 - 1.) / (c2 * al2)) / (PI * al2 * c2 * c2), V = .5 / max(nl * sqrt(nv * nv * (1. - al2) + al2) + nv * sqrt(nl * nl * (1. - al2) + al2), 1e-5); return vec3(.02 + .98 * pow(1. - vh, 5.)) * D * V * nl;
}
float fresnelAgua(float nv, float al2) { float s = sqrt(al2 * .5); return .02 + .98 * pow(1. - nv, 5. * exp(-2.69 * s)) / (1. + 22.7 * pow(s, 1.5)); } // Bruneton: el mar picado refleja menos al ras
