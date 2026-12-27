// Las fotos del satelite que rodean a la camara en cualquier parte de la Tierra (src/sim/satelite.cpp): la misma cuenta que FotoSat::uv. Por ventana: este, norte y arriba con lo que mide la camara sobre cada uno (m); seno y coseno de la latitud del centro y 1 / (ancho, alto) en radianes; capa y fineza (0: 10 m por punto, 1: 40, 2: 160)
layout(binding = 52) uniform sampler2DArray tSat; uniform int uNSat; uniform vec4 uSat[15];
vec4 satCubica(vec2 u, float l) { // de muy cerca se pasa entre punto y punto con una curva suave: cuatro lecturas hacen las dieciseis
    vec2 x = u * 2048. - .5, i = floor(x), f = x - i, a = 1. - f, w0 = a * a * a / 6., w1 = (4. - 3. * f * f * (2. - f)) / 6., w3 = f * f * f / 6., w2 = 1. - w0 - w1 - w3, g0 = w0 + w1, g1 = w2 + w3, p0 = (i - .5 + w1 / g0) / 2048., p1 = (i + 1.5 + w3 / g1) / 2048.;
    return (textureLod(tSat, vec3(p0, l), 0.) * g0.x + textureLod(tSat, vec3(p1.x, p0.y, l), 0.) * g1.x) * g0.y + (textureLod(tSat, vec3(p0.x, p1.y, l), 0.) * g0.x + textureLod(tSat, vec3(p1, l), 0.) * g1.x) * g1.y; }
// mc: el color y el agua que habia; k: cuanto manda cada fineza, en el orden de Zona. Devuelve cuanto manda la foto
float satelite(vec3 P, vec3 qx, vec3 qy, inout vec4 mc, inout vec3 k) {
    float zs = 0.; for (int i = 0; i < uNSat; i++) {
        vec4 E = uSat[i * 5], N = uSat[i * 5 + 1], U = uSat[i * 5 + 2], d = uSat[i * 5 + 3], e = uSat[i * 5 + 4]; float z = dot(P, U.xyz) + U.w; if (z < 5.7e6) continue; float x = dot(P, E.xyz) + E.w, y = dot(P, N.xyz) + N.w, A = z * d.y - y * d.x; if (A < 1e5) continue; float t = x / A, r = x * x / (A + A * sqrt(1. + t * t)), q = (y - d.x * r) / (z + d.y * r);
        vec2 u = vec2((t - t * t * t / 3.) * d.z, -(q - q * q * q / 3.) * d.w); float m = max(abs(u.x), abs(u.y)) * 2.; if (m >= .98) continue; u += .5; vec2 a = vec2(dot(qx, E.xyz) / A * d.z, -dot(qx, N.xyz) / z * d.w), b = vec2(dot(qy, E.xyz) / A * d.z, -dot(qy, N.xyz) / z * d.w);
        float fp = max(length(a), length(b)) * 2048.; vec4 c = fp > 1. ? textureGrad(tSat, vec3(u, e.x), a, b) : satCubica(u, e.x); float v = (1. - smoothstep(.84, .98, m)) * smoothstep(.2, .48, c.a); if (v <= 0.) continue; mc = mix(mc, vec4(c.rgb, 1. - smoothstep(.58, .92, c.a)), v); zs = max(zs, v); if (e.y < .5) k.z = max(k.z, v); else if (e.y < 1.5) k.y = max(k.y, v); else k.x = max(k.x, v); }
    return zs;
}
