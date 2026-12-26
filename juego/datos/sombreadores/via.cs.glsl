// Fondo del cielo profundo en coordenadas galacticas (x al centro, z al polo norte): Via Lactea con su polvo, nebulosas, Nubes de Magallanes y Andromeda. Valores en brillo de pantalla.
#include "comun.glsl"
layout(local_size_x = 8, local_size_y = 8) in;
layout(r11f_g11f_b10f, binding = 0) writeonly uniform imageCube oImg; uniform int uCara; uniform ivec2 uOrig;
vec3 dirCubo(ivec3 p, vec2 s) { vec2 u = (vec2(p.xy) + .5) / s * 2. - 1.; vec3 d = p.z == 0 ? vec3(1, -u.y, -u.x) : p.z == 1 ? vec3(-1, -u.y, u.x) : p.z == 2 ? vec3(u.x, 1, u.y) : p.z == 3 ? vec3(u.x, -1, -u.y) : p.z == 4 ? vec3(u.x, -u.y, 1) : vec3(-u.x, -u.y, -1); return normalize(d); }
float fb(vec3 p, int n) { float s = 0., a = .5, t = 0.; for (int i = 0; i < n; i++) { s += a * ruido(p); t += a; p = p * 2.07 + 5.3; a *= .52; } return s / t; }
float hebra(vec3 p, int n) { float s = 0., a = .5, t = 0.; for (int i = 0; i < n; i++) { s += a * (1. - abs(ruido(p) * 2. - 1.)); t += a; p = p * 2.13 + 2.7; a *= .55; } return s / t; }
vec3 gal(float l, float b) { l = radians(l); b = radians(b); return vec3(cos(b) * cos(l), cos(b) * sin(l), sin(b)); }
float man(vec3 g, float l, float b, float r) { vec3 k = g - gal(l, b); return exp(-dot(k, k) / (radians(r) * radians(r))); }
float anillo(vec3 g, float l, float b, float r, float w) { float x = (length(g - gal(l, b)) - radians(r)) / radians(w); return exp(-x * x); }
void main() {
    ivec3 px = ivec3(ivec2(gl_GlobalInvocationID.xy) + uOrig, uCara); vec2 sz = vec2(imageSize(oImg)); if (any(greaterThanEqual(vec2(px.xy), sz))) return; vec3 g = dirCubo(px, sz); float b = asin(clamp(g.z, -1., 1.)), l = atan(g.y, g.x); vec3 c = vec3(0);
    vec3 w = vec3(fb(g * 3.1, 4), fb(g * 3.1 + 17., 4), fb(g * 3.1 + 41., 4)) - .5, q = g + w * .20; float ce = exp(-l * l / 1.1), b2 = b + w.z * .05;
    if (abs(b) < 1.05) { // ---------- el disco ----------
        float an = .085 + .060 * ce, di = exp(-pow(abs(b2 - .008) / an, 1.3)) * (.40 + .90 * ce + .34 * exp(-pow((l - 1.33) / .38, 2.)) + .26 * exp(-pow((l + 1.27) / .36, 2.)) + .10 * exp(-pow((l - 2.3) / .5, 2.))), bu = exp(-(l * l / .085 + b * b / .026)) * 1.25, gr = fb(q * 8.5, 6), gn = fb(q * 43., 4); float luz = di * (.30 + 1.5 * pow(gr * 1.42, 2.6)) + bu * (.7 + .5 * gr); luz *= .62 + .80 * gn;
        float h1 = hebra(q * vec3(5.2, 5.2, 8.5) + 3., 6), h2 = fb(q * vec3(13., 13., 19.) + 9., 5), eje = .012 + .020 * sin(l * 2.3 + .5), fr = exp(-pow((b2 - eje) / (.034 + .020 * fb(g * 5. + 2., 3)), 2.)), gt = exp(-pow((b2 - .050 - .030 * sin(l * 3. + .3)) / .040, 2.)) * smoothstep(-.25, .15, l) * (1. - smoothstep(1.15, 1.55, l)); // la Gran Grieta, del centro al Cisne
        float tau = (fr * 2.6 + gt * 2.1 + .75 * exp(-b * b / .030)) * smoothstep(.40, .78, h1 * .58 + h2 * .42) * (.5 + .8 * ce + .35 * smoothstep(1.6, .8, abs(l - .8))) * 1.55 + man(g, 303., -.6, 3.) * 2.4 + (man(g, 354., 16., 5.) + man(g, 2., 12., 5.) * .7) * smoothstep(.35, .7, h1) * 2.;
        vec3 co = mix(vec3(.70, .82, 1.16), vec3(1.20, .91, .64), clamp(ce * .80 + bu * .6, 0., 1.)); c += co * luz * exp(-tau * vec3(.70, 1., 1.45)) * .085;
    }
    // ---------- nebulosas de emision y reflexion ----------
    float t1 = fb(q * 24., 6), t2 = hebra(q * 17. + 4., 5), hi = 0., az = 0., tr = .25 + 1.6 * t1 * t1 + .9 * smoothstep(.55, .9, t2);
    hi += man(g, 287.6, -.7, 1.7) * 1.9 + man(g, 6., -1.2, .9) * 1.4 + man(g, 7., -.3, .4) + man(g, 17., .8, .8) + man(g, 15.1, -.7, .6) * 1.2 + man(g, 85., -1., 2.) * .75 + man(g, 79., 1.2, 4.) * .55 + man(g, 135., 1., 2.2) * .7 + man(g, 206.3, -2.1, 1.) * .9 + man(g, 160.5, -12.4, 1.4) * .5 + man(g, 294.8, -1.7, 1.1) * .8 + man(g, 209., -19.4, .7) * 3. + man(g, 206.5, -16.4, .8) * .8 + anillo(g, 205., -18.5, 6.5, 1.1) * smoothstep(-.05, .05, dot(g - gal(205., -18.5), gal(214., -16.) - gal(205., -18.5))) * .30 + man(g, 195., -12., 4.2) * .20 + anillo(g, 258., -2., 16., 3.5) * .10 + man(g, 353., .8, 1.2) * .7 + man(g, 279.5, -31.7, .5) * 1.2;
    az += man(g, 166.6, -23.5, .9) * .55 + man(g, 353.7, 17.7, 2.6) * .35 + man(g, 209., -19.4, 1.5) * .5 + man(g, 225., -8., 4.) * .10; c += (vec3(1., .24, .32) * hi * .60 + vec3(.30, .52, 1.) * az) * tr * tr * .050;
    // ---------- galaxias vecinas ----------
    if (man(g, 288., -37., 22.) > .02) { // Nubes de Magallanes: una barra torcida y grumos, no una mancha
        vec3 a = gal(280.3, -32.9), e = normalize(cross(a, vec3(0, 0, 1))), n = cross(e, a), k = g - a; vec2 u = vec2(dot(k, e) * .86 + dot(k, n) * .51, -dot(k, e) * .51 + dot(k, n) * .86) + (w.xy) * .012; float f1 = fb(g * 58., 6), f2 = fb(g * 170. + 3., 4), gm = pow(clamp(f1 * .62 + f2 * .48, 0., 1.2), 2.6) * 3.2;
        float L = exp(-(u.x * u.x / .00120 + u.y * u.y / .00016)) * (.35 + .9 * gm) + exp(-(u.x * u.x / .0030 + u.y * u.y / .0016)) * gm * .62; vec3 a2 = gal(302.7, -44.3), e2 = normalize(cross(a2, vec3(0, 0, 1))), n2 = cross(e2, a2), k2 = g - a2; vec2 v = vec2(dot(k2, e2) * .5 + dot(k2, n2) * .87, -dot(k2, e2) * .87 + dot(k2, n2) * .5) + w.yz * .010; float M = exp(-(v.x * v.x / .00090 + v.y * v.y / .00026)) * (.25 + gm * .85);
        c += vec3(.80, .90, 1.12) * (L * .034 + M * .020); }
    { vec3 a = gal(121.2, -21.6), e = normalize(cross(a, vec3(0, 0, 1))), n = cross(e, a), k = g - a; float x = dot(k, e), y = dot(k, n), u = x * .82 + y * .57, v = -x * .57 + y * .82; c += vec3(1., .90, .78) * (exp(-sqrt(u * u / .00016 + v * v / .000018) * 1.5) * .10 + exp(-(u * u + v * v) / .000009) * .10); }
    // ---------- velo tenue en todo el cielo: gas y polvo iluminados ----------
    float v1 = fb(q * 2.4 + 7., 6), v2 = fb(q * 3.3 + 23., 6); c += vec3(.16, .25, .52) * pow(v1, 3.4) * .030 + vec3(.42, .16, .40) * pow(v2, 4.2) * .032 * (.35 + exp(-b * b / .12)); c += vec3(.0005, .0006, .0010);
    imageStore(oImg, px, vec4(max(c, 0.), 1));
}
