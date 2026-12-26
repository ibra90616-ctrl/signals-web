#include "comun.glsl"
#include "ciudad.glsl"
struct Ch { vec4 p, uv, up, ex; }; layout(std430, binding = 0) readonly buffer Chs { Ch ch[]; };
layout(binding = 0) uniform sampler2DArray tAlb; layout(binding = 1) uniform sampler2DArray tNrm; layout(binding = 2) uniform sampler2DArray tOrm; layout(binding = 7) uniform samplerCube tColor;
in vec3 vPos, vN; in vec2 vM; in float vAgua, vAlt; flat in uint vI; in vec4 vCl, vPr;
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
#define ACANT uCapas[2].w
#define PLAYA uCapas[3].x
#define BASALTO uCapas[3].y
struct Capa { vec3 a; vec2 n; float r; };
float vn(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(hash2(i), hash2(i + vec2(1, 0)), f.x), mix(hash2(i + vec2(0, 1)), hash2(i + vec2(1, 1)), f.x), f.y); }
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
    vec3 up = normalize(uCam.xyz * 1000. + vPos), N = normalize(vN), v = normalize(-vPos); float dist = length(vPos), cu = uAtm.z; vec3 mac = texture(tColor, up).rgb; float pend = 1. - clamp(dot(N, up), 0., 1.); vec3 ex = normalize(ch[vI].ex.xyz - up * dot(ch[vI].ex.xyz, up)), ey = cross(up, ex); vec3 alb = mac; float rug = .95, met = 0.; vec3 n = N; float marca = 0.; vec3 emi = vec3(0);
    vec3 mv = mac; if (cu < 1.5) { // Tierra: donde el esparcido planta bosque (misma cuenta que bio() en sim/dispersion.cpp) el suelo lejano toma el color de las copas; el resto, un poco mas vivo
        float bm = luma(mac), gv = (2. * mac.g - mac.r - mac.b) / (mac.r + mac.g + mac.b + 1e-4), bq = smoothstep(.12, .75, smoothstep(.05, .20, gv) * (1. - smoothstep(.055, .11, bm))); mv = max(mix(vec3(bm), mac, 1.28), vec3(.002)); mv = mix(mv, vec3(.034, .053, .0185) * clamp(bm / .055, .65, 1.5), bq * mix(.45, .88, smoothstep(300., 2600., dist))); alb = mv; }
    gDx = dFdx(vM); gDy = dFdy(vM); gA = manchas(vn(vM * .13 + 3.) * 4. + vn(vM * .31 + 11.) * 2.5, fA); gB = manchas(vn(vM * .019 + 5.) * 4. + vn(vM * .047 + 1.) * 2.5, fB); vec2 da = vec2(dFdx(vAlt), dFdy(vAlt)); vec2 ux1 = vec2(gDx.x, da.x), ux2 = vec2(gDy.x, da.y), uy1 = vec2(gDx.y, da.x), uy2 = vec2(gDy.y, da.y); vec3 aw = abs(vec3(dot(N, ex), dot(N, ey), 0)); // proyeccion lateral para acantilados
    float cerca = 1. - smoothstep(1500., 9000., dist); float g1 = vn(vM / 37.) * .6 + vn(vM / 9.) * .4, g2 = vn(vM / 211. + 7.);
    if (vAgua > .012 && cu < 1.5) { // mar y lagos
        float prof = vAgua * vAgua * 200.; vec3 hondo = mix(vec3(.004, .020, .034), textureLod(tColor, up, 5.).rgb * .35, .35), /* mar abierto: color promedio, sin los bloques de la textura comprimida */ playa = mix(mac, vec3(.10, .22, .20), .5); alb = mix(playa, hondo, 1. - exp(-prof * .35)); float t = uT.x, U = uViento.w, hu = max(length(gDx), length(gDy)), mss = (.003 + .00512 * U) / 14., rest = .0006; // hu: huella del pixel en metros; mss: pendiente cuadratica de cada ola (Cox y Munk); lo que no se llega a ver pasa a rugosidad
        vec2 wd = vec2(dot(uViento.xyz, ex), dot(uViento.xyz, ey)), g = vec2(0); wd = U > .2 ? wd / max(length(wd), .05) : vec2(.8, .6); float cq = 1. - smoothstep(6., 40., hu); vec2 q = vM + (vec2(vn(vM / 83. + 4.), vn(vM / 83. + 61.)) - .5) * 30. * cq; float lam = 62., ra = mix(1., .55 + .9 * vn(vM / 210. + t * .01), cq);
        for (int i = 0; i < 14; i++) { float fa = 1. - smoothstep(lam * .20, lam * .48, hu); if (fa > 0.) { float an = (fract(float(i) * .618 + .13) * 2. - 1.) * (.4 + .06 * float(i)), ca = cos(an), sa = sin(an), K = 6.2832 / lam; vec2 d = vec2(ca * wd.x - sa * wd.y, sa * wd.x + ca * wd.y); float ph = dot(q, d) * K - t * sqrt(9.81 * K) + float(i) * 2.4; g += d * cos(ph) * exp(.5 * sin(ph) - .13) * sqrt(2. * mss) * fa; } rest += mss * (1. - fa * fa); lam *= .70; }
        n = normalize(up - (ex * g.x + ey * g.y) * ra); rug = clamp(sqrt(sqrt(2. * rest)), .05, .5); marca = 4.; float ce = 1. - smoothstep(1.2, 5., hu), esp = smoothstep(.985, 1.02, vn(q * .35 + t * .08) * .5 + vn(q * 1.9 - t * .3) * .35 + U * .022) * ce + (1. - smoothstep(0., .5, prof)) * smoothstep(.45, .7, vn(q * .8 + vec2(sin(t * .5) * 1.5, 0.))) * .7 * ce + (1. - ce) * clamp(3.84e-6 * pow(U, 3.41), 0., .2); alb = mix(alb, vec3(.55), clamp(esp, 0., .8)); rug = mix(rug, .7, clamp(esp, 0., 1.));
    } else if (cerca > 0. || cu > .5) {
        Capa c; float roca = smoothstep(.10, .30, pend + (g1 - .5) * .10); vec2 uL = aw.x > aw.y ? vec2(vM.y, vAlt) : vec2(vM.x, vAlt), gLx = aw.x > aw.y ? uy1 : ux1, gLy = aw.x > aw.y ? uy2 : ux2;
        if (cu < 1.5) {
            float ver = smoothstep(.004, .035, mac.g - max(mac.r * .92, mac.b)), bri = luma(mac), rojo = smoothstep(1.25, 1.9, mac.r / max(mac.b, .003)), nie = smoothstep(.42, .62, bri) * smoothstep(1.35, 1.1, mac.r / max(mac.b, .01)); 
            float kA = smoothstep(.16, .34, bri + (g2 - .5) * .1), kS = smoothstep(.25, .7, ver * .8 + (1. - rojo) * .25 + (g1 - .5) * .7), kP = smoothstep(.35, .75, ver + (g1 - .5) * .6), kN = nie * (1. - roca * .7), W = 0., q = (1. - kN) * (1. - roca); c.a = vec3(0); c.n = vec2(0); c.r = 0.; cM = vec3(0); // solo se muestrean las capas que pesan
            suma(c, W, q * kP, PASTO, 2.2, dist); c.a *= vec3(.80, 1.06, .76); suma(c, W, q * (1. - kP) * kS, PSECO, 2.6, dist); suma(c, W, q * (1. - kP) * (1. - kS) * kA, ARENA, 3.4, dist); suma(c, W, q * (1. - kP) * (1. - kS) * (1. - kA), PTIERRA, 3., dist); suma(c, W, kN, NIEVE, 3., dist); float wr = (1. - kN) * roca; if (wr > .025) { Capa z = muestraG(ACANT, uL, 7., dist, gLx, gLy); c.a += z.a * wr; c.n += z.n * wr; c.r += z.r * wr; cM += media(ACANT) * wr; W += wr; } cM /= max(W, .01); c.a /= max(W, .01); c.n /= max(W, .01); c.r /= max(W, .01);
            float pl = 1. - smoothstep(.6, 3.2, vAlt); if (pl > 0. && pend < .1 && uCam.w < 20000.) { c = mezcla(c, muestra(PLAYA, vM, 4., dist), pl); cM = mix(cM, media(PLAYA), pl); }
        } else if (cu < 2.5 || cu > 3.5 && cu < 4.5) { c = muestra(REGOLITO, vM, 3., dist); c.n *= .8; c.r = 1.; if (roca > 0.) c = mezcla(c, muestraG(ROCA, uL, 6., dist, gLx, gLy), roca * .35); } // regolito: Luna y Mercurio
        else if (cu > 4.5) { // Venus: basalto en losas, con tierra oscura en las grietas y en los bajos
            c = muestra(ROCA, vM, 5., dist); Capa z = muestra(GRAVA, vM, 2.4, dist); float gl = luma(c.a) / max(luma(media(ROCA)), .02), gz = luma(z.a) / max(luma(media(GRAVA)), .02), pt = smoothstep(.36, .62, g1 * .55 + g2 * .45 + (gl - 1.) * .25), fl = 1. - smoothstep(25., 160., dist); c.a = vec3(gl); c.n *= .55; vec2 w2 = vec2(vn(vM * 2.3 + 5.), vn(vM * 2.3 + 47.)) - .5; vec4 L = losas(vM + (vec2(vn(vM * .45), vn(vM * .45 + 31.)) - .5) * .95 + w2 * .26);
            float an = fwidth(L.w) + .01, qa = vn(vM * .8 + 9.), wd = .02 + .30 * qa * qa * qa, gr = 1. - smoothstep(wd * .35, wd + an, L.w); if (dist < 45.) { vec4 M = losas(vM * 2.6 + w2 * .9 + 77.); gr = max(gr, (1. - smoothstep(.02, .07 + fwidth(M.w), M.w)) * step(.55, L.z) * .75 * smoothstep(45., 25., dist)); c.a *= 1. + (M.z - .5) * .16 * step(.55, L.z); } // algunas losas, partidas de nuevo
            c.a *= mix(1., (.80 + .40 * L.z) * (1. - .66 * gr), fl * pt); c.n += L.xy * .16 * fl * pt; z.a = vec3(gz * .70); z.n *= .8; c = mezcla(z, c, pt * (1. - roca * .3)); if (roca > 0.) { Capa y = muestraG(ROCA, uL, 6., dist, gLx, gLy); y.a = vec3(luma(y.a) / max(luma(media(ROCA)), .02)); c = mezcla(c, y, roca); } c.r = .92; }
        else { c = muestra(MSUELO, vM, 3., dist); float kp = smoothstep(.5, .8, g1 * .6 + g2 * .5) * .6; if (kp > .02) c = mezcla(c, muestra(MPIEDRA, vM, 4., dist), kp); if (roca > 0.) c = mezcla(c, muestraG(MPIEDRA, uL, 6., dist, gLx, gLy), roca); c.r = max(c.r, .9); }
        vec3 dt = c.a / max(vec3(luma(textureLod(tAlb, vec3(vM / 40., cu < 1.5 ? PTIERRA : cu < 2.5 || cu > 3.5 ? REGOLITO : MSUELO), 9.).rgb)), .02); if (cu > 4.5) dt = c.a; float k = cu < 1.5 ? .62 * cerca : cu > 3.5 ? 0. : .15 * cerca; vec3 fina = mac * mix(vec3(1), clamp(vec3(luma(dt)), .35, 2.2), cerca * .9); if (cu < 1.5) { vec3 tx = clamp(c.a / max(cM, vec3(.012)), .2, 2.6); alb = mix(mv * mix(vec3(1), tx, cerca * .9), c.a * clamp(luma(mac) / max(luma(cM), .01), .5, 1.7), .55 * (1. - smoothstep(60., 900., dist))); } else alb = mix(fina, c.a, k); float f2 = 1. - smoothstep(60., 1200., dist); n = normalize(N + (ex * c.n.x + ey * c.n.y) * (.35 + .65 * f2) * cerca); rug = mix(.95, c.r, cerca);
        for (int i = 0; i < uNZ; i++) { vec4 a = uZona[i * 2], b = uZona[i * 2 + 1]; float d = length(vPos - a.xyz); if (d > b.x) continue; float w = 1. - smoothstep(a.w, b.x, d + (g1 - .5) * (b.x - a.w) * .7); w *= cerca; if (b.y > .5) { float l = b.y > 3.5 ? PASTO : b.y > 2.5 ? REGOLITO : b.y > 1.5 ? PTIERRA : GRAVA; Capa z = muestra(l, vM, 2.6, dist); vec3 col = b.y > 3.5 ? z.a * vec3(.47, .63, .44) : z.a; /* cesped: mas verde y menos claro que la foto */ if (cu > 2.5 && cu < 3.5) col *= vec3(1.05, .62, .42); if (cu > 1.5 && cu < 2.5) col = z.a * .9; if (cu > 3.5) col = vec3(luma(z.a)) / max(luma(media(l)), .02) * mac; alb = mix(alb, col * (.85 + .3 * g2), w); n = normalize(mix(n, normalize(N + (ex * z.n.x + ey * z.n.y)), w)); rug = mix(rug, .95, w); } }
        alb *= .88 + .24 * mix(.5, g1 * .5 + g2 * .5, cerca); if (uAmb.w > 0. && cu < 1.5) { alb *= 1. - .45 * uAmb.w; rug = mix(rug, .35, uAmb.w * smoothstep(.45, .7, g2)); }
        if (cu > 1.5 && cu < 2.5 || cu > 3.5 && cu < 4.5) marca = 5.;
    }
    if (cu < 1.5 && uCam.w > 5e3) emi += ciudades(up, uSolReal.xyz, max(length(gDx), length(gDy)) * .001) * smoothstep(5e3, 22e3, uCam.w);
    o0 = vec4(sqrt(clamp(alb, 0., 1.)), 1.); o1 = octE(n); o2 = vec4(rug, met, (marca + .25) / 8., 0); o3 = emi; o4 = (vCl.xy / vCl.w - vPr.xy / vPr.w) * .5;
}
