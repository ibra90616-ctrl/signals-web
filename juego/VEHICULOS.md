# Vehículos: cómo tienen que venir los modelos

Vale para los autos y aviones hechos acá (`blender/vehiculos.py`) y para los que manda el usuario (los convierte `herramientas/importar_vehiculo.py`).
Cada vehículo son dos cosas: mallas en un paquete `.imp` y una ficha `datos/vehiculos/<id>.json` con peso, motor, ruedas y vuelo.

## Ejes y origen
Metros. **+Y adelante, +X a la derecha, +Z arriba.** (En Blender: el frente mira a +Y.)
- Auto: origen en el piso, en el medio entre los dos ejes de ruedas, con el auto apoyado y sin ocupantes.
- Avión: origen en el centro de gravedad normal; el eje Y paralelo al larguero del fuselaje (actitud de crucero, no la de estacionado).

## Mallas
`auto_<id>` o `avion_<id>` es el cuerpo **sin nada que se mueva**. Lo que se mueve o se puede romper va en mallas aparte llamadas `<cuerpo>__<parte>`,
modeladas con los mismos ejes que el cuerpo y con **su bisagra (o su centro) en el origen**. En el cuerpo hay un enganche con el mismo nombre
que la parte: dice dónde va, y su cuaternión lleva **+Z local al eje de giro**. Así todo gira igual: ángulo positivo alrededor de ese eje.
Si una parte no está, el juego sigue sin ella (los modelos ajenos casi nunca traen todo).

Partes del auto (i = izquierda, d = derecha, D = delante, T = atrás):
| parte | eje de giro (+Z del enganche) | notas |
|---|---|---|
| `rueda` | (sin enganche propio) | una sola malla, eje X, **cara de afuera hacia +X**; el juego la da vuelta para el lado izquierdo |
| enganches `rueda_Di rueda_Dd rueda_Ti rueda_Td` | – | centro de cada rueda, tamaño = radio |
| `pinza` | – | pinza de freno, quieta, para la rueda derecha (opcional) |
| `volante` | hacia el conductor | |
| `aguja_vel`, `aguja_rpm` | hacia el conductor | aguja apuntando a las 12 (+arriba de la esfera); malla compartida `aguja` si son iguales |
| `capo` | X (bisagra atrás, junto al parabrisas) | |
| `baul` | X (bisagra adelante) | baúl o portón |
| `puerta_i`, `puerta_d` (y `puerta_Ti`, `puerta_Td`) | Z (bisagra adelante) | con su vidrio y su tapizado por dentro |
| `paragolpe_D`, `paragolpe_T` | – | se desprenden |
| `espejo_i`, `espejo_d` | – | |
| `parabrisas`, `luneta` | – | vidrio solo, para poder romperlo |
| `luz_baja`, `luz_freno`, `luz_pos`, `luz_marcha`, `luz_guino_i`, `luz_guino_d` | – (van en el origen del cuerpo, sin enganche) | cáscaras emisivas 1 mm por delante de cada óptica; se dibujan solo cuando están prendidas |

Enganches sueltos del auto: `ojo` (ojos del conductor), `ojo_acomp`, `faro_i`, `faro_d` (+Z = hacia donde alumbra), `tras_i`, `tras_d`, `escape` (+Z = hacia donde sale el humo).

Partes del avión:
| parte | eje de giro | positivo quiere decir |
|---|---|---|
| `helice` (o `helice1`, `helice2`) | +Y adelante | malla de las palas y el cono |
| `disco` | igual que `helice` | disco liso para cuando gira rápido |
| `aleron_i`, `aleron_d` | a lo largo de la bisagra, hacia +X | borde de fuga hacia **abajo** = positivo |
| `flap_i`, `flap_d` | igual | hacia abajo = positivo |
| `elevador` | +X | borde de fuga hacia abajo = positivo |
| `timon` | +Z | borde de fuga hacia la izquierda (−X) = positivo |
| `nariz` | +Z | pata y horquilla de la rueda que dobla (de nariz o de cola) |
| `rueda_N`, `rueda_i`, `rueda_d` | +X | ruedas; si son iguales, una sola malla `rueda` y enganches `rueda_N`… |
| `volante_i`, `volante_d` | hacia el piloto | mandos |
| `acelerador` | – | se corre a lo largo de Y |
| `aguja_vel`, `aguja_alt`, `aguja_alt2`, `aguja_vert`, `aguja_rpm`, `aguja_rumbo` | hacia el piloto | instrumentos |
| `horizonte` | hacia el piloto | disco celeste y marrón detrás de su marco |
| `puerta_i`, `puerta_d` | por la bisagra | |
| `luz_nav_i` (roja), `luz_nav_d` (verde), `luz_cola`, `luz_baliza`, `luz_destello`, `luz_aterriza` | – | emisivas |

Enganches sueltos del avión: `ojo`, `ojo_acomp`, `faro`, `escape`, `punta_i`, `punta_d` (puntas de ala), `cola` (lo que puede tocar atrás).

## Calidad
- Cuerpo con chapa en **cuadros de 12 cm o menos** en el nivel 0 (el choque empuja vértices: con triángulos grandes no se abolla).
- Interior de verdad donde se ve desde el asiento: tablero, volante, asientos, techo, parantes. Nada de caras sin espesor vistas de atrás.
- Vidrio `vidrio` (transparente) en las ventanas; ópticas con reflector y cubierta.
- Presupuesto: auto 40–90 mil triángulos, avión 50–110 mil, en el nivel 0. El resto de los niveles se hacen solos.
- Pintura en `librea` (la elige el jugador; la máscara va en la segunda franja de color).
- Sin marcas ni logos reales. Patentes inventadas.

## Traer un modelo ajeno
Sirve cualquier modelo del que se tengan los derechos (propio, o con licencia que permita venderlo dentro de un juego). Lo mejor es un `.glb`; de `.blend`, `.fbx` y `.obj` se exporta uno desde Blender.

1. Guardar el `.glb` fuera del repositorio y mirar cómo se llaman sus nodos y materiales: `python3 herramientas/importar_vehiculo.py modelo.glb receta.json salida.imp -v` corta y los lista si la receta no los nombra.
2. Escribir la receta en `herramientas/recetas/<id>.json` (la de ejemplo es `torogoz.json`).
3. Convertir: `python3 herramientas/importar_vehiculo.py modelo.glb herramientas/recetas/<id>.json datos/modelos/<id>.imp`. Al final dice cuánto se apartó de la forma original.
4. Revisar: `python3 herramientas/revisar_modelos.py <id>` tiene que dar 0 avisos.
5. Escribir la ficha `datos/vehiculos/<id>.json`. El juego lo muestra solo en «Mundo abierto».

Lo que dice la receta:
| campo | qué es |
|---|---|
| `malla` | `auto_<id>` o `avion_<id>` |
| `ejes`, `escala`, `corre` | filas de la matriz que lleva los ejes del modelo a los del juego; factor; metros que se suman después |
| `materiales` | `{material del modelo: material del juego}`. Si falta uno, corta y lo dice |
| `partes` | `{parte: {nodos, quita, centro o bisagra, eje, mueve}}`. La parte `""` es el cuerpo. `mueve` corre la parte entera (sirve para subir un volante que quedó bajo) |
| `sueltas` | cáscaras del cuerpo que se apartan en una pieza propia, por material y por caja. Con parte `"-"` se descartan |
| `luces` | copias de una óptica, un pelo por delante, que se dibujan cuando esa luz está prendida |
| `enganches` | `{nombre: {p, d, s}}`: posición, dirección y tamaño de los enganches sueltos |
| `triangulos`, `chapa`, `niveles` | cuántos triángulos por parte, lado máximo de un cuadro de chapa (m) y cuánto baja cada nivel |
| `textura` | qué materiales usan sus propias coordenadas; el resto se proyecta |
| `oclusion`, `cabina` | canal del modelo que trae la luz ambiente; materiales de adentro, a los que les entra luz por los vidrios |

Los espejos se curvan y se orientan solos con `herramientas/espejos.py`, para que reflejen lo que corresponde. Si el modelo trae un interior pobre, `blender/cabina.py` arma uno: tablero, asientos, consola, volante y manos en su lugar.

Enganches que se agregaron después: `patente_d` y `patente_t` (dónde va la chapa, adelante y atrás; el juego pone la del país) y, en los aviones, `brujula`.

## La ficha
`datos/vehiculos/<id>.json`. Los números que salen de un catálogo van tal cual; los demás se ajustan hasta que las pruebas `auto_` y `avion_` den lo que da el vehículo de verdad (0 a 100, velocidad máxima, frenada, pérdida, trepada).

Campos que no se explican solos:
- `sonido`: `nafta`, `v12`, `diesel`, `moto` o `avion`. Todo se sintetiza; no hay grabaciones.
- `tablero`: a cuánto llegan las esferas (`rpm`, `vel`). `capot`: por dónde sale el humo y desde dónde mira la cámara del capó.
- `asiento`: cómo se sienta el conductor (ángulos de espalda, cadera, rodilla y tobillo, y cuánto abre las piernas).
- `despeje`: altura del punto más bajo; decide si toca en un cordón o en una rampa.
- `aire.mueve`: cuánto cambian la resistencia y el apoyo cuando salen las aletas móviles. `sube_adelante` y `sube_atras` negativos aprietan contra el piso.
- `goma`: agarre a lo largo y de costado, a qué deslizamiento llega el máximo y cuánto pierde con la carga.
- `colores`: pares de pintura y detalle. El jugador elige entre esos.

## Sin marcas
El juego se vende, así que nada lleva nombres, escudos ni letras de fabricantes reales, tampoco en los nombres de archivos. Una forma muy parecida a la de un auto real también puede traer reclamos: conviene retocarla antes de publicarlo.
