// Sonda viva: las cosas que rodean a la nave propia, vistas desde su eje. Forma, color y luz sin detalle fino, porque el metal las muestra borrosas. Radiancia por unidad de uAmb.x, como la otra sonda.
#include "comun.glsl"
#include "atm.glsl"
#include "malla.glsl"
#include "pbr.glsl"
uniform vec3 uDesde; // centro del cubo, relativo a la camara
in vec3 vPos, vN, vT, vLoc, vNl; in vec2 vUv; in vec4 vCol, vCl, vPr; flat in uvec2 vMat; flat in uint vI; flat in float vSg; layout(location = 0) out vec4 o; layout(location = 1) out vec2 o1; // o1: distancia al centro y cuanto tapa
void main() {
    Inst I = inst[vI]; Mat M = mats[vMat.x]; uint fl = floatBitsToUint(M.e.z); if ((fl & 512u) != 0u || I.ext2.w > 3.5) discard; vec2 uv = (fl & 4u) != 0u ? vUv * M.p.z : vUv * I.par.x * M.p.z; vec4 A = texture(tAlb, vec3(uv, M.t.w)); vec3 O = texture(tOrm, vec3(uv, M.t.w)).rgb; if ((fl & 8u) != 0u && recorte(O.b, textureQueryLod(tOrm, uv).y, (fl & 4u) != 0u, ign(gl_FragCoord.xy)) < .5) discard;
    vec3 al = A.rgb * M.t.rgb; if ((fl & 1u) != 0u) al *= mix(I.c1.rgb, I.c2.rgb, smoothstep(.45, .55, vCol.b)); if ((fl & 130u) != 0u) al = vec3(.03); al = mix(al * (1. - .22 * I.ext.x), vec3(.018), clamp(I.ext.y * 1.2, 0., .9)); float met = M.p.y >= 0. ? M.p.y : O.g;
    vec3 n = normalize(vN), v = normalize(uDesde - vPos); if (dot(n, v) < 0.) n = -n; float nl = max(dot(n, uSol.xyz), 0.), sh = nl > 0. ? sombra(vPos, n, gl_FragCoord.xy) : 0.; vec3 sol = solEn(uCam.xyz + vPos * .001, uSol.xyz) * uSolE.rgb / max(uAmb.x, 1e-9);
    vec3 c = al * (nl * sh * sol / PI + mix(texture(tIrr, n).rgb, textureLod(tAmb, reflect(-v, n), 3.5).rgb, met * .7) * vCol.r); if (uLuces.x > .5) c += lucesLocales(vPos, n, v, al, vec3(0), 1.) / max(uAmb.x, 1e-9); if (M.e.x > 0.) c += A.rgb * M.t.rgb * M.e.x * max(vCol.a, (fl & 16u) != 0u ? 1. : 0.) * 12. * uT.w / max(uAmb.x, 1e-9);
    o = vec4(min(c, vec3(3e4)), 1); o1 = vec2(length(vPos - uDesde), 1);
}
