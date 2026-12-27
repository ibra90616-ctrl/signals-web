// Disco de una helice que gira: un cuadrado en el plano de giro.
#include "comun.glsl"
uniform vec4 uH[4]; // centro desde la camara y radio | eje x y angulo | eje z y lo que barre | palas, cuerda, cuanto se ve
out vec3 vP; out vec2 vQ;
void main() { vec2 q = vec2(gl_VertexID & 1, gl_VertexID >> 1) * 2. - 1.; q *= uH[0].w; vQ = q; vP = uH[0].xyz + uH[1].xyz * q.x + uH[2].xyz * q.y; gl_Position = uVP * vec4(vP, 1.); }
