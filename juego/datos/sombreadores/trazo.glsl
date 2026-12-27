// Reflejos trazados. Lo que rodea al auto (o a quien camina) se dibuja entero desde su centro en un cubo: color y 1/profundidad. Aca se sigue el rayo por ese mundo hasta lo primero que toca: asi se refleja tambien lo que no esta en la pantalla (la vereda de enfrente, el trafico que viene de atras, los edificios del costado), y cada cosa en su lugar justo. Va despues de comun.glsl.
layout(binding = 55) uniform samplerCube tCubo; layout(binding = 56) uniform samplerCube tCuboZ;
float ejeM(vec3 p) { p = abs(p); return max(p.x, max(p.y, p.z)); }
// Color ya expuesto y multiplicado por lo que tapa del cielo (a). cre: cuanto creerle (0: esto queda lejos del cubo y se ve de otra manera).
vec4 trazo(vec3 P, vec3 N, vec3 R, float rug, float az, out float cre) {
    cre = 0.; if (uCubo[0].w < .5) return vec4(0); vec3 q = P - uCubo[0].xyz; float L = length(q); cre = 1. - smoothstep(50., 120., L); if (cre <= 0.) return vec4(0); q += N * (.008 + .004 * L);
    float t = (.08 + .010 * L) * (.7 + .6 * az), k = pow(260. / t, 1. / 15.), t0 = 0., T = 260.; bool aire = ejeM(q) * textureLod(tCuboZ, q, 0.).r < 1.02; // aire: el punto se ve desde el centro; si no, esta detras de algo y todavia no se sabe
    for (int i = 0; i < 16; i++, t0 = t, t *= k) {
        vec3 p = q + R * t; float m = ejeM(p), z = textureLod(tCuboZ, p, 0.).r; if (m * z < 1.) { aire = true; continue; } if (!aire) continue;
        float a = t0, b = t; for (int j = 0; j < 6; j++) { float c = (a + b) * .5; vec3 u = q + R * c; if (ejeM(u) * textureLod(tCuboZ, u, 0.).r > 1.) b = c; else a = c; } // lo cruzo entre a y b
        vec3 u = q + R * b; float w = 1. / max(textureLod(tCuboZ, u, 0.).r, 1e-6), e = ejeM(u); if (e - w < .12 + .03 * e + (b - a) * 2.) { T = b; break; } aire = false; /* paso por detras: un poste no es una pared */
    }
    vec3 D = q + R * T; float lod = log2(max(rug * rug * 1.3 * T / max(length(D), .05) * uCubo[1].x * .5, 1.)); vec4 c = textureLod(tCubo, D, min(lod, 6.)); return vec4(c.rgb * uT.w, c.a);
}
