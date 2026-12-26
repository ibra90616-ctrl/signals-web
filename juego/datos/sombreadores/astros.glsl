// Sol, planetas y lunas lejanas, Via Lactea.
uniform int uNA; uniform vec4 uAst[15]; // por astro: dir+radio angular, 3 filas mundo->fijo, (E relativa, tipo, atmosfera, distancia / distancia al Sol)
layout(binding = 24) uniform samplerCube tAst0; layout(binding = 25) uniform samplerCube tAst1; layout(binding = 26) uniform samplerCube tAst2;
uniform mat3 uGal; // mundo -> galactico
layout(binding = 23) uniform samplerCube tVia;
vec3 texAst(int i, vec3 d) { return i == 0 ? texture(tAst0, d).rgb : i == 1 ? texture(tAst1, d).rgb : texture(tAst2, d).rgb; }
vec3 viaLactea(vec3 d) { vec3 c = texture(tVia, uGal * d).rgb; float cs = dot(d, uSolReal.xyz); c *= 1. - .97 * uEspacio.w * smoothstep(.55, .97, cs); return c * uEspacio.y; } // en brillo de pantalla
vec3 astros(vec3 d, vec3 T, float noche) { // noche: 1 cielo negro, 0 de dia
    vec3 fondo = vec3(0);
    vec3 c = vec3(0); vec3 S = uSolReal.xyz; float ca = dot(d, S), as = uSol.w; if (as <= 0.) as = .00465; bool tapa = false; vec3 l = vec3(0);
    for (int i = 0; i < uNA; i++) { vec4 q = uAst[i * 5]; float sn = length(cross(d, q.xyz)); if (dot(d, q.xyz) < 0.) continue; float x = sn / sin(q.w); if (x > 1.35) continue; vec4 k = uAst[i * 5 + 4]; vec3 Sa = normalize(S - q.xyz * k.w); // el Sol visto desde ese astro: da la fase
        if (x < 1.) { float cz = sqrt(1. - x * x); vec3 t = normalize(d - q.xyz * dot(d, q.xyz) + 1e-9); vec3 n = normalize(t * x - q.xyz * cz); vec3 f = vec3(dot(uAst[i * 5 + 1].xyz, n), dot(uAst[i * 5 + 2].xyz, n), dot(uAst[i * 5 + 3].xyz, n)); float nl = dot(n, Sa); vec3 al = k.y > 4.5 ? vec3(.86, .80, .62) : texAst(i, f); float li = k.y > 1.5 && k.y < 2.5 || k.y > 3.5 && k.y < 4.5 ? smoothstep(-.01, .06, nl) * pow(max(nl, 0.), .35) * .85 : smoothstep(-.08, .15, nl) * max(nl + .05, 0.); if (k.z > .5) { float nu = smoothstep(.03, .75, climaL(f, 20.).r * 1.15); al = mix(al, vec3(.68), nu * .92); al += vec3(.05, .11, .24) * pow(1. - cz, 1.6) * 1.4; } l = al * li * uSolReal.w * k.x / PI; if (k.z > .5) fondo = ciudades(f, Sa * mat3(uAst[i * 5 + 1].xyz, uAst[i * 5 + 2].xyz, uAst[i * 5 + 3].xyz), 25.) * .5; tapa = true; }
        else if (k.z > .5) { vec3 t = normalize(d - q.xyz * dot(d, q.xyz) + 1e-9); float nl = dot(t, Sa); l += vec3(.25, .5, 1.) * exp(-(x - 1.) * 55.) * smoothstep(-.35, .4, nl) * uSolReal.w * k.x * .05; } }
    c += l; if (!tapa) { float an = acos(clamp(ca, -1., 1.)); if (uAmb.y < .5 && ca > .9) { float x = an / as; if (x < 1.) { float mu = sqrt(1. - x * x); vec3 osc = pow(vec3(mu), vec3(.397, .503, .652)); c += osc * uSolReal.w / (PI * as * as) * vec3(1., .96, .91); } } fondo = viaLactea(d) * noche; }
    return c * T * uT.w + fondo * T;
}
