// Lugares: edificios y equipos puestos sobre el terreno, leidos de datos/sitios/*.json.
#pragma once
#include "gfx/render.h"
namespace ig {

struct SitePiece { std::string mesh, role; int id = -1; dvec3 p; double yaw = 0; };      // yaw en radianes; papel: mesa, brazo, grua, valla...
struct SiteDef {
    std::string id, name[2]; double r1 = 100, r2 = 250; dvec3 stand, pit; double pitYaw = 0;   // stand: donde apoya el cohete; pit: boca de la trinchera y rumbo de salida
    std::vector<SitePiece> pieces;
    bool load(const std::string& id);
};
// Marco de un lugar sobre un planeta (ejes X este, Y norte, Z arriba, girados 'yaw').
struct SiteFrame { dvec3 o; dmat3 B; dquat q; dvec3 at(const dvec3& p) const { return o + B * p; } };
SiteFrame siteFrame(BodyId b, double lat, double lon, double yaw, double flat1, double flat2);
// Agrega todas las piezas al cuadro. lamps: 0 apagadas, 1 encendidas. armOpen: 0 brazos contra el cohete, 1 retirados.
void drawSite(Renderer& R, const SiteDef& s, const SiteFrame& f, float lamps, double armOpen, u64 key0 = 1u << 20);

} // namespace ig
