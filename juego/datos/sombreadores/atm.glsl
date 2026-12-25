// Atmosfera al estilo Hillaire 2020: tablas de transmitancia y dispersion multiple; distancias en km.
layout(std140, binding = 1) uniform Atmo { vec4 aRay, aMie, aAbs, aG, aOz, aExt; }; // aRay.w=H, aMie.w=H, aOz.w=centro, aExt=(ancho ozono, Rb, Rt, albedo suelo)
layout(binding = 20) uniform sampler2D tTrans;
layout(binding = 21) uniform sampler2D tMulti;
layout(binding = 22) uniform sampler2D tCielo;
#define RB aExt.y
#define RT aExt.z
vec2 esfera(vec3 o, vec3 d, float r) { float b = dot(o, d), c = dot(o, o) - r * r; vec3 q = o - b * d; float h = r * r - dot(q, q); if (h < 0.) return vec2(-1); h = sqrt(h); return vec2(-b - h, -b + h); }
void medio(float h, out vec3 sR, out vec3 sM, out vec3 ex) {
    float dr = exp(-max(h, 0.) / aRay.w), dm = exp(-max(h, 0.) / aMie.w), dz = max(0., 1. - abs(h - aOz.w) / max(aExt.x, 1e-3));
    sR = aRay.rgb * dr; sM = aMie.rgb * dm; ex = sR + sM + aAbs.rgb * dm + aOz.rgb * dz;
}
vec2 uvTrans(float r, float mu) { float H = sqrt(max(RT * RT - RB * RB, 0.)), rho = sqrt(max(r * r - RB * RB, 0.)); float ds = r * r * (mu * mu - 1.) + RT * RT; float d = max(0., -r * mu + sqrt(max(ds, 0.))); float a = RT - r, b = rho + H; return vec2((d - a) / (b - a), rho / H); }
// Transmitancia hacia el sol, con la sombra del planeta suavizada por el tamano del disco.
vec3 transSol(vec3 p, vec3 s) {
    float r = length(p), mu = dot(p, s) / r; if (r > RT) { vec2 e = esfera(p, s, RB); float per = length(cross(p, s)); return mu > 0. ? vec3(1) : vec3(1) * smoothstep(RB, RB * 1.012 + 12., per) ; }
    float mh = -sqrt(max(0., 1. - RB * RB / (r * r))); vec3 t = texture(tTrans, uvTrans(max(r, RB + .001), max(mu, mh + .0005))).rgb; return t * smoothstep(-.0075, .0075, mu - mh);
}
vec3 multi(vec3 p, vec3 s) { float r = length(p); return texture(tMulti, vec2(dot(p, s) / r * .5 + .5, clamp((r - RB) / (RT - RB), 0., 1.))).rgb; }
float faseR(float c) { return .0596831 * (1. + c * c); }
vec3 faseM(float c) { vec3 g = aG.rgb, g2 = g * g; return .1193662 * (1. - g2) * (1. + c * c) / ((2. + g2) * pow(max(1. + g2 - 2. * g * c, vec3(1e-4)), vec3(1.5))); }
// Integra dispersion por unidad de iluminancia solar entre t0 y t1. Devuelve radiancia y transmitancia media.
vec3 marchar(vec3 o, vec3 d, float t0, float t1, int n, vec3 s, float tem, out vec3 T) {
    float c = dot(d, s); float pR = faseR(c); vec3 pM = faseM(c); vec3 L = vec3(0); T = vec3(1); float ant = t0;
    for (int i = 0; i < n; i++) {
        float f = (float(i) + 1.) / float(n); float t = mix(t0, t1, f * f * .55 + f * .45), dt = t - ant; vec3 p = o + d * (ant + dt * tem); ant = t; vec3 sR, sM, ex; medio(length(p) - RB, sR, sM, ex);
        vec3 S = transSol(p, s) * (sR * pR + sM * pM) + multi(p, s) * (sR + sM); vec3 tr = exp(-ex * dt); L += T * (S - S * tr) / max(ex, vec3(1e-7)); T *= tr;
    }
    return L;
}
// Tramo de atmosfera que cruza un rayo; falso si no la toca.
bool tramo(vec3 o, vec3 d, inout float t0, inout float t1) { vec2 e = esfera(o, d, RT); if (e.y <= 0.) return false; t0 = max(t0, e.x); t1 = min(t1, e.y); return t1 > t0; }
vec2 uvCielo(vec3 up, vec3 d, vec3 s, float r) {
    float mh = -sqrt(max(0., 1. - RB * RB / (r * r))); float h = asin(clamp(mh, -1., 1.)); float e = asin(clamp(dot(d, up), -1., 1.)) - h; float v = e >= 0. ? .5 + .5 * sqrt(e / (PI * .5 - h)) : .5 - .5 * sqrt(-e / (PI * .5 + h));
    vec3 dh = d - up * dot(d, up), sh = s - up * dot(s, up); float az = acos(clamp(dot(dh, sh) / max(length(dh) * length(sh), 1e-6), -1., 1.)); return vec2(sqrt(clamp(az / PI, 0., 1.)), clamp(v, .002, .998));
}
