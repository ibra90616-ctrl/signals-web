// Reflejos planos: el agua quieta, la calle mojada y los espejos del auto. La escena ya se dibujo entera desde el otro lado del plano (render.cpp, planos()), asi que se refleja todo, tambien lo que la pantalla no ve. Va despues de comun.glsl.
layout(binding = 59) uniform sampler2DArray tPlano; // 0: color ya expuesto y cuanto tapa del cielo; 1: 1/distancia; 2 y 3: lo mismo, lo que hay detras del auto para sus espejos
// Lo que ve un rayo R que sale de P en la vista c, dibujada con M. lat y ver: cuanto se abre el reflejo de costado y a lo alto (radianes). cre se achica donde la vista se termina.
vec4 miraPlano(mat4 M, float c, vec3 P, vec3 R, vec3 N, float lat, float ver, float az, inout float cre) {
    vec4 a = M * vec4(P, 1.), b = M * vec4(R, 0.), h = a; float t = 20.; vec2 uv = vec2(.5), S = vec2(textureSize(tPlano, 0).xy);
    for (int i = 0; i < 3; i++) { h = a + b * t; if (h.w < 1e-3) { cre = 0.; return vec4(0); } uv = h.xy / h.w * .5 + .5; float z = texelFetch(tPlano, ivec3(clamp(uv, 0., .9999) * S, int(c) + 1), 0).r; t = z > 0. ? clamp((1. / z - a.w) / max(b.w, .02), .01, 900.) : 900.; } // a que distancia esta lo que se refleja: con el rayo derecho acierta a la primera, con olas en dos o tres vueltas
    vec2 m = min(uv, 1. - uv); cre *= smoothstep(-.012, .02, min(m.x, m.y)); if (cre <= 0.) return vec4(0);
    vec3 L = normalize(cross(R, N + vec3(1e-3, 2e-3, 3e-3))), A = cross(L, R); vec4 l = M * vec4(L, 0.), q = M * vec4(A, 0.); float e = .5 * t / (h.w * h.w); vec2 gx = (l.xy * h.w - h.xy * l.w) * (e * lat), gy = (q.xy * h.w - h.xy * q.w) * (e * ver);
    return textureGrad(tPlano, vec3(uv + gx * (az - .5), c), gx, gy);
}
// El reflejo en el agua o en el piso mojado: v hacia el ojo, R el rayo, rug la rugosidad. Devuelve el color multiplicado por lo que tapa del cielo (a) y cuanto creerle.
vec4 plano(vec3 P, vec3 v, vec3 R, float rug, float az, out float cre) {
    cre = 0.; if (uPlano[1].x < .5) return vec4(0); vec3 N = uPlano[0].xyz; float D = length(P), h = dot(N, P), to = uPlano[1].y + .003 * D, k = 1. - smoothstep(to, to * 2.5, abs(h + uPlano[0].w)); if (k <= 0.) return vec4(0);
    // En lo aspero el reflejo se estira hacia abajo y casi nada de costado: la faceta que se inclina hacia un lado desvia el rayo solo el seno de lo rasante que se mira. Varias muestras repartidas como las pendientes de las facetas (GGX), cada una con el filtro del largo que le toca.
    vec3 n = normalize(v + R), F = P - N * h; F /= max(length(F), 1e-3); float al = rug * rug, lat = 3.2 * al * max(abs(h) / D, .03), pe = 0., a2 = fract(az * 7.13 + .37); vec4 s = vec4(0); int K = rug > .10 ? 6 : 1;
    for (int i = 0; i < K; i++) {
        vec3 r = R; float w = 1., c = 1., ver = 3.2 * al; if (K > 1) { float q = (float(i) + az) / float(K) * 2. - 1., u = 1.015 - q * q; r = reflect(-v, normalize(n - F * (al * q / sqrt(u)))); ver = min(4. * al / (float(K) * u * sqrt(u)), 1.2); } float e = dot(r, N); if (e < .004) { w = clamp(1. + e * 12., 0., 1.); r = normalize(r + N * (.008 - e)); } if (w <= 0.) continue;
        vec4 x = miraPlano(uPlVP, 0., P, r, N, lat, ver, fract(a2 + float(i) * .618), c); s += x * (c * w); cre += c * w; pe += w; }
    if (cre <= 0.) return vec4(0); s /= cre; cre *= k / pe; return s;
}
