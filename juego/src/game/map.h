// Ignis — mapa orbital: trayectorias, astros, naves, nodos de maniobra, elegir objetivo y lugar de aterrizaje, planificar viajes.
#pragma once
#include "game/app.h"
#include "game/nav.h"

namespace ig {

class MapView : NoCopy {
public:
    MapView(App& a, World& w, Autopilot& ap, Nav& nav); ~MapView();
    void open(); void close();              // al entrar y al salir del mapa
    void update(double dt);                 // camara, raton, nodos; el mundo ya avanzo este cuadro
    void frame(FrameDesc& f);               // el planeta de lejos, el cielo; las lineas van en ui()
    void ui();                              // orbitas, marcas y paneles
    bool back();                            // Escape: true si cerro algo propio (menu, panel)
private:
    struct Impl; std::unique_ptr<Impl> i_;
};

} // namespace ig
