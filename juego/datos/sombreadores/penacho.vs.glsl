#include "comun.glsl"
#include "penacho.glsl"
layout(location = 6) in uint aInst; out vec3 vP; flat out uint vI;
void main() { Pen P = pen[aInst]; int f = gl_VertexID / 6, k = gl_VertexID % 6; vec2 q = vec2[](vec2(-1, -1), vec2(1, -1), vec2(1, 1), vec2(-1, -1), vec2(1, 1), vec2(-1, 1))[k]; vec3 c = f == 0 ? vec3(q, 1) : f == 1 ? vec3(-q.x, q.y, -1) : f == 2 ? vec3(1, -q.x, q.y) : f == 3 ? vec3(-1, q.x, q.y) : f == 4 ? vec3(q.x, 1, q.y) : vec3(-q.x, -1, q.y); vec3 D = P.d.xyz, X = normalize(abs(D.z) < .9 ? cross(D, vec3(0, 0, 1)) : cross(D, vec3(1, 0, 0))), Y = cross(D, X); float R = P.q.x * 1.05; vec3 w = P.p.xyz + D * ((c.z * .5 + .5) * P.d.w * 1.02 - P.p.w * .1) + (X * c.x + Y * c.y) * R; vP = w; vI = aInst; gl_Position = uVP * vec4(w, 1); }
