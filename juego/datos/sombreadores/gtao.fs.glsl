#include "comun.glsl"
layout(binding = 9) uniform sampler2D g1; layout(binding = 12) uniform sampler2D gz; in vec2 vUv; out float o; uniform float uRad;
vec3 pv(vec2 uv) { uv = (floor(uv * uRes.xy) + .5) * uRes.zw; float z = textureLod(gz, uv, 0.).r; if (z <= 0.) return vec3(0, 0, -1e9); vec3 p = posDe(uv, z); return mat3(uV) * p; }
void main() {
    float z = textureLod(gz, vUv, 0.).r; if (z <= 0.) { o = 1.; return; } vec3 P = pv(vUv), N = mat3(uV) * octD(textureLod(g1, vUv, 0.).rg), V = normalize(-P); float dist = -P.z; if (dist > 4000.) { o = 1.; return; }
    float R = clamp(uRad * max(dist * .04, 1.), .02, 400.), rp = R / dist * .5 * abs(inverse(uIVP)[0][0]) ; rp = clamp(R / dist * .8, .004, .22); float j = ignT(gl_FragCoord.xy), j2 = ign(gl_FragCoord.yx + 17. + 3.1 * mod(uT.z, 64.)); float vis = 0.; const int SL = 2; int ST = uLuces.z > 1.5 ? 7 : 5; float asp = uRes.x * uRes.w;
    for (int s = 0; s < SL; s++) { float ph = PI * (float(s) + j) / float(SL); vec2 om = vec2(cos(ph), sin(ph)); vec3 D = vec3(om, 0), oD = D - dot(D, V) * V, ax = normalize(cross(D, V)), pN = N - ax * dot(N, ax); float lN = length(pN); float cN = clamp(dot(pN, V) / max(lN, 1e-4), -1., 1.), n = sign(dot(oD, pN)) * acos(cN); float h0 = -1., h1 = -1.;
        for (int k = 0; k < ST; k++) { float t = (float(k) + j2) / float(ST); vec2 of = om * vec2(1., asp) * max(rp * t * t, (1.5 + float(k) * .75) * uRes.z); /* nunca el mismo pixel */ vec3 a = pv(vUv + of) - P, b = pv(vUv - of) - P; float la = length(a), lb = length(b); float wa = clamp(1.6 - la / R * 1.6, 0., 1.), wb = clamp(1.6 - lb / R * 1.6, 0., 1.); h0 = max(h0, mix(-1., dot(a, V) / max(la, 1e-5), wa)); h1 = max(h1, mix(-1., dot(b, V) / max(lb, 1e-5), wb)); }
        float a0 = acos(clamp(h0, -1., 1.)), a1 = -acos(clamp(h1, -1., 1.)); a0 = n + clamp(a0 - n, -PI * .5, PI * .5); a1 = n + clamp(a1 - n, -PI * .5, PI * .5); vis += lN * .25 * ((cN + 2. * a0 * sin(n) - cos(2. * a0 - n)) + (cN + 2. * a1 * sin(n) - cos(2. * a1 - n))); }
    o = clamp(vis / float(SL), 0., 1.); o = mix(o, 1., smoothstep(1500., 4000., dist));
}
