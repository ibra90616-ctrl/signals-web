// Datos de cuadro y utilidades comunes a todos los sombreadores.
#define PI 3.14159265359
layout(std140, binding = 0) uniform Cuadro {
    mat4 uVP;       // vista-proyeccion con temblor (posiciones relativas a la camara)
    mat4 uVPn;      // sin temblor
    mat4 uPVP;      // del cuadro anterior, sin temblor, relativa a la camara ACTUAL
    mat4 uIVP;      // inversa de uVP
    mat4 uV;        // rotacion mundo -> camara
    vec4 uRes;      // ancho, alto, 1/ancho, 1/alto
    vec4 uCam;      // camara respecto del centro del planeta (km), w = altitud (m)
    vec4 uUp;       // arriba local, w = radio del planeta (km)
    vec4 uSol;      // hacia la luz principal, w = radio angular
    vec4 uSolE;     // iluminancia (klx) antes de la atmosfera ya pre-expuesta, w = 1 si la luz es el Sol
    vec4 uT;        // tiempo, dt, cuadro, pre-exposicion
    vec4 uAtm;      // radio del tope de la atmosfera (km), hay atmosfera, cuerpo (1 T, 2 L, 3 M), cobertura de nubes
    vec4 uAmb;      // nivel de ambiente (por cuanto se multiplican las sondas), modo interior, polvo/niebla, mojado
    vec4 uViento;   // direccion xyz, fuerza
    vec4 uSolReal;  // hacia el Sol, w = iluminancia del Sol (sin exponer)
    mat4 uSomb[4];  // cascadas de sombra
    vec4 uSombK[4]; // texel (m), radio (m), 1/profundidad, sesgo
    vec4 uLuces;    // cantidad de luces locales, sombra activa, calidad, zn
    vec4 uNube;     // coseno y seno del giro del clima, corrimiento de su evolucion (km), brillo minimo de noche (ya expuesto)
    vec4 uEspacio;  // brillo de las estrellas, de la Via Lactea, de las ciudades y la aurora (segun cuanto se abrio el diafragma); w: cuanto se ve el Sol desde la camara
    vec4 uLocal;    // direccion del lugar donde manda el tiempo elegido (xyz) y cuanto se nubla ahi
    vec4 uCapa;     // altura de la base de las nubes (km sobre el nivel medio; sube con el terreno); cuanto se esta en el espacio (0 a 1); parte del velo del aire que resta la camara
    vec4 uPant;     // reflejos de pantalla: pasos (0 apagado), exposicion de este cuadro sobre la del anterior; balance de blancos del rojo y del azul respecto del verde (0: no se corrige el rosado del aire)
    vec4 uVivo[2];  // sonda viva: centro de la nave propia (rel. a la camara) y su radio (0: apagada); eje y semilargo
    vec4 uLlama[2]; // de noche, la llama mas fuerte alumbra las nubes: donde esta (km, desde el centro del planeta), 1 si hay; color: klx ya expuestos a 1 km
    vec4 uLluvia;   // cuanto llueve ahora (0 a 1); yzw: desde donde se mira, respecto de la camara (cero, menos al dibujar el cubo de los reflejos)
    vec4 uCubo[2];  // cubo de los reflejos (trazo.glsl): su centro respecto de la camara y si esta; pixeles por cara, 1 si la camara va adentro de la cabina
    vec4 uFilo;    // al dibujar un reflejo plano: el plano que recorta la escena (normal y distancia, respecto de la camara). Cero en la vista normal
    vec4 uPlano[2]; // reflejo plano (plano.glsl): el plano, normal y distancia respecto de la camara; si esta, cuanto puede apartarse un punto (m), 1 si es agua, pixeles por radian
    vec4 uRetro;    // lo que ven los espejos del auto: si esta, pixeles por radian
    mat4 uPlVP;     // desde donde se dibujo el reflejo plano
    mat4 uReVP;     // y lo de los espejos
};
float luma(vec3 c) { return dot(c, vec3(.2126, .7152, .0722)); }
vec2 octW(vec2 v) { return (1. - abs(v.yx)) * vec2(v.x >= 0. ? 1. : -1., v.y >= 0. ? 1. : -1.); }
vec2 octE(vec3 n) { n /= abs(n.x) + abs(n.y) + abs(n.z); return n.z >= 0. ? n.xy : octW(n.xy); }
vec3 octD(vec2 e) { vec3 n = vec3(e, 1. - abs(e.x) - abs(e.y)); if (n.z < 0.) n.xy = octW(n.xy); return normalize(n); }
vec3 posDe(vec2 uv, float d) { vec4 p = uIVP * vec4(uv * 2. - 1., d, 1.); return p.xyz / p.w; }
vec3 rayo(vec2 uv) { vec4 p = uIVP * vec4(uv * 2. - 1., .5, 1.); return normalize(p.xyz / p.w - uLluvia.yzw); }
float ign(vec2 p) { return fract(52.9829189 * fract(dot(p, vec2(.06711056, .00583715)))); }
float ignT(vec2 p) { return ign(p + 5.588238 * mod(uT.z, 64.)); }
// Recortes: con .5 o mas el pixel queda. a: cuanto tapa el texel; niv: nivel de la textura. Las hojas se engordan un poco de lejos para que la copa no ralee; un tejido de alambre de lejos es un velo: cada pixel tira el dado y el promedio en el tiempo da la transparencia.
float recorte(float a, float niv, bool hoja, float dado) { niv = max(niv, 0.); return hoja ? a * (1. + .24 * niv) : mix(a, a - dado + .5, smoothstep(.8, 2.2, niv)); }
float hash1(float n) { return fract(sin(n) * 43758.5453); }
float hash2(vec2 p) { vec3 q = fract(vec3(p.xyx) * .1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
vec3 hash32(vec2 p) { vec3 q = fract(vec3(p.xyx) * vec3(.1031, .1030, .0973)); q += dot(q, q.yxz + 33.33); return fract((q.xxy + q.yzz) * q.zyx); }
float hash3(vec3 p) { p = fract(p * .1031); p += dot(p, p.zyx + 31.32); return fract((p.x + p.y) * p.z); }
float ruido(vec3 p) { vec3 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(mix(hash3(i), hash3(i + vec3(1, 0, 0)), f.x), mix(hash3(i + vec3(0, 1, 0)), hash3(i + vec3(1, 1, 0)), f.x), f.y), mix(mix(hash3(i + vec3(0, 0, 1)), hash3(i + vec3(1, 0, 1)), f.x), mix(hash3(i + vec3(0, 1, 1)), hash3(i + vec3(1, 1, 1)), f.x), f.y), f.z); }
float fbm(vec3 p) { return ruido(p) * .5 + ruido(p * 2.03 + 7.1) * .25 + ruido(p * 4.01 + 3.7) * .125 + ruido(p * 8.05) * .0625; }
vec3 aLin(vec3 c) { return mix(c / 12.92, pow((c + .055) / 1.055, vec3(2.4)), step(.04045, c)); }
vec3 aSrgb(vec3 c) { return mix(c * 12.92, 1.055 * pow(max(c, vec3(1e-6)), vec3(1. / 2.4)) - .055, step(.0031308, c)); }
// Color de cuerpo negro normalizado (luminancia 1) para T en kelvin.
vec3 negro(float T) { float t = T / 100.; vec3 c; c.r = t <= 66. ? 1. : clamp(1.292936 * pow(t - 60., -.1332047), 0., 1.); c.g = t <= 66. ? clamp(.3900816 * log(t) - .6318414, 0., 1.) : clamp(1.1298909 * pow(t - 60., -.0755148), 0., 1.); c.b = t >= 66. ? 1. : t <= 19. ? 0. : clamp(.5432068 * log(t - 10.) - 1.1962541, 0., 1.); c = aLin(c); return c / max(luma(c), 1e-3); }
