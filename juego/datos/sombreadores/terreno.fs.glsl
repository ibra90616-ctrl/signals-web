#include "comun.glsl"
#include "ciudad.glsl"
#include "suelo.glsl"
#include "costa.glsl"
#include "laderas.glsl"
#include "zonas.glsl"
#include "mar.glsl"
struct Ch { vec4 p, uv, up, ex; }; layout(std430, binding = 0) readonly buffer Chs { Ch ch[]; };
layout(binding = 0) uniform sampler2DArray tAlb; layout(binding = 1) uniform sampler2DArray tNrm; layout(binding = 2) uniform sampler2DArray tOrm; layout(binding = 7) uniform samplerCube tColor;
in vec3 vPos, vN; in vec2 vM; in float vAgua, vAlt, vAsp, vPaso; flat in uint vI; in vec4 vCl, vPr;
layout(location = 0) out vec4 o0; layout(location = 1) out vec2 o1; layout(location = 2) out vec4 o2; layout(location = 3) out vec3 o3; layout(location = 4) out vec2 o4;
uniform int uNZ; uniform vec4 uZona[24]; // zonas aplanadas: centro rel. camara + r1; (r2, tipo, 0, 0)
uniform vec4 uCapas[4]; // numero de capa de cada suelo, por nombre (TerrainView::setLayers): la lista de materiales puede cambiar de orden
#define ROCA uCapas[0].x
#define REGOLITO uCapas[0].y
#define MPIEDRA uCapas[0].z
#define MSUELO uCapas[0].w
#define ARENA uCapas[1].x
#define GRAVA uCapas[1].y
#define LATERITA uCapas[1].z
#define NIEVE uCapas[1].w
#define PASTO uCapas[2].x
#define PSECO uCapas[2].y
#define PTIERRA uCapas[2].z
#define HOJAR uCapas[3].z
#define ACANT uCapas[2].w
#define PLAYA uCapas[3].x
#define BASALTO uCapas[3].y
struct Capa { vec3 a; vec2 n; float r; };
float vn(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(hash2(i), hash2(i + vec2(1, 0)), f.x), mix(hash2(i + vec2(0, 1)), hash2(i + vec2(1, 1)), f.x), f.y); }
float vq(vec2 p, float per) { vec2 i = floor(p), f = fract(p), a = mod(i, per), b = mod(i + 1., per); f = f * f * (3. - 2. * f); return mix(mix(hash2(a), hash2(vec2(b.x, a.y)), f.x), mix(hash2(vec2(a.x, b.y)), hash2(b), f.x), f.y); } // el mismo, pero se repite cada per celdas: vM da la vuelta a los 1024 m y asi no se ve la junta entre trozos
vec3 zk = vec3(0), zp = vec3(0); float zh = 0.; // lo que dicen las fotos de la zona (zonas.glsl)
vec2 gDx, gDy; // derivadas de vM, calculadas fuera de las ramas
// Contra la repeticion: el suelo se reparte en manchas y cada una corre la textura un tramo al azar. Solo en las costuras hacen falta dos muestras. gA: escala fina, gB: escala grande (xy, zw: corrimientos; f: mezcla)
vec4 gA, gB; float fA, fB;
vec4 manchas(float v, out float f) { float i = floor(v); f = smoothstep(.30, .70, v - i); return fract(sin(vec4(i, i, i + 1., i + 1.) * vec4(127.1, 311.7, 127.1, 311.7) + vec4(1.3, 4.1, 1.3, 4.1)) * 4375.85); }
void toma(inout vec3 a, inout vec2 n, float l, vec2 q, vec2 dx, vec2 dy, float w, vec4 o, float f) {
    if (f < .99) { vec3 p = vec3(q + o.xy, l); float k = w * (f > .01 ? 1. - f : 1.); a += textureGrad(tAlb, p, dx, dy).rgb * k; n += (textureGrad(tNrm, p, dx, dy).rg * 2. - 1.) * k; }
    if (f > .01) { vec3 p = vec3(q + o.zw, l); float k = w * (f < .99 ? f : 1.); a += textureGrad(tAlb, p, dx, dy).rgb * k; n += (textureGrad(tNrm, p, dx, dy).rg * 2. - 1.) * k; }
}
Capa muestraG(float l, vec2 u, float t, float dist, vec2 dx, vec2 dy) { // dos escalas: la grande toma el relevo a lo lejos
    Capa c; vec2 q = u / t; dx /= t; dy /= t; float k = smoothstep(4., 40., dist / t); vec3 a = vec3(0); vec2 n = vec2(0); float w = 1. - k * .75; if (k < 1.) toma(a, n, l, q, dx, dy, w, gA, fA); else w = 0.;
    c.r = textureGrad(tOrm, vec3(q + gA.xy, l), dx, dy).r; if (k > 0.) { toma(a, n, l, q * .137 + 3.3, dx * .137, dy * .137, k * .75, gB, fB); w += k * .75; } c.a = a / w; c.n = n / w; return c;
}
Capa muestra(float l, vec2 u, float t, float dist) { return muestraG(l, u, t, dist, gDx, gDy); }
vec3 media(float l) { return textureLod(tAlb, vec3(.5, .5, l), 9.).rgb; }
vec3 cM; // color medio de las capas que se mezclaron
void suma(inout Capa c, inout float W, float w, float l, float t, float dist) { if (w < .025) return; Capa q = muestra(l, vM, t, dist); c.a += q.a * w; c.n += q.n * w; c.r += q.r * w; cM += media(l) * w; W += w; }
Capa mezcla(Capa a, Capa b, float k) { a.a = mix(a.a, b.a, k); a.n = mix(a.n, b.n, k); a.r = mix(a.r, b.r, k); return a; }
// Losas de basalto de Venus: las mismas celdas que slabs() en terrain.cpp (2 m, periodo de 1024 m). Devuelve inclinacion (xy), tono y distancia a la grieta en metros.
uint hx(int x, int y, int z) { uint h = 4242u * 0x9E3779B1u ^ uint(x) * 0x85EBCA77u ^ uint(y) * 0xC2B2AE3Du ^ uint(z) * 0x27D4EB2Fu; h ^= h >> 15; h *= 0x2C1B3C6Du; h ^= h >> 12; h *= 0x297A2D39u; h ^= h >> 15; return h; } // = hash3 de core.h
vec4 losas(vec2 m) {
    vec2 u = m * .5; ivec2 f = ivec2(floor(u)); vec2 q = u - vec2(f); float d1 = 9., d2 = 9.; vec3 a = vec3(0); for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) { int X = (f.x + i) & 511, Y = (f.y + j) & 511; uint h = hx(X, Y, 7); vec2 p = vec2(i, j) + .1 + .8 * vec2(h & 1023u, h >> 10 & 1023u) / 1023. - q; float d = length(p); if (d < d1) { d2 = d1; d1 = d; uint k = hx(Y, X, 11); a = vec3(vec2(k >> 10 & 1023u, k >> 20 & 1023u) / 1023. - .5, float(k & 1023u) / 1023.); } else if (d < d2) d2 = d; }
    return vec4(a, (d2 - d1) * 2.); }
void main() {
    vec3 up = normalize(uCam.xyz * 1000. + vPos), N = normalize(vN), v = normalize(-vPos); float dist = length(vPos), cu = uAtm.z; vec4 mc = texture(tColor, up); vec3 mac = mc.rgb, qx = dFdx(vPos), qy = dFdy(vPos); float ag = sqrt(max(vAgua, 0.) / 200.), lago = 0., nev = 0.; vec2 dAg = vec2(dFdx(vAgua), dFdy(vAgua)); Fino fi = Fino(vec3(0), 0., vec3(0), 0.); float zr = 0., ola = 1.;
    if (cu < 1.5 && uNRec > 0) { Zona z = zonaReal(vPos, qx, qy, mc, vPaso); mc = z.c; mac = mc.rgb; zr = max(z.k.x, max(z.k.y, z.k.z)); ola = z.ola; zk = z.k; zp = z.pend; zh = z.kh; for (int i = 0; i < uNZ; i++) mc.a *= smoothstep(uZona[i * 2].w, uZona[i * 2 + 1].x, length(vPos - uZona[i * 2].xyz)); } // donde se nivelo para una base no queda agua
    if (cu < 1.5 && uSueOk > .5) { // Tierra: lo que hay entre los puntos del mapa sale de fotos y relieves reales
        float ri = .001 / uUp.w, asp = vAsp * vAsp * 4000., w = mix(costa(mc.a, up, asp, max(length(qx), length(qy)) * .001), mc.a, zr); fi = sueloFino(up, (qx - up * dot(qx, up)) * ri, (qy - up * dot(qy, up)) * ri, asp, vPaso, smoothstep(28., 110., luzN(up, 0.)) * (1. - zr), vec2(1. - zr, (1. - .8 * zk.y) * (1. - zk.z))); fi.pend = mix(fi.pend, zp, zh); N = normalize(N / max(dot(N, up), .2) - fi.pend);
        if (ignT(gl_FragCoord.xy) < smoothstep(mix(120., 5., zr), mix(420., 16., zr), vPaso) || vAlt > 240.) ag = w > .5 ? max(ag, mix(.35, .06, zr)) : 0.; // de lejos la costa sale del mapa, punto por punto; de cerca, de la malla
        float hp = max(length(qx), length(qy)) * .001, mon = smoothstep(30., 130., asp);
        if (ag < .003) { // tierra firme
            vec4 su = vec4(0); if (mon > 0.) { vec3 q = N / max(dot(N, up), .2); su = surcos(up * uUp.w, up, up - q, hp, vPaso * .018, mon) * mon; N = normalize(q - su.xyz); }
            float pe = 1. - dot(N, up), n1 = ruidoG(up * uUp.w / 1.9, 41u), n2 = ruidoG(up * uUp.w / .43, 42u), lc = luma(fi.col); fi.col = mix(vec3(lc), fi.col, .62) * (1. - .55 * mon); mac *= exp(fi.col + su.w * .20); lago = step(.5, fi.agua) * step(pe, .012); ag = lago * .3;
            if (mon > 0. && lago < .5) { float br = luma(mac), ver = smoothstep(-.02, .10, (2. * mac.g - mac.r - mac.b) / (mac.r + mac.g + mac.b + 1e-4)), la = vAlt - fi.nieve + 1000. + n1 * 420. + n2 * 200.; // laderas: bosque oscuro hasta el limite de los arboles, pradera y pedregal arriba, roca en lo empinado
                float bq = ver * (1. - smoothstep(-180., 160., la)) * smoothstep(-.34, .10, n1 * .8 + n2 * .7 + pe * 1.2); mac = mix(mac, vec3(.030, .046, .020) * clamp(br / .07, .7, 1.7), bq * .80 * mon); mac = mix(mac, br * vec3(1.16, 1.04, .72), (1. - bq) * ver * smoothstep(-200., 300., la) * .55 * mon);
                float ro = smoothstep(.10, .26, pe + n2 * .05 + su.w * .03) * mon * mix(1. - .72 * ver, 1., smoothstep(-500., 250., la)); mac = mix(mac, mix(vec3(.150, .143, .136), mac * (.145 / max(br, .02)), .42) * (1. + .30 * su.w), ro * .78); }
            nev = smoothstep(-140., 260., vAlt - fi.nieve + n1 * 420. + n2 * 220. + su.w * 90.) * (1. - smoothstep(.12, .34, pe)) * (1. - lago); mac = mix(mac, vec3(.80, .84, .88), nev);
        } else if (mac.g > .02 && w > .5 && zr < 1.) { // bajos y bancos de arena: el mapa los trae borrosos (2,4 km); se corre el lugar donde se lee para que el borde quede recortado, y se le dibujan canales
            vec3 dq = vec3(0); float n = 0., a = 1., wl = 7., cl = smoothstep(800., 7000., dist); /* de cerca el fondo se ve parejo */ for (int o = 0; o < 5; o++) { float k = 1. - smoothstep(wl * .22, wl * .5, hp); if (k <= 0.) break; vec3 q = up * uUp.w / wl; dq += a * k * cl * vec3(ruidoG(q, 900u + uint(o)), ruidoG(q + 31.7, 900u + uint(o)), ruidoG(q + 77.1, 900u + uint(o))); n += a * k * cl * ruidoG(q * vec3(1.6, 1.6, 1.) + 13.9, 940u + uint(o)); wl *= .5; a *= .60; }
            const vec3 F = vec3(.003, .010, .033); vec3 m2 = texture(tColor, up + dq * (3.4 / uUp.w)).rgb; float sh = clamp((m2.g - .012) / .22, 0., 1.), s2 = clamp(mix(sh, smoothstep(0., 1., sh), .7) + n * 1.1 * sh * (1. - sh), 0., 1.); mac = mix(mac, max(F + (m2 - F) * clamp(s2 / max(sh, .03), .2, 1.7), vec3(.003, .010, .030)), smoothstep(.02, .05, mac.g) * (1. - zr)); } }
    float pend = 1. - clamp(dot(N, up), 0., 1.); vec3 ex = normalize(ch[vI].ex.xyz - up * dot(ch[vI].ex.xyz, up)), ey = cross(up, ex); vec3 alb = mac; float rug = .95, met = 0.; vec3 n = N; float marca = 0.; vec3 emi = vec3(0); float copas = 0.;
    vec3 mv = mac; if (cu < 1.5) { // Tierra: donde el esparcido planta bosque (misma cuenta que bio() en sim/dispersion.cpp) el suelo lejano toma el color de las copas; el resto, un poco mas vivo
        float bm = luma(mac), gv = (2. * mac.g - mac.r - mac.b) / (mac.r + mac.g + mac.b + 1e-4), bq = smoothstep(.12, .75, smoothstep(.05, .20, gv) * (1. - smoothstep(.055, .11, bm))); mv = max(mix(vec3(bm), mac, 1.08), vec3(.002)); mv = mix(mv, vec3(.034, .053, .0185) * clamp(bm / .055, .65, 1.5), bq * mix(.45, .88, smoothstep(300., 2600., dist)));
        float lb = clamp((bm - .045) / .17, 0., 1.), gc = (1. - smoothstep(400., 3000., dist)) * (1. - smoothstep(.30, .45, bm)); vec3 gu = vec3(max(mv.r, mix(.88, 1., lb) * mv.g), mv.g, min(mv.b, mix(.50, .84, lb) * mv.g)); mv = mix(mv, gu * (luma(mv) / max(luma(gu), 1e-4)), gc); alb = mv; } // la foto trae el azul del aire y la sombra de las copas: de cerca, tierra y pasto nunca son celestes
    gDx = dFdx(vM); gDy = dFdy(vM); gA = manchas(vq(vM * .125 + 3., 128.) * 4. + vq(vM * .3125 + 11., 320.) * 2.5, fA); gB = manchas(vq(vM * .01953125 + 5., 20.) * 4. + vq(vM * .046875 + 1., 48.) * 2.5, fB); vec2 da = vec2(dFdx(vAlt), dFdy(vAlt)); vec2 ux1 = vec2(gDx.x, da.x), ux2 = vec2(gDy.x, da.y), uy1 = vec2(gDx.y, da.x), uy2 = vec2(gDy.y, da.y); vec3 aw = abs(vec3(dot(N, ex), dot(N, ey), 0)); // proyeccion lateral para acantilados
    float cerca = 1. - smoothstep(1500., 9000., dist); float g1 = vq(vM / 32., 32.) * .6 + vq(vM / 8., 128.) * .4, g2 = vq(vM / 204.8 + 7., 5.);
    if (ag > .003 && cu < 1.5) { // mar y lagos
        float prof = ag * ag * 200., lej = smoothstep(9e3, 50e3, dist), hu = max(length(gDx), length(gDy)), U = mix(uOlaR.y, 6.5, smoothstep(3e4, 3e5, dist)); vec3 hondo = mix(mix(vec3(.004, .020, .034), textureLod(tColor, up, 5.).rgb * .35, .35), mac, lej), playa = mix(mac, vec3(.10, .22, .20), .5); alb = mix(playa, hondo, max(1. - exp(-prof * .35), lej)); alb = mix(alb, vec3(.0065, .0125, .0145), lago); if (zr > 0.) alb = mix(alb, mix(mac, max(mac, vec3(.150, .142, .098)), exp(-prof * 1.7) * .7), zr); /* de lejos manda el color del mapa, que ya trae el fondo claro de los bajos */
        float cal = mix(1., .30, max(lago, 1. - ola)) * mix(1., (.003 + .00512 * 6.5) / (.003 + .00512 * uOlaR.y), smoothstep(3e4, 3e5, dist)); vec4 O = olas(vM, gDx, gDy, cal, max(prof, .05) + lago * 9., mix(1., rizado(up, hu * .001), smoothstep(0., 6., prof + lago * 9.) * .85 + .15)); n = normalize(up - ex * O.x + ey * O.y); /* de lejos el viento de aca ya no dice nada: el promedio de los mares */
        float t = uT.x, ce = 1. - smoothstep(1.2, 5., hu), z0 = 2.09 - .87 * log2(max(U, 1.) / 12.), pic = vn(vM * .9 + t * .06) * .5 + vn(vM * 3.7 - t * .11) * .3 + vn(vM * 11. + 7.) * .2, esp = smoothstep(z0 - .12, z0 + .75, O.z + (pic - .5) * 1.5) * smoothstep(.28, .62, pic) * ce * cal; // espuma: donde la ola se pone empinada, con la cantidad que se mide para cada viento (Monahan)
        // Rompientes. La ola tarda en llegar a la orilla 19,3 s por cada metro de hondura (playa de arena), asi que la fase sale de la profundidad: cada linea llega 8 s despues de la anterior y se junta con ella al subir el fondo.
        if (prof < 5. && lago < .5 && ola > .3) {
            float ol = smoothstep(.35, .75, ola), al = (vq(vM / 256. + 3., 4.) - .5) * 4.2 + (vq(vM / 64., 16.) - .5) * 1.9 + (vq(vM / 16. + 5., 64.) - .5) * .7, fi = (prof * 15.2 + t * .7853982 + al) * .1591549, nn = mod(floor(fi), 16.), ph = fract(fi), cr = 1. - smoothstep(1.5, 7., hu);
            float rom = 1.25 + (vq(vM / 128. + 9., 8.) - .5) * .9 + .07 * (U - 7.), fu = smoothstep(rom + .30, rom - .12, prof) * smoothstep(.20, .52, vq(vM / 64. + 9. + vec2(nn * 7., nn * 3.), 16.) + .25 * U / 12.); // desde donde rompe, y que tramos de cada ola
            float fr = smoothstep(0., .04, ph) * exp(-ph * 7.) * 1.2 * smoothstep(.12, .42, pic), es = smoothstep(0., .07, ph) * exp(-ph * 2.6) * .55 * smoothstep(.30, .62, pic), ri = smoothstep(.32, .0, prof + sin(t * .5497787 + al * 1.6) * .10) * smoothstep(.38, .66, pic);
            esp = max(esp, max(fu * max(fr, es), ri) * ol * (1. - smoothstep(3., 14., hu)) * .95);
            float de = gDx.x * gDy.y - gDx.y * gDy.x, H = min(.45 * prof, .6) * smoothstep(5., 2.2, prof) * ol * cr; if (H > .01 && abs(de) > 1e-9) { vec2 gf = vec2(dAg.x * gDy.y - dAg.y * gDx.y, dAg.y * gDx.x - dAg.x * gDy.x) / de * 2.419; float m = length(gf); if (m > 1e-4) { gf *= min(1., .06 / m) * H * (smoothstep(.80, .93, ph) * (1. - smoothstep(.97, 1., ph)) * 7. - 2.6 * exp(-ph * 3.) * smoothstep(0., .03, ph)); n = normalize(n - ex * gf.x + ey * gf.y); } } // el lomo de cada ola: la cara empinada mira a la playa
        }
        if (esp > .01 && hu < .4) { vec2 q = vM + (vec2(vn(vM * 1.7 + t * .05), vn(vM * 1.7 + 19.)) - .5) * .6; vec3 e = 1. - abs(vec3(vn(q * 1.5 + t * .04), vn(q * 4.3 + 5. - t * .06), vn(q * 12.7 + 9.)) * 2. - 1.); float en = dot(e, vec3(.46, .33, .21)), u = .86 - .42 * esp, an = .05 + hu * .4; esp = mix(esp, smoothstep(u - an, u + an, en) * smoothstep(.01, .12, esp), 1. - smoothstep(.08, .4, hu)); } // de cerca la espuma es un encaje: hilos y celdas que se abren cuando se va secando
        esp += (1. - ce) * clamp(3.84e-6 * pow(U, 3.41), 0., .15); rug = clamp(sqrt(sqrt(O.w)), .10, .62); marca = 4.; alb += vec3(.0012, .0125, .0105) * smoothstep(.4, 2.6, O.z) * ce * cal; /* la cresta es delgada y deja pasar la luz */ alb = mix(alb, vec3(.55), clamp(esp, 0., .85)); rug = mix(rug, .75, clamp(esp, 0., 1.));
    } else if (cerca > 0. || cu > .5) {
        Capa c; float roca = smoothstep(.10, .30, pend + (g1 - .5) * .10); vec2 uL = aw.x > aw.y ? vec2(vM.y, vAlt) : vec2(vM.x, vAlt), gLx = aw.x > aw.y ? uy1 : ux1, gLy = aw.x > aw.y ? uy2 : ux2;
        if (cu < 1.5) {
            float ver = smoothstep(.004, .035, mac.g - max(mac.r * .92, mac.b)), bri = luma(mac), rojo = smoothstep(1.25, 1.9, mac.r / max(mac.b, .003)), nie = smoothstep(.42, .62, bri) * smoothstep(1.35, 1.1, mac.r / max(mac.b, .01)); 
            float kA = smoothstep(.16, .34, bri + (g2 - .5) * .1), kS = smoothstep(.25, .7, ver * .8 + (1. - rojo) * .25 + (g1 - .5) * .7), kP = smoothstep(.35, .75, ver + (g1 - .5) * .6), kN = nie * (1. - roca * .7), W = 0., q = (1. - kN) * (1. - roca), fo = 0.; c.a = vec3(0); c.n = vec2(0); c.r = 0.; cM = vec3(0);
            if (dist < 3000.) { // donde el esparcido planta arboles (la misma cuenta que bio() en sim/dispersion.cpp) el piso es hojarasca a la sombra
                float gv = (2. * mc.g - mc.r - mc.b) / (mc.r + mc.g + mc.b + 1e-4), bm = luma(mc.rgb), tr = smoothstep(.05, .20, gv) * (1. - smoothstep(mix(.055, .046, zr), mix(.11, .074, zr), bm)), nb = ruidoG(up * uUp.w / .310, 7001u) * .6 + ruidoG(up * uUp.w / .092, 7002u) * .4;
                fo = (zr > .5 ? smoothstep(.30, .62, tr + nb * .22) : smoothstep(-.14, .14, tr - .5 + nb * .75) * smoothstep(.02, .3, tr)) * (1. - smoothstep(.10, .22, pend)) * smoothstep(1., 1.5, vAlt) * (1. - smoothstep(500., 3000., dist)) * (1. - nie); mv = mix(mv, vec3(.080, .056, .034) * (.72 + .56 * g1), fo * .86); suma(c, W, fo, HOJAR, 2., dist); q *= 1. - .94 * fo; copas = fo; if (fo > .05) marca = 6.; } // solo se muestrean las capas que pesan
            suma(c, W, q * kP, PASTO, 2.2, dist); c.a *= vec3(.80, 1.06, .76); cM *= vec3(.80, 1.06, .76); mv = mix(mv, luma(mv) * vec3(.93, 1.10, .50), .78 * q * kP * (1. - smoothstep(200., 1400., dist)) * (1. - smoothstep(.085, .17, bri))); /* el manchon de pasto es verde oliva, no tierra tenida de verde */ suma(c, W, q * (1. - kP) * kS, PSECO, 2.6, dist); suma(c, W, q * (1. - kP) * (1. - kS) * kA, ARENA, 3.4, dist); suma(c, W, q * (1. - kP) * (1. - kS) * (1. - kA), PTIERRA, 3., dist); suma(c, W, kN, NIEVE, 3., dist); float wr = (1. - kN) * roca; if (wr > .025) { Capa z = muestraG(ACANT, uL, 7., dist, gLx, gLy); c.a += z.a * wr; c.n += z.n * wr; c.r += z.r * wr; cM += media(ACANT) * wr; W += wr; } cM /= max(W, .01); c.a /= max(W, .01); c.n /= max(W, .01); c.r /= max(W, .01);
            float pl = (1. - smoothstep(1.1, 2.6, vAlt)) * smoothstep(.10, .17, bri) * smoothstep(.2, .6, ola); if (pl > 0. && pend < .1 && uCam.w < 20000.) { c = mezcla(c, muestra(ARENA, vM, 3.4, dist), pl); cM = mix(cM, media(ARENA), pl); } // playa de mar
            float se = zh * smoothstep(.26, .34, bri) * smoothstep(.004, .0012, pend) * (1. - nie) * step(60., vAlt); if (se > .01) { c = mezcla(c, muestra(PLAYA, vM, 1.7, dist), se * .8); cM = mix(cM, media(PLAYA), se * .8); } // lago seco: arcilla partida
        } else if (cu < 2.5 || cu > 3.5 && cu < 4.5) { c = muestra(REGOLITO, vM, 3., dist); c.n *= .8; c.r = 1.; if (roca > 0.) c = mezcla(c, muestraG(ROCA, uL, 6., dist, gLx, gLy), roca * .35); } // regolito: Luna y Mercurio
        else if (cu > 4.5) { // Venus: basalto en losas, con tierra oscura en las grietas y en los bajos
            c = muestra(ROCA, vM, 5., dist); Capa z = muestra(GRAVA, vM, 2.4, dist); float gl = luma(c.a) / max(luma(media(ROCA)), .02), gz = luma(z.a) / max(luma(media(GRAVA)), .02), pt = smoothstep(.36, .62, g1 * .55 + g2 * .45 + (gl - 1.) * .25), fl = 1. - smoothstep(25., 160., dist); c.a = vec3(gl); c.n *= .55; vec2 w2 = vec2(vn(vM * 2.3 + 5.), vn(vM * 2.3 + 47.)) - .5; vec4 L = losas(vM + (vec2(vn(vM * .45), vn(vM * .45 + 31.)) - .5) * .95 + w2 * .26);
            float an = fwidth(L.w) + .01, qa = vn(vM * .8 + 9.), wd = .02 + .30 * qa * qa * qa, gr = 1. - smoothstep(wd * .35, wd + an, L.w); if (dist < 45.) { vec4 M = losas(vM * 2.6 + w2 * .9 + 77.); gr = max(gr, (1. - smoothstep(.02, .07 + fwidth(M.w), M.w)) * step(.55, L.z) * .75 * smoothstep(45., 25., dist)); c.a *= 1. + (M.z - .5) * .16 * step(.55, L.z); } // algunas losas, partidas de nuevo
            c.a *= mix(1., (.80 + .40 * L.z) * (1. - .66 * gr), fl * pt); c.n += L.xy * .16 * fl * pt; z.a = vec3(gz * .70); z.n *= .8; c = mezcla(z, c, pt * (1. - roca * .3)); if (roca > 0.) { Capa y = muestraG(ROCA, uL, 6., dist, gLx, gLy); y.a = vec3(luma(y.a) / max(luma(media(ROCA)), .02)); c = mezcla(c, y, roca); } c.r = .92; }
        else { c = muestra(MSUELO, vM, 3., dist); float kp = smoothstep(.5, .8, g1 * .6 + g2 * .5) * .6; if (kp > .02) c = mezcla(c, muestra(MPIEDRA, vM, 4., dist), kp); if (roca > 0.) c = mezcla(c, muestraG(MPIEDRA, uL, 6., dist, gLx, gLy), roca); c.r = max(c.r, .9); }
        vec3 dt = c.a / max(vec3(luma(textureLod(tAlb, vec3(vM / 40., cu < 1.5 ? PTIERRA : cu < 2.5 || cu > 3.5 ? REGOLITO : MSUELO), 9.).rgb)), .02); if (cu > 4.5) dt = c.a; float k = cu < 1.5 ? .62 * cerca : cu > 3.5 ? 0. : .15 * cerca; vec3 fina = mac * mix(vec3(1), clamp(vec3(luma(dt)), .35, 2.2), cerca * .9); if (cu < 1.5) { /* el color de la foto manda; de la textura quedan su claroscuro y lo que cada punto se aparta de su propio color medio (musgo, piedras, pasto seco), en la medida de lo vivo que es el lugar */ float lm = max(luma(mv), .004), lc = max(luma(cM), .01), lt = max(luma(c.a), .002), sa = clamp((max(mv.r, max(mv.g, mv.b)) - min(mv.r, min(mv.g, mv.b))) / lm / max((max(cM.r, max(cM.g, cM.b)) - min(cM.r, min(cM.g, cM.b))) / lc, .05), .25, 1.) * .85; vec3 qt = lm * (lt / lc) * max(mix(vec3(1), mv / lm, mix(1.12, 1., smoothstep(40., 900., dist))) + (c.a / lt - cM / lc) * sa, vec3(.05)); alb = mix(mv, qt, cerca * .92); } else alb = mix(fina, c.a, k); float f2 = 1. - smoothstep(60., 1200., dist); n = normalize(N + (ex * c.n.x + ey * c.n.y) * (.35 + .65 * f2) * cerca); rug = mix(.95, c.r, cerca); if (cu < 1.5 && uCam.w < 20000. && vAlt < 1.4) { float mj = (1. - smoothstep(.10, .62, vAlt + (g1 - .5) * .22)) * smoothstep(.15, .5, ola) * cerca; alb *= mix(1., .50, mj); rug = mix(rug, mix(.24, .10, smoothstep(.25, .04, vAlt)), mj * mj); n = normalize(mix(n, N, mj * .85)); } /* arena mojada: oscura, lisa y espejada */
        for (int i = 0; i < uNZ; i++) { vec4 a = uZona[i * 2], b = uZona[i * 2 + 1]; float d = length(vPos - a.xyz); if (d > b.x) continue; float w = 1. - smoothstep(a.w, b.x, d + (g1 - .5) * (b.x - a.w) * .7); w *= cerca; if (b.y > .5) { float l = b.y > 3.5 ? PASTO : b.y > 2.5 ? REGOLITO : b.y > 1.5 ? PTIERRA : GRAVA; Capa z = muestra(l, vM, 2.6, dist); vec3 col = b.y > 3.5 ? z.a * vec3(.47, .63, .44) : z.a; /* cesped: mas verde y menos claro que la foto */ if (cu > 2.5 && cu < 3.5) col *= vec3(1.05, .62, .42); if (cu > 1.5 && cu < 2.5) col = z.a * .9; if (cu > 3.5) col = vec3(luma(z.a)) / max(luma(media(l)), .02) * mac; alb = mix(alb, col * (.85 + .3 * g2), w); n = normalize(mix(n, normalize(N + (ex * z.n.x + ey * z.n.y)), w)); rug = mix(rug, .95, w); } }
        alb *= .88 + .24 * mix(.5, g1 * .5 + g2 * .5, cerca); if (uAmb.w > 0. && cu < 1.5) { alb *= 1. - .45 * uAmb.w; rug = mix(rug, .35, uAmb.w * smoothstep(.45, .7, g2)); }
        if (cu > 1.5 && cu < 2.5 || cu > 3.5 && cu < 4.5) marca = 5.;
    }
    if (cu < 1.5 && uCam.w > 5e3) emi += ciudades(up, uSolReal.xyz, max(length(gDx), length(gDy)) * .001) * smoothstep(5e3, 22e3, uCam.w);
    o0 = vec4(sqrt(clamp(alb, 0., 1.)), 1. - .64 * copas); o1 = octE(n); o2 = vec4(rug, met, (marca + .25) / 8., 0); o3 = emi; o4 = (vCl.xy / vCl.w - vPr.xy / vPr.w) * .5;
}
