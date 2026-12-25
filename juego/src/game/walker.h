// Ignis — persona a pie o flotando con traje: caminar por el patio y las bases, salir de la nave, mochila propulsora, subir y bajar.
#pragma once
#include "game/app.h"

namespace ig {

class Walker : NoCopy {
public:
    Walker(App& a, World& w); ~Walker();
    bool on = false;                                                       // el jugador maneja a la persona
    bool leave(Vessel& ship, std::string* why = nullptr);                  // sale por la escotilla de una nave quieta o en orbita
    void spawn(BodyId b, const dvec3& fixedPos, double yaw, bool suit);    // aparece parado en un punto del suelo (marco fijo del cuerpo)
    void remove();                                                         // desaparece (subio o termino)
    void update(double dt);                                                // teclas, fisica y animacion; el mundo ya avanzo este cuadro
    bool camera(View& v, const dquat& bodyRot) const;                      // primera o tercera persona, en el marco fijo del cuerpo
    void draw(Renderer& R, const dquat& bodyRot);                          // la persona y lo que lleva
    void ui();                                                             // visor, aire, propelente de la mochila, ayudas
    BodyId body() const; bool suited() const; dvec3 fixedPos() const; dvec3 fixedVel() const;   // para el sonido y el terreno
    u32 boarded = 0;                                                       // id de la nave a la que acaba de subir (lo lee y borra la escena de vuelo)
private:
    struct Impl; std::unique_ptr<Impl> i_; mutable View vw_;                 // vw_: ultima camara de la nave, para aparecer del lado que se mira
};

} // namespace ig
