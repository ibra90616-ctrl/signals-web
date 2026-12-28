// Evalua la superficie de una pieza: material, pintura, diseno, desgaste, hollin y calor.
#include "relieve.glsl"
struct Sup { vec3 alb; vec3 n; float rug, met, ao; vec3 emi; float marca; float laca; float alfa; float som, chispa; }; // som: cuanto se tapa el Sol con su propio relieve; chispa: escamas de aluminio de la pintura que justo espejan el Sol
in float vAb; in vec3 vPos, vN, vT, vLoc, vNl; in vec2 vUv; in vec4 vCol, vCl, vPr; flat in uvec2 vMat; flat in uint vI; flat in float vSg;
#include "chorro.glsl"
float suave(float a, float b, float x) { float t = clamp((x - a) / (b - a), 0., 1.); return t * t * (3. - 2. * t); }
// Una pintura metalizada lleva escamas de aluminio de unas decimas de milimetro, cada una torcida a su manera. p: lugar en la pieza; e: lado de la celda; h: hacia donde tendria que mirar una escama para espejar el Sol
float destello(vec3 p, float e, vec3 h) { vec3 c = floor(p / e); vec3 a = hash32(vec2(hash3(c), hash3(c.zxy + 17.3)) * 397.1); float q = 1. - abs(2. * fract(a.x + dot(a.yzx - .5, h) * 11.) - 1.); return smoothstep(.90, 1., q) * (.25 + .75 * a.z * a.z); }
Sup superficie(bool frente) {
    Inst I = inst[vI]; Mat M = mats[vMat.x]; uint fl = floatBitsToUint(M.e.z); Sup S; int vj = int(M.e.w + .5); float D = max(I.ext2.x, .02), sem = I.ext.w; vec2 um = vUv * I.par.x; // metros
    vec2 uv = (fl & 4u) != 0u ? vUv * M.p.z : um * M.p.z + vec2(sem * 7.31, sem * 3.17); float cap = M.t.w; vec2 uvx = dFdx(uv), uvy = dFdy(uv); float niv = max(log2(max(sqrt(length(uvx) * length(uvy)) * 1024., 1e-3)), 0.); S.som = 0.; S.chispa = 0.; float hue = 1.;
    if ((fl & 20110u) == 0u && M.p.z > 0.) { float dis = length(vPos); vec3 v = -vPos / max(dis, 1e-4), n0 = normalize(vN), t0 = normalize(vT - n0 * dot(n0, vT)), b0 = cross(n0, t0) * vSg; if (!frente) n0 = -n0; gFuerza = M.p.w; Hondo h = hunde(cap, uv, 1. / M.p.z, vec3(dot(v, t0), dot(v, b0), dot(v, n0)), vec3(dot(uSol.xyz, t0), dot(uSol.xyz, b0), dot(uSol.xyz, n0)), dis * pasoPx(), max(niv - 1., 0.), ignT(gl_FragCoord.xy + 5.3)); uv += h.d; S.som = h.som; hue = h.ao; }
    vec4 A = textureGrad(tAlb, vec3(uv, cap), uvx, uvy); vec3 O = textureGrad(tOrm, vec3(uv, cap), uvx, uvy).rgb; vec2 nm = textureGrad(tNrm, vec3(uv, cap), uvx, uvy).rg * 2. - 1.; S.alfa = 1.;
    if ((fl & 8u) != 0u) { S.alfa = recorte(O.b, textureQueryLod(tOrm, uv).y, (fl & 4u) != 0u, ignT(gl_FragCoord.xy)); O.b = 1.; }
    S.alb = A.rgb * M.t.rgb; if ((fl & 4u) != 0u) S.alb *= mix(vec3(.84, .91, .80), vec3(1.16, 1.08, 1.02), fract(sem * 7.77)); S.rug = clamp(O.r * M.p.x, .04, 1.); if ((fl & 14u) == 0u) S.rug = asperoLejos(cap, S.rug, M.p.w * .8, niv); S.met = M.p.y >= 0. ? M.p.y : O.g; float ao = vCol.r; S.emi = vec3(0); S.laca = (fl & 64u) != 0u ? 1. : 0.;
    bool tapa = I.ext2.y > 1.5 && I.ext2.y < 7., cub = tapa && (fl & 1024u) != 0u, pint = (fl & 1u) != 0u || cub; float dif = tapa ? I.ext2.y - 2. : I.ext2.y > 7. ? 1. : I.ext2.y; if (cub) { S.alb = A.rgb * 1.04; S.rug *= .82; }   // cub: espuma pintada
    if ((fl & 2048u) != 0u) { // patente: la pinta el juego para cada auto (gfx/patentes.cpp)
        vec3 q = vec3(vUv, I.c3.w); vec4 L = texture(tPat, q); S.alb = L.rgb * .96; S.rug = mix(.36, .48, L.a); float cer = clamp(1.6 - textureQueryLod(tPat, vUv).y, 0., 1.); nm = vec2(texture(tPat, q - vec3(.0022, 0, 0)).a - texture(tPat, q + vec3(.0022, 0, 0)).a, texture(tPat, q - vec3(0, .0085, 0)).a - texture(tPat, q + vec3(0, .0085, 0)).a) * .75 * cer;
        if (I.ext.y < 0.) S.emi += L.rgb * -I.ext.y; // la luz de la chapa
    }
    if (pint) { // color del jugador + diseno
        vec3 c = mix(I.c1.rgb, I.c2.rgb, suave(.45, .55, vCol.b));
        if (I.c1.w >= 0.) {
            vec2 q; vec2 dx, dy; float v = I.c2.w + vLoc.z * I.c3.w;
            if (dif < .5) { float an = atan(vLoc.y, vLoc.x) * .15915494; float a2 = fract(an + 1.) ; q = vec2(an, v); float d1 = fwidth(an), d2 = fwidth(a2); vec2 g = d2 < d1 ? vec2(dFdx(a2), dFdy(a2)) : vec2(dFdx(an), dFdy(an)); dx = vec2(g.x, dFdx(v)); dy = vec2(g.y, dFdy(v)); }
            else { q = vec2(vLoc.x * I.c3.w * .5, v); dx = dFdx(q); dy = dFdy(q); }
            vec2 d = textureGrad(tDis, vec3(q, I.c1.w), dx, dy).rg; vec2 w = clamp(fwidth(d) * .7, .004, .4); vec2 k = smoothstep(.5 - w, .5 + w, d); c = mix(mix(c, I.c2.rgb, k.x), I.c3.rgb, k.y);
        }
        S.alb *= c;
        if (S.laca > .3) { float lu = luma(S.alb), mx = max(S.alb.r, max(S.alb.g, S.alb.b)), sa = (mx - min(S.alb.r, min(S.alb.g, S.alb.b))) / max(mx, .01), mt = (1. - smoothstep(.60, .75, lu)) * mix(1., .5, smoothstep(.70, .95, sa) * smoothstep(.10, .30, lu)); S.met = max(S.met, .36 * mt); S.alb *= 1. + .25 * mt; /* metalizada: el color esta en las escamas, no en un pigmento blanco */
            float fp = max(length(dFdx(vLoc)), length(dFdy(vLoc))), lv = max(log2(fp * 1.25 / .0004), 0.), i0 = floor(lv), fr = lv - i0; if (lv < 4. && dot(vN, uSol.xyz) > 0.) { vec3 h = normalize(uSol.xyz + normalize(-vPos)); h = vec3(dot(h, I.m0.xyz), dot(h, I.m1.xyz), dot(h, I.m2.xyz)); float e = .0004 * exp2(i0); S.chispa = mt * .95 * mix(destello(vLoc, e, h) * exp2(-i0 * .85), destello(vLoc, e * 2., h) * exp2(-(i0 + 1.) * .85), fr) * (1. - lv * .25); /* de lejos cada pixel junta muchas escamas: el brillo se promedia y queda liso */ } }
    }
    // ---------- Desgaste ----------
    float gol = suave(.03, .55, vAb), W = max(I.ext.x, .40 * gol); vec3 oxi = vec3(0); float relieve = M.p.w;
    if (vj > 0 && W > .001) {
        float es = clamp(D * .8, .16, 4.); vec2 q = um / es + vec2(sem * 5.13, sem * 1.71); vec3 a = texture(tDesA, q).rgb, b = texture(tDesB, q * .73 + .31).rgb, a2 = texture(tDesA, q * 2.7 + .17).rgb;
        float bor = max(suave(.25, .95, vCol.g), gol * (.20 + .34 * a2.r * a2.r)), cav = 1. - suave(.35, .95, ao), mug = clamp(a.g * .75 + cav * .9 - .28, 0., 1.), cho = b.r, man = b.g, pol = b.b; float hor = clamp(vNl.z, 0., 1.);
        vec3 tierra = uAtm.z > 4.5 ? vec3(.105, .094, .083) : uAtm.z > 3.5 ? vec3(.118, .107, .092) : uAtm.z > 2.5 ? vec3(.34, .17, .085) : uAtm.z > 1.5 ? vec3(.13, .125, .12) : vec3(.15, .12, .085);
        if (vj == 1) {
            S.alb = mix(S.alb, vec3(luma(S.alb)) * 1.04 + .012, .22 * W * suave(.35, .8, man)); // sol
            S.alb *= 1. - .34 * W * mug; S.alb = mix(S.alb, S.alb * vec3(.78, .70, .58), .55 * W * suave(.5, .95, cho) * (1. - hor));
            float um1 = 1.03 - .30 * W - bor * (.34 + .42 * W) - .10 * W * suave(.55, .9, man); float ch = suave(um1, um1 + .05, a.b * .82 + a2.b * .18), im = suave(um1 - .05, um1, a.b * .82 + a2.b * .18) - ch; ch *= step(.02, W);
            S.alb = mix(S.alb, vec3(.30, .32, .27), im * .75); S.alb = mix(S.alb, vec3(.42, .42, .41) * (1. - .35 * mug), ch); S.met = mix(S.met, .85, ch); S.rug = mix(S.rug, .46, ch); S.laca *= 1. - ch;
            float ra = suave(.62, .95, a.r) * W; S.alb = mix(S.alb, min(S.alb * 1.18 + .02, vec3(.8)), ra * .35); S.rug = clamp(S.rug + .22 * W * (man - .3) + ra * .12, .06, 1.); S.laca *= 1. - .6 * W;
        } else if (vj == 2) {
            S.alb *= 1. - .30 * W * mug; S.alb = mix(S.alb, S.alb * vec3(.80, .72, .60), .5 * W * suave(.55, .95, cho)); float ra = suave(.55, .95, a.r) * W; S.rug = clamp(S.rug + W * (.16 * man + .16 * mug + .10 * ra), .08, 1.); S.met = mix(S.met, S.met * .72, W * mug); S.alb = mix(S.alb, vec3(.62), ra * .12);
        } else if (vj == 3) {
            float ox = suave(.80 - .42 * W, 1.02 - .30 * W, a.b * .45 + mug * .30 + bor * .28 + man * .22 + cho * .18); oxi = mix(vec3(.24, .085, .028), vec3(.40, .17, .06), a2.b); S.alb = mix(S.alb * (1. - .25 * W * mug), oxi, ox * .92); S.met = mix(S.met, 0., ox); S.rug = mix(S.rug, .92, ox); relieve = mix(relieve, 1.2, ox);
            S.alb = mix(S.alb, oxi * .9, .45 * W * suave(.6, .95, cho));
        } else if (vj == 4) {
            S.alb = mix(S.alb, S.alb * vec3(1.03, .97, .84), .55 * W * man); S.alb *= 1. - .26 * W * mug; float ra = suave(.6, .95, a.r) * W; S.alb = mix(S.alb, S.alb + .10, ra * .45 + bor * W * .28); S.rug = clamp(S.rug + W * (.14 * man + .20 * ra + .1 * bor), .05, 1.);
        } else if (vj == 5) {
            S.alb *= mix(vec3(1), vec3(.80, .69, .52), W * suave(.45, .85, man) * .6); S.alb *= 1. - .28 * W * mug; S.alb = mix(S.alb, vec3(.46, .37, .26), bor * W * .55); S.rug = clamp(S.rug + .1 * W, 0., 1.);
        } else if (vj == 6) { S.alb *= mix(vec3(1), vec3(.74, .68, .58), W * suave(.35, .9, mug * .6 + man * .5) * .7); S.alb = mix(S.alb, vec3(luma(S.alb)) * 1.05, .2 * W);
        } else if (vj == 7) { S.alb *= 1. - W * (.30 * suave(.5, .9, cho) + .25 * mug + .18 * man); S.rug = clamp(S.rug + .05, 0., 1.);
        } else if (vj == 8) { float ra = suave(.55, .95, a.r) * W; S.alb = mix(S.alb, vec3(.20), ra * .22 + bor * W * .30); S.alb = mix(S.alb, tierra, W * .20 * mug); S.rug = clamp(S.rug + W * (.22 * man + .12 * ra), .1, 1.); S.laca *= 1. - .7 * W * man;
        } else { S.alb = mix(S.alb, vec3(.62, .60, .56), W * .35 * suave(.55, .95, cho)); S.alb *= 1. - W * .35 * man; }
        float pv = W * (.10 + .34 * hor) * suave(.30, .85, pol * .7 + mug * .5); S.alb = mix(S.alb, tierra * 1.7, pv * .55); S.rug = mix(S.rug, .95, pv * .5); S.met *= 1. - pv * .45;
        nm += (texture(tDesA, q + vec2(.002, 0)).b - a.b) * vec2(0.); // reservado
        ao *= 1. - .18 * W * mug;
    }
    float ho = I.ext.y < 1.5 ? I.ext.y : 0.; if (ho > .001 && (fl & 2u) == 0u) { vec3 q3 = vLoc / D * 3. + sem; float r = fbm(q3) + .35 * texture(tDesB, um / clamp(D, .2, 4.) + .5).r; float h = clamp(ho * 1.6 * r + ho * .35, 0., .96); S.alb = mix(S.alb, vec3(.018, .017, .016), h); S.rug = mix(S.rug, .97, h); S.met *= 1. - h; S.laca *= 1. - h; }
    float T = I.ext.z; if (T > 420.) { float t = T * (.93 + .10 * fbm(vLoc / D * 5. + 3.)); if (S.met > .5) S.alb = mix(S.alb, S.alb * vec3(.62, .52, .70), suave(480., 720., t) * .7); if (t > 760.) S.emi += negro(t) * 5.6e-3 * pow(t / 1000., 10.) * 18.; S.alb = mix(S.alb, vec3(.03), suave(900., 1500., t) * (1. - S.met)); }
    if ((fl & 16384u) != 0u) { nm = vec2(-chorro(M.e.y > .6, S), 0.); relieve = 1.; ao = 1.; O.b = 1.; } // agua que cae, o la espuma donde pega
    // ---------- Normal ----------
    vec3 n = normalize(vN), t = normalize(vT - n * dot(n, vT)), bt = cross(n, t) * vSg; if (!frente) { n = -n; } nm *= relieve; if (gol > .02) { vec3 q = vLoc * 17. + sem, e = vec3(.25, 0, 0); float r0 = ruido(q) + .5 * ruido(q * 2.3); vec3 g = vec3(ruido(q + e.xyy) + .5 * ruido((q + e.xyy) * 2.3), ruido(q + e.yxy) + .5 * ruido((q + e.yxy) * 2.3), ruido(q + e.yyx) + .5 * ruido((q + e.yyx) * 2.3)) - r0; g = vec3(dot(I.m0.xyz, g), dot(I.m1.xyz, g), dot(I.m2.xyz, g)); n = normalize(n - (g - n * dot(g, n)) * 1.5 * gol); t = normalize(vT - n * dot(n, vT)); bt = cross(n, t) * vSg; } /* chapa arrugada */ S.n = normalize(t * nm.x + bt * nm.y + n * sqrt(max(1. - dot(nm, nm), .05)));
    S.ao = ao * hue * mix(1., O.b, .8); if (M.e.x > 0.) S.emi += A.rgb * M.t.rgb * ((fl & 8192u) != 0u ? vec3(1.22, .86, .50) * mix(.28, 1., smoothstep(.20, .92, S.ao)) * clamp(1. + 1.4 * dot(S.n - n, normalize(n - uUp.xyz * .9)), .45, 1.7) : vec3(1)) /* reflectores calidos, que vienen de abajo: los rincones quedan en sombra y se nota el relieve de la piedra */ * M.e.x * max(vCol.a, (fl & 16u) != 0u ? 1. : 0.) * (I.ext.y < 0. ? -I.ext.y : 1.) * 12.; /* hollin negativo: a que parte de su brillo esta la lampara */ { int mk = int(I.ext2.w + .5); if (mk > 0) { vec3 v = normalize(-vPos); float ri = pow(1. - abs(dot(S.n, v)), 1.6); vec3 cm = mk == 1 ? vec3(.35, .75, 1.) : mk == 2 ? vec3(1., .42, .06) : mk == 3 ? vec3(1., .10, .05) : vec3(.35, .70, 1.); S.emi += cm * (mk == 1 ? .02 + .30 * ri : mk == 2 ? .03 + .55 * ri : mk == 3 ? .12 + .5 * ri : .05 + .35 * ri) / max(uT.w, 1e-6); if (mk == 4) S.alb *= vec3(.75, .88, 1.); } } // resaltados del taller
    S.marca = float((fl & 4u) != 0u ? 1u : (fl & 16640u) != 0u ? 2u : (fl & 4096u) != 0u ? 7u : S.laca > .3 ? 3u : 0u); return S;
}
