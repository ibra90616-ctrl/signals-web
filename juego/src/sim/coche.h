// Ignis — autos: motor, embrague, caja, diferencial, suspension y direccion por rueda, frenos y ayudas, aire, golpes y averias.
#pragma once
#include "sim/vehiculo.h"

namespace ig {

struct CocheD { // un modelo de auto (datos/vehiculos/<id>.json)
    std::string id = "zorzal", malla = "auto_zorzal", suena = "nafta" /* que motor se oye: nafta, v12, diesel, moto */; std::string nombre[2] = {"Zorzal 1.6", "Zorzal 1.6"}, dice[2]; double masa = 1180, largo = 4.38, ancho = 1.82, alto = 1.45, tanque = 48; dvec3 cg{0, .06, .52}, I{1720, 470, 1980};   // I: cabeceo, rolido, giro
    struct Eje { double y = 1.34, x = .77, r = .322, ancho = .205, k = 23500, cb = 1550, cr = 2900, barra = 9000, sube = .085, baja = .095, masa = 36, Iw = 1.05, freno = 1900, rc = .05; bool motriz = false, dirige = false; } ej[2];   // por rueda: k: resorte (N/m); cb, cr: amortiguador al comprimir y al estirar; barra: estabilizadora; sube, baja: recorrido; freno: par maximo (N m); rc: altura del centro de rolido
    std::vector<dvec2> par{{0, 60}, {800, 92}, {1500, 128}, {2500, 146}, {3800, 155}, {4800, 152}, {5800, 138}, {6500, 116}, {7200, 70}}; double ralenti = 800, corte = 6500, Im = .13, roza = 14, roza2 = .0035;   // N m por rpm; Im: volante del motor; roza + roza2 * rpm: lo que frena solo
    std::vector<double> marchas{3.45, 1.95, 1.31, .97, .76, .62}; double marcha_atras = 3.36, final_ = 3.94, efi = .93, traba = 40, tCambio = .24; bool automatica = true;                                            // traba: cuanto se opone el diferencial a que una rueda patine sola (N m por rad/s)
    double Cd = .31, area = 2.16, Cl[2] = {.05, .04}, mCd = 0, mCl[2] = {0, 0} /* lo que suman las aletas moviles del todo abiertas */, giroMax = .60, vuelta = 15.2, despeje = .17 /* del piso a la panza */; GomaP goma; dvec3 capot{0, 0, 0}; /* desde donde mira la camara del capot; cero: se calcula */ struct { double rpm = 8000, vel = 240; } reloj; struct { double espalda = -.20, cadera = 1.36, rodilla = .86, abre = .13, tobillo = -.18; } sienta;   // reloj: hasta donde marcan las agujas; sienta: como va sentado quien maneja (rad)
    std::vector<Json> color; bool ok = false;                                                                              // giroMax: rad de las ruedas; vuelta: relacion de la direccion
    struct Punto { std::string n; dvec3 p, d; }; std::vector<Punto> pt;                                                                                                                                                // lugares del modelo: ojo, faros, escape...
    dvec3 punto(const char* n, const dvec3& por = {}) const { for (auto& q : pt) if (q.n == n) return q.p; return por; }
    static bool lee(const Json& j, CocheD& o); double rMotriz() const { return ej[ej[0].motriz ? 0 : 1].r; }
};

class Coche {
public:
    struct Mando { double gas = 0, freno = 0, dir = 0 /* -1 a la derecha, 1 a la izquierda */, mano = 0; bool bocina = false; } m;
    struct Ayudas { bool abs = true, tcs = true, esp = true, automatica = true, tecla = true /* la direccion viene del teclado: se suaviza y se limita con la velocidad */, contra = true /* ayuda a contravolantear */; } ay;
    struct Rueda { double x = 0, vx = 0 /* cuanto subio desde el tope de abajo (m) y su velocidad */, w = 0, ang = 0, dir = 0, N = 0, Fx = 0, Fy = 0, desvio = 0 /* doblada por un golpe (rad) */, ultF = 0, calor = 0; GomaE e; PisoV s; bool toca = false, pinchada = false, suelta = false, traba = false; dvec3 en /* donde pisa, fijo al planeta */, n; } r[4];   // 0 adelante derecha, 1 adelante izquierda, 2 atras derecha, 3 atras izquierda
    CocheD d; Casco casco; dvec3 p, v; dquat q; dvec3 w;                                                                      // p: origen del modelo (en el piso, en el medio), en el marco fijo del planeta; w: en ejes del auto
    double rpm = 0, wm = 0, gas = 0, emb = 0, tMar = 0, volante = 0 /* giro del volante (rad) */, dirR = 0, nafta = 1, km = 0, temp = 20, humo = 0, aletas = 0 /* cuanto se abrieron las aletas moviles, 0..1 */, danoM = 0, danoR = 0 /* motor y radiador, 0..1 */, tEnc = 0, roce = 0, g2 = 0, carga = 0 /* cuanto empuja el motor: 1 todo lo que puede a esas vueltas, negativo si lo arrastran las ruedas */; int marcha = 1 /* 0 punto muerto, -1 atras */, quiereMarcha = 1; bool prendido = false, arranca = false, absOn = false, tcsOn = false, espOn = false, contacto = false, mojado = false, nuevo = true, faros = false, altas = false, baliza = false; int guino = 0; double acel[3] = {0, 0, 0};   // acel: g adelante, izquierda, arriba (filtradas)
    void crea(const CocheD& d); void pone(const dvec3& suelo, double rumbo, Entorno& w); void repara(); void enciende(bool si) { if (si && !prendido && danoM < .98 && nafta > 0) tEnc = .7; if (!si) prendido = false, tEnc = 0; contacto = si; }
    void sube() { quiereMarcha = clampv(quiereMarcha + 1, -1, (int)d.marchas.size()); } void baja() { quiereMarcha = clampv(quiereMarcha - 1, -1, (int)d.marchas.size()); }
    void paso(double dt, Entorno& w, std::vector<Golpe>& g);
    dvec3 en(const dvec3& c) const { return p + q * c; } dvec3 adelante() const { return q * dvec3(0, 1, 0); } dvec3 arriba() const { return q * dvec3(0, 0, 1); } double vel() const { return dot(v, adelante()); } dvec3 velEn(const dvec3& c) const { return v + q * cross(w, c - d.cg); }
    double relacion(int m) const { return m == 0 ? 0 : m < 0 ? -d.marcha_atras * d.final_ : d.marchas[(size_t)minv(m, (int)d.marchas.size()) - 1] * d.final_; } double parMotor(double rpm) const; double gira(int i) const { return dl_[i]; } double cuelga(int i) const { const CocheD::Eje& e = d.ej[i / 2]; return e.r - e.baja + r[i].x; }   // cuelga: altura del centro de la rueda en el modelo; gira: cuanto dobla (rad, positivo a la izquierda)
    double danado() const { double s = 0; for (auto& k : casco.pt) s = maxv(s, k.hunde / k.max); return s; }
private:
    GomaP gp_[2]; bool junto_ = false; /* embrague pegado */ double dl_[4] = {0, 0, 0, 0}, F0_[2] = {3000, 3000}, hAbs_[4] = {1, 1, 1, 1}, trabada_[4] = {0, 0, 0, 0} /* N m que frena la chapa hundida */, tcs_ = 1, tcT_ = 1e9 /* par que aguantan las gomas motrices (N m, en la rueda) */, tcA_ = 1, Nm_[4] = {0, 0, 0, 0}, tAbs_ = 0, luzAbs_ = 0, luzTcs_ = 0, luzEsp_ = 0, tQuieto_ = 0, tSube_ = 0; dvec3 vAnt_; void caja(double dt, double vf); void direccion(double dt, double vf, double vl); void sub(double h, Entorno& w, Rigido& b, std::vector<Golpe>& g);
};

} // namespace ig
