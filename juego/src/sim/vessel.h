// Ignis — vehiculo en vuelo: cuerpo rigido hecho de un arbol de piezas. Cada pieza recibe sus propias fuerzas y con eso se
// calculan las cargas internas de cada union; si pasan la resistencia, la union se corta y nace otro vehiculo.
// Ejes del vehiculo = ejes del diseno (Z hacia la nariz). r es la posicion del centro de masa en el marco inercial del cuerpo.
#pragma once
#include "sim/craft.h"
#include "sim/aero.h"
#include "sim/orbit.h"
#include "sim/dispersion.h"

namespace ig {

enum class Ev : u8 { Ignite, Cutoff, Flameout, StartFail, EngineDamage, Separate, Chute, ChuteTorn, Break, Crush, Explode, Burst, Melt, Touch, Splash, Stage, Liftoff, Deploy, Eject, Info, Dock, Undock };
struct SimEvent { Ev type; u32 vessel = 0; int uid = 0; BodyId body = EARTH; dvec3 pos, vel; double size = 0; double t = 0; std::string text; };   // pos y vel en el marco fijo del cuerpo

// Caja solida fija al cuerpo (mesas, torres, edificios).
struct Collider { dvec3 c; dmat3 B; dvec3 h; double mu = .7; };
struct Weather { double wind = .15, dir = .6; };             // 0 calmo .. 1 tormenta; rumbo hacia donde sopla

enum class ES : u8 { Off, Start, Run, Stop, Dead };
enum class Falta : u8 { Nada, Motor, Etapa, Encendidos, Propelente, Bateria, Roto };   // por que no hay ningun motor para encender
struct Geo {                                                 // geometria aerodinamica ya resuelta
    u8 kind = 0;                                             // 0 nada, 1 cuerpo de revolucion, 2 aleta, 3 rejilla, 4 flap, 5 bulto, 6 losetas pegadas a la piel (no agregan frente: cda es hacia donde miran, th la mitad del arco que tapan y rn el radio del casco)
    double A = 0, fine = 1, dA = 0, th = 0, Et = 0, Eb = 0, zp = 0, Ap = 0, Sw = 0, AR = 1, cs = 1, S = 0, Kb = 1, tc = .02, le = 0, slot = 0; dvec3 cp; bool nose = false, blunt = false, nobase = false; double rn = 1, rough = 1e-5; dvec3 cda;   // cda: bultos, area de arrastre por eje
};
struct Contact { int part = 0; dvec3 lp; u8 kind = 0; bool on = false; dvec3 anchor; double press = 0, spin = 0; };   // kind: 0 punto, 1 pata, 2 rueda, 3 airbag, 4 zapata de un pasador de captura
struct Thruster { int part = 0; dvec3 p, d; double F = 0, isp = 1; int prop = P_NONE; double on = 0; int noz = 0; dvec3 a, b; double n2 = 0; };        // d: sentido de la fuerza, ejes del vehiculo; a, b, n2: uso interno del reparto

// Datos del catalogo que se usan en cada paso, ya convertidos y escalados al tamano de la pieza.
struct PartK { double movil = 0, torque = 0, hmax = 0, kw = 0, vmax = 0; double w = 0, wide = 0, efi = 0, kgkwh = 0, F1 = 0; bool abre = false, cabecera = false; };   // kw, vmax: ruedas de suelo, potencia por rueda y velocidad maxima; w: consumo o generacion (kW) ya escalado; wide, efi, abre: paneles, superficie desplegada, rendimiento y si se despliega; kgkwh: celdas, propelente por kWh; cabecera: tanque chico que alimenta los motores aunque la nave venga acostada

struct VPart {
    const PartDef* def = nullptr; PartPhys ph; PartCfg cfg; Paint paint; int uid = 0, parent = -1, stage = 0, sym = 0; u16 groups = 0; Attach at; dvec3 pos; dquat rot; double D = 0, L = 0, D2 = 0; Geo g; int target = -1; dvec3 tpos;
    double m = 0, dry = 0, ox = 0, fu = 0; dvec3 com, Io; int group = -1;                    // com en ejes del vehiculo; Io: inercia propia de la pieza, en sus ejes
    double T = 288, abl = 0, abl0 = 0, hurt = 0, load = 0, soot = 0, burn = 0; bool shield = false, active = false, dead = false, half = false, popped = false; int halfId = 0; int slow = 0; bool wet = false, palo = false;   // popped: punta suelta que cuelga del cordon
    EngineSpec e; SolidSpec s; ES es = ES::Off; double thr = 0, ign = 0, tb = -1, thrust = 0, mdot = 0, tOn = 0; dvec2 gim; bool sep = false;
    double dep = 0, want = 0, hold = 0, boca = 0; dvec3 cdir; bool armed = false, torn = false;     // boca: del paracaidas hasta la punta abierta del tubo que lo guarda; despliegue: patas, paneles, paracaidas...
    double defl = 0; dvec3 hw; dvec2 tgt; PartK k;                                         // aletas moviles; momento de ruedas de reaccion; mando pedido (-1..1)
    dvec3 F, M;                                                                           // fuerza y momento externos de este paso (respecto del com propio), ejes del vehiculo
    bool flip = false, onSide = false, off = false, stby = false, mirror = false, suave = false;                         // suave: arranque en ralenti con el propelente flotando; flip: tras un acople el arbol se recorre al reves y 'at' dice como se engancha el PADRE en esta pieza; onSide: cuelga del costado de otra; off: apagada a mano; stby: motor en espera mientras la nave esta acoplada a otra que manda; mirror: copia reflejada, el flap se pliega para el otro lado
    int ownNode() const { return flip ? at.pn : at.cn; } int parNode() const { return flip ? at.cn : at.pn; }   // nudo propio y nudo del padre de la union, sin importar el sentido
    double Ja = 0, Jm = 0, Jt = 0, JaU = 0, JaL = 0; int Ju = -1; dvec3 Jp, Jn; bool jside = false;                      // union con el padre: resistencia, lugar y normal hacia afuera del padre; Ju, JaU, JaL: pieza de arriba y compresion que aguanta cada lado
    bool is(PT t) const { return def->type == t; } bool corta() const { return is(PT::Decoupler) || (stage > 0 && is(PT::Struct) && def->id == "acople_modelo"); } double propMass() const { return ox + fu; }
    dvec3 at3(const dvec3& l) const { return pos + rot * l; } void specs();
    double zEmpuje() const { return is(PT::SolidL) ? minv(.9 * D, .12 * L) : L * .8; }   // donde gira la tobera: arriba del motor liquido, en el fondo del acelerador solido
};

// Boca de acople: lugar, direccion hacia afuera y referencia de giro en ejes del vehiculo. busy: tiene algo enganchado (other: que pieza).
struct Port { int part = -1; dvec3 p, d, up; double D = 0; bool busy = false; int node = 1, other = -1; };
struct Liga { int a = 0, b = 0; std::string na, nb; u32 ia = 0, ib = 0; double ta = -1, tb = -1; dquat ra, rb; };   // acople hecho: uid de las dos bocas, y nombre, identidad, hora de despegue y giro de la boca en los ejes de cada nave antes de unirse

enum class Sas : u8 { Off, Hold, Prograde, Retrograde, Normal, AntiNormal, RadialOut, RadialIn, Target, AntiTarget, Node, Direction };
struct Controls { dvec3 rot, trans; double thr = 0; bool rcs = false, gear = false, brakes = false, lights = false, panels = false; Sas sas = Sas::Off; dvec3 dir; dquat att; double rollTo = NAN; dvec3 side; bool abort = false; double maxRate = 0; double drive = 0, steer = 0, agil = 1, giro = 0; bool viento = false; };   // viento: una capsula que cae con el centro de masa corrido se acomoda sola contra el aire; los chorros solo la giran alrededor del camino hasta att y frenan el bamboleo; giro: rad/s que tiene que girar sobre su eje mientras apunta a dir (asi queda derecha una etapa sin gobierno); side: hacia donde tiene que mirar el eje X de la nave mientras apunta a 'dir' (cero: da igual); drive, steer: rovers, -1..1; agil: que tan nerviosa responde la orientacion automatica (1 tranquila, 2 para posarse y acoplar)

struct WaterSys { bool on = false; double V = 0, mw = 0, mair = 0, P = 0, T = 293, A = 0, cd = .97, tube = 0; int nozzle = -1; std::vector<int> bottles; };
struct FlowGroup { std::vector<int> tanks, feeders; };
struct Effector { int part = 0; u8 kind = 0; dvec3 b; double u = 0, lo = -1, hi = 1; };   // kind: 0 y 1 cardan (x, y), 2 aleta, 3 verniers de giro, 4..6 rueda de reaccion, 7 paletas en el chorro, 8 rejilla

struct CatchTower;
struct Env {                                                 // lo que el mundo le presta al paso; t y rot corresponden al final del paso
    double t = 0; dquat rot; dvec3 om; Weather wx; const std::vector<Collider>* boxes = nullptr; const std::vector<Obstacle>* rocks = nullptr; const CatchTower* tower = nullptr; std::vector<SimEvent>* ev = nullptr; bool failures = true, cuida = true, limita = true; double resist = 2; dvec3 sun; double solar = 0;   // limita: los encendidos de cada motor estan contados; cuida: el mando a mano afloja antes de romper algo; resist: cuantas veces mas que la cota de calculo aguantan las uniones (0: no se rompen); sun: direccion inercial (cero a la sombra), solar: W/m2
};
struct Flight {                                              // instrumentos
    double alt = 0, agl = 0, speed = 0, vs = 0, hs = 0, ospeed = 0, mach = 0, q = 0, aoa = 0, gload = 0, gmax = 0, qmax = 0, vmax = 0, altmax = 0, tmax = 0, twr = 0, thrust = 0, rho = 0, press = 0, heat = 0; bool ground = false, water = false; double lat = 0, lon = 0, pitch = 0, heading = 0, roll = 0; dvec3 up; double met = 0;
};

class Vessel {
public:
    u32 id = 0; std::string name; FlightPlan plan; BodyId body = EARTH; dvec3 r, v; dquat q; dvec3 w;       // w en ejes del vehiculo
    std::vector<VPart> parts; Controls ctl; Flight fl; int stage = 0, stages = 0; bool debris = false; u32 been = 0; /* astros que piso, un bit por BodyId: al acoplarse las naves comparten el recuerdo */
    double mass = 0; dvec3 com; dmat3 I, Iinv; double radius = 1, len = 1, t0 = -1;          // t0: hora del despegue
    bool coast = false, held = false, release = false, rail = false, rest = false, onRails = false; dvec3 pinP, railD; dquat pinQ; double railL = 0, railS = 0, railV = 0; // sujeto a la plataforma (pinP, pinQ: origen y ejes en el marco fijo) o a una guia de largo railL
    WaterSys ws; std::vector<FlowGroup> groups; std::vector<Thruster> rcs; std::vector<Contact> touch; double charge = 0, chargeMax = 0;
    dvec3 authority;                                                                       // par maximo disponible por eje (N m)
    std::vector<int> cuts, booms, crushed; std::vector<std::string> why;                                                 // uniones que se cortan y piezas que estallan o se aplastan tras el paso

    static Vessel fromCraft(const Craft& c);
    void rebuild();                                          // tras cambiar el arbol: grupos de combustible, geometria, contactos
    std::vector<Port> bocas; std::vector<Liga> ligas; bool capt = false;                   // capt: otra nave la tiene agarrada por la boca y no maniobra hasta que cierre el enganche
    void reframe(const dquat& X);                            // cambia los ejes del vehiculo (X lleva los viejos a los nuevos) sin mover nada
    void compactStages();                                    // renumera las etapas sin huecos, conservando el orden y cuales ya se usaron
    void massProps(bool keepOrigin = true);
    double stepSize() const;                                 // paso de integracion que necesita ahora
    void step(Env& e, double h);
    int dentro(int k) const;                                 // bodega (contenedor o punta con puerta) en la que esta metida una pieza; -1 si en ninguna
    std::vector<int> sepJoints(int k) const;                 // uniones que corta un separador (indices de la pieza del lado de afuera)
    void airForces(const AirState& A, const dvec3& u, dvec3& F, dvec3& M);   // aire solo, para calculos de diseno: fuerza y momento respecto del centro de masa
    Vessel split(int part);                                  // separa el subarbol en otro vehiculo
    void activate(int stage, Env& e); void fire(VPart& p, Env& e);
    void instruments(const Env& e);
    dvec3 panza() const;                                     // hacia donde mira la panza (ejes de la nave), segun para donde se pliegan los flaps; cero si no tiene o no se ponen de acuerdo
    dvec3 flapPar(const AirState& A) const;                  // cuanto giro pueden dar los flaps con el aire de ahora, por eje (N m)
    dvec3 flapDan(const AirState& A, double dep = -1) const; // el que dan como estan (dep < 0) o todos con el mismo pliegue
    dvec3 flaps(const AirState& A, const dvec3& T, const dvec3& par, bool manda, bool puede, double h);   // los mueve hacia lo que hace falta para dar T (manda) o hacia donde los dejaron; devuelve el momento que dan ahora
    dvec3 quieta(const AirState& A, const dvec3& u);              // copias para calcular: pone los flaps en equilibrio con ese aire y devuelve la fuerza
    void flapPide(const AirState& A, const dvec3& T, const dvec3& par, double* f) const;   // pliegue de cada flap (en orden de pieza) para que juntos den T, lo mas cerca posible del de reposo
    static constexpr double REPOSO = .3;                     // pliegue de reposo de los flaps cuando sostienen la caida: deja lugar para abrir y para cerrar
    double cabecera(int part, int prop) const;               // propelente en tanques de cabecera, que alimentan los motores sin asentar
    double drawProp(int part, int prop, double dm);           // saca propelente de los tanques conectados; devuelve la fraccion lograda
    double propLeft(int part, int prop) const; double propCap(int part, int prop) const;
    double ventea(double kg, int k = -1); double ventT = -1e9; int ventP = -1;            // abre las valvulas de purga y tira propelente afuera (del tanque k, o del que mas tenga); ventT, ventP: hasta cuando se ve salir y de que pieza
    bool flota(int k) const;                                 // el propelente anda suelto en los tanques de ese motor: si arranca asi, traga gas
    double empujaChorros() const;                            // lo que pueden empujar hacia adelante los chorros de control (N)
    bool pide() const;                                       // hay un motor listo esperando para encender: el tiempo tiene que correr normal
    int rearma(double pa, bool limita, Falta& por);          // si no quedo ningun motor listo, prepara de nuevo los que ya se usaron y todavia sirven; devuelve cuantos, o en 'por' lo que falta
    double reserva() const { return .1 * chargeMax; }        // carga que la computadora se guarda: por debajo se duerme todo lo que esta de mas
    bool controllable() const; bool powered() const { for (auto& p : parts) if (p.thrust > 0) return true; return false; }
    dvec3 origin() const { return r - q * com; } dvec3 worldAt(const dvec3& local) const { return r + q * (local - com); }
    dvec3 velAt(const dvec3& local) const { return v + q * cross(w, local - com); }
    dvec3 nose() const { return q * dvec3(0, 0, 1); }
    dvec3 sasDir(const Env& e, bool& ok) const;              // direccion inercial que pide el piloto automatico simple
    dvec3 target; bool hasTarget = false;                    // posicion inercial relativa al cuerpo del objetivo elegido
    dvec3 nodeDir;
    double maxThrust(double pa) const; double curThrust = 0; dvec3 acc, alp; dvec3 lastU, trim, mctl, wMano, airD; double cedeK = 0; double wAero = 0, settle = 1, junta = 0, tRest = 0, minGap = 1e9; int nStep = 0; double loadK = 1; dvec3 aFelt, aInst;   // aFelt: aceleracion sentida, ejes del vehiculo; aInst: lo que marca el acelerometro (filtro de 30 ms); airD: rumbo contra el aire en el paso anterior, para mantener el angulo de ataque cayendo de panza
    double cpZ = 0; // centro de presion instantaneo (z del vehiculo)
    Ground gc; double gcT = -1; dvec3 gcD; u8 mandos = 0;  // suelo recordado bajo la nave; mandos: posicion anterior de patas, frenos, luces y paneles
    std::vector<Effector> eff; double groundR = 0, groundT = -1e9; dvec3 groundN; double sleepT = 0, flatT = 0; int nTouch = 0; double thrW = 0;
private:
    void geometry(); void reach(); void findPorts(); void plant(Env& e, double h, double& kwh); void waterStep(Env& e, double pa, double h); void ignite(VPart& p, Env& e); void engines(Env& e, const AirState& a, double h); void aero(Env& e, const AirState& a, const dvec3& u, double h); void heatStep(Env& e, const AirState& a, const dvec3& u, double h);
    void control(Env& e, double h); void contacts(Env& e, double h); void loads(Env& e, double h); void chutes(Env& e, const AirState& a, const dvec3& u, double h); void deploys(Env& e, double h); void emit(Env& e, Ev t, int part, double size = 0, const std::string& s = "");
    friend class World;
};

// Fuerzas del aire sobre una pieza (ejes de la pieza). u: velocidad de la pieza respecto del aire en esos ejes, w: giro.
void bodyAero(const VPart& p, const dvec3& u, const dvec3& wl, const dvec3& arm, double rho, double a, double mu, double Lref, double plume, dvec3& F, dvec3& M);
dvec3 plegado(const VPart& p, const dvec3& l);               // donde queda un punto del panel de un flap (ejes de la pieza) con el pliegue que tiene
dvec3 flapAero(const VPart& p, double dep, const dvec3& u, double rho, double a);   // fuerza del aire sobre un flap con ese pliegue
void finAero(const VPart& p, const dvec3& u, double rho, double a, double mu, dvec3& F, double* slope);

} // namespace ig
