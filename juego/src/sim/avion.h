// Ignis — aviones. Cada tramo de ala, cola y timon siente su propio aire (velocidad, giro, rafagas, chorro de la helice) y se despega por su cuenta: de ahi salen solos la perdida, la barrena, la guinada adversa y el efecto suelo.
#pragma once
#include "sim/vehiculo.h"

namespace ig {

struct AvionD { // un modelo de avion (datos/vehiculos/<id>.json)
    std::string id = "chimango", malla = "avion_chimango"; std::string nombre[2] = {"Chimango 160", "Chimango 160"}, dice[2]; double masa = 850 /* vacio, con quien vuela */, tanque = 150 /* litros */, largo = 8.29, envergadura = 11, alto = 2.74; dvec3 I{1825, 1285, 2667};   // I: cabeceo, rolido, giro
    struct Sup { std::string n; std::vector<dvec4> est /* x, y, z del cuarto de cuerda y la cuerda, de la raiz a la punta */; bool espejo = true, vertical = false; double inc[2] = {0, 0} /* rad, raiz y punta */, alfa0 = 0, perdida = .28, cd0 = .009, diedro = 0 /* el que agrega el fuselaje */; dvec3 flap, aleron /* desde x, hasta x, parte de la cuerda */; double timon = 0 /* parte de la cuerda que se mueve: elevador, o timon si es vertical */; }; std::vector<Sup> sup;
    struct Pata { std::string n; dvec3 p /* centro de la rueda con el avion parado */; double r = .2, sube = .16, baja = .08, giro = 0 /* rad: dobla con los pedales */, freno = 0 /* N m */, Iw = .3, aguanta = 8 /* veces su peso normal */, carga = 0 /* N con el avion parado: sale sola de donde esta */; }; std::vector<Pata> pata; bool guarda = false;   // guarda: tren retractil
    struct Motor { dvec3 p{0, 2.1, 0}, d{0, 1, 0}; }; std::vector<Motor> mot; bool jet = false; double empuje = 0 /* N, turbina: por motor */, consumo = 7.6e-8 /* kg por J, o kg/s por N en turbina */;
    std::vector<dvec2> par{{0, 250}, {500, 330}, {1000, 385}, {1500, 415}, {2000, 430}, {2400, 428}, {2700, 420}, {2900, 385}, {3100, 300}}; double ralenti = 680, corte = 2750, Ih = 1.75, R = .955, paso_ = 1.42, cuerda = .150; int palas = 2;   // N m por rpm; Ih: helice y ciguenal; R, paso_, cuerda: helice (m)
    std::vector<double> flaps{0, 10, 20, 30}; double elev[2] = {-28, 23}, aler[2] = {-20, 15}, tim = 18, CdA = .30, lado = 5.2, techo = 7.5, fus = 2.4, vne = 82, vs = 25, aguanta = 6.2;   // grados (arriba, abajo); CdA: lo que frena sin alas; lado, techo: m2; fus: m3 del fuselaje que desestabiliza; vne: velocidad maxima, vs: de perdida (m/s); aguanta: g antes de romper el ala
    std::vector<dvec4> fuselaje;                                                                                  // y, medio ancho, z de abajo, z de arriba
    struct Punto { std::string n; dvec3 p, d; }; std::vector<Punto> pt; std::vector<Json> color; Json aguja; bool ok = false;
    dvec3 punto(const char* n, const dvec3& por = {}) const { for (auto& q : pt) if (q.n == n) return q.p; return por; } double area() const; static bool lee(const Json& j, AvionD& o);
};

class Avion {
public:
    struct Mando { double gas = 0, cab = 0 /* 1: palanca atras, trompa arriba */, ala = 0 /* 1: a la derecha */, tim = 0 /* 1: pedal derecho */, freno = 0; int flap = 0; bool tren = true, mano = false; } m;
    struct Ayudas { bool facil = true /* la computadora nivela, coordina y cuida que no entre en perdida */, tecla = true; } ay;
    struct Tira { dvec3 r, c, n /* donde, hacia adelante, hacia arriba */; double S = 1, cu = 1, a2 = 5.8, AR = 7, b = 11, a0 = 0, ap = .28, cd0 = .009, kf = 0, ka = 0, ke = 0, cm = 0, lava = 0 /* cuanto la agarra el chorro */, sep = 1 /* 1: aire pegado, 0: despegado */, cl = 0, al = 0, L = 0; int lado = 0, sup = 0, mo = -1; bool cola = false, vert = false, rota = false; };
    struct Rueda { double x = 0 /* cuanto subio desde la posicion de reposo */, w = 0, ang = 0, N = 0, dir = 0; GomaE e; PisoV s; bool toca = false, rota = false; dvec3 en, n; };
    struct Hel { double w = 0 /* rad/s */, ang = 0, vi = 0 /* aire que chupa (m/s) */, T = 0, Q = 0, giro = 0, dano = 0; bool prendido = false, rota = false; double tEnc = 0, emp = 0; };
    AvionD d; Casco casco; std::vector<Tira> ti; std::vector<Rueda> ru; std::vector<Hel> he; dvec3 p, v; dquat q; dvec3 w;   // p: centro de gravedad (origen del modelo), en el marco fijo del planeta; w: en ejes del avion
    double gas = 0, elev = 0, tim = 0 /* rad: borde de fuga hacia abajo, hacia la izquierda */, aler = 0 /* -1 a 1: cuanto pide rolar a la derecha */, flap = 0 /* grados */, tren = 1, comp = 0 /* compensador, -1 a 1 */, nafta = 1, ias = 0, tas = 0, alfa = 0, beta = 0, nz = 1, vs = 0, bata = 0 /* cuanto tiembla por aire despegado */, turb = .3 /* rafagas, 0 a 1 */, tAire = 0, roce = 0, dano = 0, humo = 0, inunda = 0; int enSuelo = 0; bool avisa = false /* chicharra de perdida */, roto = false, alaRota[2] = {false, false} /* derecha, izquierda */, colaRota = false, agua = false, nuevo = true, luces = true, aterriza = false; double acel[3] = {0, 0, 1};
    // Piloto automatico: altura (m sobre el mar) y rumbo (rad, desde el este hacia el norte)
    bool ap = false; double apAlt = 0, apRumbo = 0;
    void crea(const AvionD& d); void pone(const dvec3& suelo, double rumbo, Entorno& w); void enElAire(const dvec3& p, double rumbo, double vel); void repara(); void enciende(bool si); bool prendido() const { for (auto& h : he) if (h.prendido) return true; return false; } double rpm(size_t i = 0) const { return i < he.size() ? he[i].w * 30 / PI : 0; }
    void paso(double dt, Entorno& w, std::vector<Golpe>& g); void rompe(int parte);                              // rompe: 0 ala derecha, 1 ala izquierda, 2 cola
    dvec3 en(const dvec3& c) const { return p + q * c; } dvec3 adelante() const { return q * dvec3(0, 1, 0); } dvec3 arriba() const { return q * dvec3(0, 0, 1); } double vel() const { return dot(v, adelante()); } dvec3 velEn(const dvec3& c) const { return v + q * cross(w, c); }
    double cabeceo() const { return std::asin(clampv(dot(adelante(), normalize(p)), -1., 1.)); } double rolido() const; double rumbo() const;   // rolido: positivo a la derecha; rumbo: desde el este hacia el norte
    double aleron(int lado) const { const double c = lado > 0 ? aler : -aler; return (c > 0 ? c * d.aler[0] : -c * d.aler[1]) * DEG; }   /* rad, borde de fuga hacia abajo; lado: 1 derecha, -1 izquierda */
    double cae(size_t i) const { return tren >= 1 ? ru[i].x : -.0; } double peso() const { return d.masa + nafta * d.tanque * (d.jet ? .80 : .72); }
private:
    double suelo_ = 0, agua_ = -1e9, eps_ = 0, clAla_ = 0, ro_ = 1.2, iEl_ = 0, iAl_ = 0, iTi_ = 0, gam_ = 0, sue_ = 0, chorro_ = 0, giraC_ = 0, rumQ_ = 0, momA_[2] = {0, 0}; bool gamOk_ = false, rumOk_ = false; dvec3 vi_, raf_[4], rafQ_[4], vAnt_; u32 sem_ = 1; double tRaf_ = 0;
    void mandos(double dt, Entorno& E); void motor(size_t i, double h, Rigido& b, const dvec3& va); void sub(double h, Entorno& E, Rigido& b, std::vector<Golpe>& g); double sue_h() const { return maxv(suelo_, agua_); }
};

} // namespace ig
