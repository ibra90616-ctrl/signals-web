// Pasa una cara recien iluminada al cubo de los reflejos: el color en kcd/m2, sin exponer y en cero donde hay cielo (a: 1 si tapa), y la inversa de la profundidad.
#include "comun.glsl"
layout(binding = 8) uniform sampler2D tC; layout(binding = 12) uniform sampler2D gz; layout(location = 0) out vec4 o; layout(location = 1) out float zi;
void main() { ivec2 q = ivec2(gl_FragCoord.xy); float z = texelFetch(gz, q, 0).r, a = z > 0. ? 1. : 0.; o = vec4(min(max(texelFetch(tC, q, 0).rgb, 0.) / max(uT.w, 1e-9), vec3(6e4)) * a, a); zi = z / uLuces.w; }
