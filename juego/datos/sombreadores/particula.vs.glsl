#include "comun.glsl"
#include "atm.glsl"
#include "part.glsl"
// Tipos: 0 humo, 1 chispa, 2 gota, 3 fuego que se vuelve humo, 4 mancha proyectada sobre el piso.
layout(binding = 16) uniform sampler2DArrayShadow tSombra; layout(location = 6) in uint aInst; uniform uint uBase;
out vec2 vQ, vR; flat out uint vI; out vec3 vP; flat out vec3 vSolC, vX, vY; flat out float vL; out float vVis;
void main() {
    uint k0 = aInst + uBase; Par P = par[k0]; vec2 q = vec2[](vec2(-1, -1), vec2(1, -1), vec2(1, 1), vec2(-1, -1), vec2(1, 1), vec2(-1, 1))[gl_VertexID % 6]; float tipo = floor(P.v.w), r = P.p.w, D = length(P.p.xyz), Dm = D; vec3 d = P.p.xyz / max(D, 1e-5), w, Rc = vec3(uV[0][0], uV[1][0], uV[2][0]);
    vX = normalize(Rc - d * dot(Rc, d) + 1e-6); vY = cross(vX, d); vL = 0.; vQ = q; vR = q; vI = k0;
    if ((tipo == 1. || tipo == 2.) && length(P.v.xyz) > .001) { vec3 V = P.v.xyz, sd = normalize(cross(V, d) + 1e-9); w = P.p.xyz + sd * q.x * r + V * q.y * .5 + normalize(V) * q.y * r; }
    else if (tipo == 4.) w = P.p.xyz - d * r + (vX * q.x + vY * q.y) * r;
    else { // humo: capsula vista de frente (si el eje mira a la camara queda un disco)
        vec3 ax = P.a.xyz, pp = ax - d * dot(ax, d); float la = length(pp), l2 = dot(ax, ax); if (la > r * .01) { vX = pp / la; vY = cross(vX, d); vL = la / r; } if (l2 > 0.) Dm = length(P.p.xyz + ax * clamp(-dot(P.p.xyz, ax) / l2, -1., 1.)); vQ = vec2(q.x * (1. + vL), q.y); float c = cos(P.e.w), s = sin(P.e.w); vR = vec2(vQ.x * c - vQ.y * s, vQ.x * s + vQ.y * c); w = P.p.xyz + (vX * vQ.x + vY * vQ.y) * r;
    }
    vP = w; gl_Position = uVP * vec4(w, 1); if (tipo == 4.) { if (D < r * 1.3 + .3) gl_Position = vec4(q, 0, 1); gl_Position.z = gl_Position.w; } // las manchas nunca quedan tapadas: se proyectan sobre lo que haya
    vec3 E = uSolE.rgb; vec3 pk = uCam.xyz + P.p.xyz * .001; if (uAmb.y < .5) E *= uAtm.y > .5 ? transSol(pk, uSol.xyz) : vec3(1); float sh = 1.; if (uLuces.y > .5) for (int k = 1; k < 4; k++) { if (uSombK[k].y <= 0.) continue; vec4 h = uSomb[k] * vec4(P.p.xyz, 1); vec3 u = h.xyz; u.xy = u.xy * .5 + .5; if (all(greaterThan(u.xy, vec2(.01))) && all(lessThan(u.xy, vec2(.99))) && u.z > 0. && u.z < 1.) { sh = texture(tSombra, vec4(u.xy, float(k), u.z + .0005)); break; } }
    vSolC = E * sh * P.x.x; vVis = tipo == 4. ? 1. : smoothstep(r * .3 + .02, r * 1.4 + .15, Dm);
}
