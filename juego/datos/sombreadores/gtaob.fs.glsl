#include "comun.glsl"
layout(binding = 8) uniform sampler2D tA; layout(binding = 12) uniform sampler2D gz; in vec2 vUv; out float o;
void main() { vec2 px = 1. / vec2(textureSize(tA, 0)); float z = textureLod(gz, vUv, 0.).r; float s = 0., w = 0.; for (int y = -2; y <= 2; y++) for (int x = -2; x <= 2; x++) { vec2 u = vUv + vec2(x, y) * px; float q = textureLod(gz, u, 0.).r; float k = exp(-abs(z - q) / max(z, 1e-9) * 40.) + 1e-4; s += textureLod(tA, u, 0.).r * k; w += k; } o = s / w; }
