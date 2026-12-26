// Ignis — catalogo de piezas: datos, materiales, propelentes y propiedades fisicas segun el tamano elegido.
#pragma once
#include "core/core.h"

namespace ig {

// ---------- Materiales estructurales ----------
struct MatInfo { const char* id; double rho, sy, E, cp, eps; };   // densidad, fluencia Pa, modulo Pa, calor especifico J/kgK, emisividad
const MatInfo& matInfo(const std::string& id);

// ---------- Propelentes ----------
enum Prop : int { P_NONE = -1, P_RP1LOX = 0, P_CH4LOX, P_LH2LOX, P_ETOHLOX, P_MMHNTO, P_H2O2, P_N2H4, P_N2, P_XE, P_LH2, PROP_COUNT };
struct PropInfo {
    const char* id; const char* name[2]; double of, rhoOx, rhoF; double boil;   // mezcla O/F (0 = un solo liquido), densidades kg/m3, evaporacion por dia sin aislar
    double tnt, cost, cstar, gamma, molar; bool cryo; vec3 c1, c2; float glow, smoke; // equivalente TNT, $/kg, c* m/s, gamma, masa molar g/mol, colores de llama (nucleo, borde), brillo, humo
    double bulk() const { return of > 0 ? (1 + of) / (of / rhoOx + 1 / rhoF) : rhoF; }
};
const PropInfo& propInfo(int p); int propId(const std::string& s); struct PartDef; std::vector<int> tankProps(const PartDef& d);   // tankProps: lo que se puede cargar en ese tanque

// ---------- Tipos ----------
enum class PT : u8 { Bottle, WaterCoupler, WaterNozzle, Fin, Nose, Ballast, Chute, Timer, Cargo, Camera, Sensor, Tube, Adapter, Struct, SolidS, Guide, Bay, Hybrid, AirBrake, Decoupler, Spike, Fairing, Tank, Pressurant,
    Engine, SolidL, Interstage, Skirt, EnginePlate, Strut, Feed, Wheel, Rcs, GridFin, Flap, JetVane, Command, Antenna, Fts, Light, Battery, Panel, Generator, Radiator, Leg, Airbag, Shield, CatchPin, RoverWheel, Capsule, Habitat, Airlock,
    LifeSupport, Dock, Escape, Ladder, Seat, Satellite, Dispenser, Rover, Module, Isru, Drill, Science, Flag, Launcher, Clamp, COUNT };
enum class Shape : u8 { Cyl, Cone, Ogive, Ellipse, Haack, Sphere, Blunt, Box };
enum class Cycle : u8 { Pressure, Mono, Electric, GasGen, Staged, FullFlow, Expander, Ion, Nuclear };

struct EngineSpec {
    int prop = P_NONE; double F = 0, isp = 0, ispSl = 0, pc = 0, eps = 1, de = 0; Cycle cycle = Cycle::GasGen; double thrMin = 1, gimbal = 0, spool = 1; int ignitions = 1, nc = 1; bool vac = false, spike = false; double vernier = 0, kw = 0, mass = 0;
    double exitArea() const { return PI / 4 * de * de * nc; }
    double areaEff() const { return ispSl > 0 && isp > 0 ? F * (1 - ispSl / isp) / 101325.0 : exitArea(); }  // area efectiva para la perdida por presion ambiente
    double mdot() const { return isp > 0 ? F / (isp * 9.80665) : 0; }
    double pe() const;                                                       // presion de salida (Pa) a pleno empuje
};
struct SolidSpec { double prop = 0, It = 0, Fmax = 0, tb = 1, delay = -1; int curve = 0; double isp = 0, ispSl = 0, gimbal = 0, eject = 0, de = 0, cant = 0; bool vac = false; vec3 color{1, .6f, .25f}; std::array<float, 33> f{}, c{}; }; // curve: 0 polvora negra, 1 compuesto chico, 2 neutro, 3 regresivo, 4 silla, 5 modelo compuesto

struct PartDef {
    int idx = 0; std::string id, name[2]; int cat = 0; PT type = PT::Struct; std::string typeId; int level = 0; double d[3]{}, l[3]{}; double m = 0, me = 2.6, cost = 0, Tmax = 800, imp = 12; int rad = 0; Json x; std::string mat; Shape shape = Shape::Cyl; EngineSpec eng; SolidSpec sol; double d2 = 0; // d2: diametro superior por defecto (conos)
    struct Noz { dvec3 p, d; double s; }; std::vector<Noz> noz; std::vector<dvec3> mouths, wheels; dvec3 legP, legF, canopy; double wheelR = 0; const PartDef* malla = nullptr /* pieza de la que usa el modelo; null = el suyo */; bool hasCanopy = false; // puntos sacados del modelo (enganches.json), en metros del tamano por defecto
    double xn(const char* k, double z = 0) const { return x[k].num(z); } bool stack() const { return rad != 1; } bool surf() const { return rad != 0; } bool cone() const { return d2 > 0; }
};
class Catalog : NoCopy {
public:
    static Catalog& get(); bool load(); const PartDef* find(const std::string& id) const; std::vector<PartDef> parts; std::vector<std::pair<std::string, std::array<std::string, 2>>> cats;
private:
    std::unordered_map<std::string, int> by_;
};

// ---------- Opciones que el jugador ajusta por pieza ----------
struct PartCfg {
    int prop = P_NONE; double fill = 1, press = 0, wall = 1;                 // tanques: propelente, llenado, presion (bar, 0 = automatica), refuerzo de pared
    double thr = 1; bool gimbal = true; double water = 0.33, bar = 6;        // motores: limite de empuje; cohete de agua: fraccion de agua y presion manometrica
    double deployAlt = 0, delay = -1, force = 1, mass = 0; bool crossfeed = false, inv = false, paint = false; // paint: la espuma de los tanques frios va pintada; paracaidas: altura (0 = apogeo), retardo s, fuerza de separacion, lastre kg
    double pc = 0, eps = 0; int cycle = -1, nc = 0;                          // disenador de motores
    int crew = -1; double angle = 0;                                         // tripulantes a bordo (-1 = lleno), angulo de montaje de aletas (rad)
};

// Compartimento de liquido dentro de una pieza (coordenadas de la pieza).
struct Cell { double z0 = 0, z1 = 0, area = 0, cap = 0; };                   // cap: masa maxima kg
// Propiedades fisicas de una pieza de tamano concreto.
struct PartPhys {
    double dry = 0, prop = 0, cost = 0; dvec3 com; dvec3 I;                  // masa seca y de propelente a pleno, centro de masa e inercia (diagonal respecto del com)
    double rb = 0, rt = 0, L = 0;                                            // radio abajo y arriba, largo
    double wall = 0, press = 0; const MatInfo* mat = nullptr; double knock = 1; // pared equivalente (m), presion interna (Pa), factor de rigidizado
    double vol = 0; int propId = P_NONE; Cell ox, fu;                        // volumen util m3
    double wet = 0, front = 0, side = 0;                                     // areas: mojada, frontal expuesta por si misma, lateral
    double cap = 0;                                                          // capacidad calorifica J/K de la piel
    bool lateral = false; double depth = 0;                                  // piezas al costado: cuanto sobresalen (x)
    double nAllow = 0, mAllow = 0, tAllow = 0;                               // carga axial de compresion, momento y traccion admisibles
};
double ojiva(double R, double L, double u);                  // radio de una punta ojival a la altura relativa u
bool bodega(const PartDef& d);                               // contenedor o punta con puerta: lo de adentro espera a que se abra
bool losetas(const PartDef& d);                              // losetas termicas: forran la piel de la pieza que las lleva
PartPhys partPhys(const PartDef& d, double D, double L, double D2, const PartCfg& c);
double partMassScaled(const PartDef& d, double D, double L);
double radiusAt(const PartDef& d, const PartPhys& p, double z);             // radio exterior a la altura z de la pieza
SolidSpec solidSpec(const PartDef& d, double D, double L, const PartCfg* c = nullptr);   // solidos grandes: dependen del tamano; con ajustes, thr quema mas rapido o mas lento el mismo grano y fill es cuanto grano lleva
EngineSpec engineSpec(const PartDef& d, double D, const PartCfg& c);         // incluye el motor propio
EngineSpec designEngine(int prop, Cycle cy, double pcBar, double eps, double deTotal, int nc, double gimbal);
std::vector<dvec2> engineSlots(int n, double R, double dEng);               // disposicion de n motores en una placa de radio R
// Curva de empuje de un solido: empuje en vacio (N) y fraccion quemada segun el tiempo.
double solidThrust(const SolidSpec& s, double t); double solidBurned(const SolidSpec& s, double t);

} // namespace ig
