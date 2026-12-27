// Helice girando: en vez de palas, cuanto tiempo tapa cada punto mientras el obturador esta abierto. Devuelve la luz ya multiplicada por lo que tapa, y cuanto tapa.
// q: en los ejes de la helice (gira en el plano xz); c1: angulo de la pala a mitad de la toma, cuanto barre (rad), cuantas palas; c2: radio, cuerda, cuanto se ve; n: el eje; P: el punto, desde la camara.
vec4 helice(vec2 q, vec3 c1, vec3 c2, vec3 n, vec3 P) {
    float r = length(q), x = r / c2.x; if (x > 1. || x < .1) return vec4(0); float a = atan(q.y, q.x) + c1.x, T = 6.2831853 / c1.z, s = c1.y, w = c2.y * (x < .6 ? .82 + .3 * x : 1.24 - .4 * x) * .46 / r, cu = 0.; a = mod(a + .5 * T, T) - .5 * T;
    for (int k = -3; k <= 3; k++) { float b = abs(a + float(k) * T); cu += max(min(b + .5 * s, w) - max(b - .5 * s, -w), 0.); } cu = min(cu / s, 1.) * c2.z * smoothstep(1., .985, x) * smoothstep(.1, .2, x); if (cu < .002) return vec4(0);
    vec3 v = normalize(-P); if (dot(n, v) < 0.) n = -n; vec3 al = mix(vec3(.028), vec3(.62, .60, .55), smoothstep(.865, .87, x) * (1. - smoothstep(.955, .96, x))), sol = uSolE.rgb; if (uAmb.y < .5) sol *= solEn(uCam.xyz + P * .001, uSol.xyz); n = normalize(n + vec3(0., 0., .001)); return vec4(texture(tIrr, n).rgb * al * uAmb.x + brdf(n, v, uSol.xyz, al, vec3(.045), .42) * sol + al * .3183 * abs(dot(n, uSol.xyz)) * sol * .5, 1.) * cu;
}
