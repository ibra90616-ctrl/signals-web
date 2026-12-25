// Ignis — musica generada en vivo. instrumentos.cpp fabrica los instrumentos al arrancar, temas.cpp trae los temas escritos nota por nota
// y esta clase los toca en el hilo de audio con humanizacion, capas por intensidad y reverberacion propia.
#pragma once
#include "audio/audio.h"
#include "audio/banco.h"

namespace ig::snd {

enum Inst : int { I_PIANO, I_GUITAR, I_BASS, I_EP, I_STR, I_CHOIR, I_HORN, I_GLASS, I_SAW, I_SUB, I_CEL, I_KAL, I_MAR, I_CRY, I_QUENA, I_TIMP,
    I_BOMBO, I_ARO, I_TAIKO, I_SNARE, I_SHAKER, I_TICK, I_BLOCK, I_SWELL, I_CRASH, I_KICK, I_HAT, I_ANVIL, I_GONG, I_SAMPLED,
    I_STAC = I_SAMPLED, I_LEAD, INST };                     // I_STAC e I_LEAD usan las muestras de I_STR e I_HORN con otra articulacion
struct InstDef {
    int src; int z0, dz, nz, var, tab;                      // muestras: primera nota, paso y cantidad de zonas, variantes; tab: 0 muestra, 1 tabla en bucle, 2 tabla leida en dos puntos (estereo ancho)
    float lv, att, dec, sus, rel, fc, fv, kt, send;         // nivel dB; envolvente s; corte Hz, cuanto lo abre la fuerza (octavas) y la altura; envio
    float vd = 0, vr = 5, vw = .3f, q = 0, fe = 0, fd = .2f, spr = 0;   // vibrato: cents, Hz, demora; filtro resonante: q, apertura (octavas) y caida; reparto izquierda-derecha por altura
};
extern const InstDef INSTR[INST];
void renderInst(int in, int zone, int var, Buf& L, Buf& R, bool& loop);     // R vacio = mono

struct Ev { float t, d, m, v, g, pan; u8 in, lay, rep, mel; };  // tiempo y duracion en pulsos, nota MIDI, fuerza 0..1 (timbre y volumen), nivel de la parte dB; lay: capa de intensidad; rep: 0 siempre, 1 solo vueltas impares, 2 solo pares; mel: es melodia
struct Song { float bpm = 90, len = 0, loop = 0, gain = 0, t60 = 2.4f, hz = 4500, wet = 1, hum = 1; float bar = 4; bool once = false; u32 need = 0; std::vector<Ev> ev;
    struct Ch { float t = 0, d = 0; int root = 0, bass = 0, n = 0; int pc[6]{}, w[6]{}; }; std::vector<Ch> ch; };   // acordes, para la conduccion de voces y para revisar las melodias; w: importancia de cada nota
const Song* songs();                                        // uno por Audio::Track, armados la primera vez que se piden

class Music {
public:
    Music(); ~Music(); void init(Bank& b); void play(int track, float fade); void mood(float k) { mood_ = k; } void clear(); int notes() const { return active_; } bool done() const { return !dk_[cur_].run; } void duck(float g) { duck_ = g; }
    void render(float* L, float* R);                        // un bloque
private:
    static constexpr int NV = 112, MZ = 24; struct V { const Clip* c = nullptr; u64 p = 0, q = 0, inc = 0; int wait = 0, hold = 0, st = 0, in = 0, deck = 0, lay = 0, age = 0; float e = 0, g = 0, gl = 0, gr = 0, gs = 0, fc = 8000, vp = 0, out = 0; f4 z1 = _mm_setzero_ps(), z2 = _mm_setzero_ps(); Svf s1; }; V v_[NV];
    struct Deck { int tr = 0; float x = 0, dx = 0, g = 0; double beat = 0; size_t i = 0; int rep = 0; bool run = false, end = false; float rub = 0; } dk_[2]; int cur_ = 0;
    std::atomic<const Clip*> z_[I_SAMPLED][MZ][2]{}; Rnd r_{5}; Wander wr_; Reverb rv_; Bus in_, out_; One air_[2]; float mood_ = -1, lg_[4]{1, 1, 1, 1}, t60_ = 2.4f, hz_ = 4500, duck_ = 1, dg_ = 1; int active_ = 0;
    bool have(u32 need) const; void trigger(const Ev& e, int deck, int delay); void voice(V& v);
};

} // namespace ig::snd
