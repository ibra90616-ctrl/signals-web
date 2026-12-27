// Ignis — relieve real (DEM por caras de cubo) + detalle procedural coherente entre fisica y dibujo.
#pragma once
#include "sim/body.h"

namespace ig {

struct Ground { double h = 0; dvec3 n{0, 0, 1}; bool water = false; double bottom = 0; }; // h: altitud de la superficie (agua incluida)

// Zona aplanada alrededor de una base o plataforma.
struct FlatZone { dvec3 dir; double r1, r2, h; };
// Zonas aplanadas de un astro. Solo crece y no se muda de lugar: los hilos que arman el suelo la leen mientras el juego agrega un sitio.
class FlatList { public: static constexpr int MAX = 256; const FlatZone* begin() const { return z_.data(); } const FlatZone* end() const { return z_.data() + n_.load(std::memory_order_acquire); } bool add(const FlatZone& q) { int k = n_.load(std::memory_order_relaxed); if (k >= MAX) return false; z_[(size_t)k] = q; n_.store(k + 1, std::memory_order_release); return true; } private: std::array<FlatZone, MAX> z_{}; std::atomic<int> n_{0}; };

// Recorte de alta resolucion (lugar de lanzamiento): plano tangente ENU centrado en dir.
// h: n x n muestras en [-half, half], fila 0 al sur (en la Tierra, negativo = agua). rgb: foto aerea del mismo cuadrado, cn x cn, sRGB (puede faltar).
struct Inset { std::string name; dvec3 dir; dmat3 enu; int n = 0, cn = 0; double half = 0, fade = 0; std::vector<float> h; std::vector<u8> rgb; };

// Detalle real del suelo de la Tierra (herramientas/planetas/suelo_detalle.py): el relieve de dieciseis paisajes, 102,4 km de lado con un punto cada 100 m, y el mapa que dice cual va en cada lugar.
// Se reparten por celdas (mosaico.glsl, la misma cuenta en terrain.cpp) y cada lugar los sube o los baja segun lo aspero que es el relieve grueso ahi: el llano queda llano.
struct Suelo {
    static constexpr int NC = 16, N = 1024, NIV = 5, CELDAS = 140; static constexpr double LADO = 102400; std::vector<i16> h[NC][NIV]; float esc[NC] = {}, rel[NC] = {}, lejos[NC] = {}, cerca[NC] = {}; // esc: metros por unidad; rel: aspereza del lugar de donde salio; lejos y cerca: rango del color de cada foto
    int cn = 0; std::vector<u8> mapa; std::atomic<bool> ok{false}; };   // mapa: seis caras de cn x cn, RGB (paisaje, contraste del color, libre)

// Zona real: foto, agua y relieve de satelite alrededor de una base, en un plano tangente (herramientas/planetas/sitios.py). De cada zona hay recortes de grueso a fino; el mas fino manda.
struct Recorte { int zona = 0, n = 0, archivo = 0, capa = 0, hn = 0; dvec3 dir; dmat3 enu; double half = 0, orilla = 240; std::vector<u8> agua, rgb; std::vector<float> h; };   // archivo: 0 los de 2048 puntos, 1 los de 1024; fila 0 al sur; rgb (sRGB) llega despues, con el dibujo
// Lo que dicen los recortes de un punto. k: cuanto mandan (0 afuera); agua: 0..1; d: distancia a la orilla (m), positiva mar adentro; alto: altura de la orilla (m), tierra: 0 en la orilla, 1 adentro; mar: 1 donde tambien es mar en el mapa del planeta; h y kh: relieve real y cuanto manda.
struct Orilla { double k = 0, agua = 0, d = 0, alto = 0, tierra = 1, mar = 0, h = 0, kh = 0, paso = 2400, liso = 0; };   // paso: metros entre puntos del relieve; liso: 1 donde es una mesa


class Terrain : NoCopy {
public:
    const std::vector<Recorte>& crops() const { return rec_; } void setCropColor(size_t i, std::vector<u8>&& rgb);   // de a uno, desde el hilo del dibujo
    bool shore(const dvec3& dir, double w, Orilla& o) const;   // w: agua segun el mapa del planeta
    static Terrain& get();
    bool load(BodyId b);                       // bloqueante (reparte entre hilos); falso si faltan los datos
    bool ready(BodyId b) const { return d_[b].n > 0; }
    // Altitud (m sobre el radio medio) del suelo solido. lambda: longitud de onda minima del detalle.
    double height(BodyId b, const dvec3& dir, double lambda = 1.0, double* rough = nullptr) const;   // rough: aspereza del relieve grueso (m en unos 10 km), ya sin el agua
    double sinCalles(const dvec3& dir, double paso) const;   // Tierra: el relieve sin las calles ni los sitios del juego, con lo que hay de `paso` metros para arriba
    const Suelo& soil() const { return suelo_; } int demSize(BodyId b) const { return d_[b].n; } void demFace(BodyId b, int f, int y0, int y1, float* out) const;   // filas [y0, y1) del relieve grueso, con un punto de mas en cada borde: (n + 2) por fila
    double water(const dvec3& dir) const;      // Tierra: fraccion de agua 0..1
    double aguaMapa(const dvec3& dir) const { return waterBase(dir); }   // lo mismo, solo con el mapa del planeta (2,4 km por punto)
    Ground ground(BodyId b, const dvec3& dir) const;
    double surfaceAlt(BodyId b, const dvec3& dir) const; // max(suelo, agua)
    void addFlat(BodyId b, double lat, double lon, double r1, double r2, double h = NAN);
    double flatMask(BodyId b, const dvec3& dir) const;   // 1 dentro de una zona aplanada
    bool addInset(BodyId b, const std::string& file, double lat, double lon);
    const std::vector<Inset>& insets(BodyId b) const { return d_[b].ins; }
    // Color del suelo en CPU (albedo lineal). Verdadero si sale de un recorte fino; si todavia no hay mapa, deja c como estaba.
    int color(BodyId b, const dvec3& dir, vec3& c, bool soloMapa = false) const;   // 0: el mapa grueso; 1: hay foto de la zona; 2: hay foto del satelite, con los verdes bien separados
    void setColor(BodyId b, int n, const std::vector<u8>& rgb); bool hasColor(BodyId b) const { return d_[b].cn > 0; }   // seis caras de n x n, sRGB
    int version() const { return ver_; }       // cambia cuando se agregan zonas planas, recortes o color
    float lo(BodyId b) const { return d_[b].lo; }
    // Conversion direccion <-> cara/s/t (convencion de cubemap de GL)
    static int face(const dvec3& d, double& s, double& t);
    static dvec3 dirOf(int f, double s, double t);
private:
    struct Data { std::atomic<int> n{0}; int border = 0, m = 0; float lo = 0, step = 1; std::vector<u16> f[6]; FlatList flat; std::vector<Inset> ins; std::vector<u8> col; std::atomic<int> cn{0}; } d_[BODY_COUNT]; std::atomic<int> ver_{0};
    std::vector<Recorte> rec_; std::vector<std::pair<dvec3, double>> zon_; std::atomic<u32> rgbOk_{0}; void loadCrops(); bool cropColor(const dvec3& dir, vec3& c) const;   // zon_: centro y coseno del borde de cada zona
    Suelo suelo_; void loadSoil(); double soilH(const dvec3& dir, double rel, double lambda) const; int wn_ = 0; std::vector<u32> wi_; std::vector<u8> w_; void loadWater(); int waterAt(int f, int x, int y) const { const u32 k = wi_[((size_t)f * (wn_ / 32) + (size_t)(y >> 5)) * (wn_ / 32) + (size_t)(x >> 5)]; return k < 256 ? (int)k : w_[(size_t)(k - 256) * 1024 + (size_t)((y & 31) * 32 + (x & 31))]; } double waterBase(const dvec3& dir, double rel = 60) const; void loadInsets(BodyId b); static bool loadWave(Data& D, const std::vector<u8>& buf, int& n);
    double natural(BodyId b, const dvec3& dir, double lambda, double* rough) const; double base(const Data& D, int f, double s, double t, double* rel) const;
    double detail(BodyId b, const dvec3& dir, double rel, double h, double lambda, double kh = 0, double paso = 2400) const;
};

} // namespace ig
