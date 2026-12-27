// Pasada de luz: sol + sombras + ambiente + luces locales + cielo + perspectiva aerea.
#include "comun.glsl"
#include "atm.glsl"
#include "pbr.glsl"
#include "agua.glsl"
#include "nube.glsl"
#include "ciudad.glsl"
#include "astros.glsl"
layout(binding = 53) uniform sampler2D tCon; layout(binding = 8) uniform sampler2D g0; layout(binding = 9) uniform sampler2D g1; layout(binding = 10) uniform sampler2D g2; layout(binding = 11) uniform sampler2D g3; layout(binding = 12) uniform sampler2D gz; layout(binding = 13) uniform sampler2D tAO;
uniform float uRell; // luz de relleno en el vacio, en brillo de pantalla
#include "reflejo.glsl"
#include "trazo.glsl"
#include "humo.glsl"
#include "campo.glsl"
in vec2 vUv; out vec4 o;
// Venus: la luz del cielo cambia con la altura del suelo lejano y, cerca, las sombras de la luz cenital hacen de oclusion bajo los objetos.
float luzV(vec3 P, vec3 n, vec3 pk, vec3 ck) {
    vec3 S = uSolReal.xyz; float k = clamp(luma(multi(pk, S)) / max(luma(multi(ck, S)), 1e-6), 0., 4.), w = (1. - smoothstep(45e3, 52e3, uCam.w)) * smoothstep(-.1, .6, dot(n, uUp.xyz)); if (w <= 0. || uLuces.y < .5) return k; float o = 1.;
    for (int c = 0; c < 4; c++) { if (uSombK[c].y <= 0.) continue; vec4 h = uSomb[c] * vec4(P + uUp.xyz * uSombK[c].x * 2.5, 1.); vec3 u = h.xyz; u.xy = u.xy * .5 + .5; vec2 m = abs(u.xy - .5); if (max(m.x, m.y) > .46 || u.z < 0. || u.z > 1.) continue;
        float a = ignT(gl_FragCoord.xy) * 6.2832, ca = cos(a), sa = sin(a), e = .5 / uSombK[c].y; mat2 R = mat2(ca, sa, -sa, ca); o = 0.; for (int i = 0; i < 12; i++) { vec2 q = R * VOG[i] * e; o += texture(tSombra, vec4(u.xy + q * .6, float(c), u.z)) + texture(tSombra, vec4(u.xy + q.yx * 3.2, float(c), u.z)); } o /= 24.; break; }
    return k * mix(1., .22 + .78 * o, w);
}
// Las luces de cerca sobre el agua: facetas de Beckmann, que no brillan hacia atras a kilometros como haria un metal.
vec3 lucesAgua(vec3 p, vec3 n, vec3 v, vec3 dif, float al2) {
    vec3 s = vec3(0), l; int N = int(uLuces.x); for (int i = 0; i < N; i++) { LuzG L = luces[i]; float at = llega(L, p, l), k = 1., e = sqrt(max(al2, .004)); if (at <= 0.) continue; vec3 q = l; if (L.c.w > 1.5) q = tramoLlama(L, p, reflect(-v, n), e, k); s += (brilloAgua(n, v, q, e * e) * k + dif * max(dot(n, l), 0.) / PI) * L.c.rgb * at; }
    return s * uT.w;
}
// La sombra de lo que esta pegado: un rayo corto hacia el Sol sobre la imagen de profundidad. El mapa de sombras no llega a ver la suela de un zapato, un zocalo o el borde de una vereda.
float roce(vec3 P, vec3 n, vec3 s, float az) {
    float D = length(P); if (D > 130. || uLuces.z < 1.5) return 1.; float L = .20 + .012 * D; vec3 A = P + n * (.004 + .0012 * D);
    for (int i = 0; i < 12; i++) { float t = (float(i) + az) / 12.; vec4 c = uVP * vec4(A + s * (L * t), 1.); if (c.w <= 0.) break; vec2 u = c.xy / c.w * .5 + .5; if (min(u.x, u.y) < 0. || max(u.x, u.y) >= 1.) break; float z = texelFetch(gz, ivec2(u * uRes.xy), 0).r; if (z <= 0.) continue; float d = c.w - uLuces.w / z; if (d > .010 + .002 * D && d < .06 + .009 * D) return mix(smoothstep(.55, 1., t) * .8, 1., smoothstep(80., 130., D)); }
    return 1.;
}
void main() {
    float z = texture(gz, vUv).r; vec3 d = rayo(vUv), ck = uCam.xyz; bool atm = uAtm.y > .5; vec3 E = uSolE.rgb; vec3 c;
    if (z <= 0.) {
        if (uAmb.y > .5) { o = vec4(textureLod(tAmb, d, 1.).rgb * uAmb.x, 0); return; }
        vec3 T = vec3(1), L = vec3(0); if (atm) { if (length(ck) < RT - 1.) { vec4 s = texture(tCielo, uvCielo(normalize(ck), d, uSol.xyz, length(ck))); L = s.rgb; vec2 g = esfera(ck, d, RB); T = g.x > 0. ? vec3(0) : vec3(s.a); } else { float t0 = 0., t1 = 1e9; vec2 g = esfera(ck, d, RB); if (g.x > 0.) t1 = g.x; if (tramo(ck, d, t0, t1)) L = marchar(ck, d, t0, t1, 28, uSol.xyz, ignT(gl_FragCoord.xy), T); if (g.x > 0.) T = vec3(0); } } else if (esfera(ck, d, RB).x > 0.) T = vec3(0);
        if (VENUS && atm) L *= vetasV(ck, d); { float br = luma(L * E) / max(uT.w, 1e-9), ve = clamp(1. - (log2(max(br, 1e-9)) * .30103 + 7.) / 3.6, 0., 1.); ve = mix(ve * ve, exp(-luma(L * E) * 30.), smoothstep(2e4, 6e4, uCam.w)); c = L * E + astros(d, T, ve); } if (VENUS) c += vec3(3.35, .4, .01) * 4.6e-7 * uT.w * exp(-max(uCam.w, 0.) / 14e3) * (1. - T); o = vec4(min(c, vec3(6e4)), 0); return;
    }
    vec4 a = texture(g0, vUv), m = texture(g2, vUv); vec3 alb = a.rgb * a.rgb, n = octD(texture(g1, vUv).rg), P = posDe(vUv, z), v = -d; float ao = a.a * texture(tAO, vUv).r * texelFetch(tCon, ivec2(gl_FragCoord.xy), 0).r, r = m.r, met = m.g; int mk = int(m.b * 8. + .5); vec3 f0 = mix(vec3(mk == 4 ? .02 : mk == 1 ? mix(.040, .009, smoothstep(.70, .94, r)) : .04), alb, met), dif = alb * (1. - met); vec3 pk = ck + P * .001; gReg = mk == 5; gPoro = mk == 3 || mk == 4 ? 0. : smoothstep(.76, .93, r) * (1. - met); gF90 = mix(1., .10, gPoro); float Fl = 0.; if (mk == 3 && m.a > .05) { vec3 q = sqrt(f0); q = (1. - 5. * q) / (5. - q); f0 = mix(f0, q * q, m.a); gF90 *= clamp(16.7 * (f0.r + f0.g + f0.b), 0., 1.); Fl = (.04 + .96 * pow(1. - max(dot(n, v), 0.), 5.)) * m.a; dif *= 1. - Fl; } /* abajo de la laca no hay aire: la pintura casi no brilla por su cuenta, y lo que espeja la laca no llega al color */
    vec3 s = uSol.xyz, sun = E; float sh = 1.; if (uAmb.y < .5) { sun *= solEn(pk, s); if (uAtm.z < 1.5 && uAtm.y > .5 && uAtm.w >= 0.) sun *= sombraNube(pk, s, length(P) * .001 * 2. / (uRes.y * length(vec3(uVPn[0][1], uVPn[1][1], uVPn[2][1])))); }
    if (uHumo[3].z > .5) { vec2 hu = humoLuz(P, s); sun *= hu.x; ao *= mix(.42, 1., hu.y); } // la nube del despegue da sombra
    float nl = dot(n, s); vec3 dir = vec3(0); if (luma(sun) > 0. && (nl > 0. || mk == 1 || mk == 2 || mk == 4)) { sh = sombra(P, mk == 1 ? s : n, gl_FragCoord.xy); if (sh > .02 && mk != 1 && mk != 4) sh *= roce(P, n, s, ignT(gl_FragCoord.xy + 11.3)); if (uAtm.z < 1.5 && uAtm.y > .5) sh *= 1. - clamp((m.b * 8. - float(mk) - .02) / .42, 0., 1.); /* la sombra que el propio relieve de la fachada se hace (ver edificio.fs.glsl) */ dir = mk == 4 ? brilloAgua(n, v, s, clamp(r * r * r * r, 2e-4, .16)) + dif * max(dot(normalize(pk), s), 0.) / PI : brdf(n, v, s, dif, f0, r); if (mk == 1) dir += dif * vec3(.9, 1.05, .45) * max(-nl * .55 + .12, 0.) / PI; if (mk == 2) dir += dif * max(-nl * .35, 0.) / PI; if (mk == 4 && m.a > .01) dir += vec3(.018, .078, .056) * m.a * (.06 + 1.5 * pow(max(dot(d, s) * .5 + .5, 0.), 6.)) / PI; /* la cresta de una ola es delgada: a contraluz el Sol la atraviesa y se ve verde */ if (m.a > .05 && mk != 4 && nl > 0.) { vec3 h = normalize(v + s); float F = .04 + .96 * pow(1. - max(dot(v, h), 0.), 5.); dir += D_ggx(max(dot(n, h), 0.), .012) * V_smith(max(dot(n, v), 1e-3), nl, .012) * F * nl * m.a * .25; } }
    c = texture(g3, vUv).rgb + dir * sun * sh; bool capa = m.a > .05; vec3 R = reflect(-v, n); vec4 rf = vec4(0); float az = ignT(gl_FragCoord.xy + 3.7);
    if (mk == 4) { // el agua: el rayo no puede salir hacia abajo, y al ras se ven las caras de ola que miran hacia aca
        vec3 up = normalize(pk); float al2 = clamp(r * r * r * r, 1e-4, .16), al = sqrt(al2), ru = dot(R, up); R = normalize(R + up * (max(-2. * ru, 0.) + .85 * al * (1. - smoothstep(.0, .5, abs(ru))))); if (uCam.w < 2e4) rf = reflejo(P, up, R, min(r, .55), az);
        c += texture(tIrr, up).rgb * dif * uAmb.x + mix(textureLod(tAmb, R, r * 3.2).rgb * uAmb.x, rf.rgb, rf.a) * fresnelAgua(max(dot(n, v), .0), al2);
    } else { bool esp = capa || r < .45 || (met > .3 && r < .62); float cre = 0., fe = capa ? 1. : 1. - (met > .3 ? smoothstep(.50, .62, r) : smoothstep(.34, .45, r)); vec4 tr = vec4(0); if (esp) { rf = reflejo(P, n, R, capa ? .12 : r, az); rf.a *= fe; if (rf.a < .99) tr = trazo(P, n, R, capa ? .06 : r, ignT(gl_FragCoord.xy + 23.1), cre); cre *= fe; } /* se apaga de a poco: con un corte seco el plastico salia manchado */ vec3 kv = vec3(VENUS && uAmb.y < .5 ? luzV(P, n, pk, ck) : 1.); if (uAtm.z < 1.5 && (mk == 1 || mk == 6)) kv *= mix(vec3(1.10, 1.08, .50), vec3(1), smoothstep(.30, .95, a.a)); /* entre las copas llega la luz que dejan pasar las hojas */ if (mk == 1 && uAtm.z < 1.5) kv *= mix(vec3(.74, .62, .66), vec3(1), smoothstep(0., .015 * uSolReal.w, luma(sun))); /* de noche, con luz de faroles y carteles, el follaje se ve mas apagado */ Campo q = campo(P, n, R); vec3 irr = plomo(texture(tIrr, n).rgb * uAmb.x), es = plomo(entorno(P, R, r * 5.) * uAmb.x), ci = es; if (q.w > 0.) { irr = mix(irr, q.irr * uT.w, q.w); es = mix(es, mix(q.esp * uT.w, es, q.cielo), q.w); } /* en la ciudad: la luz que de verdad llega a este punto */ if (cre > 0. && !capa) es = mix(es, ci * (1. - tr.a) + tr.rgb, cre); if (uAtm.z < 1.5 && uAmb.y < .5) irr = mix(irr, vec3(luma(irr)), .52 * smoothstep(1.05, 2.1, irr.b / max(irr.r, 1e-9))); /* el ojo (y el balance de blancos de la camara) se acomoda a la sombra: queda apenas azulada, no celeste */ c += ambienteC(n, v, irr, es, dif, f0, r, ao, capa ? vec4(0) : rf) * kv; if (capa) { float F = .04 + .96 * pow(1. - max(dot(n, v), 0.), 5.); vec3 e2 = entorno(P, R, .4) * uAmb.x, c2 = e2; if (q.w > 0.) e2 = mix(e2, mix(q.esp * uT.w, e2, q.cielo), q.w); if (cre > 0.) e2 = mix(e2, c2 * (1. - tr.a) + tr.rgb, cre); c += mix(e2 * ao, rf.rgb, rf.a) * F * m.a; } }
    if (uRell > 0.) { float dia = min(luma(solEn(pk, s)), 1.), nv = max(dot(n, v), 0.), L = length(P), su = fract(m.b * 8. + .06) > .2 ? .3 * (1. - smoothstep(150., 1500., L)) : 1. - smoothstep(6e3, 2e4, L); c += (dif * .9 + f0 * .35) * uRell * su * mix(1., .15, dia) * (.3 + .7 * nv) * ao; } // naves (y un poco el suelo cercano) visibles donde no llega el Sol
    if (uAtm.z < 1.5 && uAmb.y < .5) { float nn = smoothstep(-.09, -.24, dot(uUp.xyz, uSolReal.xyz)); if (nn > 0.) c += (dif + f0 * .3) * vec3(.56, .70, 1.) * uNube.w * 8.4 * nn * (.35 + .65 * max(dot(n, uUp.xyz), 0.)) * ao * (1. - smoothstep(3e4, 2e5, uCam.w) * .8); } // luz de las estrellas y del aire: de noche el suelo no queda en negro
    if (uLuces.x > .5) c += mk == 4 ? lucesAgua(P, n, v, dif, clamp(r * r * r * r, 2e-4, .16)) : lucesLocales(P, n, v, dif, f0, r) * (.35 + .65 * ao);
    if (atm && uAmb.y < .5) { float t1 = length(P) * .001, t0 = 0.; if (t1 > .03 && tramo(ck, d, t0, t1)) { vec3 T; vec3 L = marchar(ck, d, t0, t1, t1 - t0 < 4. ? 5 : t1 - t0 < 60. ? 9 : 14, s, ignT(gl_FragCoord.xy), T); L *= E * velo(T); T = limpio(T); float lu = luma(c * T); c = c * T + L; c.g *= mix(1., verdeAire(T, L), smoothstep(.05, .45, lu / max(luma(c), 1e-9))); /* donde ya casi solo se ve aire tiene que seguir al cielo de al lado: sin esto el mar quedaba turquesa en el horizonte */ } if (uLluvia.x > 0.) { float k = cortina(t1); c = c * k + brilloLluvia(texture(tIrr, normalize(d + uUp.xyz * .25)).rgb * uAmb.x) * (1. - k); } }
    if (VENUS && uAmb.y < .5) c += vec3(3.35, .4, .01) * 5.7e-7 * uT.w * exp(-23300. * (1. / clamp(735. - 7.9 * (length(pk) - RB - aAbs.w), 200., 760.) - 1. / 735.)); // a 735 K todo brilla apenas, en rojo
    o = vec4(min(c, vec3(6e4)), 1);
}
