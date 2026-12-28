// Lo que comparten el trafico (vida.cpp) y la gente (vida_gente.cpp). No es para el resto del juego.
// Todo se mueve en un plano de metros (x al este, y al norte) pegado a la tesela donde esta la camara; las teselas vecinas caen justo al lado.
#pragma once
#include "sim/vida.h"
#include "core/core.h"
#include <unordered_set>

namespace ig {

inline constexpr u32 NADA = 0xffffffffu; inline constexpr int NTM = 16384;
struct Red { // lo que hace falta de una tesela para andar por ella. Una "punta" es arista * 2 + 1 si es la del lado b
    std::shared_ptr<const Tesela> t; int x = 0, y = 0; bool izq = false; u8 estilo = 0; std::vector<float> s;               // s: recorrido en cada punto de pts
    std::vector<vec2> sal; std::vector<u8> gr, cede, lado, ciega /* por punta: los que llegan ahi no tienen por donde seguir */; std::vector<u32> bra, braI;                                    // por punta: hacia donde sale del nudo, grupo del semaforo, si ahi hay que ceder (2: pare en todas); por arista: 1 se camina a la derecha de a -> b, 2 a la izquierda; brazos de calle de cada nudo, en orden de angulo
    struct Est { vec2 p; float yaw, z; u8 tipo; u32 color, sem; }; std::vector<Est> es; std::vector<u32> celE;             // autos estacionados, por celda (Tesela::GC)
    struct Peso { u32 ar; float w, L; vec2 c; }; std::vector<Peso> pA, pG;                                                 // cuantos autos y cuanta gente en cada arista a media manana
    struct Grupo { vec2 p; float yaw; u8 n; u32 sem; }; std::vector<Grupo> ch; std::vector<u32> celG;                     // gente que se para a charlar
};
struct EnAr { vec2 p, t; u32 k = 0; float f = 0, z = 0; }; EnAr enRed(const Red& R, u32 e, float s);                       // un punto de la arista, a s metros de la punta a
inline vec2 izqDe(const vec2& t) { return {-t.y, t.x}; }
int grupoDe(const Tesela& T, const vec2* sal, const Nudo& n, u32 punta); vec2 saleDe(const Tesela& T, u32 punta, float d); std::shared_ptr<Red> armaRed(std::shared_ptr<const Tesela> t);
struct PtR { vec2 p; float z, s, v, l = 0, aire = 0; };                                                                               // punto de una ruta: lugar, altitud, recorrido, velocidad maxima y cuanto se corre a la izquierda desde el anterior (cambio de carril)
struct Cruce { vec2 n; float sp = 0, se = 0, ss = 1e9f, lleg = -1; std::shared_ptr<const Red> r; u32 ce = 0, cs = 0; i8 giro = 0 /* 1 a la izquierda, -1 a la derecha, 2 vuelta en U */; u8 cede = 0; bool sem = false, paso = false; };   // sp: donde hay que parar; se, ss: donde empieza y termina el cruce; lleg: cuando llego a la linea
struct Auto {
    u32 id = 0, sem = 0, color = 0; u8 tipo = 0, luces = 0, trabas = 0; const AutoD* d = nullptr; float tem = 1; std::shared_ptr<const Red> r; u32 ar = 0, sig = NADA; bool rev = false, cortada = false; int carril = 0; std::vector<PtR> ru; size_t ir = 0; std::vector<Cruce> cr;
    u32 culpa = 0; /* a quien espera: otro auto, o 1 a pie, 2 quien juega, 3 el cruce */ mutable u32 por = 0; /* en el cruce: por quien */ float o = 0, v = 0, a = 0, ac = 0, giro = 0, dir = 0, esp = 0, atasco = 0, imp = 0 /* cuanto hace que quien juega no lo deja pasar */, boc = 0, bocE = 0 /* lo que le queda de bocinazo, y hasta cuando no vuelve a tocar */, ciego = 0, llegN = -1, fin = 1e9f; vec2 pD, pT; float zD = 0, zT = 0, hD = 0, hT = 0, lad = 0; /* lo que falta para apoyar cada eje en el suelo, y la inclinacion para el costado */ bool frena = false; vec2 rumbo() const { const vec2 q = pD - pT; const float l = length(q); return l > 1e-4f ? q * (1 / l) : vec2(1, 0); }
};
bool enOtraCalle(const Tesela& T, const std::vector<u32>& trAr, const vec2& p, u32 e, float mar); struct Paso { float s = 0, f = 0; vec2 a, b; std::shared_ptr<const Red> r; u32 punta = 0; bool ya = false; };              // un cruce a pie: donde se espera, donde termina, y que brazo se cruza
struct PtG { vec2 p; float z, s, iz, de; };                                                                                  // por donde camina alguien. iz, de: cuanto se puede correr a cada lado
struct Persona {
    u32 sem = 0; u8 mod = 0, est = 0 /* 0 camina, 1 espera, 2 cruza, 3 esquiva, 4 quieta */, pose = PO_CAMINA, pose2 = 0, base = PO_QUIETO, n = 1, i = 0; float esc = 1, vb = 1.35f, x = .5f /* que tan lejos del cordon */, co = 0 /* corrimiento fijo: el que va al lado de otro */, v = 0, o = 0, la = 0, laF = 0, ext = 0 /* cuanto se puede salir de su franja para rodear algo: a la izquierda, o a la derecha si es negativo */, yaw = 0, yaw0 = 0, fase = 0, fase2 = 0, mez = 0, esp = 0, t = 0; std::shared_ptr<const Red> r; u32 ar = 0; i8 lado = 1; bool rev = false, corta = false, puede = false;
    std::vector<PtG> ru; size_t ir = 0; std::vector<Paso> pa; vec2 p, dirc{1, 0}, des; float z = 0; u64 clave = 0;
};
struct Cue { vec2 p; float r; vec2 v; u32 id; u8 cl; float e = 0; /* cuanto hace que espera */ vec2 u{0, 0}; /* hacia donde mira */ };                                                                     // cl: 0 auto, 1 quien juega, 2 a pie en la calzada
struct Malla { // para encontrar vecinos: celdas de lado c que se repiten
    static constexpr int N = 64; float c = 12; std::vector<i32> cab, sig; std::vector<Cue> cu; void nada(float lado) { c = lado; cab.assign((size_t)N * N, -1); sig.clear(); cu.clear(); } static int w(float x) { return (int)std::floor(x) & (N - 1); }
    void pon(const Cue& q) { const size_t k = (size_t)w(q.p.y / c) * N + (size_t)w(q.p.x / c); sig.push_back(cab[k]); cab[k] = (i32)cu.size(); cu.push_back(q); }
    template <class F> void en(const vec2& p, float r, F&& f) const { const int x0 = (int)std::floor((p.x - r) / c), x1 = (int)std::floor((p.x + r) / c), y0 = (int)std::floor((p.y - r) / c), y1 = (int)std::floor((p.y + r) / c); for (int y = y0; y <= minv(y1, y0 + N - 1); y++) for (int x = x0; x <= minv(x1, x0 + N - 1); x++) for (i32 i = cab[(size_t)(y & (N - 1)) * N + (size_t)(x & (N - 1))]; i >= 0; i = sig[(size_t)i]) f(cu[(size_t)i]); }
};
struct Vida::Impl {
    Vida& V; dvec3 desp; double despR = 0; std::vector<std::shared_ptr<const Tesela>> fijas; double t = 0, Rt = 0; int ax = -1, ay = -1; double SA = 1; std::unordered_map<u64, std::shared_ptr<Red>> redes; std::vector<Auto> au; std::vector<Persona> pe; std::vector<AutoV> vAu, vEs; std::vector<PersonaV> vPe; Malla mAu, mPe; u32 nPaso = 0; Rng rn{7}; u32 nid = 10; double tPob = 0, tEst = -1, tQui = -1; vec2 cam, mira, estEn, quiEn; float camZ = 0; dvec3 ori; double hora = 12; float frio = 0, rA = 300, rG = 150, ultR = 0; bool llena = true, hayJ = false; Jugador ju; vec2 jp, jv, ja; std::vector<Persona> qu; std::vector<ChocadoV> cho; std::unordered_set<u32> sacados; u32 nch = 1; struct Pel { vec2 p, v, a; float L, W; }; std::vector<Pel> pel;   // cho: golpeados; sacados: estacionados que ya no estan en su lugar; pel: de lo que hay que correrse a pie
    explicit Impl(Vida& v) : V(v) {}
    vec2 aPlano(const Red& r, const vec2& p) const { const double k = SA / r.t->S; return {(float)((r.x - ax) * SA + p.x * k), (float)((ay - r.y) * SA + p.y * k)}; }
    vec2 aLocal(const Red& r, const vec2& q) const { const double k = r.t->S / SA; return {(float)((q.x - (r.x - ax) * SA) * k), (float)((q.y - (ay - r.y) * SA) * k)}; }
    dvec3 dirDe(const vec2& q) const { return merc::dir((ax + q.x / SA) / NTM, (ay + 1 - q.y / SA) / NTM); } vec2 plano(const dvec3& dir) const { const dvec2 m = merc::of(dir); return {(float)((m.x * NTM - ax) * SA), (float)((ay + 1 - m.y * NTM) * SA)}; }
    void ancla(const dvec3& cam); void redesCerca(); std::shared_ptr<const Red> redDe(const vec2& q) const; bool vigente(std::shared_ptr<const Red>& r, u32& punta) const; int luzDe(const Red& r, u32 punta, float* queda = nullptr) const; double hf() const;
    // Autos
    float latCarril(const Red& R, const Arista& A, u32 k, float c, bool rev) const; void punto(Auto& a, const vec2& p, float z, float v, float aire) const; void apoya(Auto& a, float k) const; EnAr enCarril(const Red& R, u32 e, bool rev, float s, float c) const; bool tramo(Auto& a, std::shared_ptr<const Red> R, u32 e, bool rev, float s0, float c0); bool extiende(Auto& a); u32 elige(Auto& a, const Red& R, u32 ce) const; void piensa(Auto& a) const; bool libre(const Auto& a, const Cruce& c, float d) const; bool choca(const Auto& a, const Cruce& c, const Auto& b, const Cruce& d) const; void mueve(Auto& a, float dt); bool nace(Auto& a, const std::shared_ptr<Red>& R, u32 e, bool rev, float s); void pueblaAutos(); void sacaAutos(); void cuerpos(); void pasoAutos(float dt); u8 tipoDe(const Red& R, const Arista& A, float g, u32 h, bool est) const;
    // Gente
    void pasoGente(float dt); void pueblaGente(); void quietos(); bool naceG(Persona& p, const std::shared_ptr<Red>& R, u32 e, bool rev, int lado, float s); bool sigueG(Persona& p) const; void entra(Persona& p, const std::shared_ptr<const Red>& R, u32 q, int lado, float s0) const; void cruza(Persona& p, const std::shared_ptr<const Red>& R, u32 o, float sg, float u) const; void vereda(Persona& p, const Red& R, u32 e, bool rev, int lado, float s0, float s1) const; vec2 esquina(const Red& R, u32 nodo, int j, float x, float& u, float& v) const; bool puedeCruzar(const Paso& c, const Persona& p) const; void mueveG(Persona& p, float dt); void quietaG(Persona& p, float dt); bool huye(Persona& p, float dt) const; void anima(Persona& p, u8 pose, float dt, float m) const; void viste(Persona& p, u32 h, float g, float neon) const; void saleG(); void puntoG(Persona& p, const Red& R, const vec2& w, float z, float iz, float de, bool puente) const;
    void saleA(); void estac(); void peligros();
};
u32 colorAuto(int tipo, int estilo, u32 h);

} // namespace ig
