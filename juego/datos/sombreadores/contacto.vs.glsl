#include "comun.glsl"
#include "contacto.glsl"
flat out int vI;
void main() { // un cubo agrandado alrededor de cada caja
    const int T[36] = int[36](0, 2, 1, 1, 2, 3, 4, 5, 6, 5, 7, 6, 0, 1, 4, 1, 5, 4, 2, 6, 3, 3, 6, 7, 0, 4, 2, 2, 4, 6, 1, 3, 5, 3, 7, 5); int k = T[gl_VertexID]; Con C = co[gl_InstanceID]; vec3 l = (vec3(k & 1, k >> 1 & 1, k >> 2 & 1) * 2. - 1.) * (vec3(C.x.w, C.y.w, C.z.w) + C.d.x); vI = gl_InstanceID;
    gl_Position = uVP * vec4(C.p.xyz + C.x.xyz * l.x + C.y.xyz * l.y + C.z.xyz * l.z, 1);
}
