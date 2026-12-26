// Ignis — diseno de un cohete: arbol de piezas parametricas, enganches, etapas, pintura y guardado. No sabe nada de fisica en vuelo.
#pragma once
#include "sim/parts.h"

namespace ig {

struct Paint { std::string design; u32 c[3] = {0xe4e4e0, 0x18181c, 0xb01810}; float wear = .45f, soot = 0; };

// Como se une una pieza a su padre.
enum class AK : u8 { Root, Stack, Surface, Inside, Side };
struct Attach {
    AK kind = AK::Root; int pn = 1, cn = 0;                 // Stack: nudo del padre y nudo propio. Inside/Side: nudo del padre
    double z = 0, az = 0, twist = 0, frac = .5;             // Surface: altura sobre el padre (m) y azimut; frac: altura propia que toca (Side/Surface de piezas de pila)
    dvec3 off; dquat turn;                                  // ajustes a mano (herramientas desplazar y girar), en ejes del padre
};

// Nudos: 0 = abajo, 1 = arriba; los demas segun la pieza (motores de una placa, caras, salida lateral, porta motor).
enum class NK : u8 { Bottom, Top, Slot, Inside, Face };
struct Node { dvec3 pos; dquat rot; double d = 0; NK kind = NK::Top; bool on = true; };

struct CraftPart {
    int uid = 0; const PartDef* def = nullptr; int parent = -1; Attach at; double D = 0, L = 0, D2 = 0; PartCfg cfg; Paint paint;
    int stage = 0, sym = 0; u16 groups = 0; bool mirror = false;   // stage: 0 = no se activa por etapa, 1 = primera; sym: grupo de simetria (0 = ninguno)
    int target = -1; dvec3 tpos;                                 // puntales y lineas: uid del otro extremo y punto en sus ejes
    dvec3 pos; dquat rot; PartPhys ph;                           // calculado por layout()
    dvec3 axis() const { return rot * dvec3(0, 0, 1); } dvec3 center() const { return pos + rot * (ph.lateral ? dvec3(ph.depth * .5, 0, 0) : dvec3(0, 0, L / 2)); }
};

bool isShell(const PartDef& d);                                  // cascaras huecas: comparten nudo con lo que llevan adentro
bool separates(const PartDef& d);                                // corta la union al activarse
bool sideAxial(const PartDef& d);                                // pieza rad 2 que al costado se monta paralela al eje
std::vector<Node> partNodes(const CraftPart& p);

struct FlightPlan { double alt = 0, inc = -1, reserve = 0; };   // para que orbita se penso la nave (alt 0: ninguna; inc < 0: la mas facil) y que parte del propelente guarda la primera etapa para volver
struct Craft {
    std::string name = "Sin nombre", note, author; FlightPlan plan; std::vector<CraftPart> parts; int nextUid = 1, nextSym = 1;
    int add(const std::string& id, int parent, const Attach& at, double D = 0, double L = 0, double D2 = 0);   // devuelve el indice; -1 si no existe la pieza
    int stack(const std::string& id, int parent, bool below, double D = 0, double L = 0, double D2 = 0);       // atajo: apila arriba o abajo de otra
    std::vector<int> ring(const std::string& id, int parent, int n, double z, double az0, double D = 0, double L = 0); // atajo: n copias alrededor
    int index(int uid) const; std::vector<int> kids(int i) const; std::vector<int> subtree(int i) const;
    void remove(int i);                                          // quita la pieza y todo lo que cuelga de ella
    void layout();                                               // posiciones y propiedades de todas las piezas
    void autoStage(); int stages() const;
    void bounds(dvec3& lo, dvec3& hi) const;
    Json save() const; bool load(const Json& j, std::string* err = nullptr);
    int level() const { int l = 0; for (auto& p : parts) l = maxv(l, p.def->level); return l; }
};

} // namespace ig
