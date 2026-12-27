// Ignis — reparto de plantas y piedras sobre el terreno. Una celda da siempre lo mismo, asi que el dibujo (gfx/scatter) y los choques ven las mismas piedras.
#pragma once
#include "sim/terrain.h"

namespace ig {

enum class SpKind : u8 { Grass, Fern, Bush, Tree, Log, Rock, Litter }; // Litter: hojas y ramitas caidas
struct Species { const char* mesh; SpKind kind; vec3 lo, hi; };          // lo, hi: caja solida de la malla a escala 1 (tronco en los arboles, piedra entera en las rocas)
constexpr int SPECIES = 62, SCATTER_LAYERS = 3;                      // en la placa la especie va en 6 bits: hasta 64
const Species& species(int i);

struct ScatterItem { vec3 p; float s; quat q; vec3 tint; float rank, seed; u8 sp, bosque = 0, poda = 0; };   // poda: arbol de la vereda, sin ramas bajas (disperso.glsl); bosque: 0..3, cuantos arboles hay alrededor; p: respecto del origen de la celda (ejes del planeta); tint: albedo del suelo; rank: 0..1, con la distancia se dejan de dibujar primero los de rank alto
struct ScatterCell { dvec3 o; float r = 0; std::vector<ScatterItem> v; };
struct ScatterLayer { double cell; int grid; double view; };             // lado de la celda (m), candidatos por lado, alcance del dibujo (m)
const ScatterLayer& scatterLayer(BodyId b, int L);                       // 0: arboles y penascos, 1: matas y piedras, 2: pasto y piedritas
int scatterSide(BodyId b, int L);                                        // celdas por lado en cada cara del cubo
u64 scatterKey(BodyId b, int L, const dvec3& dir); dvec3 scatterDir(BodyId b, u64 key); inline int scatterLayerOf(u64 key) { return (int)(key >> 60) & 3; }
void scatterCell(BodyId b, u64 key, ScatterCell& out);                   // se puede llamar desde cualquier hilo
double rockDensity(BodyId b, double D, double w);                        // piedras de mas de D metros por m2; w: 0 llanura vieja, 1 eyeccion fresca

// Lo construido en una base (game/site.cpp): donde no crece nada y donde hay cesped cuidado, en metros de la base. Adentro de lo nivelado solo crece pasto corto, y nunca encima de caminos, casas u hormigon.
struct Obra { struct Suelo { int type; double x, y, r1, r2; }; BodyId b = EARTH; dvec3 o; dmat3 B; double half = 0, cell = .5; int n = 0; std::vector<u8> tapa; std::vector<Suelo> suelo; };
void setObras(std::vector<Obra> v); int obrasVersion(); std::shared_ptr<const std::vector<Obra>> obras();

// Piedras de mas de 35 cm y troncos de arboles cerca de un punto, para chocar.
struct Obstacle { dvec3 c, half; dquat q; bool trunk = false; };         // elipsoide (piedra) o caja parada (tronco), en ejes fijos al planeta
void rocksNear(BodyId b, const dvec3& dir, double radius, std::vector<Obstacle>& out);
bool plantaCerca(BodyId b, const dvec3& p, ScatterItem& it, dvec3& o);       // el arbol cuyo tronco esta mas cerca de p (a menos de un metro) y el origen de su celda: para voltearlo
double obstacleGap(const Obstacle& o, const dvec3& p, dvec3& n);         // distancia con signo a la superficie y normal hacia afuera

} // namespace ig
