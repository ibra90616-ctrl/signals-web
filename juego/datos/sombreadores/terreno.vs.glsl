// variantes: | SOMBRA 1 | MAPA 1
#include "comun.glsl"
struct Ch { vec4 p, uv, up, ex; };  // origen rel. a camara + lado(m); base de textura xy, morph ini, fin; arriba + altitud; eje X de la cara xyz, sin uso
layout(std430, binding = 0) readonly buffer Chs { Ch ch[]; };
layout(location = 0) in vec3 aPos; layout(location = 1) in float aDh; layout(location = 2) in vec2 aN; layout(location = 3) in vec2 aNc; layout(location = 4) in uvec4 aG; layout(location = 5) in vec2 aAgua; /* hondura del mar (m), negativa: alto del suelo, hasta 2 m; metros hasta la orilla */ layout(location = 6) in uint aInst;
#ifdef SOMBRA
uniform mat4 uLuz; void main() { Ch C = ch[aInst]; vec3 P = C.p.xyz + aPos; if (aG.w > 0u && aAgua.x > 0.) P -= normalize(uCam.xyz) * min(aAgua.x, 6.); /* el mar no da sombra: la daria sobre si mismo, en los valles de las olas */ gl_Position = uLuz * vec4(P, 1); }
#else
#ifdef MAPA
uniform mat4 uLuz; // el suelo visto desde arriba, para la grama (gfx/hierba)
#else
layout(binding = 7) uniform samplerCube tColor;
#include "mar.glsl"
#endif
out vec3 vPos, vN; out vec2 vM; out float vAgua, vAlt, vAsp, vPaso; flat out uint vI; out vec4 vCl, vPr; out vec2 vOri; // metros hasta la orilla (negativos en tierra) y cuanto oleaje entra
void main() {
    Ch C = ch[aInst]; vec3 up = normalize(uCam.xyz * 1000. + C.p.xyz + aPos); vec3 P = C.p.xyz + aPos; float m = clamp((length(P) - C.uv.z) / max(C.uv.w - C.uv.z, 1e-3), 0., 1.); P += up * aDh * m; vPos = P; vN = normalize(mix(octD(aN), octD(aNc), m)); vM = C.uv.xy + vec2(aG.xy) / 64. * C.p.w; vAgua = aAgua.x; vOri = vec2(aAgua.y, 0.); vAsp = float(aG.z) / 255.; vPaso = C.p.w / 64. * (1. + m); vI = aInst; // vAsp: aspereza del relieve (raiz de m / 4000); vPaso: distancia entre vertices
    vAlt = C.up.w + dot(aPos, C.up.xyz) + dot(aPos, aPos) / (2000. * uUp.w);
#ifndef MAPA
    if (uAtm.z < 1.5 && aG.w > 0u) { // el mar se levanta con las olas y trepa por la playa; nunca por debajo del fondo
        float mue = aG.w < 255u ? float(aG.w) / 254. : smoothstep(.30, .48, textureLod(tColor, up, 4.).a), e = -aAgua.x; vOri.y = mue; if (e >= 0. && e < 3. && vPaso > 1. && vAlt < 60.) P -= up * vAlt * smoothstep(-1.9, -.5, aAgua.y / vPaso) * smoothstep(1., 2.2, vPaso); /* de lejos hay un vertice cada varios metros: la tierra empieza a subir recien pasando la orilla, o el agua queda pintada en la ladera */ if (vPaso < 60.) { float z = 0.; if (e < 0.) z = max(alturaMar(vM, -e, aAgua.y, mue, vPaso), e); else if (e < 1.5 && aAgua.y > -15.8 && mue > .02) z = lamina(trepa(vM, faseOla(vM), uOlaR.z * mue), e); P += up * z; vPos = P; }
    }
#endif
    vCl = uVPn * vec4(P, 1); vPr = uPVP * vec4(P, 1);
#ifdef MAPA
    gl_Position = uLuz * vec4(P, 1);
#else
    gl_Position = uVP * vec4(P, 1); gl_ClipDistance[0] = aAgua.x > .02 && dot(uFilo.xyz, uFilo.xyz) > .5 ? -1. : dot(uFilo, vec4(P, 1)); // en un reflejo plano el agua misma no esta
#endif
}
#endif
