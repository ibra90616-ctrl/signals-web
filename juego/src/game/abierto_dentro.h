// Ignis — mundo abierto por dentro: el estado de la escena. abierto.cpp: manejo, camaras, choques y efectos; abierto_ui.cpp: tablero, mapas y menues.
#pragma once
#include "game/abierto.h"
#include "game/avionview.h"
#include "game/cocheview.h"
#include "game/person.h"
#include "game/polvo.h"
#include "sim/vida.h"
#include "sim/dispersion.h"
#include <unordered_map>

namespace ig {

double solarHour(BodyId b, double lon, double t); double timeForHour(BodyId b, double lon, double t0, double hour);

struct DondeM { std::string calle, ciudad, pais; double t = -1e9; bool lista = false; };                 // donde esta el jugador, para el cartel de arriba
class Lugares { // las ciudades y los aeropuertos del mundo: se cargan una sola vez, en otro hilo
public:
    static Lugares& get(); void pide(); bool lista() const { return ok_; } const std::vector<Lugar>& ciudades() const { return c_; } const std::vector<Lugar>& aero() const { return a_; }
    const Lugar* cerca(double lat, double lon, double* km = nullptr) const;                              // la ciudad a la que pertenece ese punto: pesa mas la mas grande
    std::string pais(const Lugar& l) const; std::string nombre(const Lugar& l) const;                    // nombre: en castellano si lo tiene (Londres, Pekin)
    const std::vector<u32>& porTamano() const { return ord_; } const vec3& dir(u32 i) const { return di_[i]; }
    struct Hallado { const Lugar* l = nullptr; bool aero = false, punto = false; double la = 0, lo = 0; float s = 0; }; std::vector<Hallado> busca(const std::string& q, size_t max) const;   // por el comienzo de cualquier palabra, sin acentos; tambien codigos de aeropuerto y "lat, lon"
private:
    std::vector<Lugar> c_, a_; std::vector<u32> ord_; std::vector<vec3> di_; std::unordered_map<u32, std::string> es_; struct Texto { std::string t; std::vector<u32> i; } tc_, ta_; std::vector<std::string> tp_; std::atomic<bool> ok_{false}, va_{false}; void prepara();
};
int paisDe(const dvec3& dir);                                                                            // lugar en paisesDelMundo(), -1 si no se sabe
double inclinaVista(double al); View vistaGlobo(const dvec3& c, double h, double al, double ru, double inc); // la camara que mira el suelo desde 'al' metros: de lejos derecho hacia abajo, de cerca inclinada
struct MemoriaMundo { static MemoriaMundo& get(); std::vector<SalidaMundo> r; /* los ultimos lugares; el primero es donde se dejo de jugar */ void anota(const SalidaMundo& s); private: MemoriaMundo(); void guarda() const; };
std::vector<CocheD> autosDelJuego(); std::vector<AvionD> avionesDelJuego(); Skin pinturaDe(const std::vector<Json>& colores, int color); bool fichasColor(Rect f, const std::vector<Json>& colores, int& k);   // fichasColor: los circulitos para elegir la pintura


class Abierto final : public Scene {
public:
    explicit Abierto(SalidaMundo s) : st(std::move(s)) {} void enter() override; void leave() override; void update(double dt) override; void frame(FrameDesc& f) override; void ui() override; void back() override; std::string info() override; bool orden(const std::vector<std::string>& w) override;
private:
    enum Modo : int { CARGA, AUTO, PIE, AVION } modo = CARGA; enum Cam : int { C_ATRAS, C_LEJOS, C_CAPOT, C_CABINA, C_N };
    App& A = App::get(); Renderer& R = Renderer::get(); Mundo& M = Mundo::get(); SalidaMundo st; dvec3 dir_; double RT = 6371000;
    // tiempo y clima
    double t_ = 0, hLleva_ = 0 /* horas que faltan pasar rapido */, tr_ = 0 /* segundos de juego */; Weather wx_; int clima_ = 1; double nub_ = .3, llu_ = 0, moj_ = 0; void clima(int k, bool ya); void calidad(); int cal_ = -1; bool noche() const; float claridad() const; /* luz de dia, de 0 a 1 */
    // el mundo de los choques, la calle y lo que hay encima
    EntornoMundo E{EARTH}; Vida vi; std::vector<Golpe> go_; Restos re; Polvo po; double gracia_ = 0; int mTabla_ = -1, mCano_ = -1, mPlast_ = -1;
    // el auto
    std::vector<CocheD> autos_; int cual_ = 0, color_ = 0; Coche co; CocheView cv; bool faroAuto_ = true, quieto_ = false; /* recien puesto en la calle espera con el freno de mano hasta que lo muevan */ double tBoc_ = 0, golpeT_ = 0, tVuelco_ = 0, humoR_[4] = {0, 0, 0, 0}, humoM_ = 0; const char* quien_ = "vecino_a"; void eligeAuto(int k, int color); void ponAuto(const dvec3& d, double rumbo, double z = -1e9 /* altura del tablero; si no, la del suelo */); void alaCalle(); double rumboAuto() const;
    // el avion (abierto_avion.cpp). ave_: el vehiculo de esta salida es el avion
    std::vector<AvionD> aviones_; bool ave_ = false; int avi_ = 0; Avion av; AvionView avv; enum CamA : int { A_ATRAS, A_LEJOS, A_CABINA, A_ALA, A_PASADA, A_NC }; int camA_ = A_ATRAS; bool gasConW_ = false, sinPista_ = false, tocoFlap_ = false; double alto_ = 0 /* de las ruedas al suelo */, tFlap_ = 0, fuego_ = 0, tRoto_ = 0, pitS_ = 0, rolS_ = 0, humoA_ = 0, tToque_ = 0; dvec3 pasada_, ventA_; LightDef luzF_; bool hayLuzF_ = false; double mandoT_ = 0, mandoV_[5] = {0, 0, 0, 0, 0}; std::string aero_; dvec3 aeroD_; Pista pis_; bool hayPis_ = false; std::vector<dvec3> aeros_; size_t aeroI_ = 0;
    void eligeAvion(int k, int color); bool buscaAero(); void arrancaAvion(); void ponAvion(const dvec3& d, double rumbo); void enPista(bool cerca); void mandosAvion(double dt); void teclasAvion(); void pasoAvion(double dt); void efectosAvion(double dt); void camaraAvion(double dt); void tableroAvion(), avisos(); void brujula(); void buscaCabecera(double dt), guiaPista(), aterrizaSolo(double dt); bool empiezaSolo(); dvec3 enPistaL() const; /* cuanto falta para el umbral, cuanto va corrido a la derecha, altura sobre la pista */ bool apro_ = false; double apI_ = 0, apC_ = 0; struct { bool hay = false; dvec3 a, aero; double fx = 1, fy = 0, L = 0, z = 0, km = -1; std::string ref, nombre; } gui_; double tGui_ = 0; double altura() const; double velReloj() const { return av.enSuelo && av.ias < 14 ? minv(av.ias, length(av.v)) : av.ias; } /* parado en la pista el viento no cuenta */ dvec3 puertaV(int lado) const { return ave_ ? avv.puerta(av, lado) : cv.puerta(co, lado); } const dvec3& vehiculo() const { return ave_ ? av.p : co.p; }
    // quien camina
    struct { dvec3 p, v; double yaw = 0, cara = 0, pit = -.08, fase = 0, vz = 0, dist = 3.2, paso = 0, mez = 0; bool piso = true, primera = false; PersonPose pose; } pie; double tSube_ = 0, tBaja_ = 0; void pasoPie(double dt); bool cercaPuerta() const; void sube(); void baja();
    // camaras
    View vw_; int cam = C_ATRAS; double yawS_ = 0, orb_ = 0, alza_ = 0, tMira_ = 9, largoS_ = 5.4, sube_ = 0 /* cuanto se levanta la camara para pasar por arriba de lo que tiene atras */, zoomC_ = 1, sac_ = 0, fovS_ = 60, cabX_ = 0, cabY_ = 0; dvec3 tS_, vB_; bool camYa_ = false; void camara(double dt); double libre(const dvec3& de, const dvec3& hacia, double l) const;
    // sonido (abierto_sonido.cpp)
    struct TraS { float rpm = 0, ac = 0; int m = 0; double visto = -9; }; std::unordered_map<u32, TraS> tra_; /* caja y vueltas de cada auto del transito */ int marA_ = 1; bool manoA_ = false, giroA_ = false; struct Orilla { dvec3 p; float k = 0; } mar_[2]; double marT_ = 0; double tGolR_[4] = {0, 0, 0, 0}, paredT_ = 0, flapA_ = 0; float pared_[2] = {0, 0}, genteS_ = 0; struct { dvec3 p; double t = 9, d = 0, sig = 4; int n = 0, golpes = 1; bool sono = true, fijo = false; std::vector<vec4> c; /* los tramos, de a dos puntos desde p; w: grosor */ } rayo_; void cae(double dist, double rumbo); void dibujaRayo(FrameDesc& f); int radio_ = 0; void radio(); void suenaAuto(double dt); void suenaAvion(double dt); void suenaCalle(double dt), suenaMar(double dt); void tormenta(double dt); float fogonazo() const;
    // llegar
    double zoom_ = 0, tCarga_ = 0, negro_ = 1, pr_ = 0; bool listo_ = false, sinRed_ = false; void carga(double dt); void arranca();
    struct Apoyo { dvec3 d; double h = -1e9; } apo_[3]; /* el suelo bajo el auto, el avion y la persona en el cuadro anterior */ void acomoda(); bool sinCalles_ = false /* se empezo sin internet */; double tRed_ = 0, tBaja2_ = 0; int red_ = 0 /* 1 bajando, 2 sin internet */; float redP_ = 0; void miraRed(double dt);
    // pausa, mapa y avisos
    bool pausa_ = false, mapa_ = false, ops_ = false, guia_ = false, clim_ = false; double mapaE_ = 3 /* metros por punto */; dvec2 mapaC_; bool mapaSigue_ = true, mapaT_ = false; DondeM donde_; double ayuda_ = 0; int gps_ = 0; dvec3 meta_; void tablero(); void miniMapa(Rect r, double metros, double giro, const dvec3& cen, bool grande); void mapaGrande(); void menuPausa(); void hudPie(); void cargando();
    void mandos(double dt); void teclas(); void choques(double dt); void rompe(const Golpe& g); void efectos(double dt); void suena(double dt); void irA(const dvec3& dir, bool cerca); void anota();
    bool kp(Act a) const { const int k = A.set.keys[(int)a]; return k > 0 && k < 512 && A.in.pressed[k] && !Ui::get().typing(); } bool kd(Act a) const { const int k = A.set.keys[(int)a]; return k > 0 && k < 512 && A.in.down[k] && !Ui::get().typing(); } bool pp(int b) const { return A.in.hasPad && A.in.ppressed[b]; } bool pd(int b) const { return A.in.hasPad && A.in.pdown[b]; }
    dvec3 foco() const { return modo == PIE ? pie.p : modo == AUTO ? co.p : modo == AVION ? av.p : dir_ * RT; } double piso(const dvec3& p) const;
};

} // namespace ig
