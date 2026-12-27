// Modelo de reflexion: GGX + Lambert, sombras en cascada, luces locales y ambiente por sonda.
layout(binding = 16) uniform sampler2DArrayShadow tSombra; layout(binding = 54) uniform sampler2DArray tSomZ; // la misma textura leida sin comparar: a que altura esta lo que tapa
layout(binding = 17) uniform samplerCube tAmb;    // prefiltrado GGX por nivel
layout(binding = 18) uniform samplerCube tIrr;    // irradiancia / pi
struct LuzG { vec4 p, c, d; };                    // posicion+radio, color+tipo (0 punto, 1 foco, 2 + largo: llama; + .25: solo el reflejo; + .5: claridad que rebota, sin reflejo), direccion+cos (en una llama, tangente del cono que tapa la nave)
layout(std430, binding = 3) readonly buffer Luces { LuzG luces[]; };
float D_ggx(float nh, float a) { float a2 = a * a, f = (nh * a2 - nh) * nh + 1.; return a2 / (PI * f * f); }
float V_smith(float nv, float nl, float a) { float a2 = a * a; return .5 / max(nl * sqrt(nv * nv * (1. - a2) + a2) + nv * sqrt(nl * nl * (1. - a2) + a2), 1e-5); }
// Superficies porosas (tierra, pasto, hormigon, tela): las pone luz.fs. No tienen una cara lisa que espeje al ras, asi que gF90 baja; y cada grano hace sombra: contra el sol se ven esas sombras y todo queda mas oscuro, con el sol a la espalda no se ven y queda mas claro.
float gPoro = 0., gF90 = 1.; bool gReg = false; // gReg: regolito sin aire (Luna, Mercurio)
vec3 F_sch(vec3 f0, float vh) { float f = pow(1. - vh, 5.); return f0 + (vec3(gF90) - f0) * f; }
float difRug(float nl, float nv, float lv) {
    if (gReg) { float g = acos(clamp(lv, -1., 1.)), L = clamp(1. - .42 * g, 0., 1.); return (2. * L / max(nl + nv, .02) + 1. - L) * (.60 + .40 * exp(-1.7 * g) + .45 * exp(-g / .09)); } // Lommel-Seeliger y Lambert mezclados segun la fase (McEwen), con el resplandor alrededor de la propia sombra que se ve en las fotos de las Apolo
    if (gPoro <= 0.) return 1.; float q = .55 * gPoro, A = 1. / (1. + .904 * q), s = lv - nl * nv; return A * (1. + .38 * q) * (1. + q * clamp(s / (s > 0. ? max(max(nl, nv), .05) : 1.), -1., 2.4)); // Oren-Nayar, forma de Fujii
}
// Un metal aspero devuelve tambien la luz que rebota varias veces entre sus propios surcos: sin eso salia mas oscuro y mas gris de lo que es (Turquin). gMs se calcula una vez por punto.
vec3 gMs = vec3(1.);
vec3 brdf(vec3 n, vec3 v, vec3 l, vec3 dif, vec3 f0, float r) { // ya multiplicado por n.l
    float nl = dot(n, l); if (nl <= 0.) return vec3(0); vec3 h = normalize(v + l); float nv = max(abs(dot(n, v)), 1e-4), nh = clamp(dot(n, h), 0., 1.), vh = clamp(dot(v, h), 0., 1.), a = max(r * r, .002);
    vec3 F = F_sch(f0, vh); return (dif * (1. - F) * difRug(nl, nv, dot(l, v)) / PI + F * D_ggx(nh, a) * V_smith(nv, nl, a) * gMs) * nl;
}
// La pelusa de una tela brilla de costado (Charlie, con la visibilidad de Neubelt). La piel deja entrar la luz y la devuelve un poco mas alla, sobre todo la roja: el borde de la sombra queda tibio.
float pelusa(vec3 n, vec3 v, vec3 l) { float nl = max(dot(n, l), 0.), nv = max(dot(n, v), .05), nh = clamp(dot(n, normalize(v + l)), 0., 1.); return .64 * (1. - nh * nh) * .25 / max(nl + nv - nl * nv, .05) * nl; }
vec3 difPiel(float nl) { const vec3 w = vec3(.34, .13, .07); return max((vec3(nl) + w) / ((1. + w) * (1. + w)), 0.) / PI; }
vec2 dfg(float r, float nv) { vec4 c0 = vec4(-1, -.0275, -.572, .022), c1 = vec4(1, .0425, 1.04, -.04), q = r * c0 + c1; float a = min(q.x * q.x, exp2(-9.28 * nv)) * q.x + q.y; return vec2(-1.04, 1.04) * a + q.zw; }
void rebotes(vec3 f0, float r, float nv) { vec2 e = dfg(r, nv); gMs = 1. + f0 * (1. / clamp(e.x + e.y, .3, 1.) - 1.); }
vec3 envBRDF(vec3 f0, float r, float nv) { vec4 c0 = vec4(-1, -.0275, -.572, .022), c1 = vec4(1, .0425, 1.04, -.04), q = r * c0 + c1; float a = min(q.x * q.x, exp2(-9.28 * nv)) * q.x + q.y; vec2 ab = vec2(-1.04, 1.04) * a + q.zw; return (f0 * ab.x + ab.y * gF90) * gMs; }
vec3 ambiente(vec3 n, vec3 v, vec3 dif, vec3 f0, float r, float ao) {
    float nv = max(dot(n, v), 1e-3); vec3 R = reflect(-v, n); vec3 irr = texture(tIrr, n).rgb, esp = textureLod(tAmb, R, r * 5.).rgb; vec3 e = envBRDF(f0, r, nv);
    float aoE = clamp(pow(nv + ao, exp2(-16. * r - 1.)) - 1. + ao, 0., 1.); return (irr * dif * ao + esp * e * aoE) * uAmb.x;
}
layout(binding = 28) uniform samplerCube tVivo;   // lo que rodea a la nave propia; rgb ya multiplicado por lo que tapa (alfa)
layout(binding = 29) uniform samplerCube tVivoD;  // a que distancia del centro esta, y cuanto tapa
// Radiancia que llega por el rayo R al punto P: el cielo de la sonda y, si P es de la nave propia, la torre, la mesa y lo demas que tiene al lado. El rayo avanza a pasos cada vez mas largos y suma lo que cruza: en cada paso mira, desde el centro del cubo, a que distancia esta lo que hay en esa direccion.
vec3 entorno(vec3 P, vec3 R, float lod) {
    vec3 c = textureLod(tAmb, R, lod).rgb; float r = uVivo[0].w; if (r <= 0. || lod > 3.3) return c; vec3 q = P - uVivo[0].xyz, A = uVivo[1].xyz; float h = dot(q, A), w = (1. - smoothstep(1.03, 1.2, length(q - A * h) / r)) * (1. - smoothstep(1.02, 1.1, abs(h) / uVivo[1].w)); if (w <= 0.) return c;
    float t = r * .25 + .02, T = 1., f0 = 0.; vec3 L = vec3(0); for (int i = 0; i < 11; i++, t *= 1.55) { vec3 p = q + R * t; float l = length(p); vec2 d = textureLod(tVivoD, p, lod + .7).rg; if (d.y < .004) { f0 = 0.; continue; } float D = d.x / d.y, f = smoothstep(-.12, .12, l / D - 1.) * (1. - smoothstep(.75, 1.5, l / D - 1.)), g = max(f - f0, 0.); f0 = f; if (g < .01) continue; vec4 k = textureLod(tVivo, p * (D / l), lod); L += k.rgb * g * T; T *= 1. - clamp(k.a * g, 0., 1.); if (T < .03) break; }
    return mix(c, c * T + L, w);
}
// Lo mismo con el rayo ya elegido y con lo que se vio en pantalla (rf: color y cuanto se le cree).
vec3 ambienteR(vec3 P, vec3 n, vec3 v, vec3 R, vec3 dif, vec3 f0, float r, float ao, vec4 rf) {
    float nv = max(dot(n, v), 1e-3), aoE = clamp(pow(nv + ao, exp2(-16. * r - 1.)) - 1. + ao, 0., 1.); return texture(tIrr, n).rgb * dif * ao * uAmb.x + mix(entorno(P, R, r * 5.) * aoE * uAmb.x, rf.rgb, rf.a) * envBRDF(f0, r, nv);
}
// Y con la luz de alrededor ya calculada (irr: irradiancia / pi; es: lo que se refleja), las dos expuestas.
vec3 ambienteC(vec3 n, vec3 v, vec3 irr, vec3 es, vec3 dif, vec3 f0, float r, float ao, vec4 rf) { float nv = max(dot(n, v), 1e-3), aoE = clamp(pow(nv + ao, exp2(-16. * r - 1.)) - 1. + ao, 0., 1.); vec3 e = envBRDF(f0, r, nv); return irr * dif * (1. - min(e, .9)) * ao + mix(es * aoE, rf.rgb, rf.a) * e; }
const vec2 VOG[12] = vec2[](vec2(-.326, -.406), vec2(-.840, -.074), vec2(-.696, .457), vec2(-.203, .621), vec2(.962, -.195), vec2(.473, -.480), vec2(.519, .767), vec2(.185, -.893), vec2(.507, .064), vec2(.896, .412), vec2(-.322, -.933), vec2(-.792, -.598));
// El Sol no es un punto: la sombra sale filosa donde se apoya lo que la hace y se va ablandando con la distancia. Primero se busca a que altura esta lo que tapa y con eso se elige el ancho del borde.
float sombra(vec3 p, vec3 n, vec2 px) { // p relativo a la camara
    if (uLuces.y < .5) return 1.; float nl = clamp(dot(n, uSol.xyz), 0., 1.), si = sqrt(1. - nl * nl);
    for (int c = 0; c < 4; c++) {
        if (uSombK[c].y <= 0.) continue; float tx = uSombK[c].x; vec3 q = p + n * tx * (1.2 + 2.2 * (1. - nl)) + uSol.xyz * tx * .6; vec4 s = uSomb[c] * vec4(q, 1.); vec3 u = s.xyz; u.xy = u.xy * .5 + .5; vec2 m = abs(u.xy - .5);
        if (max(m.x, m.y) > .49 || u.z < 0. || u.z > 1.) continue;
        float a = ignT(px) * 6.2832, ca = cos(a), sa = sin(a); mat2 R = mat2(ca, sa, -sa, ca); float te = 1. / float(textureSize(tSombra, 0).x), rad = c == 0 ? 1.8 : 1.4, acc = 0.; int N = uLuces.z > .5 ? 12 : 5;
        if (c < 2 && uLuces.z > 1.5) {
            float rs = min(.34, tx * 26.), D = 0., K = 0.; vec4 t = uSomb[c] * vec4(q + n * (rs * si), 1.); vec2 w = t.xy * .5 + .5; for (int i = 0; i < 8; i++) { float h = textureLod(tSomZ, vec3(w + R * VOG[i] * (rs / tx * te), float(c)), 0.).r - t.z; if (h > 0.) D += h, K++; }
            if (K > 0.) { float ab = clamp(D / K / uSombK[c].z * .0072 / tx, rad, 26.); if (ab > rad + .3) { rad = ab; s = uSomb[c] * vec4(q + n * (ab * tx * si), 1.); u = vec3(s.xy * .5 + .5, s.z); } } }
        rad *= te;
        for (int i = 0; i < N; i++) acc += texture(tSombra, vec4(u.xy + R * VOG[i] * rad, float(c), u.z)); float f = acc / float(N); if (c == 3 || uSombK[min(c + 1, 3)].y <= 0.) f = mix(f, 1., smoothstep(.40, .49, max(m.x, m.y))); return f;
    }
    return 1.;
}
// Cuanto de la luz L llega a p (1/m2) y desde donde. Una llama no alumbra a la nave que la lleva: el casco tapa todo lo que queda en el cono de arriba.
float llega(LuzG L, vec3 p, out vec3 l) {
    l = L.p.xyz - p; float d2 = dot(l, l), R2 = L.p.w * L.p.w; if (d2 > R2) return 0.; l /= sqrt(max(d2, 1e-8)); float w = 1. - d2 * d2 / (R2 * R2), t = L.c.w; w *= w;
    if (t > 1.5) { float c = dot(l, L.d.xyz), g = t - 2.; w /= d2 + .02 * g * g + 1e-3; return L.d.w > 0. && c > 0. ? w * mix(.015, 1., smoothstep(.75, 1.6, sqrt(max(1. - c * c, 0.)) / (max(c, 1e-3) * L.d.w))) : w; }
    w /= max(d2, .01); return t > .5 ? w * smoothstep(L.d.w, mix(L.d.w, 1., uAmb.y > .5 ? .35 : .85), dot(-l, L.d.xyz)) : w; // al aire libre el borde del haz se apaga de a poco: un corte neto en el piso parece de teatro
}
// El brillo de una llama no es un punto: sale del tramo que cae mas cerca del rayo reflejado y se reparte segun el tamano con que se la ve. e: rugosidad al cuadrado (alfa), que sale ensanchada; k: cuanto se reparte a lo largo.
vec3 tramoLlama(LuzG L, vec3 p, vec3 Rf, inout float e, out float k) {
    float g = L.c.w - 2.; vec3 u = L.d.xyz, A = L.p.xyz - u * g * .36 - p; float b = dot(Rf, u), s = clamp((b * dot(Rf, A) - dot(u, A)) / max(1. - b * b, 1e-3), 0., g); vec3 q = A + u * s; float d = max(length(q), 1e-3); e = min(e + .05 * g / d, 1.); k = e / (e + .25 * g / d); return q / d;
}
vec3 lucesLocales(vec3 p, vec3 n, vec3 v, vec3 dif, vec3 f0, float r) {
    vec3 s = vec3(0), l; int N = int(uLuces.x);
    for (int i = 0; i < N; i++) { LuzG L = luces[i]; float at = llega(L, p, l); if (at <= 0.) continue; if (L.c.w == .5) { s += dif * ((.40 + .60 * max(dot(n, l), 0.)) / PI) * L.c.rgb * at; continue; } if (L.c.w < 1.5) { s += brdf(n, v, l, fract(L.c.w) > .1 ? vec3(0) : dif, f0, max(r, .11)) * L.c.rgb * at; continue; }
        float e = max(r * r, .006), k, nl = max(dot(n, l), 0.); vec3 q = tramoLlama(L, p, reflect(-v, n), e, k); s += (dif * nl * difRug(max(nl, 1e-3), max(abs(dot(n, v)), 1e-4), dot(l, v)) / PI + brdf(n, v, q, vec3(0), f0, sqrt(e)) * k) * L.c.rgb * at; }
    return s * uT.w;
}
