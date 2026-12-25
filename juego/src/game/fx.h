// Ignis — efectos: llamas, humo, vapor, polvo, chispas, explosiones, restos, salpicaduras, calor de reentrada y las luces que dan.
// Todo vive en el marco fijo del cuerpo que se mira y se mueve con el viento y la gravedad del lugar.
#pragma once
#include "game/craftview.h"

namespace ig {

class Fx : NoCopy {
public:
    static Fx& get();
    void init();                                                                                   // despues de cargar los modelos
    void reset();                                                                                  // al cambiar de escena: borra todo, tambien 'pad' (ponerla despues). El cambio de cuerpo se detecta solo en update
    // Lugar de despegue: por donde sale el humo de la plataforma. deluge: caudal del diluvio, 0..1.
    struct Pad { bool on = false; dvec3 stand, pit, dir, up; double deluge = 0, size = 1; } pad;    // marco fijo del cuerpo; dir: hacia donde sale la trinchera; size: escala (1 = plataforma mediana)
    void events(const World& w, const std::vector<SimEvent>& ev);                                   // lo que acaba de pasar en la simulacion
    void update(const World& w, BodyId body, const dquat& bodyRot, const dvec3& cam, double dt);    // emite y avanza; dt: segundos de simulacion (0 en pausa)
    void draw(Renderer& R, const FrameDesc& f, const World& w, const dquat& bodyRot);               // penachos, particulas, luces y restos
    double shake = 0;                                                                              // cuanto tiembla la camara ahora (0..1)
    int count() const; int pieces() const; int bad();                                              // para las pruebas: particulas dibujadas en el ultimo cuadro, pedazos sueltos, valores rotos descartados desde la ultima consulta
    float quality = 1;                                                                             // 0.3 .. 1.5: cantidad de particulas
private:
    void clear(); struct Impl; std::unique_ptr<Impl> i_;
};

} // namespace ig
