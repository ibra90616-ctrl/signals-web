// Ignis — campo de luz de la ciudad: que parte del cielo se ve desde cada punto de la calle, lo que rebota de las paredes al sol y, de noche, los faroles, las vidrieras y las pantallas. Tres cajas de 128 x 128 x 16 celdas alrededor de la camara (256 m, 1 km y 4 km), que se rehacen de a poco en la placa.
#pragma once
#include "gfx/device.h"
#include "core/math.h"
#include <functional>

namespace ig {

struct FrameDesc; struct Tesela; class MundoView;
// Una luz de la calle vista de cerca, con su forma. p: centro desde la camara y alcance (m); n: hacia donde alumbra y medio ancho; u: eje del ancho y medio alto; c: radiancia (kcd/m2) si es un rectangulo o intensidad (kcd) si es un punto, y tipo (0 rectangulo, 1 punto hacia n, 2 punto parejo); m: lo que de ella ya cuenta el campo de luz
struct LuzCerca { vec4 p, n, u, c, m; };

class CampoLuz : NoCopy {
public:
    using Dibuja = std::function<void(int que, const mat4& m, const vec4* pl, double tx)>;   // que: 0 suelo, 1 edificios, 2 lo que se ve desde abajo (puentes, aleros), 3 elegir los arboles, 4 dibujarlos
    void paso(const FrameDesc& f, const MundoView& mu, const Dibuja& dib, float unidad, const vec3& suelo);   // un pedazo por cuadro (todo junto si hay que esperar); unidad: la de la sonda del cielo
    void usa(Shader& s, const dvec3& cam) const; void apaga() { for (auto& n : nv_) n.ok = false; obra_ = -1; } bool hay() const { return nv_[0].ok || nv_[1].ok || nv_[2].ok; } void destroy();
    void cerca(const FrameDesc& f, const MundoView& mu, const std::vector<LuzCerca>& otras, int tope = 34); // los carteles, pantallas y vidrieras de alrededor, mas las luces chicas que se le pasen
    int luces = 0, hechos = 0, nCerca = 0; bool on = true;                                                  // luces que entraron en la ultima caja; cuantas cajas se hicieron
private:
    static constexpr int N = 128, NZ = 16, M = 512, NIV = 3; static constexpr double Z = 1500;
    struct Niv { dvec3 c; vec3 e, n, u; double t = -1e9; dvec3 sol; u32 serie = 0; bool ok = false, noche = false; } nv_[NIV], ob_; struct LuzE { vec3 p, n, i; float a; }; struct LuzC { vec4 p, n, c; };
    int obra_ = -1, fase_ = 0, nl_ = 0; Texture atlas_, crudo_, mapa_, pisoN_, piso_, z_[5]; Fbo fb_[5]; Buffer bl_; std::unordered_map<const Tesela*, std::pair<u32, std::vector<LuzE>>> le_; std::vector<LuzC> lc_; std::vector<vec4> dir_; double reloj_ = 0; struct Viva { float f = 0; bool va = false; }; std::unordered_map<u64, Viva> viva_; Buffer bCe_;
    static double lado(int l) { return 128. * (double)(1 << (2 * l)); }                          // media medida
    void crea(); void mapas(const FrameDesc& f, const Dibuja& dib); void rayos(const FrameDesc& f, int z0, int n, float unidad, const vec3& suelo); void cierra(); void junta(const MundoView& mu); const std::vector<LuzE>& lucesDe(const Tesela& t, const MundoView& mu); bool planea(const FrameDesc& f, const MundoView& mu, bool todo);
};

} // namespace ig
