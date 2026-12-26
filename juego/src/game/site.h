// Lugares: edificios y equipos puestos sobre el terreno, leidos de datos/sitios/*.json.
#pragma once
#include "gfx/render.h"
#include "sim/dispersion.h"
#include "sim/torre.h"
namespace ig {

struct SitePiece { std::string mesh, role; int id = -1; dvec3 p; double yaw = 0; };      // yaw en radianes; papel: mesa, brazo, grua, valla...
struct SiteSoil { int type; double x, y, r1, r2; };                                       // mancha de suelo: 1 grava, 2 tierra, 3 regolito, 4 pasto; plena hasta r1 y se pierde en r2
struct SiteDef {
    std::string id, name[2]; double r1 = 100, r2 = 250; dvec3 stand, pit; double pitYaw = 0;   // stand: donde apoya el cohete; pit: boca de la trinchera y rumbo de salida
    std::vector<SitePiece> pieces; std::vector<dvec3> pads, people;                               // pads: centro de las losas de aterrizaje; people: x, y y rumbo (radianes) donde se para la gente a mirar
    std::vector<SiteSoil> soil; std::vector<vec4> bare;                                     // bare: rectangulos x0,y0,x1,y1 donde no crece nada
    bool load(const std::string& id, const std::string& ground = "");                       // ground: suelo propio del lugar alrededor de un sitio que se usa en varios lados ("pasto")
};
// Marco de un lugar sobre un planeta (ejes X este, Y norte, Z arriba, girados 'yaw').
struct SiteFrame { dvec3 o; dmat3 B; dquat q; dvec3 at(const dvec3& p) const { return o + B * p; } };
SiteFrame siteFrame(BodyId b, double lat, double lon, double yaw, double flat1, double flat2);
// Estado de las partes que se mueven: brazos y mordazas 0 = contra el cohete, 1 = abiertos; crane: giro de la pluma en radianes.
struct SiteState { float lamps = 0; double arms = 0, crewArm = 1, clamps = 0, crane = 0, tilt = 0, catchArm[2] = {0, 0}, alto = 0; };   // tilt: cuanto se recosto el erector (radianes); catchArm: brazos de captura derecho e izquierdo, 0 abiertos y 1 cerrados (CatchTower::arm); alto: hasta donde llega el cohete sobre su apoyo (m), para apuntar los reflectores
bool siteTower(const SiteDef& s, const SiteFrame& f, BodyId b, const std::string& place, CatchTower& t);   // torre de captura del lugar, lista para World::addTower; falso si no tiene
Obra siteWorks(const SiteDef& s, const SiteFrame& f, BodyId b);                                           // lo que tapa el suelo (caminos, casas, hormigon) y el cesped del lugar, para que el pasto no crezca encima: setObras()
void drawSite(Renderer& R, const SiteDef& s, const SiteFrame& f, const SiteState& st, u64 key0 = 1u << 20);

} // namespace ig
