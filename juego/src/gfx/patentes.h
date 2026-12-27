// Ignis — patentes: cada auto lleva la suya, con el formato del pais (o del estado, o de la ciudad) de donde es. Se pinta al acercarse, letra por letra, en una capa de una textura; en el alfa va cuanto sobresale la chapa estampada.
// Los formatos estan en datos/mundo/patentes.json (herramientas/mundo_patentes.py).
#pragma once
#include "gfx/device.h"

namespace ig {

class Patentes : NoCopy {
public:
    enum Clase : u8 { PARTICULAR, TAXI, COLECTIVO, CARGA, MOTO, OFICIAL, CLASES };
    struct Placa { int capa = -1, malla = 0; float esc = 1; };                                // malla: 0 corta (2 a 1), 1 mediana (3 a 1), 2 larga (la europea); esc: respecto de su medida
    static Patentes& get();
    void cuadro() { cua_++; nuevas_ = 0; }                                                    // al empezar cada cuadro
    Placa de(const dvec3& dir, u32 sem, int clase, bool atras);                               // dir: donde anda el auto; sem: siempre el mismo para el mismo auto. capa -1: todavia no esta pintada
    static constexpr u32 LOCAL = 1u << 31;                                                    // sumado a sem: el auto es de ahi, seguro (el del jugador)
    std::string texto(const dvec3& dir, u32 sem, int clase);                                  // solo las letras (para pruebas)
    void usa(int unidad) { if (!tex_.id) crea(); tex_.bind(unidad); } void destroy(); bool hay() const { return tex_.id != 0; } void hoja(const std::string& archivo, int clase, bool atras);   // todas juntas en una imagen, para revisarlas
    int porCuadro = 6; /* cuantas se pintan como mucho en cada cuadro */
    static constexpr int W = 512, H = 128, N = 96;
private:
    struct Estilo { std::string cod, s, s2, cab, pie, ue, der, sup, alf = "ABCDEFGHJKLMNPRSTUVWXYZ", al2, dig = "0123456789", n, c; float w = 305, h = 152, y = 0, a = 0, an = 0, ac = 0, ap = 0; int malla = 0, letra = 0, nf = 1; float esc = 1; u32 fondo[3] = {0xf6f6f2, 0, 0}, k = 0x17181a, kc = ~0u, kp = ~0u, ks = 0x1b3f94, kue = 0x003399, borde = ~0u; bool jp = false, ar = false, franjas = false, estre = false; };
    struct Capa { u64 clave = 0; u32 uso = 0; Placa p; }; struct Fuente { std::vector<u8> d, info; }; struct Lienzo { std::vector<u8> px; float sx, sy; };
    bool lee(); void crea(); Estilo estilo(const dvec3& casa, int clase, bool atras); void pone(Estilo& e, const Json& j) const; std::string serie(const Estilo& e, const std::string& f, u32 sem) const; dvec3 casa(const dvec3& dir, u32 sem) const;
    void pinta(const Estilo& e, u32 sem, Lienzo& l); float ancho(const std::string& t, float alto, int letra); void letras(Lienzo& l, const std::string& t, float x, float y, float alto, float tope, u32 col, float ali, float rel, int letra); void caja(Lienzo& l, float x0, float y0, float x1, float y1, float r, u32 col, float rel, float borde = 0); const Fuente* quien(u32 cp, int letra, int& g) const;
    Json j_; bool leido_ = false; Fuente fu_[3]; Texture tex_; Capa ca_[N]; std::unordered_map<u64, int> ind_; u32 cua_ = 1; int nuevas_ = 0;
};

} // namespace ig
