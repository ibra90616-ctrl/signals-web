// Ignis — textos de las piezas: que es, para que sirve y sus datos, segun el tamano. Los usan el taller y el vuelo.
#include "game/partinfo.h"

namespace ig {

const TypeInfo& typeInfo(PT t) {
    static const TypeInfo I[(int)PT::COUNT] = {
        {"droplet", "Botella a presión", "Pressure bottle", "Guarda agua y aire comprimido. El aire empuja el agua por la boquilla y el cohete sale disparado.", "Holds water and compressed air. The air pushes the water out of the nozzle and the rocket shoots up."},
        {"link", "Unión de botellas", "Bottle joiner", "Une dos botellas por las bocas o por las bases para que trabajen como una sola.", "Joins two bottles neck to neck or base to base so they work as one."},
        {"droplets", "Boquilla", "Nozzle", "Por acá sale el agua. Más ancha: más empuje y menos tiempo.", "The water leaves through here. Wider means more thrust for less time."},
        {"wind", "Aleta", "Fin", "Corre el centro de presión hacia atrás para que el cohete vuele derecho. Poné tres o cuatro, abajo de todo.", "Moves the center of pressure back so the rocket flies straight. Use three or four, at the very bottom."},
        {"cone", "Nariz", "Nose cone", "Abre el aire con la menor resistencia posible.", "Splits the air with as little drag as possible."},
        {"weight", "Lastre", "Ballast", "Peso para correr el centro de masa hacia adelante y ganar estabilidad.", "Weight that moves the center of mass forward for more stability."},
        {"umbrella", "Paracaídas", "Parachute", "Frena la bajada. Si se abre demasiado rápido, se rompe.", "Slows the descent. If it opens too fast, it tears."},
        {"timer", "Temporizador", "Timer", "Suelta el paracaídas después de unos segundos.", "Releases the parachute after a few seconds."},
        {"egg", "Carga", "Payload", "Algo delicado que hay que traer entero.", "Something fragile that has to come back in one piece."},
        {"camera", "Cámara", "Camera", "Filma el vuelo desde el cohete. Se elige en vuelo con la tecla de cámara.", "Films the flight from the rocket. Pick it in flight with the camera key."},
        {"gauge", "Instrumento", "Instrument", "Mide y guarda los datos del vuelo.", "Measures and records the flight data."},
        {"cylinder", "Tubo", "Tube", "Cuerpo del cohete. Lleva adentro el motor y el paracaídas.", "Rocket body. The motor and the parachute go inside."},
        {"cone", "Adaptador", "Adapter", "Une dos diámetros distintos.", "Joins two different diameters."},
        {"box", "Estructura", "Structure", "Pieza que aguanta y une a las demás.", "Holds and joins the other parts."},
        {"flame", "Motor sólido", "Solid motor", "Arde entero una vez encendido: no se puede apagar ni regular.", "Burns all the way once lit: it can't be stopped or throttled."},
        {"arrow-up-down", "Guía", "Launch guide", "Corre por la varilla o el riel hasta que el cohete tiene velocidad para estabilizarse solo.", "Slides on the rod or rail until the rocket is fast enough to stabilise by itself."},
        {"package", "Bahía de carga", "Payload bay", "Espacio cerrado para llevar cosas.", "Closed space for carrying things."},
        {"flame", "Motor híbrido", "Hybrid motor", "Combustible sólido con oxidante líquido: se puede apagar.", "Solid fuel with liquid oxidiser: it can be shut down."},
        {"separator-horizontal", "Frenos de aire", "Air brakes", "Aletas que salen del cuerpo para clavar el apogeo justo donde querés.", "Flaps that come out of the body to hit the exact apogee you want."},
        {"unlink", "Separador", "Decoupler", "Corta la unión y empuja las dos partes.", "Cuts the joint and pushes both parts away."},
        {"navigation", "Aguja", "Aerospike", "Corre la onda de choque hacia adelante y baja la resistencia en supersónico.", "Moves the shock wave forward and lowers supersonic drag."},
        {"split", "Cofia", "Fairing", "Protege la carga mientras hay aire y se abre en dos en el espacio.", "Protects the payload while there is air and splits in two in space."},
        {"cylinder", "Tanque", "Tank", "Guarda combustible y oxidante. Elegí el propelente según el motor.", "Stores fuel and oxidiser. Pick the propellant your engine uses."},
        {"circle-dot", "Presurizador", "Pressurant", "Helio a alta presión para mantener firmes los tanques.", "High-pressure helium that keeps the tanks firm."},
        {"flame", "Motor", "Engine", "Quema propelente líquido. Se regula, se orienta y, según el modelo, se vuelve a encender.", "Burns liquid propellant. It throttles, gimbals and, depending on the model, restarts."},
        {"rocket", "Acelerador sólido", "Solid booster", "Mucho empuje y muy simple, pero no se apaga.", "Lots of thrust and very simple, but it can't be shut down."},
        {"between-vertical-start", "Interetapa", "Interstage", "Tubo que tapa el motor de la etapa de arriba.", "Tube that covers the upper stage engine."},
        {"cylinder", "Faldón", "Skirt", "Protege los motores y reparte la carga en la base.", "Protects the engines and spreads the load at the base."},
        {"circle-dot", "Placa de motores", "Engine plate", "Lleva varios motores. Un motor soltado acá se copia en todos los lugares.", "Carries several engines. One engine dropped here is copied to every slot."},
        {"minus", "Puntal", "Strut", "Ata dos partes para que no se muevan.", "Ties two parts so they don't move."},
        {"droplets", "Línea de alimentación", "Fuel line", "Pasa propelente de un tanque a otro mientras quema.", "Moves propellant from one tank to another while burning."},
        {"refresh-cw", "Ruedas de reacción", "Reaction wheels", "Giran la nave sin gastar propelente. Se saturan si las forzás mucho tiempo.", "Turn the ship without using propellant. They saturate if pushed for long."},
        {"move", "Propulsores RCS", "RCS thrusters", "Chorros chicos para girar y moverse en el vacío. Imprescindibles para acoplar.", "Small jets for turning and translating in vacuum. Essential for docking."},
        {"grid-3x3", "Rejilla aerodinámica", "Grid fin", "Timón plegable para guiar la bajada de una etapa.", "Folding control surface that steers a returning stage."},
        {"wind", "Alerón", "Flap", "Superficie grande que frena y dirige la caída de panza.", "Large surface that brakes and steers a belly-first fall."},
        {"arrow-down-up", "Timón de gases", "Jet vane", "Desvía el chorro del motor para guiar cuando todavía no hay aire que empuje.", "Deflects the engine jet to steer while there is no airspeed yet."},
        {"gamepad-2", "Computadora de mando", "Command unit", "Controla la nave sin tripulación: estabiliza, apunta y sigue el autopiloto.", "Flies the ship without a crew: stabilises, points and follows the autopilot."},
        {"radio-tower", "Antena", "Antenna", "Comunica la nave con la Tierra.", "Links the ship with Earth."},
        {"bomb", "Terminación de vuelo", "Flight termination", "Destruye el cohete si se desvía. Obligatorio en los campos de tiro reales.", "Destroys the rocket if it strays. Mandatory at real ranges."},
        {"lightbulb", "Luz", "Light", "Ilumina o marca la posición.", "Illuminates or marks the position."},
        {"battery-charging", "Batería", "Battery", "Guarda electricidad para la aviónica, las ruedas y los motores eléctricos.", "Stores electricity for avionics, wheels and electric engines."},
        {"sun", "Panel solar", "Solar panel", "Da electricidad cuando le pega el sol.", "Makes electricity when sunlit."},
        {"zap", "Generador", "Generator", "Da electricidad sin depender del sol.", "Makes electricity without the sun."},
        {"thermometer", "Radiador", "Radiator", "Tira el calor al espacio.", "Dumps heat into space."},
        {"anchor", "Pata de aterrizaje", "Landing leg", "Se despliega y amortigua el toque.", "Deploys and cushions the touchdown."},
        {"cloud", "Airbag", "Airbag", "Bolsas que se inflan para caer sin romperse.", "Bags that inflate for a soft crash."},
        {"shield", "Escudo térmico", "Heat shield", "Aguanta el calor de la entrada a la atmósfera. Tiene que ir adelante al entrar.", "Withstands re-entry heat. It has to face forward on entry."},
        {"anchor", "Pasador de captura", "Catch pin", "La torre agarra el cohete de estos pernos.", "The tower grabs the rocket by these pins."},
        {"circle-dot", "Rueda", "Wheel", "Para andar por el suelo de otros mundos.", "For driving on other worlds."},
        {"users", "Cápsula", "Capsule", "Lleva tripulación y manda la nave.", "Carries crew and commands the ship."},
        {"house", "Hábitat", "Habitat", "Lugar para vivir y trabajar.", "A place to live and work."},
        {"door-open", "Esclusa", "Airlock", "Por acá se sale al vacío con traje.", "The way out into vacuum in a suit."},
        {"heart-pulse", "Soporte vital", "Life support", "Aire, agua y temperatura para la tripulación.", "Air, water and temperature for the crew."},
        {"combine", "Puerto de acople", "Docking port", "Une dos naves. Con esto se arman estaciones y se trasvasa combustible.", "Joins two ships. This is how stations are built and fuel is transferred."},
        {"triangle-alert", "Torre de escape", "Escape tower", "Arranca la cápsula del cohete si algo sale mal.", "Rips the capsule off the rocket if something goes wrong."},
        {"arrow-up-down", "Escalera", "Ladder", "Para bajar al suelo.", "To climb down to the ground."},
        {"user", "Asiento exterior", "External seat", "Lleva a una persona con traje, al aire libre.", "Carries one suited person in the open."},
        {"satellite", "Satélite", "Satellite", "Carga que se deja en órbita.", "Payload to leave in orbit."},
        {"layers", "Dispensador", "Dispenser", "Suelta muchos satélites chicos.", "Releases many small satellites."},
        {"car", "Rover", "Rover", "Vehículo para explorar la superficie.", "Vehicle for exploring the surface."},
        {"building", "Módulo de base", "Base module", "Parte de una base en otro mundo.", "Part of a base on another world."},
        {"factory", "Planta ISRU", "ISRU plant", "Fabrica propelente con hielo y aire del lugar.", "Makes propellant from local ice and air."},
        {"drill", "Perforadora", "Drill", "Saca hielo del suelo para la planta ISRU.", "Digs ice out of the ground for the ISRU plant."},
        {"beaker", "Ciencia", "Science", "Experimentos para dejar en la superficie.", "Experiments to leave on the surface."},
        {"flag", "Bandera", "Flag", "Para dejar marca.", "To leave a mark."},
        {"rocket", "Lanzador", "Launcher", "Base con guía desde donde despega el cohete.", "Guided base the rocket takes off from."},
        {"lock", "Sujeción", "Hold-down", "Sostiene el cohete en la mesa hasta que los motores empujan de verdad.", "Holds the rocket on the table until the engines really push."}};
    return I[clampv((int)t, 0, (int)PT::COUNT - 1)];
}
const char* cycleName(Cycle c) { static const char* N[][2] = {{"alimentado a presión", "pressure-fed"}, {"monopropelente", "monopropellant"}, {"bomba eléctrica", "electric pump"}, {"generador de gas", "gas generator"}, {"combustión escalonada", "staged combustion"}, {"flujo completo", "full flow"}, {"expansor", "expander"}, {"iónico", "ion"}, {"nuclear térmico", "nuclear thermal"}}; return N[clampv((int)c, 0, 8)][gLang ? 1 : 0]; }
std::string kwStr(double kw) { return std::fabs(kw) < 1 ? strf("%.0f W", kw * 1000) : strf("%.1f kW", kw); }
std::string moneyStr(double c) { return c <= 0 ? std::string("—") : c < 1e4 ? "$" + num(c) : c < 1e6 ? strf("$%.0f k", c / 1e3) : c < 1e9 ? strf("$%.1f M", c / 1e6) : strf("$%.2f B", c / 1e9); }
std::string sizeStr(double m) { return m < .1 ? strf("%.0f mm", m * 1000) : m < 1 ? strf("%.1f cm", m * 100) : strf("%.2f m", m); }

void partRows(const PartDef& d, double D, double L, double D2, const PartCfg& c, Rows& r) {
    PartPhys p = partPhys(d, D, L, D2, c); auto add = [&](const char* k, const std::string& v) { r.push_back({k, v}); }; const Json& x = d.x;
    switch (d.type) {
    case PT::Engine: { EngineSpec e = engineSpec(d, D, c); add(T("Empuje en vacío", "Vacuum thrust"), forceStr(e.F)); if (e.ispSl > 0) add(T("A nivel del mar", "At sea level"), forceStr(maxv(0., e.F * e.ispSl / e.isp))); add(T("Impulso específico", "Specific impulse"), e.ispSl > 0 ? strf("%.0f / %.0f s", e.ispSl, e.isp) : strf("%.0f s", e.isp)); if (e.prop >= 0) add(T("Propelente", "Propellant"), T(propInfo(e.prop).name[0], propInfo(e.prop).name[1])); add(T("Ciclo", "Cycle"), cycleName(e.cycle)); if (e.pc > 0) add(T("Presión de cámara", "Chamber pressure"), strf("%.0f bar", e.pc)); add(T("Consumo", "Flow rate"), massStr(e.mdot()) + "/s"); add(T("Regula hasta", "Throttles to"), e.thrMin < .999 ? strf("%.0f %%", e.thrMin * 100) : T("no regula", "fixed")); if (e.gimbal > 0) add(T("Cardán", "Gimbal"), strf("±%.1f°", e.gimbal / DEG)); add(T("Encendidos", "Ignitions"), e.ignitions > 90 ? T("sin límite", "unlimited") : std::to_string(e.ignitions)); if (e.kw > 0) add(T("Consumo eléctrico", "Power draw"), kwStr(e.kw)); break; }
    case PT::SolidL: case PT::SolidS: case PT::Hybrid: { SolidSpec s = solidSpec(d, D, L, &c); add(T("Impulso total", "Total impulse"), s.It > 1e6 ? strf("%.0f MN·s", s.It / 1e6) : s.It > 1e4 ? strf("%.0f kN·s", s.It / 1e3) : strf("%.1f N·s", s.It)); add(T("Empuje medio", "Average thrust"), forceStr(s.It / maxv(.01, s.tb))); add(T("Empuje máximo", "Peak thrust"), forceStr(s.Fmax)); add(T("Duración", "Burn time"), strf("%.1f s", s.tb)); if (s.delay >= 0) add(T("Retardo", "Delay"), strf("%.0f s", s.delay)); add(T("Propelente", "Propellant"), massStr(s.prop)); break; }
    case PT::Tank: { if (p.propId >= 0) add(T("Propelente", "Propellant"), T(propInfo(p.propId).name[0], propInfo(p.propId).name[1])); add(T("Capacidad", "Capacity"), massStr(p.ox.cap + p.fu.cap)); add(T("Volumen", "Volume"), p.vol < 1 ? strf("%.0f L", p.vol * 1000) : strf("%.1f m³", p.vol)); if (p.mat) add(T("Pared", "Wall"), strf("%.1f mm", p.wall * 1000)); break; }
    case PT::Bottle: add(T("Volumen", "Volume"), strf("%.2f L", p.vol * 1000)); add(T("Revienta a", "Bursts at"), strf("%.0f bar", x["pmax"].num())); break;
    case PT::WaterNozzle: add(T("Diámetro de paso", "Throat"), sizeStr(x["paso"].num(x["garganta"].num(D)))); break;
    case PT::Chute: { double k = D / d.d[2], A = x["area"].num() * k * k; add(T("Superficie", "Area"), strf("%.2f m²", A)); add(T("Coeficiente", "Drag coefficient"), strf("%.2f", x["cd"].num(.8))); add(T("Aguanta hasta", "Survives up to"), speed(std::sqrt(2 * x["qmax"].num(1000) / 1.225))); int n = x["n"].i(1); if (n > 1) add(T("Velas", "Canopies"), std::to_string(n)); break; }
    case PT::Wheel: { double k = std::pow(D / d.d[2], 3); add(T("Torque", "Torque"), strf("%.2f N·m", x["torque"].num() * k)); add(T("Momento máximo", "Max momentum"), strf("%.0f N·m·s", x["h"].num() * k)); add(T("Consumo", "Power draw"), kwStr(x["w"].num() / 1000)); break; }
    case PT::Rcs: { double k = sqr(D / d.d[2]); add(T("Empuje por tobera", "Thrust per nozzle"), forceStr(x["F"].num() * 1000 * k)); add(T("Toberas", "Nozzles"), std::to_string(x["tob"].i(1))); add(T("Impulso específico", "Specific impulse"), strf("%.0f s", x["isp"].num())); int q = propId(x["prop"].str()); if (q >= 0) add(T("Propelente", "Propellant"), T(propInfo(q).name[0], propInfo(q).name[1])); break; }
    case PT::Battery: add(T("Energía", "Energy"), strf("%.1f kWh", x["kwh"].num(x["bat"].num()) * std::pow(D / d.d[2], 3))); break;
    case PT::Panel: if (x["efi"].num() > 0) add(T("Eficiencia", "Efficiency"), strf("%.0f %%", x["efi"].num() * 100)); break;
    case PT::Generator: add(T("Potencia", "Power"), kwStr(x["kw"].num(x["w"].num() / 1000) * (d.m > 0 ? partMassScaled(d, D, L) / d.m : 1))); break;
    case PT::Decoupler: add(T("Velocidad de separación", "Separation speed"), strf("%.1f m/s", x["dv"].num())); break;
    case PT::Capsule: add(T("Tripulantes", "Crew"), std::to_string(x["trip"].i())); if (x["dias"].num() > 0) add(T("Autonomía", "Endurance"), strf(T("%.0f días", "%.0f days"), x["dias"].num())); break;
    case PT::Leg: add(T("Carga por pata", "Load per leg"), massStr(x["carga"].num())); add(T("Recorrido", "Stroke"), sizeStr(x["carrera"].num(.3))); break;
    case PT::Shield: add(T("Aguanta", "Withstands"), strf("%.0f °C", d.Tmax - 273)); break;
    case PT::Fin: add(T("Envergadura", "Span"), sizeStr(D)); add(T("Cuerda", "Chord"), sizeStr(L)); break;
    default: break;
    }
    if (p.press > 2e5 && d.type != PT::Engine) add(T("Presión interna", "Internal pressure"), strf("%.0f bar", p.press / 1e5)); if (d.type != PT::Fin) add(T("Medidas", "Size"), "Ø" + sizeStr(D) + " × " + sizeStr(L)); add(T("Masa vacía", "Dry mass"), massStr(p.dry)); if (p.prop > 0 && d.type == PT::Tank) add(T("Masa llena", "Full mass"), massStr(p.dry + p.prop)); add(T("Costo", "Cost"), moneyStr(p.cost)); add(T("Temperatura máxima", "Max temperature"), strf("%.0f °C", d.Tmax - 273));
}

} // namespace ig
