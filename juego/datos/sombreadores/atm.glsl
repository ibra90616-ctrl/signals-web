// Atmosfera al estilo Hillaire 2020: tablas de transmitancia y dispersion multiple; distancias en km.
layout(std140, binding = 1) uniform Atmo { vec4 aRay, aMie, aAbs, aG, aOz, aExt; }; // aRay.w=H, aMie.w=H, aOz.w=centro, aExt=(ancho ozono, Rb, Rt, albedo suelo). Venus: aAbs.w = km de Rb al radio medio (en los demas 0), aOz = (suelo local en km, giro de las nubes)
layout(binding = 20) uniform sampler2D tTrans;
layout(binding = 21) uniform sampler2D tMulti;
layout(binding = 22) uniform sampler2D tCielo;
#define RB aExt.y
#define RT aExt.z
vec2 esfera(vec3 o, vec3 d, float r) { float b = dot(o, d), c = dot(o, o) - r * r; vec3 q = o - b * d; float h = r * r - dot(q, q); if (h < 0.) return vec2(-1); h = sqrt(h); return vec2(-b - h, -b + h); }
// ---------- Venus ----------
// Con profundidad optica de decenas no alcanza la dispersion simple: tMulti guarda la columna resuelta en venusluz.cpp, 5 bandas de 128 filas (x: altura del Sol, y: altura):
// 0 intensidad media difusa, 1 flujo neto (por 3), 2 haz directo, 3 dispersion por km (gas rgb, gotas a), 4 absorcion por km. Todo por unidad de iluminancia solar.
// Bajo las nubes uSol apunta al cenit (sirve para la oclusion del cielo): aca se usa siempre uSolReal.
#define VENUS (aAbs.w > .5)
#ifndef OZONO_VISTA
#define OZONO_VISTA vec3(1. - .776 * uCapa.w, 1. - .988 * uCapa.w, 1.) // con tres colores, el ozono visto de costado desde muy arriba tira a lila: ahi se afloja
#endif
float filaV(float h) { return pow(clamp((h - aOz.x) / (100. - aOz.x), 0., 1.), .62) * 127. + .5; }
float colV(float mu) { return sqrt(clamp((mu + .12) / 1.12, 0., 1.)); }
vec4 ven(float b, float y, float x) { return textureLod(tMulti, vec2(x, (b * 128. + y) / 640.), 0.); }
float hg1(float c, float g) { return .0795775 * (1. - g * g) / pow(max(1. + g * g - 2. * g * c, 1e-4), 1.5); }
vec3 marcharV(vec3 o, vec3 d, float t0, float t1, int n, float tem, out vec3 T) {
    vec3 s = uSolReal.xyz, L = vec3(0); T = vec3(1); float R = RB + aAbs.w; vec2 e = esfera(o, d, R + 96.); if (e.y <= 0.) return L; t0 = max(t0, e.x); t1 = min(t1, e.y); if (t1 <= t0) return L; // arriba de 96 km no queda nada que se vea
    float c = dot(d, s), pR = .0596831 * (1. + c * c), pN = .4375 * hg1(c, .4286) * .95 + .02, pP = .5625 * hg1(c, .90), t = t0; vec3 p = o + d * t; float y = filaV(length(p) - R); vec4 a0 = ven(3., y, .5); vec3 b0 = a0.rgb + a0.a + ven(4., y, .5).rgb, S = vec3(0), ex = vec3(1);
    for (int i = 0; i < n; i++) {
        float mr = abs(dot(p, d)) / length(p), dt = min(clamp(.6 / b0.g, .10, 80.), 2.6 / max(mr, .035)); if (i == n - 1) dt = t1 - t; dt = min(dt, t1 - t); // pasos por profundidad optica y por altura
        vec3 q = o + d * (t + dt * mix(.5, tem, .8)); float rq = length(q), yq = filaV(rq - R), x = colV(dot(q, s) / rq); p = o + d * (t + dt); y = filaV(length(p) - R); vec4 a1 = ven(3., y, .5), am = ven(3., yq, .5); vec3 b1 = a1.rgb + a1.a + ven(4., y, .5).rgb, ab = ven(4., yq, .5).rgb, sR = am.rgb; float sN = am.a;
        ex = mix((b0 + b1) * .5, sR + sN + ab, .5); vec3 J = ven(0., yq, x).rgb, F = ven(1., yq, x).rgb, E = ven(2., yq, x).rgb; S = sR * (J + E * pR) + sN * (J - .75 * F * (dot(q, d) / rq) + E * pN + pow(E, vec3(2.29)) * pP); S *= ex / max(sR + sN + ab, vec3(1e-7));
        vec3 tr = exp(-ex * dt); L += T * S * (1. - tr) / max(ex, vec3(1e-7)); T *= tr; b0 = b1; t += dt; if (t >= t1 - 1e-4 || max(T.r, T.g) < .004) break;
    }
    if (t < t1 - 1e-4) { L += T * S / max(ex, vec3(1e-7)); T = vec3(0); } return L;
}
// Vetas del tope de las nubes: en luz visible casi no se notan. Giran hacia el oeste una vuelta cada 4.2 dias, mas rapido hacia los polos, y dibujan una Y acostada.
vec3 vetasV(vec3 o, vec3 d) {
    float R = RB + aAbs.w + 68.; vec2 e = esfera(o, d, R); if (e.x <= 0.) return vec3(1); vec3 q = normalize(o + d * e.x); float mu = -dot(q, d), la = q.z, a = aOz.y + 1.1 * la * la, c = cos(a), z = sin(a); vec3 p = vec3(c * q.x + z * q.y, c * q.y - z * q.x, la);
    vec3 w = vec3(ruido(p * 2.3 + 5.), ruido(p * 2.3 + 17.), 0.) - .5; float f = fbm(vec3(p.xy * 2.2 + w.xy * 1.3, la * 8. + w.x * 2.)) * 1.07, g = fbm(vec3(p.xy * 7. + w.xy * 3., la * 24. + w.y * 5.)) * 1.07, k = (f - .5) * 1.5 + (g - .5) * .7; k += .30 * smoothstep(.80, .97, abs(la)) - .16 * exp(-pow((abs(la) - .80) / .10, 2.));
    k *= smoothstep(.0, .45, mu) * smoothstep(71., 88., length(o) - RB - aAbs.w); return 1. + k * vec3(.055, .095, .26);
}
void medio(float h, out vec3 sR, out vec3 sM, out vec3 ex) {
    if (VENUS) { float y = filaV(h - aAbs.w); vec4 a = ven(3., y, .5); sR = a.rgb; sM = vec3(a.a); ex = a.rgb + a.a + ven(4., y, .5).rgb; return; }
    float dr = exp(-max(h, 0.) / aRay.w), dm = exp(-max(h, 0.) / aMie.w), dz = max(0., 1. - abs(h - aOz.w) / max(aExt.x, 1e-3));
    sR = aRay.rgb * dr; sM = aMie.rgb * dm; ex = sR + sM + aAbs.rgb * dm + aOz.rgb * dz * OZONO_VISTA;
}
vec2 uvTrans(float r, float mu) { float H = sqrt(max(RT * RT - RB * RB, 0.)), rho = sqrt(max(r * r - RB * RB, 0.)); float ds = r * r * (mu * mu - 1.) + RT * RT; float d = max(0., -r * mu + sqrt(max(ds, 0.))); float a = RT - r, b = rho + H; return vec2((d - a) / (b - a), rho / H); }
// Transmitancia hacia el sol, con la sombra del planeta suavizada por el tamano del disco.
vec3 transSol(vec3 p, vec3 s) {
    float r = length(p), mu = dot(p, s) / r; if (r > RT) { vec2 e = esfera(p, s, RB); float per = length(cross(p, s)); return mu > 0. ? vec3(1) : vec3(1) * smoothstep(RB, RB * 1.012 + 12., per) ; }
    if (VENUS) return max(ven(2., filaV(r - RB - aAbs.w), colV(dot(p, uSolReal.xyz) / r)).rgb - 1e-4, 0.);
    float mh = -sqrt(max(0., 1. - RB * RB / (r * r))); vec3 t = texture(tTrans, uvTrans(max(r, RB + .001), max(mu, mh + .0005))).rgb; return t * smoothstep(-.0075, .0075, mu - mh);
}
vec3 solEn(vec3 p, vec3 s) { return uAtm.y > .5 ? transSol(p, s) : vec3(smoothstep(-.004, .004, dot(normalize(p), s) + sqrt(max(0., 1. - RB * RB / dot(p, p))))); } // lo mismo, tambien donde no hay aire
vec3 multi(vec3 p, vec3 s) { float r = length(p); if (VENUS) { float y = filaV(r - RB - aAbs.w), x = colV(dot(p, uSolReal.xyz) / r); return max(ven(0., y, x).rgb - ven(1., y, x).rgb * .666667, 0.); } return texture(tMulti, vec2(dot(p, s) / r * .5 + .5, clamp((r - RB) / (RT - RB), 0., 1.))).rgb * (uAtm.z < 1.5 ? vec3(.93, 1.04, 1.28) : vec3(1)); }
float faseR(float c) { return .0596831 * (1. + c * c); }
vec3 faseM(float c) { vec3 g = aG.rgb, g2 = g * g; return .1193662 * (1. - g2) * (1. + c * c) / ((2. + g2) * pow(max(1. + g2 - 2. * g * c, vec3(1e-4)), vec3(1.5))); }
// Integra dispersion por unidad de iluminancia solar entre t0 y t1. Devuelve radiancia y transmitancia media.
// Desde arriba, la camara resta parte del velo azul del aire, como el contraste de las fotos de la estacion. Solo donde hay poco aire de por medio: en el horizonte no toca nada, y el borde del planeta sigue al cielo.
// Con tres colores sueltos en lugar del espectro entero, a lo blanco visto a traves de mucho aire le falta verde y sale rosado. Cuanto hay que sumarle, visto en un blanco al Sol. T: lo que pasa; L: lo que suma el aire, ya con la luz del Sol. nube: 1 si lo que se ve es de verdad blanco: tiene que quedar neutro, sin tirar ni a rosa ni a verde.
float verdeAire(vec3 T, vec3 L, float nube) { if (uPant.z <= 0.) return 1.; vec3 w = T * .22 * uSolE.g + L * vec3(uPant.z, 1., uPant.w); float b = mix(min(w.r, w.b), (w.r + w.b) * .5, nube * smoothstep(.04, .30, T.g * .22 * uSolE.g / max(w.g, 1e-9))); return clamp(mix(1., b / max(w.g, 1e-9), smoothstep(.09, .28, dot(uUp.xyz, uSolReal.xyz))), 1., 1.2); }
float verdeAire(vec3 T, vec3 L) { return verdeAire(T, L, 0.); }
float velo(vec3 T) { float l = luma(T); return 1. - uCapa.z * l * l; }
vec3 limpio(vec3 T) { float l = luma(T); return mix(T, vec3(l), uCapa.z * l * l); } // al sacar velo azul hay que devolver tambien lo que el aire le comio al azul: si no, desde el avion las nubes quedan color crema
// Con el cielo cerrado casi no llega el Sol al aire que esta debajo del manto: si no, la tormenta quedaba envuelta en una bruma celeste y brillante. h: altura en km.
float bajoManto(float h) { return uAtm.z > 1.5 || uLocal.w <= 1. ? 1. : 1. - min((uLocal.w - 1.) * 1.7, 1.) * .93 * (1. - smoothstep(uCapa.x + .2, uCapa.x + 2.4, h)); }
// La luz que atraviesa un manto cerrado sale gris: ya paso por miles de gotas y perdio el azul del cielo.
vec3 plomo(vec3 c) { float k = uAtm.z > 1.5 || uLocal.w <= 1. ? 0. : min((uLocal.w - 1.) * 2., 1.) * .78 * smoothstep(-.04, .10, dot(uUp.xyz, uSolReal.xyz)); return mix(c, luma(c) * vec3(.975, 1., 1.03), k); }
// Lo que brilla la cortina de lluvia: el cielo de alrededor y, si justo cae un rayo, el fogonazo. a: luz que llega de todos lados
vec3 brilloLluvia(vec3 a) { vec3 c = plomo(a); if (uLlama[0].w > .5) { vec3 q = uLlama[0].xyz - uCam.xyz; c += uLlama[1].rgb * .035 / (dot(q, q) + .5); } return c; }
// Cortina de lluvia: que parte de lo que hay a km kilometros se ve a traves de ella. Tormenta fuerte: se ve hasta unos 2.5 km.
float cortina(float km) { float k = uAtm.z > 1.5 ? 0. : uLluvia.x * (1. - smoothstep(uCapa.x - .1, uCapa.x + 1.2, uCam.w * .001)); return k <= 0. ? 1. : exp(-1.45 * pow(k, 1.35) * km); }
vec3 marchar(vec3 o, vec3 d, float t0, float t1, int n, vec3 s, float tem, out vec3 T) {
    if (VENUS) return marcharV(o, d, t0, t1, n, tem, T);
    float c = dot(d, s); float pR = faseR(c); vec3 pM = faseM(c); vec3 L = vec3(0); T = vec3(1); float ant = t0, h0 = length(o + d * t0) - RB, h1 = length(o + d * t1) - RB; int md = h1 < h0 * .6 ? 1 : h0 > 45. && h1 > 45. ? 2 : 0; // los pasos se juntan donde el aire es mas denso: cerca de la camara, al final o en el medio
    for (int i = 0; i < n; i++) {
        float f = (float(i) + 1.) / float(n), x = 2. * f - 1.; f = md == 0 ? f * f * .55 + f * .45 : md == 1 ? 1. - (1. - f) * ((1. - f) * .7 + .3) : .5 + .5 * x * (abs(x) * .65 + .35); float t = mix(t0, t1, f), dt = t - ant; vec3 p = o + d * (ant + dt * tem); ant = t; vec3 sR, sM, ex; medio(length(p) - RB, sR, sM, ex);
        vec3 S = (transSol(p, s) * (sR * pR + sM * pM) + multi(p, s) * (sR + sM)) * bajoManto(length(p) - RB); vec3 tr = exp(-ex * dt); L += T * (S - S * tr) / max(ex, vec3(1e-7)); T *= tr;
    }
    return L;
}
// Tramo de atmosfera que cruza un rayo; falso si no la toca.
bool tramo(vec3 o, vec3 d, inout float t0, inout float t1) { vec2 e = esfera(o, d, RT); if (e.y <= 0.) return false; t0 = max(t0, e.x); t1 = min(t1, e.y); return t1 > t0; }
vec2 uvCielo(vec3 up, vec3 d, vec3 s, float r) { if (VENUS) s = uSolReal.xyz;
    float mh = -sqrt(max(0., 1. - RB * RB / (r * r))); float h = asin(clamp(mh, -1., 1.)); float e = asin(clamp(dot(d, up), -1., 1.)) - h; float v = e >= 0. ? .5 + .5 * sqrt(e / (PI * .5 - h)) : .5 - .5 * sqrt(-e / (PI * .5 + h));
    vec3 dh = d - up * dot(d, up), sh = s - up * dot(s, up); float az = acos(clamp(dot(dh, sh) / max(length(dh) * length(sh), 1e-6), -1., 1.)); return vec2(sqrt(clamp(az / PI, 0., 1.)), clamp(v, .002, .998));
}
