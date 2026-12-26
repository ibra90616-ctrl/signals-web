// Luces de las ciudades desde arriba: el mapa real dice cuanta luz hay y el resto (barrios, avenidas, rutas) se dibuja con celdas. En brillo de pantalla.
layout(binding = 19) uniform sampler2D tLuces;
float celdas(vec3 p, float dens) { vec3 i = floor(p), f = p - i; float s = 0.; for (int k = 0; k < 8; k++) { vec3 o = vec3(k & 1, k >> 1 & 1, k >> 2 & 1) + step(.5, f) - 1., c = i + o; float h = hash3(c + 3.7); if (h > dens) continue; vec3 q = o + .3 + .4 * vec3(hash3(c + 11.3), hash3(c + 27.1), hash3(c + 41.9)) - f; s += exp(-dot(q, q) * 26.) * (.4 + 1.2 * h / max(dens, .01)); } return s; }
vec3 ciudades(vec3 u, vec3 s, float hu) { // u: direccion en el planeta, hu: lado del pixel en km
    float n = smoothstep(.045, -.10, dot(u, s)); if (n <= 0.) return vec3(0); vec2 uv = vec2(atan(u.y, u.x) / (2. * PI) + .5, .5 - asin(clamp(u.z, -1., 1.)) / PI); float l = textureLod(tLuces, uv, max(0., log2(hu / 19.5))).r; if (l < .03) return vec3(0); float b = l * l; vec3 p = u * uUp.w;
    float a1 = smoothstep(3., 1., hu), a2 = smoothstep(.9, .3, hu), a3 = smoothstep(.22, .07, hu), d = clamp(b * 1.5 + .05 * l, 0., .95), c1 = mix(d * .42, celdas(p / 5.2, d), a1), c2 = mix(d * .42, celdas(p / 1.6 + 7., d), a2), c3 = mix(d * .42, celdas(p / .42 + 19., d), a3);
    float r1 = 1. - smoothstep(.0, .012 + hu * .035, abs(ruido(p / 31.) - .5)), v = c1 * (.35 + 1.5 * c2 * (.5 + 1.2 * c3)) + r1 * .16 * l * a1 * (.3 + c3 * 1.7); vec3 co = mix(vec3(1., .56, .22), vec3(1., .86, .66), smoothstep(.35, .8, ruido(p / 9. + 31.) * .6 + b * .6)); return co * v * (.35 + 2.1 * b) * n * uEspacio.z;
}
