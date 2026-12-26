// Aurora (cortinas entre 95 y 270 km sobre el ovalo magnetico) y brillo propio del aire a 95 km. Solo de noche; en brillo de pantalla.
const vec3 POLO = vec3(.04806, -.15430, .98685); // polo geomagnetico: 80.7 N, 72.7 O
float cort(float y, float fi, float t, float k) { float w = ruido(vec3(fi * 5. * k, t * .010 + k, k * 7.)) * 3.4 + ruido(vec3(fi * 23. * k, t * .035, k * 3.)) * .9 + ruido(vec3(fi * 90., t * .09, k)) * .16; return y + w - 2.2 * k; }
vec3 aurora(vec3 o, vec3 d, float fin, float jit) {
    vec2 a = esfera(o, d, RB + 270.), b = esfera(o, d, RB + 92.); if (a.y <= 0.) return vec3(0); float t0 = max(a.x, 0.), t1 = min(a.y, fin); if (b.x > 0.) t1 = min(t1, b.x); else if (b.y > 0.) t0 = max(t0, b.y); if (t1 <= t0) return vec3(0);
    float m = max(max(abs(dot(normalize(o + d * t0), POLO)), abs(dot(normalize(o + d * t1), POLO))), abs(dot(normalize(o + d * mix(t0, t1, .5)), POLO))); if (m < .80) return vec3(0); vec3 L = vec3(0); const int N = 44; float dt = (t1 - t0) / float(N), t = t0 + dt * jit; vec3 ex = normalize(cross(vec3(0, 1, 0), POLO)), ey = cross(POLO, ex);
    for (int i = 0; i < N; i++, t += dt) {
        vec3 p = o + d * t, u = normalize(p); float z = dot(u, POLO), n = smoothstep(.06, -.22, dot(u, uSolReal.xyz)); if (abs(z) < .82 || n <= 0.) continue; float h = length(p) - RB, y = degrees(acos(min(abs(z), 1.))) - 22.5, fi = atan(dot(u, ey), dot(u, ex)) + (z < 0. ? 9. : 0.), ti = uT.x; if (abs(y) > 7.) continue;
        float an = .10 + dt * .0028, c1 = cort(y, fi, ti, 1.), c2 = cort(y + 1.6, fi, ti, 1.6), ry = .45 + 1.1 * ruido(vec3(fi * 420., ti * .25, 1.)) * ruido(vec3(fi * 130., ti * .11, 5.)) * 2., v = (exp(-c1 * c1 / (an * an)) + .6 * exp(-c2 * c2 / (an * an))) * .10 / an * ry * 2.2 + .10 * exp(-y * y / 5.); v *= smoothstep(.30, .62, ruido(vec3(fi * 2.3, ti * .004, 2.)) * .7 + ruido(vec3(fi * 9., ti * .012, 8.)) * .4) * n;
        float ve = exp(-max(h - 104., 0.) / 26.) * smoothstep(92., 103., h), ro = smoothstep(130., 200., h) * exp(-max(h - 200., 0.) / 55.) * .15, ba = exp(-pow((h - 97.) / 3.5, 2.)) * .5; L += v * dt * (vec3(.12, 1., .42) * ve + vec3(.95, .13, .30) * ro + vec3(.70, .20, .85) * ba);
    }
    return L * .0050;
}
vec3 luzAire(vec3 o, vec3 d, float fin) { // linea verdosa sobre el borde de la Tierra
    vec3 L = vec3(0); for (int k = 0; k < 2; k++) { float h0 = k == 0 ? 88. : 215., h1 = k == 0 ? 99. : 275.; vec2 a = esfera(o, d, RB + h1), b = esfera(o, d, RB + h0); if (a.y <= 0.) continue; float A = max(a.x, 0.), B = min(a.y, fin), l = max(B - A, 0.); if (b.y > 0.) l -= max(min(b.y, fin) - max(b.x, 0.), 0.); vec3 p = o + d * mix(A, B, .5); float n = smoothstep(.02, -.20, dot(normalize(p), uSolReal.xyz)); L += (k == 0 ? vec3(.34, .80, .36) * 2.6e-5 : vec3(.55, .12, .10) * 4e-6) * max(l, 0.) * n; } return L;
}
