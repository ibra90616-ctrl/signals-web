// variantes: | SOMBRA 1 | MAPA 1
#include "comun.glsl"
struct Ch { vec4 p, uv, up, ex; };  // origen rel. a camara + lado(m); base de textura xy, morph ini, fin; arriba + altitud; eje X de la cara xyz, sin uso
layout(std430, binding = 0) readonly buffer Chs { Ch ch[]; };
layout(location = 0) in vec3 aPos; layout(location = 1) in float aDh; layout(location = 2) in vec2 aN; layout(location = 3) in vec2 aNc; layout(location = 4) in uvec4 aG; layout(location = 5) in float aAgua; layout(location = 6) in uint aInst;
#ifdef SOMBRA
uniform mat4 uLuz; void main() { Ch C = ch[aInst]; vec3 P = C.p.xyz + aPos; gl_Position = uLuz * vec4(P, 1); }
#else
#ifdef MAPA
uniform mat4 uLuz; // el suelo visto desde arriba, para la grama (gfx/hierba)
#endif
out vec3 vPos, vN; out vec2 vM; out float vAgua, vAlt, vAsp, vPaso; flat out uint vI; out vec4 vCl, vPr;
void main() {
    Ch C = ch[aInst]; vec3 up = normalize(uCam.xyz * 1000. + C.p.xyz + aPos); vec3 P = C.p.xyz + aPos; float m = clamp((length(P) - C.uv.z) / max(C.uv.w - C.uv.z, 1e-3), 0., 1.); P += up * aDh * m; vPos = P; vN = normalize(mix(octD(aN), octD(aNc), m)); vM = C.uv.xy + vec2(aG.xy) / 64. * C.p.w; vAgua = aAgua; vAsp = float(aG.z) / 255.; vPaso = C.p.w / 64. * (1. + m); vI = aInst; // vAsp: aspereza del relieve (raiz de m / 4000); vPaso: distancia entre vertices
    vAlt = C.up.w + dot(aPos, C.up.xyz) + dot(aPos, aPos) / (2000. * uUp.w); vCl = uVPn * vec4(P, 1); vPr = uPVP * vec4(P, 1);
#ifdef MAPA
    gl_Position = uLuz * vec4(P, 1);
#else
    gl_Position = uVP * vec4(P, 1);
#endif
}
#endif
