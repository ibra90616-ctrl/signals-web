// Ignis — monumentos famosos: modelos hechos a mano (datos/modelos/monumentos.imp) puestos en su lugar real, en vez del bloque que trae el mapa. Donde van: datos/mundo/monumentos.json, que escribe blender/monumentos.py
#pragma once
#include "core/math.h"
#include <string>
#include <vector>

namespace ig {

struct MonuM {
    struct Quita { vec2 c; float r = 0, area = 1e9f, desde = -1; };      // se sacan los edificios del mapa con el centro a menos de r metros de c (hasta esa area; desde: solo las partes que arrancan a esa altura o mas)
    struct Cuerpo { float z0 = 0, z1 = 0; std::vector<vec2> p; };        // lo que frena: contorno en metros del modelo, entre dos alturas sobre su piso
    std::string malla, es, en; dvec3 dir; dvec2 m; double la = 0, lo = 0; // m: lugar en el mapa (0..1)
    float rumbo = 0, esc = 1, sube = 0, r = 50, plana = 0; double alt = -1e9; int rep = 1; float inclina = 0, hacia = 0; vec2 reloj; // inclina, hacia: cuanto se cae y para donde (del norte al este), en radianes. reloj: si tiene, distancia del eje al plano de las agujas y altura del centro. rumbo: para donde mira el frente (+Y), del norte al este, en radianes. plana: radio con el suelo parejo. alt: altitud fija del piso, si no va el suelo. rep: el modelo es un pedazo que se repite girado
    std::vector<Quita> quita; std::vector<Cuerpo> cuerpos;
    dvec2 aMapa(const vec2& p) const;                                    // punto del modelo -> metros al este y al norte del centro
};
const std::vector<MonuM>& monumentosM();
double pisoMonu(const MonuM& m);                                         // altitud donde se apoya, con el relieve que haya cargado

} // namespace ig
