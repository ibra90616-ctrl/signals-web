// Temas: acordes, melodias y arreglos escritos a mano. Cada tema se arma una sola vez como lista de notas ordenada; el hilo de audio solo la lee.
// Un motivo une todo el juego: quinta, tonica, segunda, tercera, quinta (la-re-mi-fa#-la en re mayor). Aparece completo en el menu, el ascenso y el triunfo,
// en menor en la cuenta regresiva y en Marte, estirado en orbita y cortado a la mitad, como una pregunta, en el fracaso.
#include "audio/musica.h"

namespace ig::snd {
namespace {

using Ch = Song::Ch; using std::vector;
int letter(const char*& p) { static const int S[7] = {9, 11, 0, 2, 4, 5, 7}; int k = S[*p++ - 'A']; for (; *p == '#' || *p == 'b'; p++) k += *p == '#' ? 1 : -1; return k; }
struct Qual { const char* n; vector<int> iv; };
const Qual* quality(const std::string& q) {
    static const Qual Q[] = {{"", {0, 4, 7}}, {"m", {0, 3, 7}}, {"5", {0, 7}}, {"6", {0, 4, 7, 9}}, {"m6", {0, 3, 7, 9}}, {"7", {0, 4, 7, 10}}, {"maj7", {0, 4, 7, 11}}, {"m7", {0, 3, 7, 10}}, {"9", {0, 4, 7, 10, 2}}, {"maj9", {0, 4, 7, 11, 2}}, {"m9", {0, 3, 7, 10, 2}},
        {"add9", {0, 4, 7, 2}}, {"madd9", {0, 3, 7, 2}}, {"69", {0, 4, 7, 9, 2}}, {"sus2", {0, 2, 7}}, {"sus4", {0, 5, 7}}, {"7sus4", {0, 5, 7, 10}}, {"9sus4", {0, 5, 7, 10, 2}}, {"m7b5", {0, 3, 6, 10}}, {"dim7", {0, 3, 6, 9}}, {"maj7#11", {0, 4, 7, 11, 6}}, {"7b9", {0, 4, 7, 10, 1}}, {"m11", {0, 3, 7, 10, 5}}};
    for (auto& x : Q) if (q == x.n) return &x; fprintf(stderr, "acorde desconocido: %s\n", q.c_str()); return Q;
}
vector<Ch> chords(const char* p, float bar) { // "D G/B Em7:2 A7sus4:2": sin duracion vale un compas
    vector<Ch> r; float t = 0; while (*p) { if (*p == ' ' || *p == '|') { p++; continue; } Ch c; c.root = (letter(p) + 12) % 12; std::string q; while (*p && *p != ' ' && *p != ':' && *p != '/') q += *p++; c.bass = c.root; if (*p == '/') { p++; c.bass = (letter(p) + 12) % 12; } c.d = bar; if (*p == ':') { char* e; c.d = strtof(p + 1, &e); p = e; }
        for (int i : quality(q)->iv) { c.pc[c.n] = (c.root + i) % 12; c.w[c.n++] = i == 3 || i == 4 ? 12 : i == 5 ? 10 : i == 0 ? 3 : i == 7 ? 2 : 7; } c.t = t; t += c.d; r.push_back(c); } return r;
}
vector<int> voicing(const Ch& c, int n, int lo, int hi, const vector<int>& pv) { // conduccion de voces: la disposicion que menos se mueve, sin perder tercera ni septima y sin amontonar abajo
    vector<int> k, best; for (int m = lo; m <= hi; m++) for (int i = 0; i < c.n; i++) if (m % 12 == c.pc[i]) { k.push_back(m); break; } int K = (int)k.size(); n = minv(n, K); float bc = 1e9f; if (n <= 0) return best; bool same = (int)pv.size() == n, big = false; for (int i = 0; i < c.n; i++) big |= (c.pc[i] - c.root + 12) % 12 == 11;   // con septima mayor la fundamental la toca solo el bajo
    for (u32 b = (1u << n) - 1; b < (1u << K);) {
        int x[8], j = 0; for (int i = 0; i < K; i++) if (b >> i & 1) x[j++] = k[(size_t)i]; float f = 0, mean = 0; for (int i = 0; i < n; i++) { mean += (float)x[i]; if (same) f += std::fabs((float)(x[i] - pv[(size_t)i])); } f += std::fabs(mean / (float)n - .5f * (float)(lo + hi)) * (same ? .35f : 1.5f);
        for (int i = 1; i < n; i++) { int g = x[i] - x[i - 1]; f += g == 1 ? 6.f : g == 2 ? 1.2f : g > 9 ? (float)(g - 9) : 0.f; if (x[i - 1] < 48 && g < 5) f += 5; for (int j = 0; j < i; j++) if (x[i] - x[j] == 13) f += 9; if (big && x[i] % 12 == c.root) f += 7; } if (big && x[0] % 12 == c.root) f += 7; for (int q = 0; q < c.n; q++) { int h = 0; for (int i = 0; i < n; i++) h += x[i] % 12 == c.pc[q]; if (!h) f += (float)c.w[q]; else if (h > 1) f += (c.w[q] > 6 ? 3.5f : 1.2f) * (float)(h - 1); }
        if (f < bc) { bc = f; best.assign(x, x + n); } u32 u = b & (~b + 1), v = b + u; b = v | (((v ^ b) / u) >> 2);
    } return best;
}
struct Rg { int n, lo, hi, blo, bhi; };                     // voces y registro del acorde; registro del bajo

struct Bd {
    Song& s; float o = 0, len = 0, w0 = 0, w1 = 1e9f; vector<Ch> c; u8 lay = 0, rep = 0;
    Bd(Song& q, float bpm, float bar, float gain, float t60, float hz, float wet = 1) : s(q) { s.bpm = bpm; s.bar = bar; s.gain = gain; s.t60 = t60; s.hz = hz; s.wet = wet; }
    float sb(float sec) const { return sec * s.bpm / 60; }  // segundos a pulsos
    void sec(const char* pr) { o += len; c = chords(pr, s.bar); len = 0; for (auto& x : c) { x.t += o; len += x.d; s.ch.push_back(x); } }
    Bd& win(float a, float b = 1e9f) { w0 = a; w1 = b; return *this; }           // la parte que sigue suena solo en ese tramo de la seccion (pulsos)
    Bd& on(int r) { rep = (u8)r; return *this; }            // 1 solo en vueltas impares, 2 solo en pares
    bool in(float t) const { return t - o >= w0 - 1e-3f && t - o < w1 - 1e-3f; } void done() { w0 = 0; w1 = 1e9f; rep = 0; }
    void ev(int i, float t, float d, float m, float v, float g, float pan, bool mel = false) { if (in(t)) s.ev.push_back({t, d, m, v, g, pan, (u8)i, lay, rep, mel}); }
    static bool acc(const char*& p, float& a) { if (*p == '!') { a *= 1.28f; p++; return true; } if (*p == '_') { a *= .72f; p++; return true; } return false; }
    // Melodia: "E5:1.5 F#5:.5 A5:2 r:1". La duracion se hereda, + junta notas, ! acentua, _ suaviza. tr: transporte; leg: ligadura
    void mel(int i, const char* p, float v, float g, float pan = 0, int tr = 0, float leg = .98f) {
        float t = o, d = 1; const float ph = s.bar * 4; while (*p) { if (*p == ' ' || *p == '|') { p++; continue; } int n[8], k = 0; float a = 1; if (*p == 'r') p++; else for (;;) { int l = letter(p); n[k++] = l + 12 * (*p++ - '0' + 1) + tr; if (*p != '+') break; p++; } while (acc(p, a)) {} if (*p == ':') { char* e; d = strtof(p + 1, &e); p = e; }
            float x = std::fmod(t - o, ph) / ph, b = std::fmod(t - o, s.bar); a *= .93f + .11f * std::sin(PIf * x) + (b < .01f ? .05f : 0.f); for (int j = 0; j < k; j++) ev(i, t + sb(.009f) * (float)j, d * leg, (float)n[j], v * a * (1 + .006f * (float)(n[j] - 69)), g, pan, true); t += d; }
        if (std::fabs(t - o - len) > .01f && t - o > len) fprintf(stderr, "melodia mas larga que la seccion: %g de %g (compas %g)\n", t - o, len, o / s.bar); done();
    }
    // Acordes sostenidos: las notas comunes entre acordes no se vuelven a atacar
    void pad(int i, int n, int lo, int hi, float v, float g, float sp = .25f, float mx = 1e9f) {
        vector<int> pv; vector<std::pair<int, size_t>> op; for (auto& x : c) { auto k = voicing(x, n, lo, hi, pv); vector<std::pair<int, size_t>> nw; if (in(x.t)) for (size_t j = 0; j < k.size(); j++) { bool tie = false; for (auto& q : op) if (q.first == k[j] && s.ev[q.second].d + x.d <= mx) { s.ev[q.second].d += x.d; nw.push_back(q); tie = true; break; } if (!tie) { ev(i, x.t, x.d, (float)k[j], v, g + 3, sp * (k.size() > 1 ? (float)j / (float)(k.size() - 1) * 2 - 1 : 0)); nw.push_back({k[j], s.ev.size() - 1}); } } op = nw; pv = k; } done();
    }
    // Figuras sobre el acorde: "b 2 3 4 3 2". Numeros: voces de abajo hacia arriba; b bajo, o su octava, f quinta, t tercera, a nota de paso al bajo que sigue; . silencio. ring: cuanto suenan (0 = hasta que cambia el acorde). pan >= 1: va y viene con ancho pan - 1
    void arp(int i, const char* pat, float step, Rg q, float v, float g, float pan = 0, float ring = 0, float roll = 0) {
        vector<std::string> tk; std::string u; for (const char* p = pat;; p++) if (*p == ' ' || !*p || *p == '|') { if (!u.empty()) tk.push_back(u); u.clear(); if (!*p) break; } else u += *p; vector<int> pv; int pb = -1;
        for (size_t h = 0; h < c.size(); h++) {
            const Ch& x = c[h]; vector<int> k = voicing(x, q.n, q.lo, q.hi, pv); if (q.n) pv = k; auto low = [&](const Ch& y, int near) { int bst = -1; float bc = 1e9f; for (int m = q.blo; m <= q.bhi; m++) if (m % 12 == y.bass) { float f = std::fabs((float)(m - (near < 0 ? (q.blo + q.bhi) / 2 : near))) + (near >= 0 ? .3f * std::fabs((float)(m - (q.blo + q.bhi) / 2)) : 0.f); if (f < bc) { bc = f; bst = m; } } return bst; }; int bs = q.blo ? low(x, pb) : -1; if (bs >= 0) pb = bs;
            int N = (int)std::ceil(x.d / step - 1e-3f); for (int n = 0; n < N; n++) {
                const std::string& w = tk[(size_t)n % tk.size()]; float t = x.t + (float)n * step, a = 1; const char* p = w.c_str(); int nn = 0; float ps = std::fmod(t - o + 1e-3f, s.bar), fr = ps - std::floor(ps); float mt = ps < .01f ? 1.f : fr < .01f ? .93f : std::fabs(fr - .5f) < .02f ? .85f : .78f; float d = ring > 0 ? ring : x.t + x.d - t;
                while (*p) { if (*p == '.') { p++; continue; } if (acc(p, a)) continue; int m = -1; char z = *p++; if (z >= '1' && z <= '9') { if ((size_t)(z - '1') < k.size()) m = k[(size_t)(z - '1')]; } else if (z == 'b') m = bs; else if (z == 'o') m = bs + 12; else if (z == 'f' || z == 't') { int best = -1; for (int j = bs + 2; j <= bs + 13; j++) { int iv = (j - x.root + 144) % 12; if ((z == 'f' && (iv == 7 || iv == 6)) || (z == 't' && (iv == 3 || iv == 4))) for (int e = 0; e < x.n; e++) if (x.pc[e] == j % 12) best = best < 0 ? j : best; } m = best < 0 ? bs + 12 : best; } else if (z == 'a') { int nx = low(c[(h + 1) % c.size()], bs); m = nx == bs ? bs + 7 : nx + (nx > bs ? -2 : 2); }
                    if (m >= 0) ev(i, t + sb(roll) * (float)nn++, d, (float)m, v * a * mt, g, pan >= 1 ? (n & 1 ? pan - 1 : 1 - pan) : pan); }
            }
        } done();
    }
    // Percusion: un caracter por paso. X x o - , de fuerte a suave; . silencio
    void hits(int i, const char* pat, float step, float v, float g, float pan = 0, float m = 60) {
        std::string k; for (const char* p = pat; *p; p++) if (*p != ' ' && *p != '|') k += *p; int N = (int)std::ceil(len / step - 1e-3f); for (int n = 0; n < N; n++) { char z = k[(size_t)n % k.size()]; float a = z == 'X' ? 1.2f : z == 'x' ? 1.f : z == 'o' ? .78f : z == '-' ? .58f : z == ',' ? .4f : 0.f; if (a > 0) ev(i, o + (float)n * step, step, m, v * a, g, pan); } done();
    }
    void one(int i, float t, float d, float m, float v, float g, float pan = 0) { ev(i, o + t, d, m, v, g, pan); done(); }       // una nota suelta
    void rise(int i, float t, float d, float step, float m, float v0, float v1, float g, float pan = 0) { int n = (int)(d / step); for (int k = 0; k < n; k++) ev(i, o + t + (float)k * step, step * .6f, m, (v0 + (v1 - v0) * (float)k / (float)n) * (k % 2 ? .88f : 1.f), g, pan); done(); }   // redoble que crece
    void swell(float t, float g, float v = .8f) { ev(I_SWELL, o + t - sb(3.4f), 9, 60, v, g, 0); done(); }                        // platillo que crece y llega al maximo en t
    void ramp(int i, float a, float b, float v0, float v1) { for (auto& e : s.ev) if (e.in == i && e.t - o >= a - .01f && e.t - o < b) e.v *= v0 + (v1 - v0) * (e.t - o - a) / (b - a); }
    void fin(float loop) { s.len = o + len; s.loop = loop; std::stable_sort(s.ev.begin(), s.ev.end(), [](const Ev& a, const Ev& b) { return a.t < b.t; }); while (!s.ev.empty() && s.ev[0].t < 0) { s.ev.erase(s.ev.begin()); } for (auto& e : s.ev) s.need |= 1u << INSTR[e.in].src; }
};

// ---------- Menu: re mayor, el motivo entero. Piano de fieltro, cuerdas, trompa ----------
void menu(Song& q) {
    Bd b(q, 72, 4, 6, 3.2f, 4200); const Rg P{4, 50, 67, 36, 47}, B{0, 0, 0, 36, 47};
    b.sec("Dadd9 G6/D Dadd9 G6/D"); b.arp(I_PIANO, "b 2 3 4 3 2 3 2", .5f, P, .42f, -5); b.win(8).pad(I_STR, 3, 53, 69, .35f, -15); b.mel(I_PIANO, "r:15 A4:.5 D5", .6f, 0);
    b.sec("D G Em7 A7sus4:2 A7:2 Bm7 G Em7:2 A7:2 D"); b.arp(I_PIANO, "b 2 3 4 3 4 3 2", .5f, P, .43f, -5); b.pad(I_STR, 3, 53, 69, .36f, -14);
    b.mel(I_PIANO, "E5:1.5 F#5:.5 A5:2 | B5:1.5 A5:.5 F#5:1 D5 | G5:1.5 F#5:.5 E5:1 D5 | E5:2 r:1 A4:.5 D5 | E5:1.5 F#5:.5 A5:2 | D6:1.5 B5:.5 A5:1 F#5 | G5:1.5 F#5:.5 E5:1 C#5 | D5:3 A4:.5 D5", .68f, 0);
    b.sec("D G Em7 A7sus4:2 A7:2 Bm7 G Em7:2 A7:2 D"); b.arp(I_PIANO, "b 2 3 4 3 4 3 2", .5f, P, .46f, -5); b.pad(I_STR, 4, 55, 74, .42f, -14); b.arp(I_STR, "b", 4, B, .45f, -9);
    b.mel(I_PIANO, "E5:1.5 F#5:.5 A5:1 F#5:.5 A5 | B5:1.5 A5:.5 F#5:1 D5 | G5:1 A5:.5 G5 F#5:1 E5 | E5:2 r:1 A4:.5 D5 | E5:1.5 F#5:.5 A5:1 F#5:.5 A5 | D6:1.5 B5:.5 A5:1 B5 | G5:1.5 F#5:.5 E5:1 C#5 | D5:4", .72f, 0);
    b.mel(I_STR, "A3:2 F#3 | G3 B3 | B3 G3 | D4 C#4 | D4 B3 | B3 D4 | B3 G3 | F#3:4", .55f, -6, -.3f);
    b.sec("Bm7 Gmaj7 D/F# A Em7 F#m7 Gmaj7 A7sus4:2 A7:2"); b.arp(I_PIANO, "b 2 3 4 3 4 3 2", .5f, P, .44f, -6); b.pad(I_STR, 4, 55, 74, .45f, -13); b.pad(I_CHOIR, 3, 57, 72, .45f, -15); b.arp(I_STR, "b", 4, B, .5f, -8);
    b.mel(I_LEAD, "r:.5 F#4 B4:1.5 A4:.5 F#4:1 | r:.5 F#4 B4:1.5 A4:.5 D5:1 | r:.5 A4 D5:1.5 C#5:.5 A4:1 | E5:1 C#5 A4:2 | r:.5 E4 G4:1.5 A4:.5 B4:1 | r:.5 F#4 A4:1.5 B4:.5 C#5:1 | D5:2 B4:1 D5 | E5:2 C#5", .62f, -2, .12f);
    b.mel(I_PIANO, "r:12 | r:2 E6:.5 C#6 A5:1 | r:12 | r:3 A4:.5 D5", .5f, -2); b.swell(32, -13);
    b.sec("D/F# Gmaj7 Em7 A7sus4:2 A7:2 Bm7 Gmaj7 Em7:2 A7:2 Bb:2 C:2"); b.arp(I_PIANO, "b 2 3 4 3 4 3 2", .5f, P, .5f, -5); b.pad(I_STR, 4, 55, 74, .5f, -12); b.pad(I_CHOIR, 4, 55, 74, .5f, -14); b.arp(I_STR, "b", 4, B, .55f, -7); b.arp(I_SUB, "b", 4, B, .5f, -10);
    const char* A3 = "E5:1.5 F#5:.5 A5:1 F#5:.5 A5 | B5:1.5 A5:.5 F#5:1 D5 | G5:1 A5:.5 G5 F#5:1 E5 | E5:2 r:1 A4:.5 D5 | E5:1.5 F#5:.5 A5:1 F#5:.5 A5 | D6:1.5 B5:.5 A5:1 B5 | G5:1.5 F#5:.5 E5:1 C#5 | D5:3 r:1"; b.mel(I_PIANO, A3, .78f, 0); b.mel(I_PIANO, A3, .5f, -5, 0, -12); b.win(0, 8).mel(I_CEL, A3, .5f, -9, 0, 12); b.win(16, 24).mel(I_CEL, A3, .5f, -9, 0, 12);
    b.mel(I_STR, "A5:4 | B5:2 D6 | B5:4 | A5:2 G5 | F#5:4 | D6:2 B5 | B5 G5 | F5 G5", .55f, -7, .3f); b.one(I_CRASH, 0, 8, 60, .45f, -13); b.rise(I_TIMP, 26, 2, .125f, 45, .2f, .5f, -9); b.one(I_TIMP, 28, 2, 46, .6f, -7); b.one(I_TIMP, 30, 2, 48, .65f, -7); b.mel(I_CEL, "r:31 A5:.5 D6", .5f, -5);
    b.sec("D Gm6/D D Gm6/D Bm7 Gmaj7 A7sus4 A7sus4"); b.arp(I_PIANO, "b . 2 3 4 . 3 .", .5f, P, .42f, -5); b.pad(I_GLASS, 3, 57, 76, .4f, -13); b.win(16).pad(I_STR, 3, 53, 69, .36f, -14); b.one(I_TIMP, 0, 4, 38, .5f, -9);
    b.mel(I_CEL, "E6:1.5 F#6:.5 A6:2 | Bb5:1.5 A5:.5 G5:2 | r:4 | Bb5:1.5 A5:.5 G5:1 E5 | r:8 | r:2 F#6:.5 E6 D6:1 | r:4", .55f, -4); b.mel(I_PIANO, "r:8 | E5:1.5 F#5:.5 A5:2 | r:4 | D5:1.5 E5:.5 F#5:2 | F#5:1 A5 D6:2 | B5:2 A5 | E5:3 A4:.5 D5", .6f, 0);
    b.fin(16);
}

// ---------- Barrio: sol mayor en seis por ocho, con aire de zamba. Guitarra, piano suave, quena, bombo ----------
void barrio(Song& q) {
    Bd b(q, 84, 3, 5, 1.9f, 4600, .8f); const Rg G{4, 50, 67, 40, 51}, B{0, 0, 0, 31, 43}; const char *BO = "..o.x.", *AR = "x..-..|x..-.,";
    b.sec("G D/F# Em7 Cadd9"); b.arp(I_GUITAR, "b 2 3 4 3 2", .5f, G, .5f, -3, -.2f);
    b.sec("G D/F# Em7 Bm7 C G/B Am7 D7sus4:1.5 D7:1.5"); b.arp(I_GUITAR, "b 2 3 4 3 2", .5f, G, .44f, -6, -.35f);
    b.mel(I_GUITAR, "r:.5 D4 G4 A4 B4:1 | D5:1.5 B4:.5 A4:1 | r:.5 E4 G4 A4 B4:1 | D5:1.5 A4:.5 F#4:1 | r:.5 E4 G4 B4 C5:1 | D5 B4 G4 | A4:1.5 B4:.5 C5:1 | A4:1.5 G4:.5 F#4:1", .7f, 0, .25f, 0, 1.5f);
    b.sec("G D/F# Em7 Bm7 C G/B Am7:1.5 D7:1.5 G"); b.arp(I_GUITAR, "b 2 3 4 3 2", .5f, G, .46f, -6, -.35f); b.arp(I_BASS, "b . . . f .", .5f, B, .55f, -6, 0, 1.4f); b.hits(I_BOMBO, BO, .5f, .5f, -11, .1f); b.hits(I_ARO, AR, .5f, .4f, -18, .3f); b.pad(I_STR, 3, 55, 71, .35f, -17);
    b.mel(I_GUITAR, "r:.5 D4 G4 A4 B4:1 | D5:1.5 B4:.5 A4:1 | r:.5 E4 G4 B4 E5:1 | D5:1.5 B4:.5 F#4:1 | r:.5 E4 G4 B4 E5:1 | D5:1.5 B4:.5 G4:1 | C5 B4:.5 A4 F#4:1 | G4:2 r:1", .72f, 0, .25f, 0, 1.5f); b.mel(I_PIANO, "r:3 | r:2 F#5:.5 A5 | B5:3 | r:3 | r:2 G5:.5 B5 | D6:3 | r:3 | r:1 D5:.5 G5 B5:1", .42f, -5);
    b.sec("Em7 D C G/B Am7 Bm7 Cmaj7 D7sus4:1.5 D7:1.5"); b.arp(I_GUITAR, "b 2 3 4 3 2", .5f, G, .48f, -6, -.35f); b.arp(I_BASS, "b . . . f .", .5f, B, .58f, -6, 0, 1.4f); b.hits(I_BOMBO, BO, .5f, .55f, -10, .1f); b.hits(I_ARO, AR, .5f, .45f, -17, .3f); b.pad(I_STR, 4, 55, 74, .42f, -15);
    { const char* M = "B4:1 E5:1.5 F#5:.5 | G5 F#5 D5:2 | C5:1 E5:1.5 G5:.5 | F#5 E5 D5:2 | C5:1 E5 A5 | F#5:1.5 E5:.5 D5:1 | E5 G5 B5 | A5:1.5 G5:.5 F#5:1"; b.on(1).mel(I_QUENA, M, .6f, -3, .1f); b.on(2).mel(I_PIANO, M, .62f, 0); b.on(2).mel(I_STR, M, .5f, -7, .2f, -12); }
    b.sec("G D/F# Em7 Bm7 C G/B Am7:1.5 D7:1.5 G"); b.arp(I_GUITAR, "b 2 34 2 3 2", .5f, G, .5f, -6, -.35f); b.arp(I_BASS, "b . . . f a", .5f, B, .6f, -6, 0, 1.f); b.hits(I_BOMBO, "X.o.x.|..o.xo", .5f, .5f, -10, .1f); b.hits(I_ARO, AR, .5f, .45f, -17, .3f); b.pad(I_STR, 4, 55, 74, .42f, -15);
    b.mel(I_PIANO, "r:.5 D5 G5 A5 B5:1 | D6:1.5 B5:.5 A5:1 | r:.5 E5 G5 B5 E6:1 | D6:1.5 B5:.5 F#5:1 | r:.5 E5 G5 B5 E6:1 | D6:1.5 B5:.5 G5:1 | C6 B5:.5 A5 F#5:1 | G5:2 r:1", .62f, -1); b.mel(I_QUENA, "r:3 | A4:1.5 D5 | B4:3 | r:1 D5 B4 | G4:1.5 C5 | B4:3 | E5:1.5 C5 | B4:2 r:1", .45f, -7, -.1f);
    b.sec("Cmaj7 Bm7 Am7 Gmaj7 Cmaj7 Bm7 Am9 D7sus4"); b.arp(I_PIANO, "b 2 3 4 . .", .5f, {4, 52, 67, 36, 47}, .38f, -6); b.win(12).pad(I_STR, 3, 55, 71, .35f, -16); b.arp(I_GUITAR, ". . . . 4 3", .5f, {4, 55, 72, 0, 0}, .4f, -8, -.3f);
    b.mel(I_PIANO, "G5:2 E5:1 | F#5:3 | E5:2 C5:1 | D5:3 | E5:1 G5 B5 | A5:1.5 F#5 | G5:1 E5 C5 | D5:3", .56f, 0);
    b.sec("G Cadd9 G D7sus4"); b.arp(I_GUITAR, "b 2 3 4 3 2", .5f, G, .5f, -4, -.2f); b.win(6).hits(I_BOMBO, BO, .5f, .4f, -12, .1f);
    b.fin(12);
}

// ---------- Taller: pulso tibio en mi menor, para trabajar sin que moleste. Kalimba, piano electrico, pulsos analogicos ----------
void taller(Song& q) {
    Bd b(q, 100, 4, 3.5f, 1.8f, 4200, .8f); const Rg E{4, 52, 69, 0, 0}, B{0, 0, 0, 28, 40}; const char *K1 = "E5:.5 B4 F#5 G5 r B4 D5 B4 | E5 B4 G5 E5 r E5 D5 B4 | D5 B4 G5 D5 r B4 D5 A4 | D5 A4 F#5 D5 r A4 B4 A4", *K2 = "r:.5 E5 G5 A5 r C5 E5 B4 | r F#5 A5 F#5 r D5 E5 D5 | r B4 D5 F#5 r A4 B4 D5 | r G5 E5 D5 r B4 D5 E5 | r E5 G5 B5 r D5 E5 G5 | r F#5 A5 F#5 r D5 F#5 D5 | r E5 G5 E5 r C5 E5 G5 | r E5 F#5 B5 r D#5 F#5 A5";
    auto kal = [&](const char* k, float v, float g) { for (int i = 0; i < 2; i++) { float o = b.o; b.o += (float)i * 16; b.mel(I_KAL, k, v, g, .42f, 0, 2); b.o = o; } }; auto beat = [&](float g) { b.hits(I_KICK, "x.....o...x.....", .25f, .7f, g - 5); b.hits(I_BLOCK, "....-.......-...", .25f, .4f, g - 17, .2f, 55); b.hits(I_HAT, "x.-.x.-.x.-.x.-,", .25f, .5f, g - 20, -.4f); b.hits(I_SHAKER, ",-x-", .25f, .5f, g - 21, .5f); };
    b.sec("Em7 Cmaj7 G D/F#"); b.mel(I_KAL, K1, .5f, -5, .42f, 0, 2); b.win(8).pad(I_EP, 3, 52, 67, .4f, -10); b.win(8).hits(I_SHAKER, ",-x-", .25f, .4f, -22, .35f);
    b.sec("Em7 Cmaj7 G D/F# Em7 Cmaj7 G D/F#"); kal(K1, .5f, -6); b.arp(I_EP, "1234 . . . . 234_ . . . . 1234_ . . . . .", .25f, E, .5f, -9, -.35f, .9f, .006f); b.arp(I_BASS, "b . . . . . b_ . . . f . . . a .", .25f, B, .62f, -5, 0, .7f); beat(0);
    b.sec("Em7 Cmaj7 G D/F# Em7 Cmaj7 G D/F#"); kal(K1, .42f, -8); b.arp(I_EP, "1234 . . . . 234_ . . . . 1234_ . . . . .", .25f, E, .5f, -10, -.35f, .9f, .006f); b.arp(I_BASS, "b . . . . . b_ . . . f . . . a .", .25f, B, .64f, -5, 0, .7f); beat(0); b.arp(I_SAW, "1 3 2 4 3 2 4 3", .25f, {4, 52, 69, 0, 0}, .4f, -14, 1.6f, .2f); b.pad(I_STR, 3, 57, 72, .35f, -17);
    { const char* M = "r:1 B4:.5 D5 E5:1.5 D5:.5 | E5:1 G5:1.5 F#5:.5 E5:1 | D5:2.5 B4:.5 A4 B4 | A4:3 r:1 | r:1 B4:.5 D5 E5:1 G5 | B5:1.5 A5:.5 G5:1 E5 | D5:1.5 E5:.5 G5:2 | F#5 E5:1 D5"; b.on(1).mel(I_EP, M, .7f, -1, .1f); b.on(2).mel(I_CEL, M, .5f, -5, .1f, 12); b.on(2).mel(I_EP, M, .55f, -4, .1f); }
    b.sec("Am7 D Gmaj7 Em7 Cmaj7 Bm7 Am7 B7sus4:2 B7:2"); b.mel(I_KAL, K2, .42f, -9, .42f, 0, 2); b.arp(I_BASS, "b . . . . . b_ . . . f . . . a .", .25f, B, .66f, -5, 0, .7f); beat(1); b.pad(I_STR, 4, 55, 74, .42f, -14); b.arp(I_EP, ". . 1234_ . . . 234 . . . 1234_ . . . . .", .25f, E, .45f, -11, -.35f, .6f, .006f); b.arp(I_SAW, "1 3 2 4 3 2 4 3", .25f, {4, 55, 72, 0, 0}, .5f, -14, 1.6f, .2f);
    b.mel(I_EP, "C5:1.5 B4:.5 A4:1 E5 | D5:3 A4:1 | B4:1.5 A4:.5 G4:1 D5 | E5:3 r:1 | G5:1.5 E5:.5 D5:1 E5 | F#5:1.5 D5:.5 B4:2 | G4:1 A4 C5 E5 | E5:2 D#5", .72f, -1, .1f);
    b.sec("Em7 Cmaj7 G D/F# Em7 Cmaj7 G D/F#"); kal(K1, .5f, -7); b.arp(I_EP, "1234 . . . . 234_ . . . . 1234_ . . . . .", .25f, E, .52f, -10, -.35f, .9f, .006f); b.arp(I_BASS, "b . . b_ . . b . . . f . o_ . a .", .25f, B, .66f, -5, 0, .6f); beat(1); b.arp(I_SAW, "1 3 2 4 3 2 4 3", .25f, {4, 57, 76, 0, 0}, .62f, -13, 1.6f, .22f); b.pad(I_STR, 4, 57, 76, .42f, -15);
    b.mel(I_MAR, "r:1.5 E5:.5 G5 B5 r:1 | r:1.5 E5:.5 G5 C6 B5:1 | r:1.5 D5:.5 G5 B5 r:1 | r:1.5 D5:.5 F#5 A5 F#5:1 | r:1.5 E5:.5 G5 B5 D6:1 | C6:.5 B5 G5:1 E5:2 | r:1.5 D5:.5 G5 B5 A5 G5 | F#5:1 A5 D5:2", .6f, -5, -.1f);
    b.sec("Cmaj7 G/B Am7 G Cmaj7 G/B Am7 D7sus4"); b.pad(I_EP, 4, 52, 69, .42f, -10); b.pad(I_GLASS, 3, 60, 79, .35f, -16); b.arp(I_SUB, "b", 4, {0, 0, 0, 31, 43}, .5f, -11); b.win(16).hits(I_SHAKER, ",-x-", .25f, .4f, -22, .35f); b.win(16).mel(I_KAL, "r:16 r:.5 E5:.5 G5 B5 r B4 E5 G5 | r D5 G5 B5 r B4 D5 G5 | r E5 G5 A5 r C5 E5 G5 | r D5 G5 A5 r C5 D5 A4", .42f, -8, .25f, 0, 2);
    b.mel(I_PIANO, "E5:1.5 G5:.5 B5:2 | A5:1.5 G5:.5 D5:2 | C5:1.5 E5:.5 G5:2 | D5:4 | E5:1.5 G5:.5 B5:2 | D6:1.5 B5:.5 G5:2 | A5:1.5 G5:.5 E5:2 | D5:4", .52f, -2);
    b.fin(16);
}

// ---------- Industria: la menor hacia do mayor, maquina optimista. Yunque, marimba, cuerdas cortas, trompas ----------
void industria(Song& q) {
    Bd b(q, 112, 4, 3, 1.9f, 3800, .8f); const Rg M{4, 57, 76, 0, 0}, B{0, 0, 0, 29, 41}; const char *ST = "1 3 2 3 4 3 2 3", *MR = "1 . 3 . 4 . 3 2 . 3 . 4 3 . 2 .";
    auto maq = [&](float g) { b.hits(I_KICK, "x...x...x...x...", .25f, .72f, g - 6); b.hits(I_ANVIL, "......o.......x.", .25f, .42f, g - 17, .3f); b.hits(I_BLOCK, "o..x..o.x..o..x.", .25f, .45f, g - 18, -.35f); b.hits(I_SHAKER, "o,-,", .25f, .5f, g - 21, .2f); b.hits(I_SNARE, "....x.......x..,", .25f, .5f, g - 15, .05f); };
    b.sec("Am F C G"); b.hits(I_ANVIL, "......o.......x.", .25f, .42f, -16, .3f); b.hits(I_BLOCK, "o..x..o.x..o..x.", .25f, .45f, -17, -.35f); b.arp(I_STAC, ST, .5f, M, .5f, -8, -.4f, .4f); b.win(8).hits(I_KICK, "x...x...x...x...", .25f, .7f, -7); b.win(8).hits(I_SHAKER, "o,-,", .25f, .45f, -21, .2f);
    b.sec("Am F C G Am F C G"); maq(0); b.arp(I_STAC, ST, .5f, M, .5f, -9, -.4f, .4f); b.arp(I_MAR, MR, .25f, {4, 57, 77, 0, 0}, .55f, -7, .42f, .4f); b.arp(I_BASS, "b . . b . . b . b . . b . . a .", .25f, B, .68f, -5, 0, .4f); b.win(16).pad(I_STR, 3, 55, 72, .4f, -15);
    b.sec("Am F C G Am F C G"); maq(0); b.arp(I_STAC, ST, .5f, M, .5f, -10, -.4f, .4f); b.arp(I_MAR, MR, .25f, {4, 57, 77, 0, 0}, .5f, -10, .42f, .4f); b.arp(I_BASS, "b . . b . . b . b . . b . . a .", .25f, B, .7f, -5, 0, .4f); b.pad(I_STR, 3, 55, 72, .42f, -15);
    b.mel(I_LEAD, "A4:1.5 B4:.5 C5:1 E5 | C5:3 A4:1 | G4:1.5 A4:.5 C5:1 E5 | D5:3 r:1 | A4:1.5 B4:.5 C5:1 E5 | F5:2 E5:1 C5 | G5:2 E5:1 C5 | D5:2 B4", .68f, -1, .1f);
    b.sec("F G Em7 Am F G C E7sus4:2 E7:2"); maq(1); b.arp(I_STAC, "1 3 2 4 3 2 4 3", .5f, M, .55f, -9, -.4f, .4f); b.arp(I_BASS, "b . . b . . b . b . . f . . a .", .25f, B, .7f, -5, 0, .4f); b.pad(I_HORN, 3, 52, 67, .5f, -12); b.arp(I_SAW, "1 2 3 4 2 3 4 3", .25f, {4, 52, 69, 0, 0}, .5f, -14, 1.6f, .2f);
    b.mel(I_STR, "A5:2 G5:1 F5 | G5:1.5 D5:.5 B4:2 | G5 E5:1 D5 | C5:3 r:1 | A4:1 C5 F5:2 | B4:1 D5 G5:2 | E5:1 G5 C6:2 | B5 G#5", .68f, -2, .15f);
    b.sec("Am F C G F G Am G"); maq(1); b.arp(I_STAC, "1 3 2 4 3 2 4 3", .5f, M, .58f, -9, -.4f, .4f); b.arp(I_MAR, MR, .25f, {4, 60, 79, 0, 0}, .52f, -10, .42f, .4f); b.arp(I_BASS, "b . . b . . b . b . . f . . a .", .25f, B, .72f, -5, 0, .4f); b.pad(I_STR, 4, 55, 74, .46f, -14); b.pad(I_HORN, 3, 52, 67, .48f, -14); b.one(I_CRASH, 0, 8, 60, .5f, -14);
    b.mel(I_LEAD, "E5:1.5 D5:.5 C5:1 A4 | C5:1.5 D5:.5 F5:2 | E5:1.5 D5:.5 C5:1 G4 | B4:1.5 C5:.5 D5:2 | F5:1.5 E5:.5 C5:1 A4 | D5:1.5 E5:.5 G5:2 | E5:3 D5:.5 C5 | D5:2 B4", .72f, -1, .1f); b.mel(I_STR, "r:2 E5:1 A5 | A5:3 G5:1 | G5:2 E5 | D5:4 | r:2 F5:1 A5 | B5:3 A5:1 | C6:2 A5 | B5 G5", .52f, -8, .3f);
    b.sec("Am Am F F Am Am Dm7 E7sus4:2 E7:2"); b.hits(I_KICK, "x...x...x...x...", .25f, .6f, -7); b.hits(I_ANVIL, "o..x..o...x...o.", .25f, .46f, -15, .3f); b.hits(I_BLOCK, "x.xx.x.xx.x.xx.x", .25f, .4f, -18, -.35f); b.hits(I_TAIKO, "x.....o...x.....", .25f, .5f, -11); b.arp(I_BASS, "b . . b . . b . b . . f . . o .", .25f, B, .66f, -5, 0, .4f); b.win(16).arp(I_MAR, MR, .25f, {4, 57, 77, 0, 0}, .5f, -8, .42f, .4f); b.win(16).pad(I_STR, 3, 55, 72, .42f, -14);
    b.mel(I_EP, "r:16 | A4:1 E5 D5:1.5 C5:.5 | B4:1 A4 E4:2 | F4:1 A4 D5:1.5 C5:.5 | B4:2 G#4", .55f, -5, -.1f); b.swell(32, -15); b.rise(I_SNARE, 28, 4, .25f, 60, .15f, .5f, -14);
    b.fin(16);
}

// ---------- Cuenta regresiva: re menor, un tic por segundo (120 pulsos por minuto), capas que crecen ----------
void cuenta(Song& q) {
    Bd b(q, 120, 4, 4, 2.6f, 3400); const Rg V{4, 57, 76, 0, 0}, L{4, 50, 67, 0, 0}, B{0, 0, 0, 34, 46}; auto tic = [&](float g) { b.lay = 0; b.hits(I_TICK, "x...o...", .5f, .55f, g, .12f); };
    auto cor = [&](float g) { b.lay = 0; b.hits(I_TAIKO, "o.,.............", .5f, .55f, g); };
    b.sec("Dm:16 Dm:16"); tic(-11); cor(-9); b.mel(I_STR, "D2+A2:32", .4f, -9, 0, 0, 1); b.arp(I_SUB, "b", 16, B, .45f, -11); b.mel(I_PIANO, "r:8 | D4:3 E4:1 F4:4 | r:8 | E4:3 D4:1 A3:4", .5f, -2);
    b.sec("Dm:8 Bb/D:8 Gm/D:8 A7sus4/D:4 A7/C#:4"); tic(-12); cor(-9); b.pad(I_STR, 3, 50, 65, .4f, -13); b.arp(I_STR, "b", 8, B, .45f, -7); b.lay = 1; b.arp(I_STAC, "1 3 2 3 1 3 2 3", .5f, L, .45f, -8, -.2f, .35f); b.lay = 0; b.mel(I_PIANO, "A4:4 G4:2 F4 | F4:3 G4:1 D4:4 | Bb4:4 A4:2 G4 | G4:4 E4", .5f, -2);
    b.sec("Dm:8 Bb/D:8 Gm:8 A7sus4:4 A7:4"); tic(-12); b.arp(I_STR, "b", 8, B, .5f, -6); b.pad(I_STR, 3, 53, 69, .44f, -13); b.lay = 1; b.arp(I_STAC, "1 3 2 3 4 3 2 3", .5f, V, .52f, -8, -.2f, .35f); b.arp(I_SAW, "b b_ b b_", .5f, {0, 0, 0, 38, 50}, .5f, -11, .1f, .4f); b.lay = 2; b.hits(I_TAIKO, "x..o..o.x..o..o.", .5f, .48f, -10); b.lay = 1;
    b.mel(I_HORN, "A3:3 Bb3:1 D4:4 | F4:3 D4:1 Bb3:4 | Bb3:3 A3:1 D4:4 | E4:4 C#4", .58f, -4, -.15f);
    b.sec("Dm:8 Bb:8 F:8 C/E:8"); tic(-12); b.arp(I_STR, "b", 8, B, .55f, -5); b.pad(I_STR, 4, 53, 72, .48f, -13); b.lay = 1; b.arp(I_STAC, "1 2 3 2 4 2 3 2", .25f, V, .5f, -8, 1.45f, .22f); b.arp(I_SAW, "b b_ b b_", .5f, {0, 0, 0, 38, 50}, .56f, -11, .1f, .4f); b.lay = 2; b.hits(I_TAIKO, "x..o..o.x.,o..x.", .5f, .58f, -9); b.hits(I_SNARE, "..,-..,-..,-.,-o", .5f, .4f, -17, .1f);
    b.lay = 1; b.mel(I_LEAD, "E4:3 F4:1 A4:4 | Bb4:3 A4:1 F4:4 | G4:3 A4:1 C5:4 | D5:3 C5:1 G4:4", .68f, -2, .1f); b.lay = 2; b.swell(32, -13);
    b.sec("Dm:8 Bb:4 C:4 F:4 Gm:4 A7sus4:4 A7:4"); tic(-12); b.arp(I_STR, "b", 4, B, .62f, -5); b.pad(I_STR, 4, 55, 74, .54f, -13); b.lay = 1; b.arp(I_STAC, "1 2 3 2 4 2 3 2", .25f, V, .58f, -8, 1.45f, .22f); b.arp(I_SAW, "b b_ b b_", .5f, {0, 0, 0, 38, 50}, .6f, -11, .1f, .4f); b.lay = 2; b.hits(I_TAIKO, "X.,o..x.x..o.ox.", .5f, .64f, -8); b.hits(I_SNARE, "..,-..,-..,-,-ox", .5f, .45f, -16, .1f); b.one(I_CRASH, 0, 8, 60, .5f, -14); b.rise(I_TIMP, 28, 4, .125f, 45, .2f, .65f, -10);
    b.lay = 3; b.pad(I_CHOIR, 4, 55, 74, .55f, -12); b.pad(I_HORN, 3, 50, 65, .58f, -12); b.mel(I_STR, "E5:3 F5:1 A5:4 | Bb5:3 A5:1 G5:4 | A5:2 C6 Bb5:3 A5:1 | A5:2 D6 C#6:4", .68f, -3, .2f); b.mel(I_LEAD, "E4:3 F4:1 A4:4 | Bb4:3 A4:1 G4:4 | A4:2 C5 Bb4:3 A4:1 | A4:2 D5 C#5:4", .7f, -3, -.1f); b.lay = 0;
    b.sec("Dm:16"); tic(-11); cor(-8); b.mel(I_STR, "D2+A2:16", .45f, -9, 0, 0, 1); b.arp(I_SUB, "b", 16, B, .5f, -10); b.one(I_TAIKO, 0, 4, 60, .9f, -8); b.mel(I_PIANO, "r:4 A4:1 D5 E5:2 | F5:4 r:4", .5f, -3); b.swell(16, -16);
    b.fin(32);
}

// ---------- Ascenso: el motivo heroico al doble de largo en trompas, cuerdas en semicorcheas, taikos ----------
void ascenso(Song& q) {
    Bd b(q, 120, 4, 4, 2.6f, 4200); const Rg V{4, 57, 76, 0, 0}, B{0, 0, 0, 33, 45}; const char* O1 = "1 2 3 2 4 2 3 2"; const char* O2 = "4 3 2 3 4 3 1 3";
    auto tk = [&](float g) { b.lay = 1; b.hits(I_TAIKO, "X..o..x.o.x...x.", .5f, .62f, g - 8); b.hits(I_SNARE, "x,-,x,-,x,-,x-oo", .25f, .36f, g - 17, .12f); b.lay = 0; };
    b.sec("D5 D5 C/D G/D"); b.arp(I_STAC, O1, .25f, V, .5f, -8, 1.45f, .22f); b.arp(I_STR, "b", 8, B, .5f, -6); b.hits(I_TAIKO, "X..o..x.o.x...x.", .5f, .6f, -9); b.pad(I_HORN, 3, 50, 65, .46f, -13); b.swell(16, -13); b.rise(I_TIMP, 12, 4, .125f, 45, .2f, .6f, -10); b.mel(I_LEAD, "r:14 A3:1 D4", .62f, -2);
    b.sec("D:8 Gmaj7:8 Em7:8 A7sus4:4 A:4 Bm7:8 Gmaj7:8 Em7:4 A:4 Bb:4 C:4"); b.arp(I_STAC, O1, .25f, V, .52f, -9, 1.45f, .22f); b.arp(I_STR, "b", 4, B, .55f, -6); b.arp(I_BASS, "b . b b . b b .", .5f, B, .66f, -8, 0, .45f); tk(0); b.pad(I_STR, 4, 55, 74, .5f, -13); b.one(I_CRASH, 0, 8, 60, .6f, -12); b.lay = 2; b.pad(I_CHOIR, 4, 55, 72, .5f, -14); b.lay = 0;
    b.mel(I_LEAD, "E4:3 F#4:1 A4:4 | B4:3 A4:1 F#4:2 D4 | G4:3 F#4:1 E4:2 D4 | E4:6 A3:1 D4 | E4:3 F#4:1 A4:4 | D5:3 B4:1 A4:2 F#4 | G4:3 F#4:1 E4:2 C#4 | D4:8", .74f, 0, .1f); b.mel(I_HORN, "r:8 | G3:4 B3 | B3 G3 | D4 C#4 | D4 F#4 | B3 D4 | B3:2 E4 A3 E3 | F4:4 E4", .55f, -8, -.25f);
    b.sec("Bm A G D/F# Em D/F# G A7sus4:2 A:2"); b.arp(I_STAC, O2, .25f, V, .55f, -9, 1.45f, .22f); b.arp(I_STR, "b", 4, B, .58f, -6); b.arp(I_BASS, "b . . b . . b .", .5f, B, .7f, -7, 0, .5f); tk(1); b.pad(I_HORN, 3, 50, 66, .52f, -12); b.pad(I_STR, 3, 55, 71, .46f, -15);
    b.mel(I_STR, "F#5:1.5 B5 A5:1 | E5:1.5 A5 F#5:1 | D5:1.5 G5 F#5:1 | A4:1.5 D5 E5:1 | G5:1.5 F#5:.5 E5:1 B4 | A5:1.5 G5:.5 F#5:1 D5 | B5:1.5 A5:.5 G5:1 D5 | D6:2 C#6", .7f, -2, .2f); b.mel(I_STR, "F#4:1.5 B4 A4:1 | E4:1.5 A4 F#4:1 | D4:1.5 G4 F#4:1 | A3:1.5 D4 E4:1 | G4:1.5 F#4:.5 E4:1 B3 | A4:1.5 G4:.5 F#4:1 D4 | B4:1.5 A4:.5 G4:1 D4 | D5:2 C#5", .6f, -6, -.2f); b.swell(32, -13);
    b.sec("D:8 Gmaj7:8 Em7:8 A7sus4:4 A7:4 Bm7:8 Gmaj7:8 Em7:4 A7:4 Bb:4 C:4"); b.arp(I_STAC, O1, .25f, {4, 60, 79, 0, 0}, .58f, -9, 1.45f, .22f); b.arp(I_STR, "b", 4, B, .62f, -5); b.arp(I_BASS, "b . b b . b b .", .5f, B, .7f, -8, 0, .45f); tk(2); b.pad(I_STR, 4, 57, 76, .56f, -13); b.one(I_CRASH, 0, 8, 60, .7f, -11); b.one(I_CRASH, 32, 8, 60, .6f, -13); b.lay = 2; b.pad(I_CHOIR, 4, 57, 76, .6f, -12); b.lay = 0; b.pad(I_HORN, 3, 50, 65, .54f, -14);
    b.mel(I_LEAD, "E4:3 F#4:1 A4:4 | B4:3 A4:1 F#4:2 D4 | G4:3 A4:1 F#4:2 E4 | E4:6 A3:1 D4 | E4:3 F#4:1 A4:4 | D5:3 B4:1 A4:2 B4 | G4:3 F#4:1 E4:2 C#4 | D4:8", .8f, 0, .1f); b.mel(I_STR, "A5:8 | D6:4 B5 | G5:3 B5:1 D6:4 | D6 C#6 | F#5 A5 | B5:3 D6:1 F#6:4 | E6:4 C#6 | D6 E6", .62f, -4, .25f); b.rise(I_TIMP, 52, 4, .125f, 45, .2f, .7f, -9); b.one(I_TIMP, 56, 4, 46, .8f, -7); b.one(I_TIMP, 60, 4, 48, .8f, -7);
    b.sec("D:8 Bm7:8 Gmaj7:8 A7sus4:8"); b.one(I_CRASH, 0, 8, 60, .6f, -13); b.pad(I_STR, 4, 55, 74, .42f, -12); b.pad(I_GLASS, 3, 60, 79, .4f, -14); b.arp(I_STR, "b", 8, B, .5f, -6); b.arp(I_STAC, "1 3 2 4", .5f, V, .4f, -10, -.2f, .3f); b.win(16).hits(I_TAIKO, "x.....o...x..,o.", .5f, .5f, -10); b.mel(I_PIANO, "r:2 A4:1 D5 E5:3 F#5:1 | A5:4 r:2 F#5:1 A5 | B5:3 A5:1 F#5:2 D5 | E5:8", .62f, -1); b.mel(I_LEAD, "r:30 A3:1 D4", .62f, -2); b.swell(32, -13); b.rise(I_TIMP, 28, 4, .125f, 45, .2f, .65f, -9);
    b.fin(16);
}

// ---------- Orbita: re lidio, muy lento y ancho. El motivo estirado sobre vidrio, coro y cuerdas ----------
void orbita(Song& q) {
    Bd b(q, 50, 4, 3.5f, 6.5f, 3600, 1.25f); const Rg B{0, 0, 0, 34, 46};
    b.sec("Dadd9:8 E/D:8 Gmaj7/D:8 Dadd9:8"); b.pad(I_GLASS, 4, 57, 78, .45f, -10); b.pad(I_STR, 3, 50, 66, .32f, -14); b.arp(I_SUB, "b", 8, B, .45f, -11);
    b.mel(I_PIANO, "r:2 A4:1 D5 E5:3 F#5:1 | G#5:4 F#5:2 E5 | B5:3 A5:1 F#5:4 | E5:3 D5:1 A4:4", .5f, 0);
    b.sec("Bm9:8 F#m7:8 Gmaj9:8 A7sus4:8"); b.pad(I_GLASS, 4, 57, 78, .45f, -11); b.pad(I_STR, 4, 52, 71, .38f, -13); b.pad(I_CHOIR, 3, 57, 72, .4f, -15); b.arp(I_SUB, "b", 8, B, .48f, -11); b.arp(I_STR, "b", 8, B, .4f, -10);
    b.on(1).mel(I_PIANO, "r:2 F#5:1 B5 C#6:3 B5:1 | A5:4 E5 | D6:3 B5:1 A5:4 | G5 E5", .52f, 0); b.on(2).mel(I_CEL, "r:2 F#5:1 B5 C#6:3 B5:1 | A5:4 E5 | D6:3 B5:1 A5:4 | G5 E5", .5f, -3);
    b.sec("Bbmaj9:8 C69:8 Dmaj9:16"); b.pad(I_GLASS, 4, 57, 78, .48f, -11); b.pad(I_STR, 4, 53, 74, .45f, -12); b.pad(I_CHOIR, 4, 55, 74, .48f, -13); b.arp(I_SUB, "b", 8, B, .5f, -11); b.arp(I_STR, "b", 8, B, .45f, -9);
    b.mel(I_LEAD, "r:2 F4:1 A4 C5:4 | r:2 G4:1 A4 D5:4 | E5:3 C#5:1 A4:4 | F#4:8", .5f, -4, .1f); b.mel(I_CEL, "r:24 | r:2 A5:1 D6 E6:1.5 F#6:.5 A6:2", .45f, -5);
    b.sec("Dadd9:8 Gmaj7/D:8 Em9/D:8 Dadd9:8"); b.pad(I_GLASS, 4, 60, 81, .4f, -10); b.win(16).pad(I_CHOIR, 3, 57, 72, .36f, -15); b.arp(I_SUB, "b", 8, B, .42f, -12); b.arp(I_CRY, "1 . 3 . 2 . 4 . 3 . . . 4 . . .", .5f, {4, 69, 88, 0, 0}, .3f, -13, .2f, 3); b.mel(I_PIANO, "r:4 F#5:2 A5 | r:4 B5:2 D6 | r:4 G5:2 F#5 | r:8", .42f, -2);
    b.fin(0);
}

// ---------- Luna: do sostenido menor, casi vacia. Piano, vidrio, celesta lejana ----------
void luna(Song& q) {
    Bd b(q, 48, 4, 5, 5.5f, 3000, 1.25f); const Rg P{0, 0, 0, 37, 49}, B{0, 0, 0, 32, 44};
    b.sec("C#madd9:8 Amaj7:8 C#madd9:8 F#m9:8 Emaj7:8 B6/D#:8 Amaj9:8 G#7sus4:4 G#7:4"); b.pad(I_GLASS, 3, 56, 75, .38f, -12); b.win(16).pad(I_STR, 3, 49, 65, .3f, -15); b.arp(I_PIANO, "b . 2 . 3 . . . . . . . . . . .", .5f, {3, 52, 66, 37, 49}, .38f, -4); b.arp(I_SUB, "b", 8, B, .4f, -13);
    b.mel(I_PIANO, "r:4 G#4:1 C#5 D#5:2 | E5:6 r:2 | r:4 G#4:1 C#5 D#5:2 | G#5:4 E5:2 C#5 | B4 D#5 G#5:4 | F#5:6 r:2 | E5 C#5 B4:4 | C#5 B#4", .5f, 0);
    b.sec("Amaj7:8 E/G#:8 F#m7:8 C#madd9:8 Dmaj7:8 G#7sus4:4 G#7:4"); b.pad(I_GLASS, 3, 56, 78, .4f, -12); b.pad(I_CHOIR, 3, 56, 71, .32f, -16); b.pad(I_STR, 3, 49, 66, .34f, -15); b.arp(I_SUB, "b", 8, B, .42f, -13); b.arp(I_PIANO, "b . . . 2 . 3 . . . . . . . . .", .5f, {3, 52, 66, 37, 49}, .36f, -5);
    b.mel(I_CEL, "C#6:3 B5:1 G#5:4 | B5:3 G#5:1 E5:4 | A5:3 G#5:1 E5:4 | D#5:8 | F#5:3 E5:1 C#5:4 | C#5 B#4", .48f, -1, .15f);
    (void)P; b.fin(0);
}

// ---------- Marte: re dorico y despues eolico. Quena sobre pedal, guitarra seca, bombo leguero ----------
void marte(Song& q) {
    Bd b(q, 63, 4, 4.5f, 3.4f, 2800); const Rg B{0, 0, 0, 34, 46}, G{4, 50, 67, 38, 50}; const char *BO = "X..,..x.|X..,.,x.", *AR = "....-...|..-.-.,.";
    b.sec("Dm:16"); b.mel(I_STR, "D2+A2:16", .4f, -8, 0, 0, 1); b.arp(I_SUB, "b", 16, B, .45f, -11); b.win(8).hits(I_BOMBO, "X......,", .5f, .5f, -7); b.mel(I_QUENA, "r:15 A4:.5 D5", .5f, -3);
    b.sec("Dm Dm G/D Dm F C/E G Dm"); b.mel(I_STR, "D2+A2:16", .4f, -9, 0, 0, 1); b.win(16).arp(I_STR, "b", 4, B, .42f, -9); b.hits(I_BOMBO, BO, .5f, .55f, -7); b.win(16).hits(I_ARO, AR, .5f, .4f, -16, .25f); b.pad(I_STR, 3, 50, 67, .34f, -14); b.arp(I_GUITAR, "b . 3 . 2 . 4 .", .5f, G, .4f, -9, -.3f);
    b.mel(I_QUENA, "E5:1.5 F5:.5 A5:2 | G5:1 F5:.5 E5 D5:2 | B5:1.5 A5:.5 G5:1 D5 | A5:3 A4:.5 D5 | E5:1.5 F5:.5 A5:1 C6 | G5:1.5 E5:.5 C5:1 E5 | D5:1.5 B4:.5 A4:1 G4 | D5:3 r:1", .6f, -1, .08f);
    b.sec("Dm Dm G/D Dm F C/E G Dm"); b.arp(I_STR, "b", 4, B, .45f, -7); b.hits(I_BOMBO, "X..,.ox.|X.,o..x-", .5f, .6f, -7); b.hits(I_ARO, AR, .5f, .45f, -15, .25f); b.hits(I_SHAKER, ",.-.", .5f, .4f, -22, -.3f); b.pad(I_STR, 4, 52, 72, .4f, -13); b.arp(I_GUITAR, "b 2 3 4 3 2 4 3", .5f, G, .44f, -9, -.3f);
    b.on(1).mel(I_QUENA, "D5:1 E5:.5 F5 A5:1.5 G5:.5 | F5:1 E5 D5:2 | D5:1 G5 B5:1.5 D6:.5 | C6:1 A5 F5:1 A4:.5 D5 | F5:1 A5 C6:1.5 A5:.5 | G5:1 E5 C5:1.5 E5:.5 | D5:1 B4 G4:1 A4 | D5:4", .62f, -1, .08f); b.on(2).mel(I_LEAD, "D4:1 E4:.5 F4 A4:1.5 G4:.5 | F4:1 E4 D4:2 | D4:1 G4 B4:1.5 D5:.5 | C5:1 A4 F4:1 A3:.5 D4 | F4:1 A4 C5:1.5 A4:.5 | G4:1 E4 C4:1.5 E4:.5 | D4:1 B3 G3:1 A3 | D4:4", .62f, -2, .08f);
    b.sec("Bbmaj7 C Dm Am7 Bbmaj7 C Gm7 A7sus4"); b.arp(I_STR, "b", 4, B, .5f, -6); b.pad(I_STR, 4, 53, 72, .46f, -12); b.pad(I_CHOIR, 3, 55, 70, .4f, -14); b.hits(I_BOMBO, "X......,|x.....,,", .5f, .55f, -7); b.arp(I_SUB, "b", 4, B, .45f, -12);
    b.mel(I_LEAD, "D4:2 F4:1 A4 | G4:3 E4:1 | F4:2 E4:1 D4 | C4:3 A3:1 | D4:2 F4:1 A4 | C5:2 G4 | Bb4 A4:1 G4 | A4:4", .6f, -1, -.05f); b.mel(I_QUENA, "r:12 | r:2 E5:1 G5 | r:12 | r:2 D5:1 E5", .42f, -6, .2f);
    b.sec("Dm:16"); b.mel(I_STR, "D2+A2:16", .42f, -8, 0, 0, 1); b.arp(I_SUB, "b", 16, B, .48f, -11); b.hits(I_BOMBO, "X..,.ox.|X.,o..x-", .5f, .62f, -6); b.hits(I_ARO, "..x.-.x.|..x.x.,-", .5f, .42f, -14, .25f); b.one(I_GONG, 0, 16, 60, .4f, -14); b.mel(I_QUENA, "r:15 A4:.5 D5", .5f, -3);
    b.fin(16);
}

// ---------- Venus: do menor, grave y espeso. Bajo que baja por semitonos, coro, gong, timbales lejanos ----------
void venus(Song& q) {
    Bd b(q, 44, 3, 2.5f, 5.f, 1700, 1.15f); const Rg B{0, 0, 0, 32, 44};
    b.sec("Cm:6 G/B:6 Gm/Bb:6 Cm6/A:6 Abmaj7:6 Fm6/Ab:6 G7sus4:6 G7:6"); b.pad(I_STR, 4, 46, 65, .36f, -10); b.arp(I_STR, "b", 6, B, .5f, -4); b.arp(I_SUB, "b", 6, B, .5f, -9); b.pad(I_CHOIR, 3, 50, 65, .34f, -14); b.one(I_GONG, 0, 12, 60, .5f, -11); b.win(6).hits(I_TIMP, "x.,.........", .5f, .4f, -12, 0, 36); b.one(I_GONG, 24, 12, 60, .38f, -14);
    b.mel(I_LEAD, "r:2 G3:1 C4 D4:1.5 Eb4:.5 | D4:4 B3:2 | r D4:1 G4 A4:1.5 Bb4:.5 | A4:3 G4:1 Eb4:2 | G4:3 Eb4:1 C4:2 | D4:3 C4 | C4:6 | B3", .5f, -3, .1f);
    b.sec("Fm9:6 Dbmaj7:6 Abmaj7:6 Ebadd9/G:6 Fm7:6 Dbmaj7#11:6 G7sus4:6 G7:6"); b.pad(I_STR, 4, 48, 68, .4f, -10); b.arp(I_STR, "b", 6, B, .52f, -4); b.arp(I_SUB, "b", 6, B, .52f, -9); b.hits(I_TIMP, "x.,.........", .5f, .42f, -12, 0, 36); b.one(I_GONG, 0, 12, 60, .45f, -13); b.one(I_GONG, 36, 12, 60, .5f, -12);
    b.mel(I_CHOIR, "G4:3 Ab4:1 C5:2 | C5:3 Ab4:1 F4:2 | Eb5:3 C5:1 G4:2 | Bb4:6 | C5:3 Ab4:1 Eb4:2 | G4:4 F4:2 | C5:6 | B4", .6f, -3, -.05f); b.mel(I_CHOIR, "C4:3 Eb4:1 F4:2 | F4:3 Eb4:1 Db4:2 | C4:3 Eb4:1 C4:2 | G4:6 | Ab4:3 F4:1 C4:2 | Db4:4 Db4:2 | F4:6 | D4", .5f, -7, .1f); b.mel(I_GLASS, "r:24 | r:6 | G5:6 | r:6 | r:2 F5:2 D5", .4f, -10, .3f);
    b.fin(0);
}

// ---------- Mercurio: fa sostenido menor en siete por ocho. Cristales, pulsos y un sol enorme ----------
void mercurio(Song& q) {
    Bd b(q, 84, 3.5f, 4.5f, 2.8f, 5200); const Rg C{4, 66, 85, 0, 0}, B{0, 0, 0, 33, 45}; const char* O = "1 3 2 4 3 2 4"; const char* P = "4 2 3 1 4 3 2";
    b.sec("F#m7:7 Dmaj7:7"); b.arp(I_CRY, O, .5f, C, .45f, -5, .15f, 1.4f); b.win(7).arp(I_SUB, "b", 3.5f, B, .45f, -11);
    b.sec("F#m7:7 Dmaj7:7 A/C#:7 E:7"); b.arp(I_CRY, O, .5f, C, .45f, -7, .15f, 1.4f); b.arp(I_SUB, "b . . . b_ . .", .5f, B, .5f, -10, 0, 1.2f); b.pad(I_STR, 3, 57, 73, .36f, -14); b.hits(I_TICK, "x.-.x.,", .5f, .4f, -18, -.3f);
    b.mel(I_STR, "C#5:2 F#5:1.5 | G#5:3.5 | A5:2 F#5:1.5 | C#5:3.5 | E5:2 A5:1.5 | B5:3.5 | G#5:2 F#5:1.5 | E5:3.5", .55f, -2, .1f);
    b.sec("Bm7:7 C#m7:7 Dmaj7:7 Esus4:3.5 E:3.5"); b.arp(I_CRY, P, .5f, C, .5f, -7, .15f, 1.4f); b.arp(I_SAW, "1 2 3 4 2 3 4", .5f, {4, 54, 71, 0, 0}, .5f, -10, -.3f, .4f); b.arp(I_BASS, "b . . . b_ . f", .5f, B, .6f, -7, 0, .9f); b.hits(I_KICK, "x...x..", .5f, .6f, -8); b.hits(I_HAT, "..-.-.x", .5f, .42f, -20, .3f); b.hits(I_TICK, "x.-.x.,", .5f, .4f, -18, -.3f); b.pad(I_STR, 4, 57, 74, .42f, -13);
    b.mel(I_LEAD, "D4:2 F#4:1.5 | C#5:3.5 | B4:2 G#4:1.5 | E4:3.5 | F#4:2 A4:1.5 | C#5:3.5 | B4 | G#4", .62f, -1, -.05f);
    b.sec("F#m7:7 Dmaj7:7 A/C#:7 E:7"); b.arp(I_CRY, O, .5f, C, .5f, -7, .15f, 1.4f); b.arp(I_CEL, P, .5f, {4, 73, 92, 0, 0}, .34f, -14, -.2f, 1); b.arp(I_SAW, "1 2 3 4 2 3 4", .5f, {4, 54, 71, 0, 0}, .56f, -10, -.3f, .4f); b.arp(I_BASS, "b . . b . . f", .5f, B, .64f, -7, 0, .9f); b.hits(I_KICK, "x...x.o", .5f, .64f, -8); b.hits(I_HAT, "x.-.-.x", .5f, .45f, -19, .3f); b.hits(I_BLOCK, "..o..-.", .5f, .4f, -18, -.35f); b.pad(I_STR, 4, 57, 76, .46f, -13); b.pad(I_CHOIR, 3, 57, 73, .42f, -15);
    { const char* M = "C#5:2 F#5:1.5 | G#5:2 A5:1.5 | A5:2 F#5:1.5 | C#6:3.5 | E6:2 C#6:1.5 | B5:3.5 | B5:2 G#5:1.5 | E5:3.5"; b.mel(I_STR, M, .62f, -1, .1f); b.mel(I_GLASS, M, .45f, -9, -.2f); }
    b.sec("Bm7:7 C#m7:7 Dmaj7:7 Dmaj7#11:7"); b.arp(I_CRY, P, .5f, C, .46f, -6, .15f, 1.4f); b.arp(I_SUB, "b", 3.5f, B, .5f, -10); b.pad(I_GLASS, 3, 57, 76, .4f, -13); b.mel(I_PIANO, "r:3.5 | F#5:2 C#6:1.5 | r:3.5 | E5:2 B5:1.5 | r:3.5 | F#5:2 A5:1.5 | G#5:3.5 | C#5", .52f, -1); b.win(14).hits(I_TICK, "x.-.x.,", .5f, .4f, -18, -.3f);
    b.fin(14);
}

// ---------- Triunfo: el motivo completo con toda la orquesta, si bemol - do - re ----------
void triunfo(Song& q) {
    Bd b(q, 92, 4, 2.5f, 3.f, 4800); q.once = true; const Rg V{4, 57, 76, 0, 0}, B{0, 0, 0, 33, 45};
    b.sec("D:2"); b.swell(2, -13, .7f); b.rise(I_TIMP, 0, 2, .125f, 45, .25f, .7f, -8); b.mel(I_LEAD, "r:1 A3:.5 D4", .7f, 0);
    const char* M = "E4:1.5 F#4:.5 A4:2 | B4:1.5 A4:.5 F#4:1 D4 | G4:1.5 F#4:.5 E4:1 D4 | E4:2 r:1 A3:.5 D4 | E4:1.5 F#4:.5 A4:2 | D5:1.5 B4:.5 A4:1 B4 | G4 A4 A4 C#5 | D5:2 E5";
    b.sec("D Gmaj7 Em7 A7sus4:2 A7:2 Bm7 Gmaj7 Em7:2 F#m7:2 G:2 A7sus4:2"); b.mel(I_LEAD, M, .78f, 0, .1f); b.win(16).mel(I_STR, M, .66f, -4, .2f, 12); b.pad(I_STR, 4, 55, 74, .54f, -12); b.pad(I_HORN, 3, 50, 66, .55f, -12, -.2f); b.arp(I_STR, "b", 4, B, .6f, -5); b.arp(I_STAC, "1 2 3 4 3 2 3 4", .25f, V, .5f, -11, 1.45f, .22f); b.win(16).pad(I_CHOIR, 4, 55, 74, .55f, -12);
    b.hits(I_TAIKO, "X...o...x.o.x...", .25f, .6f, -9); b.win(16).hits(I_SNARE, "x..,x.-,x..,x-oo", .25f, .42f, -16, .1f); b.one(I_CRASH, 0, 8, 60, .7f, -10); b.one(I_CRASH, 16, 8, 60, .6f, -12); b.one(I_TIMP, 0, 2, 38, .8f, -7); b.rise(I_TIMP, 30, 2, .125f, 45, .3f, .8f, -8); b.swell(32, -12);
    b.sec("Bb C D:8"); b.mel(I_STR, "D6:2 F6:1 D6 | E6:2 G6:1 E6 | F#6:8", .72f, -2, .2f); b.mel(I_LEAD, "D5:2 F5:1 D5 | E5:2 G5:1 E5 | A4:.5 D5 E5 F#5 A5:5.5", .8f, 0, .1f); b.pad(I_STR, 4, 57, 76, .62f, -11); b.pad(I_CHOIR, 4, 57, 76, .62f, -11); b.pad(I_HORN, 4, 50, 69, .6f, -11, -.2f); b.arp(I_STR, "b", 4, B, .68f, -4); b.arp(I_SUB, "b", 4, B, .55f, -9); b.win(0, 8).arp(I_STAC, "1 2 3 4 3 2 3 4", .25f, V, .56f, -11, 1.45f, .22f);
    b.win(0, 8).hits(I_TAIKO, "X...x...x.o.x.x.", .25f, .66f, -9); b.one(I_CRASH, 0, 8, 60, .65f, -11); b.one(I_CRASH, 8, 8, 60, .8f, -9); b.one(I_TIMP, 0, 4, 46, .8f, -7); b.one(I_TIMP, 4, 4, 48, .85f, -7); b.rise(I_TIMP, 6, 2, .125f, 48, .3f, .8f, -8); b.one(I_TIMP, 8, 6, 38, .95f, -5); b.one(I_TAIKO, 8, 6, 60, 1, -7); b.mel(I_CEL, "r:10 | D6:.5 F#6 A6 D7 r:4", .5f, -6);
    b.ramp(I_STR, 12, 17, 1, .8f); b.fin(0);
}

// ---------- Fracaso: piano solo; el motivo queda abierto en la segunda, listo para volver a probar ----------
void fracaso(Song& q) {
    Bd b(q, 63, 4, 6, 4.f, 2600, 1.1f); q.once = true;
    b.sec("Bm9 Gmaj7 Em9 A7sus4 Dadd9:6"); b.arp(I_PIANO, "b . 2 3 4 . . .", .5f, {4, 52, 67, 35, 47}, .4f, -4); b.pad(I_STR, 3, 50, 67, .32f, -13); b.win(12).pad(I_GLASS, 3, 57, 76, .36f, -14); b.arp(I_SUB, "b", 6, {0, 0, 0, 35, 47}, .4f, -13);
    b.mel(I_PIANO, "r:1 F#5:1.5 E5:.5 C#5:1 | D5:3 B4:1 | G4 B4 F#5:2 | E5 D5 | r:1 A4:.5 D5 E5:4", .56f, 0);
    b.fin(0);
}

} // namespace

const Song* songs() {
    static Song S[Audio::TRACKS]; static const bool ok = [] { using T = Audio::Track; void (*F[])(Song&) = {nullptr, menu, barrio, taller, industria, cuenta, ascenso, orbita, luna, marte, venus, mercurio, triunfo, fracaso}; static_assert(sizeof F / sizeof *F == Audio::TRACKS && (int)T::Failure == Audio::TRACKS - 1); for (int i = 1; i < Audio::TRACKS; i++) F[i](S[i]); return true; }(); (void)ok; return S;
}

} // namespace ig::snd
