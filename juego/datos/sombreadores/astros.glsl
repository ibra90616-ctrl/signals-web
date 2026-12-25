// Sol, planetas y lunas lejanas, Via Lactea.
uniform int uNA; uniform vec4 uAst[15]; // por astro: dir+radio angular, 3 filas mundo->fijo, (E relativa, tipo, atmosfera, distancia / distancia al Sol)
layout(binding = 24) uniform samplerCube tAst0; layout(binding = 25) uniform samplerCube tAst1; layout(binding = 26) uniform samplerCube tAst2;
uniform mat3 uGal; // mundo -> galactico
vec3 texAst(int i, vec3 d) { return i == 0 ? texture(tAst0, d).rgb : i == 1 ? texture(tAst1, d).rgb : texture(tAst2, d).rgb; }
vec3 viaLactea(vec3 d) { vec3 g = uGal * d; float b = g.z, l = atan(g.y, g.x); float centro = exp(-l * l * .5); float w = .11 + .09 * centro; float s = exp(-b * b / (w * w)); float n = fbm(g * 6. + 3.) * .7 + fbm(g * 19.) * .5; float polvo = smoothstep(.42, .75, fbm(vec3(g.xy * 7., g.z * 17.) + 11.)) * exp(-b * b / .006); return mix(vec3(.75, .82, 1.), vec3(1., .86, .68), centro) * s * (.35 + 1.1 * centro) * n * (1. - .85 * polvo) * 2.4e-6 + vec3(2.2e-7); }
vec3 astros(vec3 d, vec3 T) {
    vec3 c = vec3(0); vec3 S = uSolReal.xyz; float ca = dot(d, S), as = uSol.w; if (as <= 0.) as = .00465; bool tapa = false; vec3 l = vec3(0);
    for (int i = 0; i < uNA; i++) { vec4 q = uAst[i * 5]; float sn = length(cross(d, q.xyz)); if (dot(d, q.xyz) < 0.) continue; float x = sn / sin(q.w); if (x > 1.35) continue; vec4 k = uAst[i * 5 + 4]; vec3 Sa = normalize(S - q.xyz * k.w); // el Sol visto desde ese astro: da la fase
        if (x < 1.) { float cz = sqrt(1. - x * x); vec3 t = normalize(d - q.xyz * dot(d, q.xyz) + 1e-9); vec3 n = normalize(t * x - q.xyz * cz); vec3 f = vec3(dot(uAst[i * 5 + 1].xyz, n), dot(uAst[i * 5 + 2].xyz, n), dot(uAst[i * 5 + 3].xyz, n)); float nl = dot(n, Sa); vec3 al = k.y > 4.5 ? vec3(.86, .80, .62) : texAst(i, f); float li = k.y > 1.5 && k.y < 2.5 || k.y > 3.5 && k.y < 4.5 ? smoothstep(-.01, .06, nl) * pow(max(nl, 0.), .35) * .85 : smoothstep(-.08, .15, nl) * max(nl + .05, 0.); if (k.z > .5) { float nu = smoothstep(.44, .72, fbm(f * 5. + vec3(uT.x * 1e-5)) * .8 + fbm(f * 17.) * .3); al = mix(al, vec3(.62), nu * .85); al += vec3(.05, .11, .24) * pow(1. - cz, 1.6) * 1.4; } l = al * li * uSolReal.w * k.x / PI; tapa = true; }
        else if (k.z > .5) { vec3 t = normalize(d - q.xyz * dot(d, q.xyz) + 1e-9); float nl = dot(t, Sa); l += vec3(.25, .5, 1.) * exp(-(x - 1.) * 55.) * smoothstep(-.35, .4, nl) * uSolReal.w * k.x * .05; } }
    c += l; if (!tapa) { float an = acos(clamp(ca, -1., 1.)); if (uAmb.y < .5 && ca > .9) { float x = an / as; if (x < 1.) { float mu = sqrt(1. - x * x); vec3 osc = pow(vec3(mu), vec3(.397, .503, .652)); c += osc * uSolReal.w / (PI * as * as) * vec3(1., .96, .91); } } c += viaLactea(d); }
    return c * T * uT.w;
}
