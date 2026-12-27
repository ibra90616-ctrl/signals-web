// Relieve de verdad en las texturas: la altura sale de sus propias normales (MeshLib::cargaRelieve). El rayo de la vista se mete entre los ladrillos, las piedras o las tejas hasta donde pega, y desde ahi se mira si el Sol llega. Solo donde el relieve ocupa mas de un pixel.
layout(binding = 58) uniform sampler2DArray tAlt; struct CapaD { float alto, medio, dis[6]; }; layout(std430, binding = 6) readonly buffer Relieves { CapaD capaD[]; };
struct Hondo { vec2 d; float h, som, ao; };       // corrimiento en lados de textura, altura 0..1 donde pega, cuanto tapa el Sol, cuanto cielo se ve
float pasoPx() { return 2. / (uRes.y * length(vec3(uVPn[0][1], uVPn[1][1], uVPn[2][1]))); } // metros por pixel a un metro
float gFuerza = 1.; // cuanto se exagera el relieve de la capa que se esta mirando
// l: capa; q: lugar en lados de textura; t: metros por lado; V, S: hacia el ojo y hacia el Sol en los ejes de la textura (z, afuera de la superficie); fp: metros por pixel; niv: nivel de detalle; az: azar 0..1
Hondo hunde(float l, vec2 q, float t, vec3 V, vec3 S, float fp, float niv, float az) {
    Hondo o = Hondo(vec2(0), 1., 0., 1.); if (uLuces.z < .5 || V.z < .02) return o; float A = capaD[int(l + .5)].alto * gFuerza, k = smoothstep(.6, 1.8, A * t / fp); if (k <= 0.) return o; A *= k;
    vec2 d = -V.xy / max(V.z, .16) * A; int N = int(mix(uLuces.z > 1.5 ? 20. : 11., 6., V.z)); float p = 1. / float(N), ra = 1., ga = 1. - textureLod(tAlt, vec3(q, l), niv).r;
    if (ga > .004) for (int i = 1; i <= N; i++) { float rb = max(1. - (float(i) - az * .9) * p, 0.), gb = rb - textureLod(tAlt, vec3(q + d * (1. - rb), l), niv).r; if (gb <= 0.) { ra = mix(ra, rb, ga / max(ga - gb, 1e-4)); break; } ra = rb; ga = gb; }
    o.d = d * (1. - ra); o.h = ra; vec2 b = q + o.d; o.ao = 1. - .8 * k * clamp((textureLod(tAlt, vec3(b, l), niv + 3.6).r - ra) * 1.5, 0., 1.);
    if (S.z > .01 && ra < .97) { vec2 s = S.xy / max(S.z, .12) * A * (1. - ra); float m = 0.; for (int i = 0; i < 6; i++) { float a = (float(i) + .35 + az * .65) / 6.; m = max(m, (textureLod(tAlt, vec3(b + s * a, l), niv).r - mix(ra, 1., a)) / (.06 + .16 * a)); } o.som = clamp(m, 0., 1.) * k; }
    return o;
}
// Lo que las normales pierden de lejos vuelve como aspereza: una chapa acanalada no se hace espejo porque sus ondas no se vean. r: aspereza; k: cuanto cuenta el relieve; niv: nivel de detalle de la textura de 1024
float asperoLejos(float l, float r, float k, float niv) { float x = clamp(niv - 2., 0., 5.); int i = int(x), j = min(i + 1, 5); CapaD c = capaD[int(l + .5)]; float v = mix(c.dis[i], c.dis[j], x - float(i)) * smoothstep(1., 2., niv); return sqrt(sqrt(min(r * r * r * r + 2. * v * k * k, 1.))); }
