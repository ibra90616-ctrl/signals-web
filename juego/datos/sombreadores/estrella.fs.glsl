in vec3 vC; out vec4 o; void main() { vec2 p = gl_PointCoord * 2. - 1.; float d = dot(p, p); o = vec4(vC * exp(-d * 2.6), 0.); }
