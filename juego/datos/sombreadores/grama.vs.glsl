// La grama: cada hoja es una tira angosta que nace aca mismo, sin malla. El suelo visto desde arriba (terreno.fs.glsl con MAPA=1, gfx/hierba) dice de que color es cada lugar, cuanto pasto hay, que tan alto y a que altura esta el piso.
#include "comun.glsl"
layout(binding = 0) uniform sampler2D tC0; layout(binding = 1) uniform sampler2D tC1; layout(binding = 2) uniform sampler2D tA0; layout(binding = 3) uniform sampler2D tA1; // color (raiz) y cuanto pasto; altura del piso y alto del pasto (m)
layout(std430, binding = 0) readonly buffer Cuadros { vec4 cu[]; }; // esquina desde la camara (este, norte), lado y azar (bits)
uniform vec4 uGe, uGn, uGu; // ejes del plano; w: la camara sobre ese plano, para que el viento no se mueva con ella
uniform vec4 uGm[2]; // por mapa: su centro desde la camara (este, norte, arriba) y media medida
uniform vec4 uGk; // tanda, desde donde y hasta donde llega, metros por pixel a un metro
uniform vec2 uGd; uniform int uNv; // lado del cuadro y donde empieza la tanda; vertices por hoja
out vec3 vPos, vN; out vec4 vC, vCl, vPr; out float vR;
uvec3 pcg(uvec3 v) { v = v * 1664525u + 1013904223u; v.x += v.y * v.z; v.y += v.z * v.x; v.z += v.x * v.y; v ^= v >> 16u; v.x += v.y * v.z; v.y += v.z * v.x; v.z += v.x * v.y; return v; }
vec3 az3(uvec3 v) { return vec3(v >> 8u) * (1. / 16777216.); }
float H, inc, fl; vec3 gP, gD, gA, gV; vec2 gQ;
vec3 hoja(float u, float t, out vec3 tg) { // punto del eje de la hoja y hacia donde va
    float W = uViento.w, on = .5 + .5 * sin(dot(gQ, vec2(.23, .15)) - t * (.9 + .10 * W)) * sin(dot(gQ, vec2(-.11, .19)) - t * .63), am = min(.05 + .05 * W * (.35 + .9 * on), .95); vec3 vi = gV * (H * am) + gD * (H * .06 * sin(t * (4.1 + 2.3 * fl) + fl * 41.) * min(1., .25 + .12 * W));
    vec3 b = gA * (H * .62) + gD * (H * inc * .22) + vi * .30, c = gA * (H * (1. - .30 * inc * inc - .25 * am * am)) + gD * (H * inc * .85) + vi; tg = mix(b, c - b, u); return gP + b * (2. * u * (1. - u)) + c * (u * u);
}
void main() {
    int b = gl_VertexID / uNv, v = gl_VertexID % uNv, tan_ = int(uGk.x + .5); vec4 Q = cu[int(uGd.y + .5) + gl_InstanceID]; uint se = floatBitsToUint(Q.w); vec3 a, c; vec2 p;
    if (tan_ == 0) { int m = b >> 2; uvec3 r = pcg(uvec3(se, uint(m), 77u)); a = az3(r); c = az3(pcg(uvec3(r.x, uint(b & 3), 5u))); p = Q.xy + (vec2(m & 15, m >> 4) + a.xy + (c.xy - .5) * .62) * (Q.z / 16.); } // de cerca: matas de cuatro hojas que salen casi del mismo lugar
    else { uvec3 r = pcg(uvec3(se, uint(b), 77u)); a = az3(r); c = az3(pcg(uvec3(r.x, r.y, 5u))); p = Q.xy + (vec2(b & 31, b >> 5) + a.xy) * (Q.z / 32.); }
    vR = 0.; vPos = vN = vec3(0); vC = vCl = vPr = vec4(0); gl_Position = vec4(0, 0, -2, 1); // la que no nace
    bool uno = max(abs(p.x - uGm[0].x), abs(p.y - uGm[0].y)) < uGm[0].w * .985; vec4 M = uno ? uGm[0] : uGm[1]; if (M.w <= 0.) return; vec2 q = (p - M.xy) / (2. * M.w) + .5; if (any(lessThan(q, vec2(0))) || any(greaterThan(q, vec2(1)))) return;
    vec4 co = uno ? textureLod(tC0, q, 0.) : textureLod(tC1, q, 0.); if (co.a < .02) return; vec2 al = uno ? textureLod(tA0, q, 0.).rg : textureLod(tA1, q, 0.).rg; float d = (uno ? 3. : 1.5) / 768.; vec2 pe = uno ? vec2(textureLod(tA0, q + vec2(d, 0), 0.).r, textureLod(tA0, q + vec2(0, d), 0.).r) : vec2(textureLod(tA1, q + vec2(d, 0), 0.).r, textureLod(tA1, q + vec2(0, d), 0.).r); pe = (pe - al.r) / (d * 2. * M.w);
    gP = uGe.xyz * p.x + uGn.xyz * p.y + uGu.xyz * (M.z + al.r - .004); float r = length(gP), k = (1. - smoothstep(uGk.z * .70, uGk.z, r)) * (tan_ == 0 ? 1. : smoothstep(uGk.y * .78, uGk.y, r)), es = clamp((co.a * k * 1.02 - c.z) * 5., 0., 1.); if (es <= 0.) return;
    gQ = p + vec2(uGe.w, uGn.w); fl = c.x; H = al.g * (.55 + .80 * a.z) * (.78 + .44 * c.y) * es; float an = 6.2831853 * (tan_ == 0 ? a.z * 7. + float(b & 3) * .25 + (c.x - .5) * .16 : c.x + a.z), alta = smoothstep(.12, .30, al.g); inc = mix(.18, 1.02, c.y * c.y) * mix(1., .80, alta); gD = uGe.xyz * cos(an) + uGn.xyz * sin(an); gA = normalize(uGu.xyz - uGe.xyz * pe.x - uGn.xyz * pe.y); gV = uViento.w > .05 ? uViento.xyz / uViento.w : vec3(0);
    int n = uNv >> 1, s = v >> 1; float u = s == n ? 1. : float(s) / float(n), la = v == uNv - 1 ? 0. : (v & 1) == 1 ? 1. : -1., px = uGk.w * r, W = (.0031 + .0075 * H) * (.75 + .5 * a.x) * (tan_ == 0 ? 1. : tan_ == 1 ? 1.8 : 3.1); W = max(W, px * .95); vec3 tg, tp, P = hoja(u, uT.x, tg), O = hoja(u, uT.x - uT.y, tp), V = P / max(length(P), 1e-3);
    vec3 cs = uGe.xyz * -sin(an) + uGn.xyz * cos(an), fr = normalize(cross(V, gA)); if (dot(cs, fr) < 0.) cs = -cs; cs = normalize(mix(cs, fr, .55)); vec3 ex = cs * (la * W * .5 * (1. - .62 * u * u)); P += ex; O += ex; vec3 nb = normalize(cross(cs, normalize(tg))); if (dot(nb, V) > 0.) nb = -nb;
    vPos = P; vN = normalize(nb * .55 + gA * .95 + cs * (la * .30)); vec3 su = co.rgb * co.rgb; float l = luma(su); float le = smoothstep(5., 22., r); vR = mix(.80, .97, le); su = mix(su, vec3(l) * vec3(1.62, 1.22, .50), (.55 * step(.90, c.x) + .10 * a.y) * mix(1., .35, le)); vC = vec4(su * mix(mix(.50, 1.46, pow(u, .75)) * (.80 + .40 * a.x), 1.02, .72 * le), mix(.42, 1., smoothstep(0., .8, u))); /* abajo hay menos luz; una de cada diez esta seca. De lejos cada hoja vale por varias: con todo el contraste titilaban */
    vCl = uVPn * vec4(P, 1); vPr = uPVP * vec4(O, 1); gl_Position = uVP * vec4(P, 1);
}
