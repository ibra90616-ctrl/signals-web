// aK.x: 0 rectangulo redondeado, 1 texto (campo de distancia), 2 imagen, 3 color plano, 4 rectangulo con borde, 5 sombra, 6 arco, 7 imagen HDR de textura 2
in vec2 vUv, vP; in vec4 vC; flat in vec4 vR, vK; out vec4 o; layout(binding = 0) uniform sampler2D tTxt; layout(binding = 1) uniform sampler2D tImg;
float caja(vec2 p, vec2 h, float r) { vec2 q = abs(p) - h + r; return length(max(q, 0.)) + min(max(q.x, q.y), 0.) - r; }
void main() { int k = int(vK.x + .5); vec4 c = vC;
    if (k == 1) { float d = texture(tTxt, vUv).r; float w = fwidth(d) * .75; float a = smoothstep(.5 - w - vK.y, .5 + w - vK.y, d); c.a *= a; }
    else if (k == 2) { vec4 t = texture(tImg, vUv); c *= t; }
    else if (k == 0) { float d = caja(vP - vR.xy, vR.zw, vK.y); c.a *= clamp(.5 - d, 0., 1.); }
    else if (k == 4) { float d = caja(vP - vR.xy, vR.zw, vK.y); float a = clamp(.5 - d, 0., 1.) - clamp(.5 - (d + vK.z), 0., 1.); c.a *= a; }
    else if (k == 5) { float d = caja(vP - vR.xy, vR.zw, vK.y); c.a *= 1. - smoothstep(-vK.z, vK.z, d); }
    else if (k == 6) { vec2 q = vP - vR.xy; float r = length(q), an = atan(q.y, q.x); float d = abs(r - vR.z) - vR.w * .5; float a = clamp(.5 - d, 0., 1.); float s = vK.y, e = vK.z; float m = mod(an - s, 6.2831853); if (m > e) a = 0.; c.a *= a; }
    if (c.a < .002) discard; o = vec4(c.rgb, c.a); }
