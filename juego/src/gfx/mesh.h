// Ignis — biblioteca de modelos (paquetes .imp exportados desde Blender) y materiales PBR.
#pragma once
#include "gfx/device.h"

namespace ig {

// 36 bytes. zone: fraccion del estirado longitudinal que recibe el vertice (piezas de largo variable).
struct Vertex {
    vec3 pos; u32 nrm; u32 tan; vec2 uv; u32 color; u8 mat, zone, flags, mat2;                                              // el material ocupa dos bytes: mat | mat2 << 8
    int material() const { return mat | mat2 << 8; } void material(int m) { mat = (u8)m; mat2 = (u8)(m >> 8); }
};
static_assert(sizeof(Vertex) == 36);
// color: R=oclusion ambiental, G=desgaste/borde, B=mascara de pintura (librea), A=emision

// zone: lo mismo que en los vertices, para que lo que cuelga del enganche acompane a la pieza cuando cambia de largo.
struct Socket {
    std::string name; vec3 pos; quat rot; float size = 0, zone = 0; bool axX = false;
    vec3 at(float scale, float dz = 0, float taper = 1, float zk = 1) const { float k = scale * (1 + (taper - 1) * zone); return axX ? vec3(pos.x * scale + zone * dz, pos.y * scale, pos.z * scale) : vec3(pos.x * k, pos.y * k, pos.z * scale * zk + zone * dz); }   // lugar en la pieza ya cambiada de tamano (igual que part.glsl)
};
struct MeshLod { u32 baseVertex = 0, firstIndex = 0, count = 0, verts = 0; float err = 0; };
struct Mesh {
    std::string name; int id = 0; MeshLod lod[4]; int lods = 0; u8 nivel[4] = {0, 0, 0, 0};   // nivel: cual de los que hay se dibuja cuando se pide el 0 (de cerca) .. 3 (lejisimos). La version liviana trae menos niveles: falta alguno del medio y va el mas fino que quede, nunca uno mas tosco
    AABB box; vec3 center; float radius = 0;
    std::vector<Socket> sockets; std::vector<vec3> hull;   // puntos para contacto con el suelo
    std::vector<AABB> boxes;                               // colisionadores (cajas) en coordenadas del modelo
    float baseLen = 0, kmin = 0; bool centered = false, axX = false;   // kmin: por debajo de esa proporcion de largo se achata; centered: origen a media altura; axX: se estira en X
    bool blend = false, decal = false, paintable = false; Json extra;     // blend: contiene materiales transparentes
    const Socket* socket(const char* n) const { for (auto& s : sockets) if (s.name == n) return &s; return nullptr; }
    // Copia en CPU del LOD de fragmentacion (triangulos sueltos) para el sistema de dano.
    std::vector<vec3> tris;
};

// Diseno de pintura (mascara de dos canales en tDes).
struct Design { std::string id, name[2]; int mode = 0; float per = 1; }; // modo: 0 estirado, 1 repetido, 2 desde la base, 3 desde el tope

struct Material {
    std::string name; int layer = 0; vec3 tint{1, 1, 1}; float rough = 1, metal = -1, uvScale = 1, normal = 1, emissive = 0; u32 flags = 0; float aux = 0; int wear = 0;
};
enum MatFlags : u32 { MF_PAINT = 1, MF_GLASS = 2, MF_FOLIAGE = 4, MF_CUTOUT = 8, MF_EMISSIVE = 16, MF_TWOSIDED = 32, MF_CLEARCOAT = 64, MF_WATER = 128, MF_FABRIC = 256, MF_DECAL = 512, MF_FOAM = 1024, MF_PLATE = 2048, MF_SKIN = 4096, MF_FLOOD = 8192 /* de noche lo alumbran reflectores calidos */, MF_JET = 16384 /* agua que cae: chorro.glsl */ };

class MeshLib : NoCopy {
public:
    static MeshLib& get();
    void loadMaterials();                             // datos/materiales.json + texturas (con cache comprimida en la carpeta del usuario)
    void loadSkins();                                 // disenos, calcomanias y desgaste
    int designId(const std::string& id) const { for (size_t i = 0; i < designs.size(); i++) if (designs[i].id == id) return (int)i; return -1; }
    std::vector<Design> designs; Texture tDes, tDecal, tWearA, tWearB;
    void loadPacks(const std::vector<std::string>& files, const std::function<void(float)>& progress = nullptr);   // todos, en paralelo
    bool loadPack(const std::string& file);           // datos/modelos/x.imp
    void finish();                                    // sube a GPU
    const Mesh* find(const std::string& n) const;     // nullptr si no existe
    const Mesh& at(int id) const { return *meshes_[(size_t)id]; }
    int count() const { return (int)meshes_.size(); }
    // Mallas creadas en tiempo de ejecucion (fragmentos, vias, cintas...). Se agregan al mismo buffer.
    int addDynamic(const std::string& name, const std::vector<Vertex>& v, const std::vector<u32>& idx);
    int matId(const std::string& n) const;
    std::vector<Material> mats; std::vector<std::string> layers;
    Texture tAlb, tNrm, tOrm, tAlt; Buffer matBuf, capBuf; void usaRelieve() const { tAlt.bind(58); capBuf.bindBase(GL_SHADER_STORAGE_BUFFER, 6); } /* tAlt y capBuf: el relieve de cada textura (relieve.glsl) */ GLuint vao = 0; Buffer vb, ib, instIds;
    int texSize = 1024;
private:
    std::vector<std::unique_ptr<Mesh>> meshes_; std::unordered_map<std::string, int> byName_;
    struct Pack { std::vector<Vertex> v; std::vector<u32> i; std::vector<std::unique_ptr<Mesh>> m; }; bool parse(const std::string& file, Pack& out) const; void append(Pack& p);
    std::vector<Vertex> v_; std::vector<u32> i_; size_t vCap_ = 0, iCap_ = 0, vUsed_ = 0, iUsed_ = 0;
    void uploadMats(); void cargaRelieve(const std::string& cdir); void setupVao(); void funde();
};

} // namespace ig
