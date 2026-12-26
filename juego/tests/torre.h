// Naves gigantes que vuelven a la torre de captura, y banco para probarlas: comparten el propulsor de treinta y tres motores con pasadores.
#pragma once
#include "bajada.h"
#include "sim/torre.h"
namespace ig {

// Propulsor gigante colgado del nodo de abajo de 'arriba'. Pasadores a los lados (rumbo X de la nave), rejillas a 45 grados y chorros de metano. lleno: fraccion del tanque. Devuelve el tanque.
inline int propulsorTorre(Craft& c, int arriba, double L = 63, double lleno = 1) {
    const double D = 9; const int in = c.stack("interetapa", arriba, true, D, 4.2); P(c, in).D2 = D; const int t = tanque(c, "tanque_inox", in, true, P_CH4LOX, D, L); P(c, t).cfg.press = 6; P(c, t).cfg.wall = 1.4; P(c, t).cfg.fill = lleno; motores(c, t, "motor_centella", 33, D, 1.6, 1.3);
    c.ring("rejilla_titanio", in, 4, 1.8, PI / 4, 3.2, 3.2); c.ring("pasador_captura", t, 2, L - 7, 0, 1.95, 1.7); c.ring("rcs_metano", in, 4, 3.2, 0, 1.2, 1); c.add("computadora_vuelo", in, dentro(1), 1.2, .5); c.add("bateria_anillo", in, dentro(1.8), 4, .5); return t;
}
// El propulsor solo, con una tapa donde iba la nave de arriba.
inline Craft cTorre(double lleno = .03, double L = 63) { Craft c; c.name = "Propulsor de torre"; const int n = c.add("nariz_acero", -1, {}, 9, 3); propulsorTorre(c, n, L, lleno); c.layout(); c.autoStage(); return c; }

// Lugar "gigantes" con su torre puesta en el mundo.
struct Torre : Bajada {
    CatchTower* T = nullptr;
    Torre(double viento = .15) : Bajada(viento) { CatchTower k; if (loadTower("gigantes", k)) w.addTower(k); T = w.tower("gigantes"); cajas(); }
    // Lo macizo del lugar, a grandes rasgos: plataforma, mesa, torre y carro de los brazos. En el juego salen de los modelos.
    void cajas() { w.boxBody = EARTH; w.boxes.clear(); auto pon = [&](dvec3 a, dvec3 b) { Collider c; c.B = T->B; c.c = T->at((a + b) * .5); c.h = (b - a) * .5; w.boxes.push_back(c); }; pon({-52, -44, 0}, {-9, 44, 12}); pon({9, -44, 0}, {52, 44, 12}); pon({-9, 9, 0}, {9, 44, 12}); pon({-9, -44, 0}, {9, -9, 12}); pon({-7.5, -7.5, 12}, {7.5, 7.5, 21}); pon({-32, -6, 12}, {-20, 6, 184}); pon({-34, -8.7, 78}, {-16.4, 8.7, 86.5}); }
    double brazos() const { return minv(T->arm[0], T->arm[1]); }
    dvec3 pasa() { Vessel* s = v(); const Pines P = pines(*s); return T->local(rotInv(bodyRot(EARTH, w.t), s->worldAt(P.c))) - T->spot(); }   // pasadores respecto del punto de captura, en el marco del lugar
    // Deja la nave derecha con los pasadores en 'x' (marco del lugar, desde el punto de captura) y con velocidad 'vel'; giro: cuanto se aparta de los brazos (rad)
    Vessel* cuelga(const Craft& c, const dvec3& x, const dvec3& vel, double giro = 0, int etapa = 1) {
        Vessel m = Vessel::fromCraft(c); m.massProps(false); const Pines P = pines(m); const dquat Q = bodyRot(EARTH, w.t); const dmat3 B = T->B; const dvec3 ax = B.c[1] * std::cos(giro) - B.c[0] * std::sin(giro); (void)P; const dquat q = normalize(Q * fromMat3(dmat3(ax, cross(B.c[2], ax), B.c[2]))); const dvec3 pf = Q * T->at(T->spot() + x), r = pf - q * (P.c - m.com); return pone(c, EARTH, r, cross(bodyOmega(EARTH, w.t), r) + Q * (B * vel), q, etapa);
    }
    // Recien separada: a 'dist' metros al este del lugar, a 'alto' metros, a V m/s respecto del suelo y subiendo con angulo 'sube' (rad) hacia el este.
    Vessel* separada(const Craft& c, double alto, double V, double sube, double dist) {
        const double R = body(EARTH).radius, a = dist / R; const dvec3 o = normalize(T->o), e = T->B.c[0], u = o * std::cos(a) + e * std::sin(a), h = e * std::cos(a) - o * std::sin(a), n = u * std::sin(sube) + h * std::cos(sube); const dquat Q = bodyRot(EARTH, w.t); const dvec3 r = Q * u * (R + alto), z = Q * n, y = Q * T->B.c[1]; return pone(c, EARTH, r, cross(bodyOmega(EARTH, w.t), r) + z * V, fromMat3(dmat3(cross(y, z), y, z)));
    }
    void pasan(double s, const std::function<void(Vessel&)>& f = {}) { double tp = -1; for (double t1 = w.t + s; w.t < t1;) { if (ver && w.t > tp + 1 && v()) { tp = w.t; const dvec3 x = pasa(); printf("     (%.1f) %.2f %.2f %.2f vz %.2f brazos %.2f %.2f thr %.2f toca %d\n", w.t - t0, x.x, x.y, x.z, v()->fl.vs, T->arm[0], T->arm[1], v()->ctl.thr, v()->nTouch); } if (Vessel* k = v(); k && f) f(*k); w.update(1 / 30.); if (!mira()) return; } }
};

} // namespace ig
