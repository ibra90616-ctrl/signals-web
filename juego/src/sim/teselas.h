// Ignis — mapas del mundo por teselas: archivos PMTiles leidos de a pedazos por la red, teselas vectoriales (MVT), y la copia en disco para no pedir dos veces lo mismo.
#pragma once
#include "core/math.h"
#include <atomic>
#include <mutex>
#include <string_view>

namespace ig {

// Cuadricula de los mapas web (Mercator). m: 0..1 en cada eje, x hacia el este y y hacia el SUR. dir: direccion desde el centro del planeta (marco fijo de la Tierra).
namespace merc {
dvec2 of(const dvec3& dir); dvec3 dir(double mx, double my); inline dvec3 dir(const dvec2& m) { return dir(m.x, m.y); }
double metros(double my, double R);                                  // cuantos metros de suelo mide el mapa entero (0..1) a esa altura del mapa: encoge con la latitud
}

bool gunzip(const u8* s, size_t n, std::vector<u8>& out);

// Un archivo PMTiles (version 3) de un servidor.
class Mapa : NoCopy {
public:
    // tema: nombre corto para la carpeta de la copia en disco. url: donde esta el archivo. sello: cambia cuando cambia la version del mapa.
    Mapa(std::string tema, std::string url, std::string sello) : tema_(std::move(tema)), url_(std::move(url)), sello_(std::move(sello)) {}
    enum Res { NoHay = 0, Bien = 1, Fallo = -1 };                    // NoHay: el mapa no tiene nada ahi (mar, desierto); Fallo: sin internet
    Res tile(int z, int x, int y, std::vector<u8>& out);             // ya descomprimida. Desde cualquier hilo
    int zmax() const { return zmax_; }
    static u64 id(int z, u32 x, u32 y);                              // orden de Hilbert
private:
    struct Dir { std::vector<u64> id, off; std::vector<u32> run, len; }; using DirP = std::shared_ptr<const Dir>;
    std::string tema_, url_, sello_; std::mutex m_; bool listo_ = false; u64 hoja_ = 0, datos_ = 0; int zmax_ = 14, comp_ = 2; DirP raiz_; std::unordered_map<u64, std::pair<DirP, u64>> hojas_; u64 uso_ = 0; double reintento_ = 0;
    bool abre(); DirP baja(u64 off, u64 len, const std::string& nombre); bool lee(const std::string& nombre, u64 off, u64 len, std::vector<u8>& o); static DirP dir(const std::vector<u8>& b);
};

// Tesela vectorial de Mapbox: capas con elementos; cada uno con sus datos y su dibujo en enteros (0..extent, y hacia abajo).
struct Mvt {
    struct Val { u8 t = 0; double n = 0; std::string_view s; double num(double d = 0) const { return t == 2 || t == 3 ? n : d; } bool b() const { return t == 3 && n != 0; } };   // t: 1 texto, 2 numero, 3 si/no
    struct Elem { u8 tipo = 0; const u8 *tg = nullptr, *tgE = nullptr, *ge = nullptr, *geE = nullptr; };   // tipo: 1 puntos, 2 lineas, 3 poligonos
    struct Capa { std::string_view nombre; int extent = 4096; std::vector<std::string_view> claves; std::vector<Val> vals; std::vector<Elem> el; int clave(std::string_view k) const { for (size_t i = 0; i < claves.size(); i++) if (claves[i] == k) return (int)i; return -1; } };
    std::vector<Capa> capas; bool lee(const std::vector<u8>& b);     // b tiene que seguir vivo mientras se use
    const Capa* capa(std::string_view n) const { for (auto& c : capas) if (c.nombre == n) return &c; return nullptr; }
    // Llama f(clave, valor) por cada dato del elemento.
    template <class F> static void datos(const Capa& c, const Elem& e, F&& f) { const u8* p = e.tg; while (p < e.tgE) { u32 k = (u32)vint(p, e.tgE), v = (u32)vint(p, e.tgE); if (k < c.claves.size() && v < c.vals.size()) f((int)k, c.vals[v]); } }
    // Tiras de puntos del dibujo (anillos ya sin repetir el primero al final).
    static void tiras(const Elem& e, std::vector<std::vector<std::pair<int, int>>>& out);
    static u64 vint(const u8*& p, const u8* e) { u64 r = 0; int s = 0; while (p < e) { u8 c = *p++; r |= (u64)(c & 127) << s; if (c < 128) break; s += 7; if (s > 63) break; } return r; }
};

// Copia en disco de lo bajado: <carpeta del usuario>/mundo/. Lo viejo se borra solo cuando pasa del tope.
namespace copia { std::string ruta(const std::string& rel); bool lee(const std::string& rel, std::vector<u8>& o); void guarda(const std::string& rel, const std::vector<u8>& d); void poda(u64 tope); u64 ocupa(); }

// Un recurso suelto por la red, con copia en disco. 1 bien, 0 no existe, -1 fallo la red.
int recurso(const std::string& url, const std::string& rel, std::vector<u8>& o, u64 off = 0, u64 len = 0, bool anotaFalta = true);   // anotaFalta: si el servidor dice que no existe, se acuerda y no vuelve a preguntar

} // namespace ig
