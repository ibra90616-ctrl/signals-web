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

class Terrain : NoCopy {
public:
    static Terrain& get();
    bool load(BodyId b);                       // bloqueante (reparte entre hilos); falso si faltan los datos
    bool ready(BodyId b) const { return d_[b].n > 0; }
    // Altitud (m sobre el radio medio) del suelo solido. lambda: longitud de onda minima del detalle.
    double height(BodyId b, const dvec3& dir, double lambda = 1.0) const;
    double water(const dvec3& dir) const;      // Tierra: fraccion de agua 0..1
    Ground ground(BodyId b, const dvec3& dir) const;
    double surfaceAlt(BodyId b, const dvec3& dir) const; // max(suelo, agua)
    void addFlat(BodyId b, double lat, double lon, double r1, double r2, double h = NAN);
    double flatMask(BodyId b, const dvec3& dir) const;   // 1 dentro de una zona aplanada
    bool addInset(BodyId b, const std::string& file, double lat, double lon);
    const std::vector<Inset>& insets(BodyId b) const { return d_[b].ins; }
    // Color del suelo en CPU (albedo lineal). Verdadero si sale de un recorte fino; si todavia no hay mapa, deja c como estaba.
    bool color(BodyId b, const dvec3& dir, vec3& c) const;
    void setColor(BodyId b, int n, const std::vector<u8>& rgb); bool hasColor(BodyId b) const { return d_[b].cn > 0; }   // seis caras de n x n, sRGB
    int version() const { return ver_; }       // cambia cuando se agregan zonas planas, recortes o color
    float lo(BodyId b) const { return d_[b].lo; }
    // Conversion direccion <-> cara/s/t (convencion de cubemap de GL)
    static int face(const dvec3& d, double& s, double& t);
    static dvec3 dirOf(int f, double s, double t);
private:
    struct Data { std::atomic<int> n{0}; int border = 0, m = 0; float lo = 0, step = 1; std::vector<u16> f[6]; FlatList flat; std::vector<Inset> ins; std::vector<u8> col; std::atomic<int> cn{0}; } d_[BODY_COUNT]; std::atomic<int> ver_{0};
    int wn_ = 0; std::vector<u8> w_; double waterBase(const dvec3& dir) const; void loadInsets(BodyId b);
    double base(const Data& D, int f, double s, double t, double* rel) const;
    double detail(BodyId b, const dvec3& dir, double rel, double h, double lambda) const;
};

} // namespace ig
