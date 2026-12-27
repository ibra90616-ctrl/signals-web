#include "comun.glsl"
in vec3 vL; noperspective in float vX; flat in vec2 vW; out vec4 o; // vX: distancia al eje del cable; vW.x: su medio grosor (los dos en pixeles)
void main() { float a = clamp(min(vX + .5, vW.x) - max(vX - .5, -vW.x), 0., 1.); if (a <= 0.) discard; o = vec4(vL * a, a); }
