// Ignis — renderizador diferido: junta mallas, terreno, cielo, luces, penachos y particulas de un cuadro y lo dibuja.
#pragma once
#include "gfx/mesh.h"
#include "gfx/terrainview.h"
#include "gfx/scatter.h"
#include "gfx/mundoview.h"
#include "gfx/calleview.h"
#include "gfx/huellas.h"
#include "gfx/hierba.h"
#include "gfx/campo.h"
#include "gfx/mar.h"
#include "gfx/humo.h"
#include "sim/venusluz.h"

namespace ig {

const dmat3& galMat();   // inercial -> galactico
struct View { dvec3 pos; dvec3 fwd{0, 1, 0}, up{0, 0, 1}; double fov = 60 * DEG, zn = 0.08; dvec3 right() const { return normalize(cross(fwd, up)); } };
struct Skin { vec3 c1{0.85f, 0.85f, 0.85f}, c2{0.02f, 0.02f, 0.025f}, c3{0.6f, 0.05f, 0.03f}; int design = -1; float v0 = 0, vs = 1; float wear = 0.5f, soot = 0; bool foam = false; };   // foam: la pintura tapa tambien la espuma
struct MeshDraw {
    int mesh = 0; dvec3 pos; quat rot; float scale = 1, dz = 0, taper = 1, coneK = 0, zk = 1; Skin skin; float heat = 290, seed = 0, diam = 1; bool planar = false; float mirror = 1; u8 mark = 0; u64 key = 0; bool shadow = true, own = false; i16 ab = -1; u8 nab = 0; vec3 gira;
}; // gira: cuanto giro sobre si misma en este cuadro (rad, ejes del mundo): una rueda rapida da mas de media vuelta por cuadro y no se puede adivinar comparando con el anterior; ab, nab: abolladuras (lo que devuelve Renderer::abolla, y cuantas); own: es de la nave propia (la sonda viva no la dibuja); zk: achatado en Z; coneK: correccion de la normal en conos; mark: 0 nada, 1 al pasar el raton, 2 seleccionado, 3 invalido, 4 fantasma
struct LightDef { dvec3 pos; float radius = 10; vec3 color; bool spot = false; vec3 dir{0, 0, -1}; float cosAng = 0.7f, largo = 0, tapa = 0; bool brillo = false, suave = false; };          // color: intensidad en kcd; largo > 0: una llama (dir: hacia donde sale; pos: a .36 del largo desde la boca); tapa: tangente del cono que la propia nave deja a oscuras; brillo: en la ciudad solo pone el reflejo, porque lo que alumbra ya esta en el campo de luz; suave: al reves, claridad que rebota y no se refleja en nada
struct HeliceV { dvec3 p; vec3 x, z /* ejes del plano en que gira */; float R = 1, cuerda = .15f, ang = 0 /* de la pala a mitad de la toma */, borra = 1 /* rad que barre */, ve = 1; int palas = 2; };
struct PlumeDef { dvec3 pos; vec3 dir; float re = 0.1f, len = 3, rmax = 1, pr = 1, diam = 0; vec3 c1, c2; float bright = 10, opac = 0.2f, speed = 60, expo = 1.5f, seed = 0; float soot = 0, scat = 0, back = .1f, spread = .045f; int mode = 0; };   // soot: hollin; scat: vapor que dispersa la luz del sol; back: cuanto empieza antes de la salida (en radios); spread: cuanto se abre por metro; mode: 0 llama, 1 plasma de reentrada, 2 cono de vapor, 3 haz de iones
struct ParticleDef { vec3 pos; float size; vec3 color; float alpha; vec3 emit; float rot; vec3 stretch; float type; vec3 axis; float heat = 0; vec3 vel; float vol = 0; };   // pos relativa a la camara; type: 0 humo, 1 chispa, 2 gota, 3 fuego, 4 mancha en el piso (+ semilla 0..0.99); axis: semieje si es alargada; heat: calor del fuego 0..1, radio interior de la mancha o suavidad del humo (0 bochas, 1 niebla); vol: 1 si es humo espeso que puede dibujar el volumen (gfx/humo.h) y vel, su velocidad (m/s), con la que viaja el dibujo fino
struct SkyBody { BodyId id; dvec3 dir; double ang; dmat3 toFixed; float dist = 1; };                                              // astros lejanos
struct GroundMark { dvec3 pos; float r1, r2; int type; };

struct FrameDesc {
    View view; BodyId body = EARTH; double time = 0, dt = 0.016; dvec3 sun{0, 0, 1}; double sunDist = 1.495978707e11; dvec3 moonDir; double moonLux = 0; dquat bodyRot; bool cut = false;
    dvec3 rayoP; float rayo = 0; /* fogonazo de un relampago: donde, y cuantos klx da a 1 km */ float clouds = 0.35f, wet = 0 /* suelo mojado */, rain = 0 /* cuanto llueve ahora */, rainR = .25f /* a menos de esto de la camara no caen gotas: la cabina */, haze = 1; dvec3 wind; double shadowR = 12; bool interior = false; vec3 keyColor{1, 1, 1}; dvec3 keyDir{0.3, 0.4, 0.85}; float keyLux = 1.2f, ambient = 1; bool terrain = true, stars = true, bodies = true; dvec3 shadowCenter; bool useShadowCenter = false; float expBias = 0, expMin = 1e-3f, expMax = 3e3f; float damage = 0; bool waitTerrain = false; float focoD = 0, focoR = 0; /* lente de retrato: distancia de foco (m) y radio del desenfoque en el infinito (fraccion del alto de la imagen); 0 = todo nitido */ dvec3 ownPos, ownAxis{0, 0, 1}; double ownR = 0, ownH = 0; dvec3 weatherAt; float bruma = 1; /* cuanta bruma baja, sobre la que corresponde a la hora y al tiempo */   // own*: cilindro de la nave propia (centro, eje, radio y semilargo; radio 0: no hay), donde vale la sonda viva; weatherAt: direccion del lugar donde vale el tiempo elegido (clouds); cero: donde este la camara
};
struct Contacto { dvec3 p; vec3 x, y, z, h; float k = .94f, alcance = 1.6f, alto = 1e3f; };   // una caja que le tapa el cielo a lo que tiene al lado: centro, ejes y medio lado; cuanto oscurece, hasta donde y hasta que altura sobre su base
struct RenderCfg { int shadowRes = 2048; float scale = 1; bool taa = true, ao = true, bloom = true; int clouds = 2, detail = 2, aniso = 8; double lodK = 1.7; float fill = .5f; int stars = 2, refl = 2; int borra = 1, estilo = 0; float con = 0, sat = 0, temp = 0, bril = 0; int aire = 2; };   // aire: bruma y rayos de Sol (0 apagado, 1 simple, 2 normal, 3 alto); borra: desenfoque de movimiento (0 apagado, 1 suave, 2 normal, 3 fuerte); estilo: gradacion de color (gfx/color.h) y lo que le suma el jugador, de -1 a 1; refl: reflejos de lo que se ve en pantalla (0 apagados); fill: luz de relleno sobre las naves donde no llega el Sol, en el vacio (0 = oscuridad real)

// Juego de superficies de trabajo para una resolucion dada.
struct Targets {
    int w = 0, h = 0; Texture alb, nrm, orm, emi, vel, depth, depthCp, hdr, foco, ao, aoT, hist[2], cloud, cloudD, cloudA, cloudH[2], cloudHD[2], cloudHA[2], bg, lum, lumS, ldr, refl, smk[2], con, mvz, mvT, mvN, mov, aire; std::vector<Texture> bloom; Fbo gbuf, light, aoF, aoTF, histF[2], cloudF, cloudHF[2], lumF, lumSF, ldrF, reflF, smkF, focoF, conF, mvzF, mvTF, mvNF, movF, aireF; std::vector<Fbo> bloomF; int hi = 0, ch = 0; bool full = false, hayNubes = false, memNubes = false, hayRefl = false;   // ch: cual de las dos memorias de nubes es la de este cuadro
    void create(int W, int H, bool full); void destroy();
};

class Renderer : NoCopy {
public:
    static Renderer& get();
    bool init(int w, int h, const RenderCfg& c); void resize(int w, int h); void setCfg(const RenderCfg& c); const RenderCfg& cfg() const { return cfg_; }
    std::vector<HeliceV> helices;                                         // helices girando de la nave propia: los vidrios las dibujan detras (se vacia en cada cuadro)
    void begin();                                                         // vacia las listas del cuadro
    void add(const MeshDraw& d) { draws_.push_back(d); if (own_) draws_.back().own = true; } void own(bool on) { own_ = on; } void add(const LightDef& l) { lights_.push_back(l); } void add(const LuzCerca& l) { cerca_.push_back(l); } void add(const PlumeDef& p) { plumes_.push_back(p); } void add(const ParticleDef& p) { parts_.push_back(p); } void add(const SkyBody& s) { sky_.push_back(s); } void add(const GroundMark& g) { marks_.push_back(g); } void add(const Contacto& c) { cont_.push_back(c); } void tapa(const dvec3& p, const quat& q, const vec3& c, const vec3& h, float k = .94f, float alcance = 1.6f, float alto = 1e3f); /* caja con centro c y medio lado h en los ejes de lo que esta parado en p con giro q */ int abolla(const vec4* v, int n);   /* n abolladuras de dos vec4 (lugar y alcance; hundido y pintura saltada) en el marco de la malla: devuelve lo que va en MeshDraw::ab, o -1 si no entran mas */ void star(const vec3& inertialDir, float mag, float bv) { extraStars_.push_back({inertialDir, mag, bv}); }
    void render(const FrameDesc& f, int screenW, int screenH);            // dibuja y deja la imagen en el framebuffer 0
    void captureProbe(const FrameDesc& f, const dvec3& pos);              // sonda de ambiente de un interior
    // Miniatura de una malla con sus partes: dibuja en la capa 'x,y' del atlas dado.
    void thumb(const std::vector<MeshDraw>& ds, const View& v, Texture& atlas, int x, int y, int size, float soft = 0, bool corta = true /* falso: se llama cuadro a cuadro y no reinicia el suavizado de la escena */); template <class Q> std::vector<MeshDraw> aparte(Q&& q) { auto a = std::move(draws_); auto b = std::move(lights_); auto p = std::move(parts_); draws_.clear(); lights_.clear(); parts_.clear(); q(); auto o = std::move(draws_); draws_ = std::move(a); lights_ = std::move(b); parts_ = std::move(p); return o; } /* lo que dibujaria q, sin ponerlo en la escena */
    bool screenshot(const std::string& path, int w, int h);
    vec3 reflectanceAt(float u, float v) const;                            // desarrollo: pi L / E del ultimo cuadro en un punto de la pantalla (0..1, desde abajo), para comparar con mediciones reales
    TerrainView terrain; ScatterView scatter; MundoView mundo; CalleView calle; Huellas huellas; vec3 smokeDir; /* hacia donde se estira la nube de humo (la trinchera de la plataforma); cero si da lo mismo */ int smokeCal = -1; /* calidad del humo de volumen: -1 la de las nubes, 0 apagado .. 3 */ float exposure = 0.05f; bool groundLoading = false; /* el suelo de este cuadro todavia no esta completo */ float gpuMs = 0; int drawnInst = 0; size_t drawnTris = 0;
    vec3 sunAt(const FrameDesc& f, const dvec3& p) const;                  // color del sol en un punto (transmitancia aproximada en CPU)
    void resetHistory() { cut_ = true; } bool lightsReady() const { return !luzD_; }
private:
    struct InstG { vec4 m0, m1, m2, p0, p1, p2, par, c1, c2, c3, ext, ext2; }; struct Prev { dvec3 pos; quat rot; u32 frame; };
    struct Cmd { u32 c, i, f; i32 bv; u32 bi; }; struct Pass { size_t off = 0; int n = 0; };
    struct UB { mat4 vp, vpn, pvp, ivp, v; vec4 res, cam, up, sol, solE, t, atm, amb, viento, solReal; mat4 somb[4]; vec4 sombK[4]; vec4 luces, nube, espacio, local, capa, pant, vivo[2], llama[2], lluvia, cubo[2]; } ub_{};
    RenderCfg cfg_; Targets main_, small_; SeaView mar_; SmokeVol humo_; CampoLuz campo_; Hierba hierba_; std::vector<MeshDraw> draws_; std::vector<LightDef> lights_; std::vector<LuzCerca> cerca_; std::vector<PlumeDef> plumes_; std::vector<ParticleDef> parts_; std::vector<SkyBody> sky_; std::vector<GroundMark> marks_; std::vector<Contacto> cont_; Buffer bCon_; struct ES { vec3 d; float m, b; }; std::vector<ES> extraStars_;
    std::unordered_map<u64, Prev> prev_; std::vector<InstG> ig_; std::vector<vec4> sph_; std::vector<Cmd> cmds_; std::vector<u32> ids_; std::vector<vec4> bollo_; Buffer bBol_, bUb_, bAtm_, bInst_, bIds_, bCmd_, bLuz_, bPen_, bPar_, bStar_; GLuint seqVao_ = 0, starVao_ = 0; int nStars_ = 0, nReal_ = 0; Buffer seqIds_; dvec3 climaAt_; double baseN_ = 1.05;
    Texture cuC_[2], cuZ_[2]; Fbo cuF_; Targets cuT_; dvec3 cuPos_[2]; int cuA_ = 0, cuCara_ = 0; bool cuOk_ = false, enCubo_ = false; void cubo(const FrameDesc& f); /* cubo de los reflejos trazados: dos, uno que se lee y otro que se va dibujando de a una cara */
    GLuint sinComp_ = 0; /* lee el mapa de sombras sin comparar */ Texture shadow_, tTrans_, tMulti_, tSky_, envRaw_, env_, irr_, envIn_, irrIn_, envMini_, irrMini_, clima_, noise_, via_, luces_, nubDet_; Texture ast_[BODY_COUNT]; Fbo shadowF_[4]; BodyId atmBody_ = NO_BODY; float atmHaze_ = -1; Texture tVen_; VenusLight venus_; bool interiorProbe_ = false; u32 frame_ = 0; dvec3 prevCam_; mat4 prevVP_; bool cut_ = true, again_ = false; float preExp_ = 0.05f, prevPre_ = 0.05f; float probeAge_ = 1e9f, rell_ = 0; dvec3 probeSun_, probePos_; int probeFace_ = 6; Texture vivoRaw_, vivo_, vivoD_, vivoZ_; Fbo vivoF_; int vivoFace_ = 0; bool vivoOk_ = false, own_ = false; dvec3 vivoPos_; float vivoAge_ = 0, ambE_ = 128, ambN_ = 128, vivoE_ = 0;
    struct LuzDat { int n = 0, niv = 0; std::vector<u8> px[6]; std::atomic<int> faltan{6}; }; std::shared_ptr<LuzDat> luzD_; void loadLights(); void pollLights();
    struct Lum { GLuint pbo = 0; GLsync s = nullptr; float pre = 1; } lum_[4]; int lumI_ = 0; std::vector<float> lumBuf_; mat4 cascV_[4]; dvec3 cascC_[4]; double cascR_[4]{};
    Pass mkPass(const vec4* pl, int np, double pxK, bool shadow, bool blend, bool decal, float minR); Pass pack(std::vector<std::pair<u32, u32>>& v); void drawPass(const Pass& p); void bindMesh(); void live(const FrameDesc& f); void setUb(); void lutUpdate(const FrameDesc& f); void probe(const FrameDesc& f); void campo(const FrameDesc& f); void usaSuelo(const FrameDesc& f, Shader& s); void hierba(const FrameDesc& f); void lluvia(const FrameDesc& f, double pxK); struct { dvec3 o, ant, corre; dmat3 E; double t = 0; bool hay = false; } llu_; void shadows(const FrameDesc& f); void instances(const FrameDesc& f); void gbuffer(const FrameDesc& f, Targets& t, const vec4* pl, int np); void lighting(const FrameDesc& f, Targets& t); void contactos(const FrameDesc& f, Targets& t); void renderSmall(const FrameDesc& f, Targets& t, float pre); Targets thumbT_; void loadStars(); void makeNoise(); void makeSky(); void skyUb(const FrameDesc& f, double el, double dip); void drawStars(const FrameDesc& f, Targets& t); void clouds(const FrameDesc& f, Targets& t); void glare(const FrameDesc& f, Targets& t); void aire(const FrameDesc& f, Targets& t); vec4 airV_; float airB_ = 0; Texture* movimiento(const FrameDesc& f, Targets& t, Texture* src); void color(const FrameDesc& f, Shader& s); vec3 whiteBalance(const FrameDesc&) const; double night(const FrameDesc& f, double tgt, double avg, float pre) const; void autoExposure(const FrameDesc& f, Targets& t); void filterEnv(Texture& src, Texture& dst, Texture* irr); void studio(); static void planes(const mat4& vp, vec4 out[6]); static bool drawGround(const FrameDesc& f) { return f.terrain && !f.interior && !(f.body == VENUS && length(f.view.pos) > body(VENUS).radius + 45e3); } // desde arriba de las nubes de Venus el suelo no se ve
};

} // namespace ig
