#include "comun.glsl"
#include "malla.glsl"
#ifdef SOMBRA
in vec2 vUv; flat in uint vMat; void main() { Mat M = mats[vMat]; uint f = floatBitsToUint(M.e.z); if ((f & 128u) != 0u || (f & 512u) != 0u) discard; if ((f & 2u) != 0u && ign(gl_FragCoord.xy) > .3) discard; if ((f & 16384u) != 0u && ign(gl_FragCoord.xy) > .38) discard; if ((f & 8u) != 0u && recorte(texture(tOrm, vec3(vUv * M.p.z, M.t.w)).b, textureQueryLod(tOrm, vUv * M.p.z).y, (f & 4u) != 0u, ign(gl_FragCoord.xy)) < .5) discard; }
#else
#include "superficie.glsl"
layout(location = 0) out vec4 o0; layout(location = 1) out vec2 o1; layout(location = 2) out vec4 o2; layout(location = 3) out vec3 o3; layout(location = 4) out vec2 o4;
void main() {
#if defined(CAPA) && CAPA == 1
    vec4 c = texture(tCalco, vUv); Inst I = inst[vI]; float W = I.ext.x; float g = texture(tDesA, vUv * 9. + I.ext.w).b; c.a *= 1. - .85 * smoothstep(1.02 - .30 * W, 1.10 - .30 * W, g + .1 * texture(tDesB, vUv * 4.).g); if (c.a < .02) discard; vec3 al = mix(c.rgb, c.rgb * vec3(.80, .74, .62), .45 * W); al = mix(al, vec3(.018), clamp(I.ext.y * 1.2, 0., .9));
    o0 = vec4(sqrt(al), c.a); o1 = octE(normalize(vN)); o2 = vec4(.62, 0, 0, c.a * .8); o3 = vec3(0); o4 = vec2(0);
#else
    uint fl = floatBitsToUint(mats[vMat.x].e.z); bool cri = (fl & 2u) != 0u && uFilo != vec4(0); if ((fl & 130u) != 0u && !cri) discard; // vidrio y agua van en la pasada transparente; en un reflejo, el vidrio es una chapa oscura y lustrosa
    if (inst[vI].ext2.w > 3.5 && ignT(gl_FragCoord.xy) > .55) discard; // fantasma
    Sup S = superficie(gl_FrontFacing == (inst[vI].ext2.z > 0.)); /* las espejadas tienen las caras al reves */ if (cri) { S.alb = vec3(.012); S.rug = .06; S.met = 0.; S.emi = vec3(0); S.laca = 1.; S.marca = 3.; S.alfa = 1.; } if (S.alfa < .5) discard;
    vec3 dx = dFdx(S.n), dy = dFdy(S.n); float vr = min(.18, .5 * (dot(dx, dx) + dot(dy, dy))); float r = sqrt(sqrt(clamp(S.rug * S.rug * S.rug * S.rug + vr * vr, 0., 1.))); // antialias especular
    o0 = vec4(sqrt(clamp(S.alb, 0., 1.)), S.ao); o1 = octE(S.n); o2 = vec4(r, S.met, (S.marca + .45 * clamp(S.marca == 3. ? S.chispa : uAtm.z < 1.5 && uAtm.y > .5 ? S.som : 0., 0., 1.)) / 8., S.laca); o3 = S.emi * uT.w; o4 = (vCl.xy / vCl.w - vPr.xy / vPr.w) * .5;
#endif
}
#endif
