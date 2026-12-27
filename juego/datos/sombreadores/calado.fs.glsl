// Sombra de lo calado (rejas, alambrados, ropa): los agujeros dejan pasar el Sol
#include "comun.glsl"
#include "reja.glsl"
in vec4 vW; flat in uvec4 vI;
void main() { vec2 tam = vec2(vW.w, vW.z), m = vW.xy * tam, f = max(fwidth(m), vec2(1e-4)); float c; vec3 k; if (vI.y == 22u) { c = reja(vI.z, m, tam, f); if ((vI.z & 15u) == 1u) c = max(c - .22, .08); } else if (vI.y == 24u) c = ropa(vI.z, m, tam, max(f.x, f.y), k); else { f = max(fwidth(vW.xy), vec2(1e-4)); c = max(barras(vW.x, 2.8, .03, f.x), .16); } if (c < hash2(gl_FragCoord.xy) * .98 + .01) discard; }
