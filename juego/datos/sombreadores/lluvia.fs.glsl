#include "comun.glsl"
in vec3 vL; in vec2 vQ; flat in float vA; out vec4 o;
void main() { float a = vA * (1. - vQ.x * vQ.x) * (1. - vQ.y * vQ.y * vQ.y * vQ.y); if (a < .002) discard; o = vec4(min(vL, vec3(3e4)) * a, a); }
