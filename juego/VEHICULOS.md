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
