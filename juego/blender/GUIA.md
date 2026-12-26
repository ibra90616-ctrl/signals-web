# Guía de modelado (Blender por script → motor Ignis)

Los modelos se hacen con Python + `bpy` usando `ignis_bl.py` (leerlo entero antes de empezar: torno, tubo, placa, caja, anillo,
pernos, celosía, booleana, Pieza, exportar, hoja…). Se corre con `python3 archivo.py` (Blender 5.3 como módulo, sin ventana).
Meta: que cada pieza se reconozca al instante como hardware **real**. Nada de cilindros pelados: soldaduras, bridas, pernos,
tapas de registro, cables, tuberías, etiquetas, juntas. Pero con criterio: el detalle va donde existe en la realidad.

## Medidas y ejes
- Metros, **Z arriba** (eje del cohete, nariz hacia +Z). Se modela al tamaño por defecto del catálogo: `D, L = medidas("id")`.
- El nombre de la malla es el **id** de la pieza en `datos/piezas.json` (fuente: `herramientas/piezas.py`; NO editarlo).
- **Piezas de pila** (sin `rad`): centradas en X=Y=0, base en z=0, tope en z=L. Diámetro exterior exacto D en las juntas para que
  piezas vecinas calcen al ras (0,5 % de tolerancia). Motores: salida de la tobera en z=0, cara de montaje en z=L.
- **Piezas laterales** (`rad` 1): el plano de apoyo es x=0 y la pieza crece hacia **+X**; Z sigue siendo el eje del cohete; origen en el
  centro del apoyo. Meter el pie un poco en x<0 (2–4 % del tamaño) para que no quede luz contra una superficie curva.
  `rad` 2 = se puede poner en pila o al costado: modelar como pieza de pila.
- Aletas: D = envergadura (eje X), L = cuerda de raíz (eje Z), borde de ataque arriba, espesor en Y; raíz centrada en z=0.

## Piezas de medida variable
El motor escala todo por `s = D/Ddef` y luego estira en Z: `z += zona * (L − Ldef·s)`. La capa `zona` (0..1 por vértice) decide quién se mueve:
0 = pegado a la base, 1 = pegado al tope, y en un solo tramo de pared lisa va de 0 a 1. Todo detalle (brida, registro, perno, domo) debe
tener zona **constante** para no deformarse. Atajo: `zona(o, lambda x,y,z: 1 if z > L/2 else 0)`. Nervaduras repetidas a lo largo: zona = z/L por
grupo (constante en cada nervadura). Toda pieza con `l` mínimo ≠ máximo necesita zona y `largo=L` en `Pieza(...)`.
Conos y transiciones con `x.d2`: el motor además multiplica XY por `mix(1, (D2/D)/(D2def/Ddef), zona)`: modelar con la zona lineal en la pared (z/L).
Las UV van en metros (las pone la biblioteca); en cilindros grandes la u da la vuelta en metros enteros.

## Enganches (sockets): `("nombre", (x,y,z)[, Quaternion, tamaño])`
- Pila: `arriba` (0,0,L) y `abajo` (0,0,0) siempre.
- Motores: `fuego` (o `fuego0..n`) en el centro de cada salida de tobera, tamaño = diámetro de salida. Si el motor pivota (`x.card`>0),
  lo que se mueve va en otra malla **`id__campana`** modelada con el pivote en el origen, y la malla fija `id` lleva el enganche `pivote`.
  Los enganches `fuego` van entonces en `id__campana`. Interior de la tobera visible (cara interna, garganta oscura).
  **La tobera se tiene que ver de costado**: que asome al menos un tercio de su diámetro por debajo de la falda (salvo que en la realidad vaya al ras, como
  los motorcitos de papel). `herramientas/revisar_modelos.py` lo controla. Para sólidos grandes, `vestir_tobera` le agrega bridas, cables y orejas.
- RCS y cohetes chicos con varias toberas: `tob0..n` con cuaternión cuyo +Z local es la dirección **hacia donde sale el gas**, tamaño = salida.
- Partes móviles: malla aparte `id__nombre` con su eje en el origen + enganche con el mismo nombre en la malla fija:
  `__rejilla` (rejillas: enganche en la raíz; modelada desplegada, el panel perpendicular al eje Z del cohete y creciendo hacia +X), `__timon`
  (aletas móviles: gira sobre X), `__flap` (gira sobre Z, crece hacia +X), `__pata` (patas: gira sobre Y; modelada **desplegada**, con `pie` en
  la suela), `__plato` (antenas: apunta hacia +Z local desde el origen), `__panel` (paneles y radiadores plegables: un tramo; bisagra en el
  origen, crece hacia +X, con enganche `sig` en el borde opuesto), `__mitad` (cofias: media cáscara del lado +X, eje en el centro de la base),
  `__rueda` (rovers y ruedas: gira sobre Y). El resto queda quieto.

## Materiales
Por nombre, los de `datos/materiales.json` (generado por `herramientas/texturas/paleta.py`; si falta uno imprescindible, decirlo en el
informe final, no editar el archivo). `librea` = piel pintable por el jugador (color 1); poner `mascara(o, 1)` donde va el color 2 (franjas,
bandas, detalles). `librea_inox`, `librea_mate`, `nylon_librea`, `etiqueta`, `papel` también son pintables. Lo que en la realidad no se
pinta (metal, espuma, carbono, MLI) usa su material propio. Emisivos: `led_*`, `luz_*`, `pantalla`.

## Aspecto usado y diseños (pedido del usuario: nada parece nuevo)
- El sombreador del juego ya agrega mugre, óxido, rayones, chorreado y aristas peladas según la `vejez` de cada material, y proyecta los
  diseños (franjas, ajedrez, llamas…) alrededor de Z en todo lo pintable (`librea*`, `carton_pintado`, `etiqueta`, `papel`, `nylon_librea`).
  La vista previa de Blender muestra una aproximación (`VEJEZ=0..1` en el entorno, 0.55 por defecto).
- A mano se agregan 2 a 5 huellas de uso por pieza: parches remachados, paños de otro tono, abolladuras, cinta, tornillos distintos,
  hollín y metal azulado cerca de toberas, óxido en acero de tierra.
- Calcomanías (`datos/calcos.json`, muestra en la carpeta temporal `bl/calcos.jpg`): `calco(nombre, pos, normal, alto, giro=0)` plana;
  `calco_cil(nombre, R, angulo, z, alto, giro=0, R2=, z2=)` pegada a un cilindro (o cono con R2/z2). R = radio real de la superficie en ese
  lugar. Se suman a los objetos de la `Pieza`; no afectan la oclusión. 1 a 4 por pieza.

## Presupuesto (triángulos del nivel 0; los LOD se decimen solos)
chicas 1–6 k · tanques y tubos 3–10 k · motores 20–60 k · cápsulas y satélites 20–60 k · edificios ≤150 k por malla.
Cilindros: 64 lados si D>1 m, 48 entre 0,1 y 1, 32 las chicas. Usar `suave` (ángulo de sombreado) correcto: aristas vivas donde las hay.

## Flujo de trabajo
Cada archivo define funciones que devuelven `Pieza`s y un `main` que admite: sin argumentos = construir y exportar todo su paquete con
`exportar("<paquete>", piezas, blend="<paquete>")`; `ver id1 id2 …` = `hoja([...], "<carpeta temporal>/x.jpg")` de esos ids armados con sus partes
móviles. Revisar **todas** las piezas mirando hojas de contacto (6 a 12 por imagen, celdas de 300 px) y corregir lo feo o irreconocible.
La máquina tiene 4 núcleos compartidos: `HILOS=2`, no lanzar renders en paralelo, muestras bajas (12).

## Oclusión (sombra de los rincones)
Va en el canal rojo del color de cada vértice y se mide sobre el modelo ya exportado, no en Blender: `python3 herramientas/oclusion.py [-n] [-c] [-p]
paquete.imp …` (necesita `numba`). `-n` solo informa; `-c` mide los motores por dentro y por fuera (motores, motores2, motores4); `-p` agrega el piso en
z = 0 para lo que se apoya en el suelo (centro, plataformas, campo, barrio, bases, gigante, zona). Se mide de nuevo cada vez que cambia una malla: con
la oclusión vieja aparecen manchas negras donde no hay ningún rincón.
