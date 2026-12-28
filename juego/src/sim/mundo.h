// Ignis — el mundo real alrededor de la camara: relieve, calles, edificios, agua y usos del suelo de cualquier lugar de la Tierra.
// Los datos vienen por la red en teselas (sim/teselas.h) y quedan guardados en disco. Cada tesela de nivel 14 mide 2,4 km por el coseno de la latitud. Todo lo que lee el juego sale de una Vista que no cambia nunca:
// cuando llega algo nuevo se arma otra y se cambia el puntero, asi la fisica, los hilos que arman el suelo y el dibujo leen sin esperar a nadie.
#pragma once
#include "sim/teselas.h"
#include "sim/body.h"
#include <thread>
#include <condition_variable>

namespace ig {

enum Via : u8 { V_AUTOPISTA, V_TRONCAL, V_PRIMARIA, V_SECUNDARIA, V_TERCIARIA, V_BARRIO, V_CONVIVE, V_SERVICIO, V_HUELLA, V_PEATONAL, V_VEREDA, V_CRUCE, V_SENDERO, V_BICI, V_ESCALERA, V_PISTA, V_RODAJE, V_TREN, V_TRANVIA, V_COUNT };
inline bool deAuto(int v) { return v <= V_HUELLA; } inline bool deAvion(int v) { return v == V_PISTA || v == V_RODAJE; }
enum Piso : u8 { P_ASFALTO, P_HORMIGON, P_ADOQUIN, P_GRAVA, P_TIERRA, P_METAL, P_PASTO, P_COUNT };                       // de que esta hecho el camino
enum ViaFlag : u8 { VF_PUENTE = 1, VF_TUNEL = 2, VF_ENLACE = 4, VF_CUBIERTO = 8, VF_PRIVADO = 16, VF_ESTACIONA = 32 /* carril de playa de estacionamiento */, VF_OBRA = 64, VF_ALZADA = 128 /* una parte va sobre un terraplen con muros (Tesela::alza) */ };

// Un tramo recto de camino, tal como lo lee la placa de video (calles.glsl): 48 bytes. Metros dentro de la tesela: x al este, y al norte.
struct Tramo { float ax, ay, bx, by; float s0, L; u32 corte, medio; u32 est, cadena; float z0, z1; };   // s0: distancia recorrida en a; L: largo de la arista; corte: donde empiezan y terminan las lineas pintadas (2 medias precisiones); medio: medio ancho y vereda (idem); est: ver Est; z0, z1: altitud de la calzada en cada punta
static_assert(sizeof(Tramo) == 48);
// Bits de est
inline float veredaDe(u32 cadena) { return (float)(cadena & 127) / 32.f; } constexpr float VEREDA_BARRIO = 1.5f; inline float troncoArbol(float ver) { return minv(.85f, .16f + .30f * ver); }                                              // del cordon al tronco (igual que en calles.glsl)
inline float pasoArbol(u32 est) { return 7.6f + 3.2f * (float)(est >> 26 & 15) / 15.f; }   // el byte de abajo de Tramo::cadena: ancho de la vereda en 1/32 m, y 128 si lleva cantero de pasto (entonces la vereda son los ultimos VEREDA_BARRIO metros)
enum Est : u32 { E_PISO = 7 /* Piso */, E_EJE = 3u << 3 /* linea del medio: 0 nada, 1 cortada, 2 doble continua, 3 simple continua */, E_AMAR = 1u << 5 /* amarilla */, E_CDER = 7u << 6 /* carriles de ida */, E_CIZQ = 7u << 9 /* de vuelta */, E_BORDE = 1u << 12 /* lineas de los bordes */, E_VEREDA = 1u << 13 /* cordon y vereda */, E_LUZ = 1u << 14 /* alumbrado */, E_CRUZA = 1u << 15, E_CRUZB = 1u << 16 /* senda peatonal en cada punta */, E_PAREA = 1u << 17, E_PAREB = 1u << 18 /* linea de detencion */, E_PUENTE = 1u << 19, E_TUNEL = 1u << 20, E_CLASE = 31u << 21 /* Via */, E_USO = 15u << 26 /* gastado, al azar */, E_ESTD = 1u << 30, E_ESTI = 1u << 31 /* franja de autos estacionados: del lado de los carriles de ida, y del otro */ };
inline constexpr float ANCHO_EST = 2.15f, LARGO_EST = 6.1f;                                                                  // esa franja, y lo que ocupa cada auto (los mismos numeros que pintura.glsl)

struct Nudo { vec2 p; float z = 0; u8 grado = 0, semaforo = 0; std::vector<u32> ar; };                                      // ar: aristas que llegan (numero * 2 + 1 si es la punta b)
struct Arista { u32 ini = 0, n = 0; int a = -1, b = -1; float L = 0, hw = 3, vereda = 0, corteA = 0, corteB = 0; u8 via = 0, piso = 0, sentido = 0 /* 0 doble, 1 de a hacia b */, der = 1, izq = 1, flags = 0, vel = 50; i8 nivel = 0; int cadena = 0, nombre = -1; u32 est = 0; bool cantero = false; /* entre el cordon y la vereda va una franja de pasto */ bool propia = true; /* el centro cae en esta tesela */ float masI = 0, masD = 0; /* cuanto se ensancha el tablero de un puente a cada lado, por la senda que lleva pegada */ };
inline float latCarril(const Arista& A, float hw, float c, bool rev, bool izq) { // centro del carril c (desde el cordon), en metros hacia la izquierda de a -> b. hw: medio ancho ahi; izq: se maneja por la izquierda
    const float pd = A.est & E_ESTD ? ANCHO_EST : 0.f, pi = A.est & E_ESTI ? ANCHO_EST : 0.f; const int nd = A.der > 1 ? A.der : 1, ni = A.sentido ? 0 : A.izq > 1 ? A.izq : 1; const float lw = (2 * hw - pd - pi) / (float)(nd + ni), x = rev && ni ? 2 * hw - pi - (c + .5f) * lw : pd + (c + .5f) * lw; float lat = x - hw; if (ni && nd + ni == 2 && std::fabs(lat) < 1.06f && pd + pi == 0) lat = rev ? 1.06f : -1.06f; return izq ? -lat : lat; }

struct Edificio { u32 ini = 0; u16 n = 0, dato = 0 /* en Pintura::de */; u8 uso = 0, techo = 0; vec2 c; float r = 0, base = 0 /* altura del piso */, alto = 0 /* tope de las paredes sobre el nivel del mar */, cumbre = 0; vec4 caja; u32 color = 0; };   // caja: x0, y0, x1, y1
enum CaraT : u16 { K_PARED, K_TECHO /* plano */, K_FALDON /* inclinado */, K_PRETIL, K_ALERO, K_CAJA /* cuarto de escalera, equipos */, K_TANQUE, K_CALZADA, K_COSTADO /* del puente */, K_BARANDA, K_PILA, K_MURO, K_CERCA, K_CIMIENTO, K_TOLDO, K_CUPULA, K_LETRERO /* cartel que sale de la pared */, K_PANTALLA /* anuncio o pantalla de luces */, K_MARQUESINA, K_MARCO /* lo que los sostiene */, K_BANDEROLA, K_PIEZA /* losas, cornisas, postes, chimeneas */, K_REJA /* barandas y todo lo calado */, K_AIRE, K_ROPA }; inline bool calada(int k) { return k == K_CERCA || k == K_REJA || k == K_ROPA; }
struct Cara { u16 p[12]; u32 a, b; };                                                                                      // una cara de cuatro puntas (o tres, con la ultima repetida), 32 bytes. p: x, y, z de cada punta dentro del bloque (0..65535); a: numero en datos | metros recorridos en la primera punta * 20 << 16; b: tipo (CaraT) | largo de la fachada * 10 << 5 | cuanto se dobla la normal en cada punta (7 bits con signo cada una, 63 = 30 grados) << 18 y << 25; en los carteles (de K_LETRERO en adelante) esos 14 bits dicen cual es: ver letreros()
static_assert(sizeof(Cara) == 32);
struct DatoEd { u32 color, color2, uso, semilla; float pisos, alto, piso, luz; };                                            // por edificio, para el sombreador (32 bytes). color: pared y MatP << 24; color2: techo y MatT << 24; semilla: 16 bits al azar | rumbo << 16; uso: ClaseEd | Lengua << 12 | estilo << 8...; pisos: cuantos, y en los decimales el alto de la planta baja / 16 si es distinta; alto: de cada piso; piso: altitud. En un puente: est, , 200 | via << 8, , medio ancho, largo, corteA, corteB
struct Bloque { u32 ini = 0, n = 0, ini2 = 0, n2 = 0, n3 = 0 /* cuantas de las ultimas son caladas */; vec3 o, s, c; float r = 0; u32 hasta[4]{}; };                         // un pedazo de la tesela, de los edificios mas grandes a los mas chicos. o, s: donde empieza y cuanto mide (metros desde el centro de la tesela; z: altitud); c, r: esfera que lo envuelve, en los mismos metros; ini2, n2: lo chiquito (pretiles, aleros, tanques), solo de cerca; hasta[k]: cuantas caras alcanzan si no se ve nada de menos de CHICO[k] metros
inline constexpr float CHICO[4] = {0, 9, 18, 36};
struct Arbol { vec2 p; float h; u8 tipo; };
struct Cosa { vec2 p; float yaw = 0; u8 tipo = 0, var = 0; float z = 0; u32 dat = 0; };                                      // faroles, semaforos, bancos... var: al azar; z: altitud del suelo; dat: en un semaforo o cartel, nudo << 4 | brazo
struct Cable { vec3 a, b; float cae = 0; u32 dat = 0; };                                                                   // de poste a poste o a una casa: x, y y altitud; cae: cuanto cuelga en el medio (m); dat: grosor en mm
struct Bandera { vec3 a, b; float h = 1; u32 dat = 0; };                                                                 // asta de a hasta b (x, y y altitud); h: alto de la tela, y 0 = guirnalda de banderines entre a y b; dat: 0 la del pais, 1 una cualquiera; al azar << 8
struct LuzF { vec3 p; i8 n[3] = {0, 0, 0}; u8 tipo = 0; float a = 0; u16 cual = 0; u8 k = 255; };                        // lo que alumbra la calle desde los edificios: x, y y altitud; n: hacia donde (este, norte, arriba; 0 = para todos lados); tipo: 0 anuncio o pantalla, 1 letrero, 2 techo de marquesina, 3 vidriera; a: m2; cual: como en la cara; k: cuanta esta prendida (255 = toda)
enum CosaT : u8 { C_FAROL, C_SEMAFORO, C_PARE, C_BANCO, C_PARADA, C_POSTE, C_TORRE, C_HIDRANTE, C_CESTO, C_BOLARDO, C_ANTENA, C_TANQUE, C_FAROLB /* en un poste de luz */, C_FAROLP /* de plaza */, C_CEDA, C_BUZON, C_GABINETE, C_CONTENEDOR, C_PUESTO, C_KIOSCO, C_MESA, C_MESAS /* con sombrilla */, C_MASTIL, C_ANDAMIO, C_BOLSAS, C_BICI, C_PARQUIMETRO, C_MACETA, C_INFO, C_LETRERO /* nombre de la calle */, C_CONO, C_VALLA, C_PAPI, C_LUZPISTA, C_MANGA, C_CARTELPISTA, C_FUENTE_A /* de aca en adelante, lo de las plazas: Cosa::dat es la escala, en milesimos */, C_FUENTE_B, C_FUENTE_C, C_CHORROS /* surtidores solos: nacen del agua o del piso */, C_ORADOR, C_MILITAR, C_DAMA, C_VIRGEN, C_SANTO, C_ECUESTRE, C_BUSTO, C_LEON, C_VICTORIA, C_OBELISCO, C_PLACA, C_NUDO, C_LAMINAS, C_ORGANICA, C_COUNT };
inline bool dePlaza(int t) { return t >= C_FUENTE_A && t < C_COUNT; } inline bool esFuenteC(int t) { return t >= C_FUENTE_A && t <= C_CHORROS; } inline float escCosa(const Cosa& c) { return dePlaza(c.tipo) && c.dat ? (float)c.dat * .001f : 1.f; }

struct Pista { std::string ref; dvec2 a, b; float ancho = 30; u8 piso = 0; };                                              // a, b en el mapa (0..1)

// Luces de una pista. p: x, y y altitud; az: hacia donde alumbra; fase: 0..255
enum BalizaT : u8 { LB_BORDE, LB_FINAL /* amarilla: quedan 600 m */, LB_UMBRAL, LB_TOPE, LB_EJE, LB_EJE_ROJA, LB_RODAJE, LB_LLEGADA, LB_DESTELLO, LB_PAPI /* y las tres que siguen: de la mas cercana a la pista a la mas lejana */ };
struct Baliza { vec3 p; float az = 0; u8 que = 0, fase = 0; };

inline double anguloPapi(int que) { static const double A[4] = {3.5, 3.17, 2.83, 2.5}; return A[clampv(que - LB_PAPI, 0, 3)]; } // grados sobre el horizonte donde pasa de roja a blanca

// Lo que solo necesita la placa de video: se suelta cuando ya esta subido.
struct Cochera { vec2 p; float yaw; };                                                                                    // donde queda el auto de una casa, y hacia donde mira
struct CercoM { vec2 a, b; float z, alto; u8 tipo; };                                                                     // paredones, rejas y tablas alrededor de las casas: z abajo, alto en metros; tipo: 1 pared, 2 pared baja con reja, 3 tablas, 4 alambre, 5 reja
struct Pintura { std::vector<Cara> ca; std::vector<DatoEd> de; std::vector<Bloque> bl; std::vector<u8> mA, mB; };         // mA, mB: cubA y cubB achicadas a la mitad una y otra vez, de K / 2 a 1
void achicaCub(const std::vector<u8>& a, int canales, std::vector<u8>& o);
struct Tesela {
    static constexpr int H = 512, G = 192, K = 1024, GE = 96;                                                             // muestras de relieve por lado; celdas de caminos; puntos de la cubierta; celdas de edificios
    int x = 0, y = 0; double S = 1; u32 num = 0; bool firme = false, conVias = false, conRelieve = false; dvec3 o; float hmin = 0, hmax = 0;                 // S: metros de lado; firme: se armo sabiendo lo que hay en las vecinas; o: centro (marco fijo de la Tierra)
    std::vector<float> h; std::vector<u8> suave;                                                                          // (H+3)^2, desde -1; suave: 255 donde el suelo es artificial y no lleva lomitas
    std::vector<Tramo> tramos; std::vector<u32> celda, lista; std::vector<vec3> pts; std::vector<Arista> ar; std::vector<Nudo> nu; std::vector<std::string> nombres;
    std::vector<Edificio> ed; std::vector<vec2> ep; std::vector<u32> celdaE, listaE; std::vector<vec2> an; std::vector<u32> trAr; std::vector<u8> alza;      // an: medio ancho y vereda en cada punto de pts; trAr: de que arista es cada tramo; alza: vacio, o por punto de pts: 1 si el pedacito que llega a el va sobre un terraplen con muros
    static constexpr int GC = 48;                                                                                        // celdas de las cosas de la vereda y de los cables: los dos van ordenados por celda, y celdaC y celdaH dicen donde empieza cada una
    static constexpr int GV = 64; std::vector<u8> vida, luces;                                                            // GV x GV: gente por metro de vereda (255 = 1 persona) en un mediodia, y cuanto cartel luminoso (255 = Times Square)
    std::vector<u8> cubA, cubB;                                                                                           // K x K: A (4 canales) cesped, pavimento, tierra, ciudad (0..191; de ahi a 255: vereda ancha del centro, hasta la pared); B (2) agua (128 en la orilla; ver orillaM) y bosque
    mutable std::shared_ptr<Pintura> pin; std::vector<Arbol> arb; std::vector<Cosa> cosas; std::vector<Cable> cables; std::vector<Bandera> band; std::vector<LuzF> alum; std::vector<u32> celdaC, celdaH; std::vector<Pista> pistas; std::vector<Baliza> balizas, papi; float densidad = 0; size_t bytes() const;
    std::vector<vec3> claros; /* x, y, radio: sin arboles silvestres alrededor de las ruinas */ std::vector<u32> plaza; /* que cosas son fuentes y estatuas: pocas y grandes, se miran una por una */ std::vector<Cochera> cocheras; std::vector<CercoM> cercos; std::vector<u32> celdaV; /* cercos por celda, GC x GC */ u8 verde = 180, uCesped = 128, uCemento = 80; // de que son los patios: verde, que tan verde es el lugar; uCesped (/ 255) y uCemento (/ 127), desde donde hay pasto y cemento en las manchas de calles.glsl
    static constexpr int GO = 32; std::vector<u8> oleaje; std::vector<i16> costa; float mueve(double u, double w) const; float mCosta(double u, double w) const;   // (GO + 1)^2, solo si hay mar: cuanto entra el mar de afuera (1 darsena cerrada, 254 costa abierta; 0 lejos del mar). mueve: lo mismo, 0..1. costa: (H + 1)^2, centimetros hasta la orilla del mar sin contar los islotes, de -80 a 80 m; las olas grandes no giran alrededor de una piedra. mCosta: lo mismo, en metros
    std::vector<i16> muro; std::vector<float> fondo; float mMuro(double u, double w) const;                                // orilla a pique (murallon de ciudad, muelle): muro, (K + 1)^2, centimetros hasta la pared, positivos en el agua (32767: aca no hay); fondo: como h pero con el lecho pasando por debajo de la tierra, y h con la tierra pasando por encima del agua, para que el corte sea justo en la pared. mMuro: lo mismo que muro, en metros; 1e9 si no hay
    dvec2 aMapa(double u, double w) const { const double N = 16384; return {(x + u / S) / N, (y + 1 - w / S) / N}; } dvec3 dir(double u, double w) const { return merc::dir(aMapa(u, w)); } dvec2 local(const dvec2& m) const { return {(m.x * 16384 - x) * S, (y + 1 - m.y * 16384) * S}; }
    double altura(double u, double w) const; double suavidad(double u, double w) const; float altoMuro(double u, double w) const; /* lo que mide la pared ahi: 0 si no hay */
};

struct Relieve { int z = 0, x0 = 0, y0 = 0, n = 0; std::shared_ptr<const std::vector<float>> px; };                          // ventana cuadrada de n x n teselas de 256 puntos, ya pegadas
struct Vista { u32 ver = 0; Relieve r[2]; bool completo = false; int x0 = 0, y0 = 0, n = 0; std::vector<std::shared_ptr<const Tesela>> t; const Tesela* en(int x, int y) const { x -= x0; y -= y0; return x < 0 || y < 0 || x >= n || y >= n ? nullptr : t[(size_t)y * n + x].get(); } };

// Lo que pide Terrain::height
struct AlturaM { double h = 0, k = 0, paso = 0; };                                                                        // k: cuanto manda (0 en el borde de lo cargado); paso: metros entre muestras
struct SueloM { bool hay = false, camino = false, puente = false, vereda = false, agua = false; double d = 1e9; int piso = 0, via = -1; double agarre = 1; const Arista* ar = nullptr; const Tesela* t = nullptr; };   // d: distancia al borde del camino mas cercano, negativa adentro
struct CubreM { float cesped = 0, pavimento = 0, tierra = 0, ciudad = 0, centro = 0, bosque = 0, arena = 0; double agua = -16; const Tesela* t = nullptr; dvec2 p; };   // 0..1; agua: metros hacia adentro de la orilla; p: metros dentro de la tesela
struct CostaM { double m = -16, muro = 1e9; float mueve = 0; bool mar = false;  float alto = 0; /* pegado a la pared, lo que mide */ };                                                     // m: metros hacia adentro del agua, hasta 80 (negativo en tierra, hasta -16); mueve: cuanto entra el oleaje; mar: el agua de ahi esta a la altura del mar; muro: metros hasta una orilla a pique (1e9: no hay cerca)
// Distancia a la orilla en un byte: pareja hasta 4 m a cada lado; tierra adentro sigue igual hasta 16 m y agua adentro se estira hasta 80, que es lo que mide una rompiente. Igual que orM() en calles.glsl
inline double orillaM(double b) { b -= 127.5; return b < 31.75 ? b * (16 / 127.) : 4 + (b - 31.75) * (76 / 95.75); }
inline u8 orillaB(double m) { return (u8)clampv((int)std::lround(127.5 + (m < 4 ? m * (127 / 16.) : 31.75 + (m - 4) * (95.75 / 76))), 0, 255); }
double nivelMar(const dvec3& dir);                                                                                         // 0, salvo el Caspio y el Muerto, que estan mas abajo
u16 mediaF(float f);                                                                                                       // a media precision, para la placa
struct ChoqueM { dvec2 n; double hondo = 0, alto = 0; const Edificio* e = nullptr; };                                      // contra una pared: hacia donde empuja (este, norte), cuanto entro, hasta donde llega

float verdorDe(const dvec3& dir);                                                                                          // que tan verde es la region: 0 desierto, 1 campo verde

class Mundo : NoCopy {
public:
    static Mundo& get();
    struct Cfg { bool on = true; int cerca = 2, lejos = 4, hilos = 6; double topeGB = 4; }; Cfg cfg;                                    // cerca: anillos de teselas con todo; lejos: hasta donde se ven los edificios grandes
    void arranca(); void para();                                                                                         // hilos de carga
    void mira(const dvec3& cam, double altura);                                                                          // cada cuadro, desde el hilo principal. altura: sobre el suelo (m)
    void apaga();                                                                                                        // no hace falta mundo (espacio, otro astro)
    double listo(int anillo = 1) const;                                                                                  // 0..1: cuanto falta de lo que rodea a la camara
    bool sinRed() const; bool activo() const { return activo_; } std::string estado() const; void espera(double seg, int anillo = 1);                // espera (pruebas y fotos) hasta que este todo o pase el tiempo
    std::string calle(const dvec3& dir) const;                                                                             // nombre de la calle de ese lugar, o ""
    // Desde cualquier hilo:
    const Vista* vista() const { return v_.load(std::memory_order_acquire); } u32 version() const { const Vista* v = vista(); return v ? v->ver : 0; }
    bool relieve(const dvec3& dir, AlturaM& a) const;                                                                     // relieve de satelite, sin calles
    bool tesela(const dvec3& dir, double& h, double& k, double& suave) const;                                              // suelo de la tesela: ya con calles y nivelado; k: cuanto manda
    SueloM suelo(const dvec3& dir, double alt = 1e9) const; double puente(const dvec3& dir, double alt) const;   // puente: altitud del tablero mas alto que quede por debajo de alt, o -1e9
    bool agua(const dvec3& dir, double& metros) const;                                                                    // agua del mapa de calles (mar, rios, lagos): metros hacia adentro de la orilla, negativo en tierra (hasta 16; agua adentro, hasta 80). Falso: ahi no hay tesela
    bool costa(const dvec3& dir, CostaM& o) const;                                                                          // lo mismo y ademas si es mar y cuanto se mueve
    bool cubre(const dvec3& dir, CubreM& o) const;                                                                          // para que se usa ese pedazo de suelo. Falso: ahi no hay tesela
    double aPared(const Tesela& t, const vec2& p, double max) const;                   // metros hasta la pared mas cercana, como mucho max; 0: adentro de una casa
    bool ocupado(const dvec3& dir, double margen) const;                              // ocupado: camino, edificio o agua a menos de margen
    int choques(const dvec3& dir, double radio, double alt, ChoqueM* out, int max) const;                                   // paredes a menos de radio de un punto que esta a esa altitud
    double techo(const dvec3& dir) const;                                                                                 // altitud del techo del edificio que hay ahi, o -1e9
    std::shared_ptr<const Pintura> pintura(const Tesela* t) const; void suelta(const Tesela* t) const;                      // para el dibujo: lo que hay que subir a la placa, y avisar que ya esta (se libera esa memoria). Si se pide de nuevo devuelve nada y la tesela se arma otra vez
    // Que partes del suelo cambiaron desde una version: centro, radio y hueco interior sin cambios (m)
    struct Cambio { u32 ver; dvec3 dir; double r0, r1; bool color = false; }; void cambios(u32 desde, std::vector<Cambio>& o) const; void avisa(const dvec3& dir, double r);   // color: solo cambio la foto, el relieve es el mismo; avisa: lo anota
    // Camino para autos mas cercano a un lugar: donde aparecer. rumbo: angulo desde el este hacia el norte.
    bool calleCerca(const dvec3& dir, double radio, dvec3& en, double& rumbo, std::string* nombre = nullptr, int hasta = V_SERVICIO, bool orilla = false, double quiero = NAN /* para que lado conviene ir (desde el este, radianes), si la calle es de doble mano */) const; /* en: sobre el carril, lejos de las esquinas; orilla: arrimado al cordon, donde se estaciona */ bool pistaCerca(const dvec3& dir, double radio, Pista& p) const;
private:
    struct Impl; std::unique_ptr<Impl> i_; std::atomic<const Vista*> v_{nullptr}; bool activo_ = false; Mundo(); ~Mundo();
};

// ---------- Piezas internas, tambien para las pruebas ----------
struct PtC { int x, y; int con = -1; };                                                                                  // puntos en 1/4096 de tesela
struct ViaCruda { u64 id = 0; u8 via = 0, piso = 0, flags = 0, sentido = 0, vel = 0; i8 nivel = 0; float ancho = 0; int nombre = -1; std::vector<PtC> p; u8 sup = 0; /* el mapa dice de que es el piso: 1 si, 2 asfalto */ };
struct EdifCrudo { u64 id = 0, padre = 0; u8 clase = 0, sub = 0, techo = 0, matF = 0, matT = 0, pisos = 0, lote = 0, ruina = 0 /* 0..2 una piramide o un templo antiguo, por el nombre (mundo_ruinas.cpp); +8 de las conocidas; +16 tiene nombre; +32 ese nombre solo dice algo adentro de un sitio conocido */; /* lote: pedazo de una cuadra repartida: 1 casa, 2 negocio, 3 ala o deposito del fondo */ bool partes = false, parte = false; float alto = 0, minimo = 0, techoAlto = 0, libre = -1e9f; /* libre: altitud hasta donde pasa una calle por abajo */ u32 colF = 0, colT = 0; std::vector<std::vector<std::pair<int, int>>> an; };
struct Crudo { int x = 0, y = 0; bool ok = false, conVias = false; std::vector<ViaCruda> vias; std::vector<EdifCrudo> ed; std::vector<u64> con; std::vector<std::string> nombres; };
struct FormaB { u8 t = 0; std::vector<std::vector<std::pair<int, int>>> an; float ancho = 0; std::string ref; u8 piso = 0; };   // t: ver BaseT
constexpr int LOSA = 160;                                                                                                  // en cubA el pavimento dice de que es: losas y hormigon hasta aca, asfalto (estacionamientos, pistas) hasta 255
enum BaseT : u8 { B_NADA, B_CESPED, B_PAVIMENTO, B_TIERRA, B_ARENA, B_BOSQUE, B_CULTIVO, B_CIUDAD, B_NATURAL, B_AGUA, B_MAR, B_RIO /* linea */, B_PISTA, B_RODAJE, B_ARBOL, B_HILERA, B_FAROL, B_SEMAFORO, B_PARE, B_BANCO, B_PARADA, B_POSTE, B_TORRE, B_HIDRANTE, B_CESTO, B_CERCA, B_MURO, B_CANCHA, B_PISCINA, B_MUELLE, B_ESCOLLERA, B_FUENTE /* piso: FuenteT (mundo_dentro.h); ancho: radio en metros */, B_ESTATUA /* piso: CosaT; ancho: alto en metros si se sabe, y si no: -1 un monumento historico, -2 un memorial, -3 de una tumba; ref: hacia donde mira */, B_COUNT };
struct Base { int x = 0, y = 0; bool ok = false; u8 sale = 0; /* por que lados siguen sus pistas de aterrizaje: 1 oeste, 2 este, 4 norte, 8 sur */ std::vector<FormaB> f; mutable std::vector<u8> ras; mutable int rasQ = 0; /* que aguas estan al ras del mar (alRas); 1: calculado sin relieve, 2: con el */ };                                                  // tesela de nivel 13, en unidades de nivel 14 (0..8192)
extern int idiomaMapa; bool seLee(std::string_view s); std::string aLatino(std::string_view s), nombreLegible(std::string_view primero, std::string_view json); /* nombres.cpp: calles y lugares en letras nuestras; idiomaMapa 0 castellano, 1 ingles */ int limpiaPicos(std::vector<float>& h, int z, int fila = -1); void alzaCumbres(std::vector<float>& h, int z, int x, int y); /* 256 x 256 alturas: borra las mediciones imposibles; dice cuantas */ bool leeVias(const std::vector<u8>& b, Crudo& c); bool leeEdificios(const std::vector<u8>& b, Crudo& c); bool leeBase(const std::vector<u8>& b, Base& c);
struct Pedido { int x = 0, y = 0; bool todo = true, conRelieve = true; std::shared_ptr<const Crudo> c[9]; std::shared_ptr<const Base> b, bl[3] /* las tres de al lado que tocan a esta tesela: el rio que pasa del otro lado del borde tambien manda en la orilla de aca */; std::vector<std::shared_ptr<const Base>> bv; /* las de al lado, si una pista de aterrizaje sigue en ellas */ int region = 0; };   // c[4]: la tesela; las demas, sus vecinas (o nada)
std::shared_ptr<Tesela> armaTesela(const Pedido& p);
bool triangula(const std::vector<vec2>& p, const std::vector<int>& fin, std::vector<u32>& ix);                               // poligono con agujeros: fin[k] es donde termina cada anillo
enum Lengua : u8 { L_ES, L_EN, L_FR, L_DE, L_IT, L_PT, L_JA, L_ZH, L_KO, L_AR, L_RU, L_HI, L_COUNT };                    // en que idioma estan los letreros de los negocios
struct Region { char pais[3] = "--"; bool izquierda = false, amarilla = false; u8 estilo = 0, lengua = L_EN; }; const Region& regionDe(const dvec3& dir); int regionId(const dvec3& dir); const Region& region(int id);   // costumbres del pais de la ciudad mas cercana (datos/mundo/ciudades.bin)

float neonEn(const dvec3& dir);                                                                                          // cuanto cartel luminoso hay en ese lugar (datos/mundo/neon.json), 0 a 1

struct Lugar { std::string nombre, iata, icao, ciudad; float lat = 0, lon = 0; u8 pais = 0, pob = 0; };                         // pob: 20 veces el logaritmo de la poblacion
struct Pais { std::string es, en; Region r; }; const std::vector<Pais>& paisesDelMundo(); std::vector<Lugar> lugaresDelMundo(bool aeropuertos);
double habitantes(const dvec3& dir);   // gente que tiene la ciudad o el pueblo en el que cae el punto (menos en las afueras); en el campo, casi nadie. Dice que tan altos son los edificios que el mapa trae sin altura

} // namespace ig
