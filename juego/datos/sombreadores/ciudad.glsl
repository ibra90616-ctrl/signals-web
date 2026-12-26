// Luces de las ciudades desde arriba: el satelite dice cuanta luz sale de cada lugar (cada 2,4 km) y lo que falta (barrios, avenidas, rutas) se dibuja. En brillo de pantalla.
layout(binding = 19) uniform samplerCube tLuces;
float luzN(vec3 u, float niv) { return exp2(textureLod(tLuces, u, niv).r * 12.) - 1.; } // cuantas veces 0,4 nW/cm2/sr: un pueblo 5, un suburbio 60, el centro 500 o mas
float celdas(vec3 p, float dens) { vec3 i = floor(p), f = p - i; float s = 0.; for (int k = 0; k < 8; k++) { vec3 o = vec3(k & 1, k >> 1 & 1, k >> 2 & 1) + step(.5, f) - 1., c = i + o; float h = hash3(c + 3.7); if (h > dens) continue; vec3 q = o + .3 + .4 * vec3(hash3(c + 11.3), hash3(c + 27.1), hash3(c + 41.9)) - f; s += exp(-dot(q, q) * 26.) * (.4 + 1.2 * h / max(dens, .01)); } return s; }
float calles(vec3 p) { vec3 i = floor(p), f = p - i; float a = 9., b = 9.; for (int k = 0; k < 27; k++) { vec3 o = vec3(k % 3, k / 3 % 3, k / 9) - 1., c = i + o, q = o + .12 + .76 * vec3(hash3(c + 11.3), hash3(c + 27.1), hash3(c + 41.9)) - f; float d = dot(q, q); if (d < a) { b = a; a = d; } else if (d < b) b = d; } return sqrt(b) - sqrt(a); } // cuan lejos esta del borde entre dos zonas: esos bordes hacen de red de rutas
vec3 ciudades(vec3 u, vec3 s, float hu) { // u: direccion en el planeta, hu: lado del pixel en km
    float n = smoothstep(.045, -.10, dot(u, s)); if (n <= 0.) return vec3(0); float L = luzN(u, max(0., log2(hu / 1.9))); if (L < .35) return vec3(0); vec3 p = u * uUp.w; float dens = clamp(log2(1. + L) / 9., 0., 1.);
    float a1 = 1. - smoothstep(1.1, 3., hu), a2 = 1. - smoothstep(.35, .9, hu), a3 = 1. - smoothstep(.08, .22, hu), v = 1.;
    if (a1 > 0.) { // rutas y avenidas; entre ellas, cuadras y pueblos sueltos
        float r1 = calles(p / 7.5), m1 = exp(-r1 * r1 * 900. / (1. + hu * hu * 40.)), c1 = celdas(p / 2.6, .25 + .75 * dens); v = mix(1., .30 + .85 * c1 * (.7 + .6 * dens) + m1 * (1.5 - dens), a1);
        if (a2 > 0.) { float r2 = calles(p / 1.7 + 9.), m2 = exp(-r2 * r2 * 260. / (1. + hu * hu * 60.)); v *= mix(1., .45 + .55 * celdas(p / .8 + 7., .35 + .65 * dens) + .95 * m2, a2); }
        if (a3 > 0.) v *= mix(1., .35 + 1.5 * celdas(p / .16 + 19., .75), a3); }
    float b = pow(L / 260., .72) * (1. - exp(-L * .35)), k = ruido(p / 46. + 31.) * .7 + ruido(p / 6. + 5.) * .5; vec3 co = mix(vec3(1., .53, .19), vec3(1., .84, .63), smoothstep(.35, .85, k + dens * .35 - .1)); return co * min(b * v, 3.2) * 1.35 * n * uEspacio.z;
}
