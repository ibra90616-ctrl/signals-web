#include "comun.glsl"
struct Ch { vec4 p, uv, up, ex; }; layout(std430, binding = 0) readonly buffer Chs { Ch ch[]; };
layout(binding = 0) uniform sampler2DArray tAlb; layout(binding = 1) uniform sampler2DArray tNrm; layout(binding = 2) uniform sampler2DArray tOrm; layout(binding = 7) uniform samplerCube tColor;
in vec3 vPos, vN; in vec2 vM; in float vAgua, vAlt; flat in uint vI; in vec4 vCl, vPr;
layout(location = 0) out vec4 o0; layout(location = 1) out vec2 o1; layout(location = 2) out vec4 o2; layout(location = 3) out vec3 o3; layout(location = 4) out vec2 o4;
uniform int uNZ; uniform vec4 uZona[24]; // zonas aplanadas: centro rel. camara + r1; (r2, tipo, 0, 0)
uniform float uNoche;
struct Capa { vec3 a; vec2 n; float r; };
vec2 gDx, gDy; // derivadas de vM, calculadas fuera de las ramas
Capa muestraG(float l, vec2 u, float t, float dist, vec2 dx, vec2 dy) { // dos escalas para disimular la repeticion
    Capa c; vec2 q = u / t; dx /= t; dy /= t; float k = smoothstep(4., 40., dist / t); vec3 a = vec3(0); vec2 n = vec2(0); float w = 1. - k * .75; if (w > .3 || k < 1.) { a = textureGrad(tAlb, vec3(q, l), dx, dy).rgb * w; n = (textureGrad(tNrm, vec3(q, l), dx, dy).rg * 2. - 1.) * w; } else w = 0.;
    c.r = textureGrad(tOrm, vec3(q, l), dx, dy).r; if (k > 0.) { vec2 g = q * .137 + 3.3; a += textureGrad(tAlb, vec3(g, l), dx * .137, dy * .137).rgb * k * .75; n += (textureGrad(tNrm, vec3(g, l), dx * .137, dy * .137).rg * 2. - 1.) * k * .75; w += k * .75; } c.a = a / w; c.n = n / w; return c;
}
Capa muestra(float l, vec2 u, float t, float dist) { return muestraG(l, u, t, dist, gDx, gDy); }
void suma(inout Capa c, inout float W, float w, float l, float t, float dist) { if (w < .025) return; Capa q = muestra(l, vM, t, dist); c.a += q.a * w; c.n += q.n * w; c.r += q.r * w; W += w; }
Capa mezcla(Capa a, Capa b, float k) { a.a = mix(a.a, b.a, k); a.n = mix(a.n, b.n, k); a.r = mix(a.r, b.r, k); return a; }
vec3 media(float l) { return textureLod(tAlb, vec3(.5, .5, l), 7.).rgb; }
float vn(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(hash2(i), hash2(i + vec2(1, 0)), f.x), mix(hash2(i + vec2(0, 1)), hash2(i + vec2(1, 1)), f.x), f.y); }
void main() {
    vec3 up = normalize(uCam.xyz * 1000. + vPos), N = normalize(vN), v = normalize(-vPos); float dist = length(vPos), cu = uAtm.z; vec3 mac = texture(tColor, up).rgb; float pend = 1. - clamp(dot(N, up), 0., 1.); vec3 ex = normalize(ch[vI].ex.xyz - up * dot(ch[vI].ex.xyz, up)), ey = cross(up, ex); vec3 alb = mac; float rug = .95, met = 0.; vec3 n = N; float marca = 0.; vec3 emi = vec3(0);
    gDx = dFdx(vM); gDy = dFdy(vM); vec2 da = vec2(dFdx(vAlt), dFdy(vAlt)); vec2 ux1 = vec2(gDx.x, da.x), ux2 = vec2(gDy.x, da.y), uy1 = vec2(gDx.y, da.x), uy2 = vec2(gDy.y, da.y); vec3 aw = abs(vec3(dot(N, ex), dot(N, ey), 0)); // proyeccion lateral para acantilados
    float cerca = 1. - smoothstep(1500., 9000., dist); float g1 = vn(vM / 37.) * .6 + vn(vM / 9.) * .4, g2 = vn(vM / 211. + 7.);
    if (vAgua > .012 && cu < 1.5) { // mar y lagos
        float prof = vAgua * vAgua * 200.; vec3 hondo = mix(vec3(.004, .020, .034), mac * .35, .35), playa = mix(mac, vec3(.10, .22, .20), .5); alb = mix(playa, hondo, 1. - exp(-prof * .35)); float t = uT.x, vi = .25 + uViento.w * .06; vec2 q = vM; vec2 g = vec2(0); float am = 1.; mat2 R = mat2(.8, .6, -.6, .8); float f = .045; vec2 di = normalize(vec2(dot(uViento.xyz, ex), dot(uViento.xyz, ey)) + 1e-3); for (int i = 0; i < 9; i++) { float lam = 1. / f; float w = sqrt(9.81 * f * 6.283); float fa = smoothstep(lam * 1.5, lam * .25, dist * uRes.w * 3.); if (fa > 0.) { float ph = dot(q, di) * f * 6.283 - t * w + float(i) * 1.7; g += di * cos(ph) * am * fa * exp(sin(ph) - 1.); } di = R * di; f *= 1.63; am *= .93; } vec2 rr = vec2(vn(q * 1.7 + t * .7), vn(q * 1.7 + 31. - t * .6)) - .5; g += rr * .5 * smoothstep(120., 5., dist);
        n = normalize(up - (ex * g.x + ey * g.y) * .16 * vi); rug = clamp(.05 + .16 * smoothstep(20., 4000., dist) + .02 * uViento.w * .3, .04, .3); marca = 4.; float esp = smoothstep(.985, 1.02, vn(q * .35 + t * .08) * .5 + vn(q * 1.9 - t * .3) * .35 + uViento.w * .022) + (1. - smoothstep(0., .5, prof)) * smoothstep(.45, .7, vn(q * .8 + vec2(sin(t * .5) * 1.5, 0.)) ) * .7; alb = mix(alb, vec3(.55), clamp(esp, 0., .8)); rug = mix(rug, .7, clamp(esp, 0., 1.)); if (dist > 30000.) { rug = .22; }
    } else if (cerca > 0. || cu > .5) {
        Capa c; float roca = smoothstep(.10, .30, pend + (g1 - .5) * .10); vec2 uL = aw.x > aw.y ? vec2(vM.y, vAlt) : vec2(vM.x, vAlt), gLx = aw.x > aw.y ? uy1 : ux1, gLy = aw.x > aw.y ? uy2 : ux2;
        if (cu < 1.5) {
            float ver = smoothstep(.004, .035, mac.g - max(mac.r * .92, mac.b)), bri = luma(mac), rojo = smoothstep(1.25, 1.9, mac.r / max(mac.b, .003)), nie = smoothstep(.42, .62, bri) * smoothstep(1.35, 1.1, mac.r / max(mac.b, .01)); 
            float kA = smoothstep(.16, .34, bri + (g2 - .5) * .1), kS = smoothstep(.25, .7, ver * .8 + (1. - rojo) * .25 + (g1 - .5) * .7), kP = smoothstep(.35, .75, ver + (g1 - .5) * .6), kN = nie * (1. - roca * .7), W = 0., q = (1. - kN) * (1. - roca); c.a = vec3(0); c.n = vec2(0); c.r = 0.; // solo se muestrean las capas que pesan
            suma(c, W, q * kP, 66., 2.2, dist); suma(c, W, q * (1. - kP) * kS, 67., 2.6, dist); suma(c, W, q * (1. - kP) * (1. - kS) * kA, 62., 3.4, dist); suma(c, W, q * (1. - kP) * (1. - kS) * (1. - kA), 68., 3., dist); suma(c, W, kN, 65., 3., dist); float wr = (1. - kN) * roca; if (wr > .025) { Capa z = muestraG(69., uL, 7., dist, gLx, gLy); c.a += z.a * wr; c.n += z.n * wr; c.r += z.r * wr; W += wr; } c.a /= max(W, .01); c.n /= max(W, .01); c.r /= max(W, .01);
            float pl = 1. - smoothstep(.6, 3.2, vAlt); if (pl > 0. && pend < .1 && uCam.w < 20000.) c = mezcla(c, muestra(70., vM, 4., dist), pl);
        } else if (cu < 2.5) { c = muestra(59., vM, 3., dist); c.n *= .8; c.r = 1.; if (roca > 0.) c = mezcla(c, muestraG(58., uL, 6., dist, gLx, gLy), roca * .35); }
        else { c = muestra(61., vM, 3., dist); float kp = smoothstep(.5, .8, g1 * .6 + g2 * .5) * .6; if (kp > .02) c = mezcla(c, muestra(60., vM, 4., dist), kp); if (roca > 0.) c = mezcla(c, muestraG(60., uL, 6., dist, gLx, gLy), roca); c.r = max(c.r, .9); }
        vec3 dt = c.a / max(vec3(luma(textureLod(tAlb, vec3(vM / 40., cu < 1.5 ? 68. : cu < 2.5 ? 59. : 61.), 9.).rgb)), .02); float k = cu < 1.5 ? .62 * cerca : .15 * cerca; vec3 fina = mac * mix(vec3(1), clamp(vec3(luma(dt)), .35, 2.2), cerca * .9); alb = mix(fina, c.a * (cu < 1.5 ? clamp(luma(mac) / max(luma(c.a), .02), .55, 1.5) : 1.), k); float f2 = 1. - smoothstep(60., 1200., dist); n = normalize(N + (ex * c.n.x + ey * c.n.y) * (.35 + .65 * f2) * cerca); rug = mix(.95, c.r, cerca);
        for (int i = 0; i < uNZ; i++) { vec4 a = uZona[i * 2], b = uZona[i * 2 + 1]; float d = length(vPos - a.xyz); if (d > b.x) continue; float w = 1. - smoothstep(a.w, b.x, d + (g1 - .5) * (b.x - a.w) * .7); w *= cerca; if (b.y > .5) { float l = b.y > 3.5 ? 66. : b.y > 2.5 ? 59. : b.y > 1.5 ? 68. : 63.; Capa z = muestra(l, vM, 2.6, dist); vec3 col = z.a; if (cu > 2.5) col *= vec3(1.05, .62, .42); if (cu > 1.5 && cu < 2.5) col = z.a * .9; alb = mix(alb, col * (.85 + .3 * g2), w); n = normalize(mix(n, normalize(N + (ex * z.n.x + ey * z.n.y)), w)); rug = mix(rug, .95, w); } }
        alb *= .88 + .24 * mix(.5, g1 * .5 + g2 * .5, cerca); if (uAmb.w > 0. && cu < 1.5) { alb *= 1. - .45 * uAmb.w; rug = mix(rug, .35, uAmb.w * smoothstep(.45, .7, g2)); }
        if (cu > 1.5 && cu < 2.5) marca = 5.;
    }
    o0 = vec4(sqrt(clamp(alb, 0., 1.)), 1.); o1 = octE(n); o2 = vec4(rug, met, marca / 8., 0); o3 = emi; o4 = (vCl.xy / vCl.w - vPr.xy / vPr.w) * .5;
}
