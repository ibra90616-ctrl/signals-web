// Ignis — audio. Todo el sonido del juego (efectos, motores, ambientes y musica) se sintetiza en codigo: no hay archivos de sonido.
// El juego llama siempre desde el hilo principal; la mezcla corre en el hilo de audio, sin bloqueos ni reservas de memoria.
// Posiciones y velocidades en metros y m/s, en el marco fijo al cuerpo (ahi el aire esta quieto) o en cualquier marco local con Z arriba.
// Orden por cuadro: listener(), engine() y loop() por cada fuente activa, playAt()/play() cuando pasa algo, y al final update(dt).
#pragma once
#include "core/math.h"

namespace ig {
class Platform;

enum class Snd : int {
    // interfaz
    UiHover, UiClick, UiBack, UiError, UiOpen, UiTab, PartPick, PartSnap, PartDrop, PartDelete, PartRotate, Paint, Save, Achievement, Cash,
    // vuelo
    StageClick, Pyro, Pneumatic, Latch, ValveOpen, Igniter, Umbilical, ClampRelease, WaterSplash, WaterBurst, ExplosionSmall, Explosion, ExplosionBig, MetalBreak, MetalCrush, WoodCrack, PlasticPop, Clank,
    ChuteDeploy, ChuteOpen, ChuteTear, GroundHit, LegDeploy, Servo, DockContact, DockLatch, Beep, BeepHigh, Alarm, RadioIn, RadioOut, SonicBoom, DoorOpen, DoorClose, PumpBike,
    FootGrass, FootConcrete, FootMetal, FootRegolith, Jump, Breath,
    // autos
    CarDoorOpen, CarDoorClose, BlinkOn, BlinkOff, HandBrake, GearClunk, CrashLight, CrashHeavy, GlassBreak, TyreThump, SuspHit, WingFlap, ThunderNear, ThunderFar, COUNT
};
// Tipos de motor para Audio::Auto::kind.
enum MotorKind : int { MK_NAFTA = 0, MK_V12, MK_DIESEL, MK_MOTO, MK_AVION, MK_COUNT };
// Tipos de motor para Audio::Engine::kind.
enum EngineKind : int { EK_LIQUID = 0, EK_SOLID, EK_WATER, EK_COLDGAS, EK_HYDROGEN, EK_ION, EK_MODEL, EK_COUNT };
// Sonidos continuos para Audio::Loop::kind. level 0..1 = intensidad (cambia tambien el timbre), pitch 1 = normal (en ruedas y bombas: giro).
enum LoopKind : int {
    L_WIND = 0,   // aire contra el vehiculo: level = presion dinamica (1 ~ 30 kPa), pitch ~ .5 lento .. 2 supersonico
    L_REENTRY,    // plasma de reentrada: level = flujo de calor
    L_WHEELS,     // ruedas de rover sobre suelo suelto: level = carga, pitch = velocidad (1 ~ 3 m/s)
    L_PUMPS,      // bombas de carga y turbobombas en vacio
    L_VENT,       // ventilacion de tanques criogenicos
    L_FIRE, L_CRICKETS, L_BIRDS, L_SEA, L_MARS, L_VENUS,
    L_STATION,    // zumbido de estacion, capsula o base: ventiladores y bombas de aire
    L_WORKSHOP, L_RAIN,
    // agregados
    L_BREEZE,     // brisa entre arboles
    L_SPACEPORT,  // centro espacial de fondo: viento abierto, generadores, algun golpe de metal lejos
    L_CHUTE,      // tela de paracaidas flameando
    L_DELUGE,     // diluvio de la plataforma
    L_SUIT,       // respiracion y ventilador dentro del traje
    L_CRANE,      // grua, brazo o motor electrico grande: pitch = velocidad
    // ciudad y manejo
    L_CITY,       // la ciudad de fondo: transito lejano, alguna bocina, una sirena; pitch < 1: de madrugada
    L_CROWD,      // murmullo de mucha gente
    L_SCRAPE,     // chapa que raspa contra una pared o el piso
    L_ROOF,       // lluvia contra el techo, desde adentro
    L_STALL,      // chicharra de perdida de un avion
    L_JET_WATER,  // chorro de agua a presion (un hidrante roto)
    L_SURF,       // la rompiente de una playa: pitch = olas que llegaron (la fraccion dice por donde va la que viene), level = tamaño
    LOOP_COUNT
};

class Audio : NoCopy {
public:
    static Audio& get();
    bool init(Platform& p);                                                             // falso si no hay placa de sonido: el juego sigue igual y todo lo demas no hace nada
    void shutdown();                                                                    // antes de Platform::shutdown()

    void play(Snd s, float vol = 1, float pitch = 1, float pan = 0);                     // sin posicion (interfaz)
    // Con posicion: retardo por la velocidad del sonido, atenuacion y absorcion del aire por distancia. En el vacio solo se oye lo que esta sobre la propia nave.
    void playAt(Snd s, const dvec3& pos, float vol = 1, float pitch = 1, double delay = 0);
    void playAt(Snd s, const dvec3& pos, const dvec3& vel, float vol = 1, float pitch = 1, double delay = 0);   // igual, con la fuente en movimiento

    struct Listener {
        dvec3 pos, fwd{0, 1, 0}, up{0, 0, 1}, vel; float air = 1, c = 340;               // air: densidad relativa del aire (1 = Tierra a nivel del mar, 0 = vacio); c: velocidad del sonido m/s
        bool inside = false; float muffle = 0;                                           // inside: cabina o traje; muffle 0..1: apagado extra (casco, bajo el agua)
        // opcionales
        float room = 0;                                                                  // 0 a cielo abierto .. 1 hangar o taller: reverberacion
        float h = 1.7f; dvec3 zen{0, 0, 0};                                              // altura del oido sobre el suelo (reflexion del suelo) y vertical del lugar (cero = se deduce sola)
        float pared[2] = {0, 0};                                                         // calle: metros hasta los edificios de la izquierda y de la derecha (0 = no hay): los autos rebotan ahi
        float craft = 40;                                                                // radio de la nave propia: en el vacio, lo que suena mas cerca que esto se oye por la estructura
    };
    void listener(const Listener& l);

    // Motor encendido: llamar cada cuadro mientras empuja; si deja de llegar se apaga con suavidad. Motores vecinos del mismo tipo se juntan solos en una fuente mas grande.
    // dir: sentido en que sale el chorro (unitario). attached: es de la nave donde va el oyente (suena sin retardo y tambien por la estructura).
    struct Engine { u64 key = 0; dvec3 pos, vel, dir{0, 0, -1}; float thrust = 0 /*N*/, throttle = 1, de = 1 /*diametro de salida m*/, ve = 2800 /*m/s*/; int kind = EK_LIQUID; bool attached = false; };
    void engine(const Engine& e);

    // Autos, motos, camiones y aviones a helice: llamar cada cuadro por cada uno que se oiga (se oyen los 14 mas fuertes).
    struct Auto {
        u64 key = 0; int kind = MK_NAFTA; dvec3 pos, vel, ade{0, 1, 0}; float rpm = 0, carga = 0 /* -1..1: fuerza del motor respecto de la maxima a esas vueltas */, gas = 0; bool propio = false /* el que maneja el jugador */; float apoya = 1 /* cuanto pisan sus gomas */, chirrido = 0, chF = 1 /* tono del chirrido */, mojado = 0, boc = 0 /* bocina */, arranca = 0 /* burro de arranque */; int piso = 0 /* 0 asfalto, 1 grava, 2 tierra o pasto, 3 adoquin */;
    };
    void coche(const Auto& a);

    // Sonido continuo: llamar cada cuadro. ui = true: envolvente, sin posicion (ambientes); si no, suena desde pos.
    struct Loop { u64 key = 0; int kind = L_WIND; dvec3 pos; float level = 1, pitch = 1; bool ui = false; };
    void loop(const Loop& l);

    // Cuerpo rapido (con o sin motor): llamar cada cuadro. Cuando el cono de Mach barre al oyente suena solo el estampido en N, con el retardo y la duracion que le tocan por su largo (m).
    void fastBody(u64 key, const dvec3& pos, const dvec3& vel, float len);

    enum class Track { None, Menu, Neighborhood, Workshop, Industry, Launch, Ascent, Orbit, Moon, Mars, Venus, Mercury, Triumph, Failure };
    static constexpr int TRACKS = 14;
    void music(Track t, float fade = 3);                                                // repetir el mismo tema no lo reinicia. Triumph suena una vez (33 s) y vuelve solo el tema que habia; Failure suena una vez (21 s) y deja silencio
    void intensity(float k);                                                            // 0..1, opcional: suma o quita capas (cuenta regresiva, ascenso). Negativo = automatico

    float volMaster = 1, volSfx = 1, volMusic = .8f, volUi = .9f, volAmb = 1;           // 0..1, curva de oido (0,5 = -12 dB)
    void pause(bool on);                                                                // congela el mundo (efectos, motores, ambientes); interfaz y musica siguen
    void stopWorld();                                                                   // corta con suavidad todo lo del mundo (al salir de un vuelo)
    void update(float dt);                                                              // una vez por cuadro, al final

    bool ready() const; float progress() const;                                          // los sonidos se sintetizan en segundo plano al arrancar (progress 0..1); lo que falta se saltea sin error
    struct Stats { float cpu = 0, cpuMax = 0, peak = 0, rms = 0; int voices = 0, engines = 0, loops = 0, notes = 0, dropped = 0; };   // cpu: fraccion de un nucleo; niveles en dBFS
    Stats stats() const;

    // Sin placa de sonido (herramienta de medicion): mismo camino que en el juego, pero lo tira el que llama.
    bool initOffline(int threads = 2); void render(float* stereo, int frames);
    static const char* name(Snd s); static const char* name(Track t); static const char* loopName(int kind); static const char* engineName(int kind);
private:
    Audio() = default; ~Audio();
    struct Impl; Impl* d_ = nullptr;
};

} // namespace ig
