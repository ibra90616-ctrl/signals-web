// Lleva el humo de volumen, que viene a media resolucion, a la imagen: junta solo muestras de la misma profundidad, sin halos en el borde de la torre ni del cohete.
#include "comun.glsl"
layout(binding = 8) uniform sampler2D tN; layout(binding = 12) uniform sampler2D gz; in vec2 vUv; out vec4 o;
void main() {
    vec2 h = vec2(textureSize(tN, 0)), q = vUv * h - .5, b = floor(q), f = q - b; float z = textureLod(gz, vUv, 0.).r, S = 0.; vec4 n = vec4(0);
    for (int i = 0; i < 4; i++) { vec2 k = vec2(i & 1, i >> 1), u = (b + k + .5) / h; float y = textureLod(gz, u, 0.).r, w = mix(1. - f.x, f.x, k.x) * mix(1. - f.y, f.y, k.y) * (z <= 0. ? y <= 0. ? 1. : .002 : y > 0. && abs(log2(y / z)) < .35 ? 1. : .002) + 1e-6; n += textureLod(tN, u, 0.) * w; S += w; }
    o = n / S; if (o.a > .999 && luma(o.rgb) < 1e-6) discard;
}
