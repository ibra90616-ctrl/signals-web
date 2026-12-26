// Profundidad de campo: lo que esta lejos de la distancia de foco se ve borroso, como con un lente de retrato. Una pasada en espiral que no deja que lo nitido manche lo borroso.
#include "comun.glsl"
layout(binding = 8) uniform sampler2D tC; layout(binding = 9) uniform sampler2D tZ; in vec2 vUv; out vec4 o; uniform vec3 uFoco;   // distancia de foco (m), radio en el infinito (pixeles), muestras
float prof(vec2 u) { float d = textureLod(tZ, u, 0.).r; return d > 0. ? uLuces.w / d : 1e9; }
float disco(float z) { return min(uFoco.y * abs(1. - uFoco.x / z), uFoco.y * 1.6); }
void main() {
    float z0 = prof(vUv), r0 = disco(z0), R = uFoco.y * 1.6, E = R * R / (2. * uFoco.z), r = .6, a = 0., n = 1.; vec3 s = textureLod(tC, vUv, 0.).rgb;
    for (int i = 0; i < 160 && r < R; i++) {
        a += 2.39996323; vec2 u = vUv + vec2(cos(a), sin(a)) * r * uRes.zw; vec3 c = min(textureLod(tC, u, 0.).rgb, vec3(3e4)); float z = prof(u), q = disco(z); if (z > z0) q = min(q, r0 * 2.); s += mix(s / n, c, smoothstep(r - .5, r + .5, q)); n += 1.; r += E / r;
    }
    o = vec4(s / n, 1.);
}
