#include "comun.glsl"
#include "hoja.glsl"
struct Mat { vec4 t, p, e; }; layout(std430, binding = 1) readonly buffer Mats { Mat mats[]; };
layout(binding = 0) uniform sampler2DArray tAlb; layout(binding = 1) uniform sampler2DArray tNrm; layout(binding = 2) uniform sampler2DArray tOrm;
#ifdef SOMBRA
in vec2 vUv; flat in uint vMat; void main() { Mat M = mats[vMat]; uint f = floatBitsToUint(M.e.z); vec3 u = vec3(vUv * M.p.z, M.t.w); if ((f & 8u) != 0u && texture(tOrm, u).b * (1. + .24 * max(textureQueryLod(tOrm, u.xy).y, 0.)) < .5) discard; }
#else
in vec3 vPos, vN, vT; in vec2 vUv; in vec4 vCl, vPr; in float vAlto; flat in uvec2 vMat; flat in vec4 vTin; flat in float vSg, vBos; in float vAO; flat in float vChica;
layout(location = 0) out vec4 o0; layout(location = 1) out vec2 o1; layout(location = 2) out vec4 o2; layout(location = 3) out vec3 o3; layout(location = 4) out vec2 o4;
void main() {
    Mat M = mats[vMat.x]; uint fl = floatBitsToUint(M.e.z); vec3 u = vec3(vUv * M.p.z, M.t.w), O = texture(tOrm, u).rgb; float sem = vTin.w, ao = vAO; if ((fl & 8u) != 0u) { if (O.b * (1. + .24 * clamp(textureQueryLod(tOrm, u.xy).y, 0., vMat.y == 0u ? 3. : 9.)) < .5) discard; /* el pasto lejano no se rellena del todo: si no, cada mata parece una caja */ O.b = 1.; }
    vec3 c = texture(tAlb, u).rgb * M.t.rgb, m = textureLod(tAlb, vec3(.5, .5, M.t.w), 9.).rgb * M.t.rgb, T = vTin.rgb; bool hoja = (fl & 4u) != 0u; if (hoja) { c *= mix(vec3(.84, .91, .80), vec3(1.16, 1.08, 1.02), fract(sem * 7.77)); if (vMat.y == 1u || vMat.y == 2u) c = tonoHoja(c, m, T); }
    if (vMat.y == 0u) { float ar = smoothstep(.12, .24, luma(T)), k = max(mix(.55, .86, smoothstep(6., 45., length(vPos))), .94 * ar); c = mix(c, c / max(mix(vec3(luma(m)), m, max(k * .7, ar)), vec3(.015)) * T * mix(mix(1.0, 1.12, k), .72, ar), k); } // en arena o arcilla clara es pasto seco, color paja // el pasto toma el color del campo donde crece
    else if (vMat.y == 3u) { float ma = step(2.5, uAtm.z) * step(uAtm.z, 3.5); /* Marte: la roca es basalto gris pardo; lo anaranjado es el polvo de arriba */ c = mix(c, c / max(luma(m), .02) * mix(vec3(luma(T)), T, mix(.7, .34, ma)) * mix(1., .60, ma) * mix(.80 + .5 * fract(sem * 5.3), .42 + 1.05 * fract(sem * 5.3), vChica), .72); c = mix(c, T, (1. - smoothstep(0., .10, vAlto)) * .75); } // piedras: tono del lugar y polvo al pie
    else if (vMat.y == 4u) { if (hoja) { float l = luma(c); c = mix(vec3(l), c, .80) * vec3(.50, .40, .38) * mix(.55, 1.25, fract(sem * 5.3)); hoja = false; } else c *= .7; } // lo caido: hojas muertas, pardas, que no dejan pasar la luz
    else if (!hoja) c = mix(c, T, (1. - smoothstep(0., .25, vAlto)) * .4);
    vec2 nm = (texture(tNrm, u).rg * 2. - 1.) * M.p.w; vec3 n = normalize(vN), t = normalize(vT - n * dot(n, vT)), b = cross(n, t) * vSg; bool copa = hoja && vMat.y > 0u && vMat.y < 3u; if (!gl_FrontFacing && !copa) n = -n; n = normalize(t * nm.x + b * nm.y + n * sqrt(max(1. - dot(nm, nm), .05))); if (copa) { vec3 V = -normalize(vPos); float nv = dot(n, V); if (nv < .15) n = normalize(n + V * (.15 - nv)); if (!gl_FrontFacing) c *= vec3(.86, .92, .62); } /* las normales de la copa miran hacia afuera del arbol: dadas vuelta, un ramillete quedaba gris y el de al lado negro */ if (vMat.y == 3u && uAtm.z > 1.5) c = mix(c, T, smoothstep(.50, .96, dot(n, uUp.xyz) + (fract(sem * 3.1) - .5) * .3) * .62); // sin lluvia, el polvo se queda en las caras de arriba
    vec3 dx = dFdx(n), dy = dFdy(n); float r = clamp(O.r * M.p.x, .04, 1.); if (copa) r = mix(max(r, .62), .96, smoothstep(1.5, 9., length(vPos))); /* de lejos un ramillete son hojas para todos lados: no espeja el cielo */ float vr = min(.18, .5 * (dot(dx, dx) + dot(dy, dy))); r = sqrt(sqrt(clamp(r * r * r * r + vr * vr, 0., 1.)));
    float som = vBos * (1. - smoothstep(1.5, 9., vAlto)); /* abajo de los arboles casi no se ve el cielo */ o0 = vec4(sqrt(clamp(c, 0., 1.)), ao * mix(1., O.b, .8) * (1. - .64 * som)); o1 = octE(n); o2 = vec4(r, 0., hoja ? .125 : som > .05 ? .75 : 0., 0.); o3 = vec3(0); o4 = (vCl.xy / vCl.w - vPr.xy / vPr.w) * .5;
}
#endif
