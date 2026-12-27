// Ignis — lo que se mueve en las calles del mundo real: autos que circulan y respetan semaforos, autos estacionados, y gente que camina, cruza, charla y compra.
// Todo pasa alrededor de la camara. Las calles, los carriles y los semaforos son los de sim/mundo: aca no hay caminos hechos a mano. No depende del dibujo: se prueba sin pantalla.
#pragma once
#include "sim/mundo.h"

namespace ig {

enum AutoT : u8 { A_SEDAN, A_HATCH, A_SUV, A_PICKUP, A_VAN, A_TAXI, A_COLECTIVO, A_CAMION, A_MOTO, A_BICI, A_PATRULLA, A_AMBULANCIA, A_COUNT };
struct AutoD { const char* id; float largo, ancho, alto, eje /* entre ejes */, adel /* del eje de adelante a la trompa */, radio, masa, acel; }; const AutoD& autoD(int tipo);
enum AutoL : u8 { AL_FRENO = 1, AL_IZQ = 2, AL_DER = 4, AL_FAROS = 8, AL_BALIZA = 16, AL_BOCINA = 32 };
struct AutoV { dvec3 pos; vec3 ade, arr; float v = 0, giro = 0 /* vuelta de las ruedas (rad) */, dir = 0 /* de las de adelante */, acel = 0 /* m/s2 */; u32 id = 0, sem = 0, color = 0; u8 tipo = 0, luces = 0; };   // un auto para dibujar. pos: en el suelo, en el medio de los ejes; ade, arr: hacia adelante y hacia arriba

struct ChocadoV { AutoV a; u64 id = 0; dvec3 v; double wz = 0, vz = 0; float fuerte = 0, t = 0, quieto = 0; u8 nb = 0; bool estaba = false, enAire = false; vec4 ab[12]; };   // un auto golpeado. ab: de a dos, como Renderer::abolla (en los ejes del auto: x derecha, y adelante, z arriba); estaba: era uno estacionado; t: desde el ultimo golpe

enum PoseG : u8 { PO_CAMINA, PO_CORRE, PO_QUIETO, PO_TELEFONO, PO_CHARLA, PO_ESCUCHA, PO_SENTADO, PO_COMPRA, PO_FOTO, PO_SALUDA, PO_COUNT };
struct PersonaV { vec3 p; float yaw = 0, esc = 1, fase = 0, fase2 = 0, mezcla = 0, v = 0; u32 sem = 0; u8 mod = 0, pose = 0, pose2 = 0; };          // p: desde Vida::centro(), en los ejes de la Tierra; yaw: desde el este hacia el norte; fase: vueltas de la animacion; mezcla: cuanto queda de pose2
enum GenteM : u8 { G_M_REMERA, G_M_OFICINA, G_M_VESTIDO, G_M_ABRIGO, G_M_DEPORTE, G_M_MAYOR, G_M_MOCHILA, G_H_REMERA, G_H_TRAJE, G_H_CAMISA, G_H_CAMPERA, G_H_BUZO, G_H_MAYOR, G_H_TURISTA, G_H_OBRERO, G_H_REPARTO, G_N_NENA, G_N_NENE, G_COUNT }; const char* genteId(int m);

class Entorno; struct Golpe;
class Vida : NoCopy {
public:
    Vida(); ~Vida();
    struct Cfg { bool on = true; int autos = 260, gente = 2600; float rAutos = 620, rGente = 300, rEstac = 330, oscuro = 0; /* lluvia o cielo de tormenta (0 a 1): cada conductor prende los faros cuando le parece */ } cfg;                    // topes y radios (m)
    struct Jugador { dvec3 pos, vel, ade; float largo = 4.5f, ancho = 1.8f; bool enAuto = true, hayAuto = false; dvec3 autoPos, autoAde; };   // el auto de quien juega, o el caminando (y donde dejo el auto: largo y ancho son los del auto)
    // Cada cuadro. mira: hacia donde ve la camara; hora: solar del lugar (0 a 24); frio: 0 remera, 1 abrigo
    void paso(double dt, const dvec3& cam, const dvec3& mira, double hora, float frio = 0, const Jugador* j = nullptr);
    void despeja(const dvec3& p, double r); /* ahi no queda ningun auto estacionado: hace falta el lugar */
    void vacia();                                                                                                        // saca todo (al irse a otro lugar)
    const std::vector<AutoV>& autos() const; const std::vector<AutoV>& estacionados() const; const std::vector<PersonaV>& gente() const; const dvec3& centro() const;
    // Los autos golpeados: salen del trafico (o de donde estaban estacionados) y siguen el envion. id: el de BultoV; v, wz: con que velocidad quedan; en, n: donde y hacia donde los empujaron; fuerte: m/s del golpe
    void golpea(u64 id, const dvec3& v, double wz, const dvec3& en, const dvec3& n, double fuerte); void pasoChocados(double dt, Entorno& E, std::vector<Golpe>& g); const std::vector<ChocadoV>& chocados() const;
    int luz(const Tesela& t, u32 dat) const;                                                                             // de un semaforo (Cosa::dat): 0 rojo, 1 amarillo, 2 verde
    double reloj() const; float radioGente() const; float radioAutos() const; std::string estado() const; static float dura(int pose); static double horaSolar(const dvec3& dir, const dvec3& sol);
    // Para las pruebas
    void prueba(std::vector<std::shared_ptr<const Tesela>> t);                                                           // andar por estas teselas y no por las del mundo
    struct Medida { int autos = 0, parados = 0, gente = 0, cruzando = 0, esperan = 0, trabados = 0, enRojo = 0, pisados = 0; double v = 0; float roce = 1e9f /* lo mas cerca que quedaron dos autos: negativo si se pisan */; int pisan = 0; std::string peor; }; Medida mide() const;
    struct Impl; private: std::unique_ptr<Impl> i_;
};

} // namespace ig
