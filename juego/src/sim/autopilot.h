// Ignis — piloto automatico: ascenso a orbita, maniobras, aterrizaje propulsado, regreso del acelerador, encuentro, acople y manejo de rovers.
// Solo escribe en Vessel::ctl y pide etapas a World; nunca toca la fisica.
#pragma once
#include "sim/world.h"
#include "sim/stats.h"

namespace ig {

enum class AP : u8 { Off, Ascent, Circularize, Node, Land, Return, Hover, Entry, Rendezvous, Dock, Drive };
struct ApParams {
    double alt = 200e3, inc = NAN, lan = NAN, roll = NAN;       // ascenso: altura de la orbita (m), inclinacion sobre el ecuador del cuerpo (rad, NAN = la minima posible desde ahi) y nodo ascendente medido desde el equinoccio (NAN = libre; si no, espera la ventana)
    double gLimit = 4, qLimit = 35e3; bool autoStage = true, circularize = true;
    dvec3 site; bool hasSite = false;                            // aterrizaje y regreso: lugar elegido (direccion unitaria en el marco fijo del cuerpo); sin lugar, baja donde caiga
    u32 target = 0; int port = -1, ownPort = -1;                 // encuentro y acople: vehiculo y boca (pieza) de destino y propia; -1 = la mejor
    double speed = 4;                                            // manejo de rovers: m/s hasta 'site'
    double reserve = 0;                                          // ascenso: fraccion de propelente que la primera etapa guarda para volver
    int engines = 0;                                             // regreso y aterrizaje: cuantos motores usar al tocar el suelo (0 = elige solo)
};
class Autopilot {
public:
    AP mode = AP::Off; ApParams p; std::string msg[2]; bool done = false, failed = false; double eta = NAN;   // msg: que esta haciendo ahora, en espanol y en ingles
    std::vector<Maneuver> nodes;                                 // maniobras por ejecutar (las que planea el jugador en el mapa y las que calcula el piloto)
    void start(AP m, const ApParams& q, World& w, Vessel& v); void stop(Vessel& v);
    void update(World& w, Vessel& v, double dt);                 // una vez por cuadro, antes de World::update
    dvec3 dondeCae(World& w, Vessel& v);                         // direccion fija del cuerpo donde tocaria si no enciende mas los motores (cero si no cae)
    double warpHint(const World& w, const Vessel& v) const;      // cuanto se puede acelerar el tiempo sin perderse la proxima accion
private:
    bool ab_ = false; int ph_ = 0; double t0_ = 0, tm_ = 0, a_ = 0, b_ = 0, best_ = 1e30; dvec3 x_, y_; std::vector<double> mem_;
    dvec3 gol_, ruta_; double golAlt_ = 0, pie_ = 0, k_ = .86, phi_ = 0, tl_ = 0, tl2_ = 0, alza_ = 0, cae_ = 0, vio_ = 0; bool prende_ = false, frena_ = false, pan_ = false; std::shared_ptr<Vessel> mod_; std::vector<dvec3> vto_; double tc_ = -1e9, esc_ = 1, hig_ = -1, vb_ = 0, mf_ = 0; int flota_ = -1; std::vector<double> cdb_; int ciclo_ = 0, npz_ = 0;   // flota_: 1 el motor al minimo puede flotar, 0 una sola frenada hasta el suelo, -1 sin decidir; bajada: lugar (marco fijo) y su altura, distancia del centro de masa a los pies, regulacion prevista, angulo que recorre la frenada, duracion
    int sub_ = 0, corte_ = 0 /* ascenso: etapa que espera el punto mas alto porque es de combustible solido; 0 = ninguna */; double seca_ = 0 /* ultima vez que algo quemaba */, tp_ = -1, ts_ = 0, tg_ = 0, tq_ = 0, az_ = 0, thr_ = 1, tst_ = -1e9, ch_ = 0; dvec3 n_, vp_, rp_; std::vector<dvec3> ref_; std::vector<double> cda_; NextStage nx_; double goalR_ = 0, goalV_ = 0, goalH_ = 0, cab_ = NAN /* cabeceo de los ultimos segundos */; std::vector<int> eng_; bool relight_ = false; int ua_ = 0, ub_ = 0; double pico_ = 0;   // ua_, ub_: uid de las dos bocas elegidas para acoplar; pico_: mayor carga (g) de la reentrada
    void say(const std::string& es, const std::string& en); void fail(Vessel& v, const std::string& es, const std::string& en); void finish(Vessel& v, const std::string& es, const std::string& en);
    bool planAscent(World& w, Vessel& v); void ascent(World& w, Vessel& v, double dt); void costa(World& w, Vessel& v, double thr); bool staging(World& w, Vessel& v, bool fairing); bool execNode(World& w, Vessel& v, double dt); bool ullage(World& w, Vessel& v);
    bool posar(World& w, Vessel& v, double dt); bool frenar(World& w, Vessel& v, double dt); bool planBajada(World& w, Vessel& v); void quieto(World& w, Vessel& v); void paneles(World& w, Vessel& v); void modelo(World& w, Vessel& v); bool caer(World& w, Vessel& v, double dt); bool planAire(World& w, Vessel& v, bool motor);
    std::vector<double> sus_, cola_; std::vector<dvec3> vol_; double hv_ = 0, gir_ = 0; void modeloPanza(World& w, Vessel& v); bool panzazo(World& w, Vessel& v, double dt);   // naves que caen de panza. sus_: sustentacion por unidad de resistencia; cola_: resistencia bajando de cola; vol_: fuerzas y momento por angulo mientras se endereza; hv_: altura que pierde y gir_: metros que se corre hacia la nariz al enderezarse
    int afina_ = 0;   /* correccion fina de la bajada en capsula: 0 sin empezar, 1 en eso, 2 lista */ std::string tid_; int buscaTorre(World& w, Vessel& v); double altGol(World& w, Vessel& v) const; double pieDe(const Vessel& v) const; void gira(World& w, Vessel& v); bool atrapar(World& w, Vessel& v, double dt); void colgada(World& w, Vessel& v);   // tid_: torre de captura elegida (World::towers), vacio si baja en el suelo
    bool mudo_ = false; int suelta_ = 0, visto_ = 0; double tsu_ = -1e9, gF_ = 0, gf_ = 0, gm_ = 1; bool limpiar(World& w, Vessel& v); bool alcanza(World& w, Vessel m);   // mudo_: fail no hace nada (planes de prueba); suelta_: etapas por pedir antes de bajar; visto_: fases en que ya se miro si cuelga algo debajo de las patas; gF_, gf_, gm_: empuje mayor y menor y masa de la etapa que hace el tramo final cuando la de ahora solo frena
    void land(World& w, Vessel& v, double dt); void returnTo(World& w, Vessel& v, double dt); void entry(World& w, Vessel& v, double dt); void hover(World& w, Vessel& v, double dt); bool acercar(World& w, Vessel& v, double dt); void rendezvous(World& w, Vessel& v, double dt); void dockTo(World& w, Vessel& v, double dt); void drive(World& w, Vessel& v, double dt);
};
double alturaLugar(const World& w, BodyId b, const dvec3& dirFija);   // altura de apoyo sobre el radio medio: el suelo, o la plataforma o barcaza (World::boxes) que haya ahi
// Calculos de planificacion que tambien usa el mapa.
Maneuver planCircularize(BodyId b, double t, const dvec3& r, const dvec3& v, bool apo);
Maneuver planChangeAlt(BodyId b, double t, const dvec3& r, const dvec3& v, bool atApo, double newAlt);     // lleva el lado opuesto a esa altura
Maneuver planMatchPlane(BodyId b, double t, const dvec3& r, const dvec3& v, const dvec3& normal);
bool vuelveSola(const Vessel& v);   // un tramo suelto que puede volver con su propio motor: tiene mando, con que apoyarse y propelente, y va camino a caer
bool tocaEtapa(const Vessel& v, const NextStage& n, double desde, bool cofia);   // ya conviene activar la etapa que sigue: lo que suelta esta vacio y no empuja, o no queda nada encendido; desde: segundos desde la etapa anterior
bool planTransfer(BodyId b, double t, const dvec3& r, const dvec3& v, BodyId to, Maneuver& out, double* tArr = nullptr);   // salida hacia la Luna o hacia otro planeta (elige fecha cercana)
bool planRendezvous(BodyId b, double t, const dvec3& r, const dvec3& v, const dvec3& tr, const dvec3& tv, std::vector<Maneuver>& out);
bool planGeo(BodyId b, double t, const dvec3& r, const dvec3& v, std::vector<Maneuver>& out);        // orbita quieta sobre el ecuador (35 786 km en la Tierra): dos maniobras, la primera sube y la segunda redondea y endereza el plano
dvec3 wheelAxis(const Vessel& v, const dvec3& up);   // hacia donde avanza un vehiculo con ruedas, con su inclinacion
struct Porkchop { int n = 0, m = 0; double t0 = 0, dt = 0, tof0 = 0, dtof = 0; std::vector<float> dv; int bi = -1, bj = -1; };   // dv total (m/s) por fecha de salida (n) y duracion (m)
Porkchop porkchop(BodyId from, BodyId to, double t0, double span, int n, int m);

} // namespace ig
