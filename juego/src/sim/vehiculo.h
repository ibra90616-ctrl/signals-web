// Ignis — lo que comparten autos y aviones: el mundo que los rodea (piso, paredes, postes, otros autos), el cuerpo rigido, la goma y la chapa que se aplasta.
#pragma once
#include "core/core.h"
#include <unordered_set>

namespace ig {

// ---------- El mundo alrededor ----------
// Cada cuadro se trabaja en un marco local: origen o, ejes este, norte y arriba. A 60 m de ahi el planeta se aparta menos de medio milimetro de ese plano.
struct Marco { dvec3 o; dmat3 E; dvec3 fijo(const dvec3& l) const { return o + E * l; } dvec3 local(const dvec3& f) const { return tmul(E, f - o); } };

enum SueloV : u8 { SV_ASFALTO, SV_HORMIGON, SV_ADOQUIN, SV_GRAVA, SV_TIERRA, SV_PASTO, SV_ARENA, SV_NIEVE, SV_AGUA, SV_METAL };
struct PisoV { u8 tipo = SV_ASFALTO; double mu = 1, rr = .011, blando = 0, bache = 0, agua = 0; };             // mu: agarre; rr: resistencia a rodar; blando: 0 asfalto .. 1 barro (ahi patinar no pierde agarre, pero hunde); bache: altura de los pocitos (m); agua: metros de agua encima

enum ConQue : u8 { CQ_PISO, CQ_CASA, CQ_MURO, CQ_REJA, CQ_CERCO /* tablas o alambre: se rompe */, CQ_ARBOL, CQ_POSTE, CQ_COSA /* tachos, bancos, carteles */, CQ_AUTO, CQ_CAJA /* lo construido en las bases */, CQ_PIEDRA };
struct CasaV { u32 ini = 0, n = 0; double z0 = 0, z1 = 0; dvec4 caja; };                                        // poligono (en orden antihorario) parado: puntos en Entorno::pts
struct MuroV { dvec2 a, b; double z0 = 0, z1 = 0, medio = .1, aguanta = 0; u8 que = CQ_MURO; u64 id = 0; bool roto = false; double fuerza = 0; };   // medio: medio espesor; aguanta: energia para voltearlo (J), 0 = no se cae; fuerza: con cuanta se opone mientras cae (sola: sale de aguanta)
struct PaloV { dvec2 p; double r = .1, z0 = 0, z1 = 3, aguanta = 0, masa = 50; u8 que = CQ_POSTE; u64 id = 0; bool roto = false; double fuerza = 0; };
struct BultoV { dvec3 c, h; double yaw = 0, masa = 0; dvec3 v; double wz = 0; u8 que = CQ_AUTO; u64 id = 0; dvec3 J; double Jz = 0; double fuerte = 0; dvec3 en; };   // caja parada; masa 0 = no se mueve; J, Jz: impulso recibido en este cuadro (N s, N m s); fuerte: velocidad del choque mas fuerte y en donde

struct Golpe { dvec3 p, n; double v = 0, J = 0; u8 que = CQ_PISO; u64 id = 0; bool rompio = false; dvec3 vb; };   // en el marco fijo del planeta. v: velocidad con que se encontraron (m/s); J: impulso (N s); rompio: el poste o el cerco se fue al piso; vb: a que velocidad sale despedido

class Entorno : NoCopy {
public:
    virtual ~Entorno() {}
    Marco m; std::vector<dvec2> pts; std::vector<CasaV> casas; std::vector<MuroV> muros; std::vector<PaloV> palos; std::vector<BultoV> bultos;
    virtual void abre(const dvec3& centro, double radio) = 0;                                                   // una vez por cuadro: pone el marco en ese punto y junta lo que hay a menos de radio
    virtual double alto(double x, double y, double z) const = 0;                                               // altura de lo que sostiene en (x, y) a algo que esta a la altura z: calle, puente, losa
    virtual PisoV piso(double x, double y, double z) const = 0;
    virtual double altoC(double x, double y, double z) const { return alto(x, y, z); }                          // lo mismo mas barato y un poco mas suave: para la chapa
    virtual double aire(double z) const { (void)z; return 1.2; } virtual dvec3 viento(const dvec3& p) const { (void)p; return dvec3(0); }   // densidad (kg/m3); m/s en el marco
    double g = 9.81; std::unordered_set<u64> rotos;                                                             // gravedad; lo que ya se rompio (postes, cercos): no vuelve a chocar, y el dibujo no lo pone
    void vacia() { pts.clear(); casas.clear(); muros.clear(); palos.clear(); bultos.clear(); }
    bool tapado(const dvec3& p, double margen) const;                                                           // adentro de una casa, un muro o un bulto (para la camara)
};

// ---------- Cuerpo rigido, en el marco local ----------
struct Rigido {
    dvec3 p, v; dquat q; dvec3 w; double m = 1000; dvec3 I{1, 1, 1}; dvec3 F, M;                                  // p: centro de masa; q: del cuerpo al marco; w y M: en el cuerpo; I: momentos principales
    dvec3 en(const dvec3& c) const { return p + q * c; } dvec3 vel(const dvec3& c) const { return v + q * cross(w, c); }
    void empuja(const dvec3& c, const dvec3& f) { F += f; M += cross(c, rotInv(q, f)); }                         // c: donde, desde el centro de masa y en el cuerpo; f: en el marco
    void impulso(const dvec3& c, const dvec3& j) { v += j / m; const dvec3 t = cross(c, rotInv(q, j)); w += dvec3(t.x / I.x, t.y / I.y, t.z / I.z); }
    double masa(const dvec3& c, const dvec3& n) const { const dvec3 t = cross(c, rotInv(q, n)); return 1 / (1 / m + t.x * t.x / I.x + t.y * t.y / I.y + t.z * t.z / I.z); }   // cuanta masa siente el que empuja ahi en direccion n
    void paso(double h);
};

// ---------- La goma ----------
// La banda se estira antes de patinar: ux y uy son esos centimetros. Por eso un auto parado en una cuesta no se resbala y al frenar no tiembla.
struct GomaP { double mux = 1.06, muy = 1.0, kx = .11, ky = .125, sx = .30, sy = .42, cae = 1.45, carga = .13, Fz0 = 3800; };   // kx, ky: deslizamiento con mas agarre; sx, sy: metros que rueda para estirarse; cae: forma (1 = no pierde al patinar); carga: cuanto agarre relativo se pierde al duplicar el peso
struct GomaE { double ux = 0, uy = 0, uso = 0, pat = 0; };                                                           // uso: 1 = en el limite; pat: m/s de patinaje
dvec2 goma(const GomaP& P, GomaE& e, const PisoV& s, double Fz, double vx, double vr, double vy, double h);          // fuerza hacia adelante y hacia la derecha (N). vx, vy: velocidad del auto sobre el piso; vr: la de la banda (giro por radio)
struct ContactoR { bool toca = false; double pen = 0; dvec3 n{0, 0, 1}, p; };                                         // rueda de radio r contra el suelo de abajo
ContactoR apoya(const Entorno& w, const dvec3& c, const dvec3& ade, const dvec3& eje, double r);

// ---------- La chapa ----------
struct PuntoC { dvec3 c, n, d; double ancho = .2, hunde = 0, max = .6, A = 40e3, B = 600e3; u8 zona = 0; double llega = 0; /* a cuanto venia el ultimo golpe (m/s): de eso depende cuanto rebota */ };             // c: en el cuerpo, desde el origen del modelo; n: hacia adentro; d: cuanto lo corrieron los golpes; hunde: su largo recorrido; A + B * hunde: fuerza por metro que aguanta antes de aplastarse mas
struct Abolla { dvec3 p, d; double r = .4; };                                                                           // en el cuerpo: donde, hacia donde y cuanto se hundio, y a que distancia llega
struct Casco {
    std::vector<PuntoC> pt; std::vector<Abolla> ab; double largo = 4.5, ancho = 1.8, y0 = -2.2, y1 = 2.2, z0 = .2, z1 = 1.4;   // caja: atras, adelante, abajo, arriba
    void auto_(double y0, double y1, double ancho, double alto, double despeje, double capo, double techo0, double techo1, double anchoTecho);   // puntos alrededor de un auto
    dvec3 corre(const dvec3& p) const;                                                                                         // cuanto se movio la chapa ahi (lo mismo que hace el sombreador)
    void abolla(const dvec3& p, const dvec3& d);                                                                            // suma una abolladura (junta las que estan cerca; quedan como mucho 16)
};
// Contra todo lo que hay alrededor, en un subpaso h. cg: centro de masa desde el origen del modelo. Devuelve la fuerza total (N), para el sonido de rozar.
double choca(Rigido& b, Casco& c, Entorno& w, const dvec3& cg, double h, std::vector<Golpe>& g, double& roce);

// El mundo de verdad (sim/entorno.cpp): relieve, calles, puentes, edificios, cercos, arboles, lo que hay en las veredas y las cajas de las bases.
struct Collider; struct Weather; class Vida;
struct CosaM { double r = .1, largo = 0 /* si es alargada, segmento en y */, alto = 1, cx = 0, cy = 0, aguanta = 0, masa = 20; }; const CosaM& cosaM(int tipo);   // como choca cada cosa de la vereda
inline u64 idCosa(int x, int y, size_t i) { return 1ull << 60 | (u64)x << 46 | (u64)y << 32 | (u64)i; } inline u64 idCerco(int x, int y, size_t i) { return 2ull << 60 | (u64)x << 46 | (u64)y << 32 | (u64)i; }
class EntornoMundo : public Entorno {
public:
    explicit EntornoMundo(int cuerpo_ = 1) : cuerpo(cuerpo_) {} int cuerpo; const std::vector<Collider>* cajas = nullptr; const Weather* clima = nullptr; double t = 0, arriba = 0 /* a que altura del suelo va el vehiculo: muy arriba no hay arboles ni casas que juntar */;   // cajas: lo construido en las bases; t: hora del juego, para las rafagas
    void abre(const dvec3& centro, double radio) override; double alto(double x, double y, double z) const override; double altoC(double x, double y, double z) const override; PisoV piso(double x, double y, double z) const override; double aire(double z) const override; dvec3 viento(const dvec3& p) const override;
    void autos(const Vida& v, double radio); double agua(double x, double y) const;                              // suma los autos que circulan y los estacionados; altura del agua que hay ahi, o -1e9
private:
    static constexpr int N = 512; static constexpr double PASO = .25; double ro_ = 0, R_ = 1, radio_ = 0; u32 ver_ = ~0u; int nivel_ = 0; bool hay_ = false, puente_ = false, agua_ = false, techos_ = false; size_t nb_ = 0; mutable std::vector<float> gr_; struct Losa { double x, y, hx, hy, c, s, z; }; std::vector<Losa> losas_;
    double suelo(double x, double y) const; dvec3 dir(double x, double y) const { return normalize(m.fijo({x, y, 0})); } double zDe(double alt, double x, double y) const { return (R_ + alt) * (1 - (x * x + y * y) / (2 * R_ * R_)) - ro_; } double altDe(double z) const { return z + ro_ - R_; }
};

} // namespace ig
