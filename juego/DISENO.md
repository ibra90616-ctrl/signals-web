# Del Patio a Marte — documento de diseño

Juego de cohetes para Steam (Windows x64 y Linux x64) con motor propio, **Ignis**, en C++20 y OpenGL 4.5.
Este documento es la referencia de arquitectura: si algo del código contradice esto, uno de los dos está mal.

## Qué pidió el dueño del proyecto (no negociable)

1. Se empieza con un **cohete de agua chiquito en el patio** y se termina con **cohetes profesionales con componentes reales**.
2. Trabajos del vecindario, **muchos lugares**, hasta fundar **compañías enteras** que hacen cohetes.
3. **Modo historia** y **modo libre** (armar cohetes cuando uno quiera).
4. **Ultra realista**, modelos hechos en **Blender**.
5. Sistema propio de **física, daño y mundo**.
6. **Mundos completamente detallados**: Tierra, Luna y Marte; después se sumaron **Mercurio y Venus**.
7. Para **Steam**, con **motor propio**, y que los cohetes puedan ser **gigantes**.
8. **Más de 100 piezas distintas** para construir cohetes (meta: ~150), cada una con función real en la simulación.

9. **Orden de entrega: V1 = modo libre. V2 = modo historia.** (decisión del dueño, reemplaza el orden anterior)
10. El modo libre tiene un **área de construcción estilo Kerbal Space Program** y el cohete puede llevar **todo lo que
    lleva un cohete real**.
11. **Estación Espacial Internacional**, acople, **reabastecer en el espacio** y **armar estaciones propias**; terreno con vida,
    paracaídas de tela y animaciones.

## V1 — Modo libre (lo que se está construyendo ahora)

**Área de construcción (edificio de ensamblaje).** Editor 3D dentro de un hangar modelado:
- Lista de piezas a la izquierda por categorías, con buscador, miniatura 3D, ficha técnica y favoritos.
- Arrastrar, soltar y encajar por nodos; montaje superficial; simetría radial 1–32 y espejo; imán angular.
- Herramientas de colocar, desplazar, rotar, escalar y re-enraizar; clonar, deshacer/rehacer, subconjuntos.
- Piezas paramétricas: diámetro, largo, material, forma, combustible. Sin límite de tamaño (hasta 18 m+ de diámetro).
- Etapas a la derecha: arrastrar iconos, encender/separar, Δv y empuje/peso por etapa en Tierra, Luna, Marte y vacío.
- Marcadores de centro de masa, empuje y presión; informe del ingeniero (estructura, control, calor, energía, avisos).
- Pintura y calcas, vista de corte (rayos X), banco de pruebas de motor y túnel de viento.
- Guardar, cargar, versiones y cohetes de ejemplo listos para volar.

**Todo lo que tiene un cohete real**, cada cosa con efecto en la simulación:
| Sistema | Qué incluye |
|---|---|
| Estructura | tanques por material y espesor, domos comunes, bafles, interetapas, faldones, estructura de empuje, cofias, adaptadores, bandejas de cables, líneas de alimentación |
| Propulsión | ciclos reales, turbobombas y su arranque, ignitores limitados, cardán, estrangulación, enfriamiento previo, separación de flujo, ulaje, asentamiento |
| Presurización y fluidos | COPV de helio, autógena, reguladores, venteo, evaporación, llenado y drenaje, alimentación cruzada |
| Aviónica | computadora de vuelo, IMU, GPS, rastreador de estrellas, radar, telemetría con alcance real, caja negra, sistema de terminación de vuelo |
| Energía y calor | baterías, paneles, RTG, celda de combustible, reactor, radiadores, aislantes, escudos |
| Control | cardán, vernieres, RCS frío/hipergólico/metano, ruedas de reacción, aletas móviles, rejillas, flaps |
| Separación | pernos pirotécnicos, empujadores neumáticos, banda Marman, anillo de separación en caliente, motores de separación y ulaje |
| Recuperación | paracaídas piloto y principal, patas, airbags, retrocohetes, captura con torre |
| Tripulación | cápsulas, soporte vital, torre de escape, esclusa, trajes, acoples |
| Tierra | plataforma, trinchera y deflector, diluvio, torre de servicio, umbilicales, brazo de tripulación, sujeciones, transportador, tanques de carga, pararrayos |

**Vuelo libre.** Elegir sitio (patio, desierto, costa, otros países, órbita, Luna, Marte), hora y clima; cuenta regresiva
con carga de propelente y secuencia real; vuelo con cámaras, telemetría, mapa orbital, nodos, autopiloto; fallas
opcionales; caminar en primera persona por el centro espacial, la Luna y Marte; rovers y bases.

**V2 — Modo historia.** Vecindario, trabajos, club, empresas y campaña (capítulos de abajo). Usa el mismo taller y el mismo vuelo.

## Convenciones

- Unidades SI. Ángulos en radianes. Tiempo del mundo: segundos desde J2000 (TDB aprox.), `double`.
- Ejes: **Z arriba** en todos lados (igual que Blender). Sitio local: X=Este, Y=Norte, Z=arriba. Cohete: eje en +Z hacia la nariz.
- Marco inercial: eclíptica J2000. Marco fijo al cuerpo: Z = polo norte, X = lon 0, Y = lon 90 E.
- Todo lo posicional del mundo es `double`. Al GPU solo llegan `float` relativos a la cámara.
- Marco de render = marco fijo al cuerpo enfocado. Profundidad invertida, 32F, plano lejano infinito.
- Cubemaps con la convención de caras de OpenGL, muestreados con la dirección en el marco fijo al cuerpo.
- Identificadores en inglés, comentarios y documentos en español. Textos del juego en español e inglés, escritos juntos en el código con `T("es", "en")` y de a pares `["es", "en"]` en los datos.

## Carpetas

| Carpeta | Contenido |
|---|---|
| `src/core` | matemática, hilos, archivos, JSON, ruido, azar |
| `src/plat` | ventana, entrada, bucle principal (SDL3 solo para esto) |
| `src/gfx` | cargador GL, sombreadores, texturas, mallas, renderer, terreno, partículas, interfaz 2D y texto |
| `src/sim` | cuerpos celestes, atmósferas, órbitas, relieve en CPU, piezas, vehículo, propulsión, aerodinámica, calor, estructura, contacto, guiado (sin gráficos: se prueba solo) |
| `src/game` | menús, editor, vuelo, mapa, caminata, guardado, Steam (carga dinámica: el juego corre igual sin Steam); en V2, historia y empresa |
| `src/audio` | mezclador y síntesis |
| `blender` | scripts que generan los modelos (`.blend`) y los exportan |
| `herramientas` | procesado de datos planetarios, texturas, tipografías |
| `datos` | lo que se distribuye con el juego (incluye `datos/sombreadores`, GLSL con `#include`) |

## Simulación

- **Vehículo** = árbol de piezas rígido. Las cargas internas de cada unión se calculan por Newton-Euler recursivo
  (fuerzas externas menos masa por aceleración del subárbol). Si superan la resistencia (fluencia, pandeo NASA SP-8007,
  estabilización por presión), la unión se rompe y nace otro vehículo. Escala a miles de piezas sin uniones elásticas.
- **No hay burbuja de física**: todos los vehículos activos se simulan aunque estén a miles de km (la primera etapa puede
  aterrizar sola mientras la segunda sigue a órbita).
- **Agua**: expansión adiabática del aire, Bernoulli en la boquilla, fase de tubo, fase de aire. Botellas que revientan.
- **Sólidos**: curvas de empuje por geometría de grano. **Líquidos**: termoquímica por combinación, ciclo, presión de cámara,
  relación de expansión, separación de flujo, cavitación. Sin gravedad el propelente flota: antes de encender lo
  asientan solos los chorros de control y, si la nave no tiene, el motor arranca en ralentí.
  Encendidos contados solo si se prenden en Opciones; la computadora se guarda una reserva
  de batería, así ninguna nave queda sorda por esperar.
- **Aerodinámica**: Barrowman + resistencia por Mach + flujo cruzado; momentos por fuerza aplicada en cada pieza.
- **Calor**: Sutton-Graves, radiación, ablación. **Atmósferas**: US Standard 1976 + termosfera, Marte; Luna sin aire.
- **Órbitas**: cónicas parcheadas con propagador universal; efemérides keplerianas de Tierra, Luna y Marte a escala 1:1.

## Historia (capítulos, V2)

1. **El patio** — cohete de agua, trabajos del vecindario, feria de ciencias.
2. **El club** — modelismo con motores A–G, paracaídas, dos etapas pequeñas.
3. **Alta potencia** — desierto, motores H–O, supersónico, recuperación doble, híbridos.
4. **La empresa** — taller, primeros empleados, motor líquido propio, línea de Kármán.
5. **Órbita** — lanzador pequeño, satélites, contratos.
6. **Gigantes** — reutilización, carga pesada, tripulación, divisiones/compañías del grupo.
7. **La Luna** — sobrevuelo, órbita, alunizaje, base.
8. **Marte** — ventana de transferencia, entrada, descenso, aterrizaje, ciudad. Después sigue abierto.

**Cómo funciona.** Los datos están en `datos/historia/` (personajes, capítulos, trabajos, mejoras, empresas y contratos) y las reglas en
`src/game/story.cpp`; las pantallas, en `storyui.cpp`. Un trabajo es una lista de objetivos medibles (`src/sim/goals.h`: altura, órbita, alunizaje,
acople, trasvase, tripulación de vuelta...) que un `Tracker` va marcando durante el vuelo con los mismos datos de la física: no hay guiones
que "hagan pasar" una misión. Cada pieza se compra o se desarrolla; cada vuelo cuesta lo que cuestan sus piezas y su propelente, y lo que
vuelve entero se recupera. Hay deuda con límite, sueldos, reputación y contratos generados según lo que la empresa ya sabe hacer.
Tres partidas (`partidas/historia1..3.json`), separadas del modo libre.

La primera noche se ve un lanzamiento desde el patio; en el final, el propio cohete despega visto desde ese mismo patio.

## Catálogo de piezas (meta ~150)

| Familia | Ejemplos |
|---|---|
| Agua (nivel 0) | botellas PET 0,5–3 L, reforzada, acoples, boquillas 9/15/21 mm, aletas de cartón/coroplast/balsa/3D, conos, lastre, paracaídas de bolsa, temporizador, cápsula de huevo |
| Modelismo (1) | tubos 18–66 mm, ojivas, reducciones, motores A–G, aletas, soporte de motor, cinta/paracaídas, altímetro, carga transparente |
| Alta potencia (2) | tubos de fibra 54–203 mm, carbono, motores H–O, híbrido, bahía de aviónica, piloto y principal, GPS, frenos de aire |
| Orbital (3–5) | tanques Al 2219 / Al-Li / inoxidable / compuesto / domo común / esférico / toroidal, COPV, motores por ciclo, placas de motor 1–33+, interetapas, cofias, separadores, sólidos segmentados, aletas de rejilla, patas, RCS, ruedas de reacción |
| Aviónica y energía | computadora, IMU, rastreador de estrellas, antenas, baterías, paneles, RTG, celda de combustible, reactor |
| Tripulación y espacio | cápsulas, torre de escape, hábitat, soporte vital, esclusa, escudos, radiadores, acoples, motores iónico y nuclear, ISRU |
| Cargas | cubesat, satélites, telescopio, rovers, módulos de base lunar y marciana |

Las piezas de nivel 2 en adelante son paramétricas: diámetro y largo libres, con masa y resistencia calculadas por física.

## Aspecto usado y diseños

Nada parece recién salido de fábrica, pero tampoco destruido ("usado, no destruido"). Cada pieza guarda en el modelo la oclusión y los bordes; el sombreador agrega según el material: pintura saltada en los cantos, chorreados, polvo abajo, óxido, manchas y parches. El jugador maneja por pieza (y por cohete entero) cuatro cosas: **diseño** (54 máscaras de tres colores), **colores**, **desgaste** (0 a 1, de fábrica 0,45) y **hollín** (0 a 1; 0,03 en tanques, 0,06 en aceleradores, 0,25 en la zona de motores; 0,35 ya es muy sucio). El hollín y las quemaduras suben solos con cada vuelo.

## Lugares

`datos/sitios/*.json` dice qué malla va en qué lugar; lo escribe `herramientas/sitios.py` y lo dibuja `src/game/site.cpp`. Cada lugar trae el radio que se aplana del terreno, el punto donde apoya el cohete y la boca de la trinchera (por ahí sale el humo). Los papeles (`mesa`, `brazo`, `brazo_tripulacion`, `grua`, `valla`) le avisan al juego qué piezas se mueven.

**Complejo 1** (cohetes de 1 a 5 m de diámetro, hasta unos 70 m de alto): cubierta a 7 m con trinchera de 10 × 23 m y deflector curvo, mesa de 5 m con cuatro mordazas y dos mástiles de servicio, torre de tramos de 10 m con ascensor, escalera y caños, tres brazos umbilicales y uno de tripulación, grúa giratoria, cuatro pararrayos de 122 m, cuatro torres de luces, diluvio, granja de tanques, torre de agua y cerco. La torre, los brazos y la mesa se acomodan solos al cohete: los tramos se apilan y la mesa se escala con el diámetro.

## Luz de noche y carga de un lugar

- **Exposición.** De noche se expone como un fotógrafo (`Renderer::night`): el promedio baja con la luz que hay, lo iluminado por focos conserva el color y la llama se quema unas veces, no mil. Para medir se usa la escena sin llamas ni humo (`lumS`).
- **La llama alumbra.** Es una luz con largo (`LightDef::largo`), no un punto: llega a la plataforma, al agua, al humo y a las nubes a kilómetros. `uLlama` lleva las dos más fuertes a los sombreadores que no recorren la lista de luces.
- **Sin aire** el cielo no se mide ni se aclara (`uVac`).
- **Carga.** Al entrar a un lugar la pantalla queda en «Preparando el lugar» hasta que están el relieve, el color y las zonas reales (`TerrainView::loading`, tope 25 s). En los guiones de prueba cada cuadro espera al terreno. Mientras faltan las zonas el agua se dibuja quieta (`uNRec` = −1): sin eso las lagunas mostraban rompientes. El relieve de la Tierra se abre en otro hilo mientras suben los modelos.

## Humo, vapor y polvo

La nube del despegue es un volumen (`src/gfx/humo.*`, sombreadores `humo*.glsl`), no carteles sueltos. `fx.cpp` sigue emitiendo bocanadas con su física (trinchera, cubierta, chorro contra el suelo, viento); las que llevan `F_VOL` no se dibujan una por una:

1. **`plan`** elige una caja que sigue a la nube (celdas de 1 a 4 m en una plataforma, milímetros en una botella), le reparte las bocanadas y parte cada una en bochas. La caja se corre de a bloques de 8 celdas y cambia de tamaño por escalones, para que no tiemble. Las que no entran, o si hay menos de cuatro, siguen como partículas.
2. **`fill`** (MODO 0) vuelca las bochas en la grilla. Aparte del espesor se guarda la **profundidad dentro de la unión de las bochas**: de ahí sale el borde nítido con relieve de coliflor. Lo tenue (polvo, bruma, humo viejo) se guarda como velo y no tiene borde.
3. **`light`** (MODO 1) calcula a media resolución cuánta luz llega del sol, del cielo, de las llamas y de los focos, y desde dónde.
4. **`humo.fs`** recorre la grilla a media resolución, en dos capas (delante y detrás del penacho, para que la llama quede en el medio), y `humocomp.fs` la pega respetando los bordes. La nube da sombra sobre el suelo y el cohete.

La opción de nubes manda el tamaño de la grilla: 0 no hay volumen, 1 → 160×80×40, 2 → 256×128×64, 3 → 320×160×80. El dibujo fino viaja con el humo y se renueva con una fase continua (`fase_`), que no depende del tamaño de la celda. Para revisar parpadeos: `efectos plataforma` con `CUADROS=1` y muchos `TIEMPOS` seguidos, y comparar cada foto con la anterior.

El polvo sale del color del suelo del lugar (donde hay pasto, la tierra de abajo; en Marte, canela), y sin aire vuela en línea recta y cae.

## Estaciones, acople y reabastecimiento

La estación es una nave más: un JSON en `datos/naves/iss.json` hecho con piezas `est_*` del catálogo, así que cualquiera puede armar la suya
en el taller, subirla de a módulos y unirlos en órbita. El acople (`src/sim/acople.cpp`) mide distancia, velocidad y alineación de las bocas,
hace captura y cierre, y a partir de ahí las dos naves son un solo cuerpo que se puede volver a separar. El propelente y la electricidad
pasan entre tanques del mismo tipo. La Estación Espacial Internacional está en su órbita real (51,6°, unos 420 km).

## Mundo abierto (desde la 1.5)

Se elige cualquier punto de la Tierra en un globo y se lo recorre en auto, a pie o en avión. Nada del mundo viene en el paquete: se baja mientras se juega y queda copiado en `<carpeta del usuario>/mundo/` (tope de disco en `Mundo::Cfg::topeGB`).

**De dónde sale** (direcciones en `datos/mundo/fuentes.json`, sin claves): calles, edificios, agua y usos del suelo de Overture Maps y OpenStreetMap (teselas de nivel 14 y 13); relieve de los mosaicos Terrarium; fotos del suelo de Sentinel-2. Ciudades, aeropuertos, banderas, patentes y nombres en castellano sí viajan con el juego (`datos/mundo/`, lo escriben `herramientas/mundo_*.py`). El cliente de red es propio (`src/core/red.cpp`: WinHTTP en Windows, libcurl en Linux) y se presenta con un nombre genérico. Los créditos obligatorios están en la pantalla de carga, en el mapa y en Créditos.

**Cómo se arma una tesela** (`src/sim/mundo*.cpp`, unos 2,4 km de lado, en hilos aparte). `Mundo::Impl::siguiente` decide qué bajar o armar según la distancia. `armaTesela` sigue siempre el mismo orden: densidad de lo construido, calles y sus cadenas, usos del suelo, relieve (se limpian los errores de medición, se cavan ríos y se aplanan aeropuertos), perfiles de puentes y pistas, nivelado del suelo contra las calles, orilla, edificios, y al final los objetos, el cableado, los árboles y los carteles. Todo sale de semillas fijas: el mismo lugar es siempre igual. Cada `Region` trae sus costumbres: lado de manejo, techos, colores, faroles, patentes, idioma de los carteles.

**Suelo único.** `Terrain::height` responde igual para el dibujo, las ruedas y los zapatos. Las calles no son mallas: el sombreador del terreno las pinta con su geometría exacta (`calles.glsl`), así no flotan ni se hunden. El mar usa la misma fase de ola en CPU y GPU.

**Vida** (`src/sim/vida*.cpp`): autos que siguen carriles, ceden el paso y respetan semáforos; gente que camina, cruza, espera el colectivo y conversa. Alcanza con simular 600 m alrededor. Lo chocado pasa a la física de verdad.

**Vehículos** (`coche.cpp`, `avion.cpp`, `vehiculo.cpp`): ver [`VEHICULOS.md`](VEHICULOS.md). El auto calcula motor, embrague, caja, diferencial, suspensión y goma 480 veces por segundo. El avión reparte la fuerza del aire en tiras de ala, cola y hélice, así que la pérdida y el efecto suelo salen solos. Hay modo fácil y modo realista en los dos.

**Luz de la ciudad.** Un campo de luz en tres cajas alrededor de la cámara (`campo.*`) junta faroles, vidrieras y carteles; los más cercanos además alumbran como rectángulos. Los reflejos se buscan en este orden: plano exacto (agua quieta, calle mojada, espejos), lo que se ve en pantalla, un cubo trazado alrededor del vehículo y por último el cielo.

**Sin conexión.** Con tres pedidos sin respuesta se da por caída la red: se usa la copia en disco, el tablero lo avisa y se vuelve a intentar cada pocos segundos. Cuando el suelo real llega con alguien ya encima, `Abierto::acomoda` lo sube o lo baja sin golpe. Para probarlo: `IGNIS_SINRED=1` o la orden `red 0` en un guion.

## Extras pedidos (para más adelante)

- **Partes estilo Starship.** Un conjunto para armar una nave gigante de acero de 9 m: cuerpo de anillos soldados, punta, cuatro flaps, losetas hexagonales en la panza, propulsor de 33 motores de metano (13 giran, 20 fijos), separación en caliente, rejillas, puerta de carga, mesa y torre que atrapa con brazos. Buena parte ya está en el catálogo suelta (flaps, rejillas, losetas, motor de metano, pasador de captura); el extra es completar lo que falte y dejar una nave de ejemplo armada. Con nombre y pintura propios del juego.

## Marcas

Los motores y cohetes tienen nombres propios del juego con prestaciones de clase real. No se usan nombres comerciales
de empresas existentes en el juego ni en la tienda.
