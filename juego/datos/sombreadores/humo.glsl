// Humo de volumen: la grilla 3D que arma gfx/humo.cpp. uHumo: tres filas que llevan un punto relativo a la camara a celdas, y (lado de la celda en metros, radio medio de las bocanadas, 1 si hay humo, segundos que dura el dibujo fino antes de renovarse).
uniform vec4 uHumo[4]; layout(binding = 34) uniform sampler3D tHL; // espesor optico hacia el sol, sol que dejan pasar las cosas (torre, cohete), cielo que se ve
vec3 humoCelda(vec3 p) { vec4 q = vec4(p, 1.); return vec3(dot(uHumo[0], q), dot(uHumo[1], q), dot(uHumo[2], q)); }
vec3 humoGira(vec3 v) { return vec3(dot(uHumo[0].xyz, v), dot(uHumo[1].xyz, v), dot(uHumo[2].xyz, v)); }
bool humoCaja(vec3 c, vec3 D, vec3 N, out float t0, out float t1) { D = mix(D, vec3(1e-7), lessThan(abs(D), vec3(1e-7))); vec3 a = (vec3(.5) - c) / D, b = (N - .5 - c) / D, mn = min(a, b), mx = max(a, b); t0 = max(max(mn.x, mn.y), max(mn.z, 0.)); t1 = min(mx.x, min(mx.y, mx.z)); return t1 > t0; }
// Sombra del humo sobre lo demas. x: cuanto sol llega; y: cuanto cielo.
vec2 humoLuz(vec3 P, vec3 s) {
    if (uHumo[3].z < .5) return vec2(1); vec3 c = humoCelda(P), D = humoGira(s), N = vec3(textureSize(tHL, 0)) * 2.; float t0, t1; if (!humoCaja(c, D, N, t0, t1)) return vec2(1);
    vec4 L = textureLod(tHL, (c + D * t0) / N, 0.); return vec2(.84 * exp(-L.r * .8) + .16 * exp(-L.r * .04), t0 <= 0. ? L.b : 1.);
}
#ifdef HUMO_FORMA
layout(binding = 31) uniform sampler3D tHA; layout(binding = 32) uniform sampler3D tHV; layout(binding = 33) uniform sampler3D tHG; // color y espesor por metro; velocidad y radio de la bocanada; brillo propio y espesor de la bocanada entera. Todo multiplicado por el espesor
layout(binding = 40) uniform sampler3D tHD; // profundidad dentro de la union de las bochas tupidas (metros) y espesor por metro de lo que ya es solo un velo
#define HUMO_AMP .30 // cuanto entran las grietas, en radios de bocanada
// Espesor por metro. El vapor recien salido es una superficie blanca y nitida: tapa en una fraccion de su radio, y el relieve le come el borde. Lo que se disipa se achica y deja un velo.
// D: x, profundidad; y, velo. r y tau: radio y espesor de una bocanada de ese lugar. n: 1 en la cima de los bultos, 0 en las grietas.
float humoForma(vec2 D, float r, float tau, float n) { float k = smoothstep(0., 1.6, tau); return smoothstep(0., .05, D.x / r - .03 - HUMO_AMP * (1. - n)) * 16. * k * sqrt(k) / r + D.y * (.08 + 2.1 * n * n); }
#endif
