#include "prueba.h"
#include "sim/terrain.h"
using namespace ig;
PRUEBA(relieve) {
    auto& T = Terrain::get(); SI(T.load(EARTH)); SI(T.load(MOON)); SI(T.load(MARS)); auto H = [&](BodyId b, double la, double lo) { return T.height(b, geoDir(la * DEG, lo * DEG), 4000); };
    INFO("Everest %.0f, Mar Muerto %.0f, Nevada %.0f, Cabo %.1f", H(EARTH, 27.988, 86.925), H(EARTH, 31.5, 35.48), H(EARTH, 40.87, -119.1), H(EARTH, 28.6, -80.8)); SI(H(EARTH, 27.988, 86.925) > 6500); CERCA(H(EARTH, 40.87, -119.1), 1190, 60);
    INFO("Olimpo %.0f, Hellas %.0f, Jezero %.0f, Shackleton %.0f, Tranquilidad %.0f", H(MARS, 18.65, -133.8), H(MARS, -42.4, 70.5), H(MARS, 18.38, 77.58), H(MOON, -89.5, 0), H(MOON, .674, 23.473)); { double mx = 0; for (int i = 0; i < 40; i++) for (int j = 0; j < 40; j++) mx = maxv(mx, H(MARS, 17.5 + i * .06, -135 + j * .06)); INFO("borde de la caldera del Olimpo %.0f", mx); CERCA(mx, 21230, 350); } CERCA(H(MOON, .674, 23.473), -1930, 120);
    // Continuidad en los bordes de las caras del cubo
    double peor = 0; Rng r(4); for (int i = 0; i < 4000; i++) { double a = r.range(-1, 1); double s = 1 - 1e-7; int f = r.irange(0, 5); dvec3 p = Terrain::dirOf(f, s, a), q = Terrain::dirOf(f, 2 - s, a); BodyId b = (BodyId)r.irange(1, 3); peor = maxv(peor, std::fabs(T.height(b, p, 5000) - T.height(b, normalize(q), 5000))); } INFO("salto maximo en bordes de cara: %.2f m", peor); SI(peor < 12);
    double t0 = nowSeconds(), acc = 0; int N = 40000; for (int i = 0; i < N; i++) acc += T.height((BodyId)(1 + i % 3), r.dir(), 1.0); INFO("%.2f us por muestra con todo el detalle (%.0f)", (nowSeconds() - t0) / N * 1e6, acc / N);
    SI(T.ground(EARTH, geoDir(28.0 * DEG, -79.5 * DEG)).water); SI(!T.ground(EARTH, geoDir(40.87 * DEG, -119.1 * DEG)).water);
    // Rugosidad a 1 m en la Luna: pendiente media razonable para alunizar
    double sl = 0, mxs = 0; for (int i = 0; i < 400; i++) { dvec3 d = geoDir(.674 * DEG + i * 3e-6, 23.473 * DEG); double a = std::acos(clampv(dot(T.ground(MOON, d).n, d), -1., 1.)) / DEG; sl += a / 400; mxs = maxv(mxs, a); } INFO("Tranquilidad: pendiente media %.1f, maxima %.1f grados", sl, mxs); SI(sl < 9);
}
