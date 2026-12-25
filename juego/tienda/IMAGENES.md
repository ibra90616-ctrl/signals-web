# Imágenes que pide Steam

Todas salen de un solo comando a partir de capturas del juego:

```
python3 herramientas/tienda_imagenes.py <carpeta con las capturas>
```

Quedan en `tienda/imagenes/`, con el logotipo en español (`_es`) y en inglés (`_en`). El programa avisa si una captura es chica o si faltan.

## Qué capturas hay que darle

| Archivo | Qué mostrar |
|---|---|
| `portada.jpg` | La imagen principal. Un cohete grande y claro, con cielo o suelo tranquilo de un lado para el logotipo. Sin interfaz. Ideal 3840 × 2160 |
| `portada-vertical.jpg` | Opcional. Un cohete parado, con lugar libre arriba |
| `portada-ancha.jpg` | Opcional. Paisaje muy ancho, 3840 × 1240, sin letras. Lo importante, en el centro |
| `captura-1.jpg`, `captura-2.jpg`… | Cinco o más, jugando de verdad, 1920 × 1080 o más |
| `encuadre.json` | Opcional: dónde está lo importante de cada foto, y de qué lado va el logotipo |

Ideas para las capturas, en este orden: taller con un cohete a medio armar · despegue desde el complejo · una etapa que vuelve a aterrizar · algo rompiéndose · la Luna o Marte con la nave posada · el cohete de agua en el patio.

## Medidas

**Página de la tienda**

| Pieza | Medida | Archivo |
|---|---|---|
| Cápsula de encabezado | 920 × 430 | `capsula_encabezado` |
| Cápsula chica | 462 × 174 | `capsula_chica` |
| Cápsula principal | 1232 × 706 | `capsula_principal` |
| Cápsula vertical | 748 × 896 | `capsula_vertical` |
| Fondo de la página (opcional) | 1438 × 810 | `pagina_fondo` |
| Capturas (5 o más) | 1920 × 1080 o más, 16:9 | `captura_01`… |
| Video | hasta 1920 × 1080, 30 o 60 cuadros, 5000 kbps o más, .mp4 | se graba aparte |
| Miniatura del video (opcional) | 1920 × 1080, un cuadro del propio video | se saca del video |

**Biblioteca del jugador**

| Pieza | Medida | Archivo |
|---|---|---|
| Cápsula | 600 × 900 | `biblioteca_capsula` |
| Encabezado | 920 × 430 | `biblioteca_encabezado` |
| Fondo ancho, **sin letras** | 3840 × 1240 | `biblioteca_fondo` |
| Logotipo transparente | 1280 de ancho o 720 de alto | `biblioteca_logotipo` |

**Íconos**

| Pieza | Medida | Archivo |
|---|---|---|
| Ícono de la aplicación | 184 × 184, .jpg | `icono_app` |
| Ícono del acceso directo | 256 × 256, .png o .ico | `icono_acceso_directo` |
| Logros | 256 × 256, color y gris | `tienda/logros/iconos` |

## Reglas de Steam que hacen rechazar una imagen

- En las cápsulas va **solo el dibujo y el nombre del juego**. Nada de «¡Nuevo!», precios, descuentos, premios, notas ni frases de reseñas.
- El fondo ancho de la biblioteca va **sin ninguna letra**.
- Las capturas tienen que ser del juego funcionando: ni dibujos, ni montajes, ni textos de publicidad encima.
- El nombre tiene que ser el mismo en todas las piezas.
- Al cargarlas, marcá como «gameplay» al menos cinco capturas y un video. El video tiene que mostrar el juego desde los primeros segundos.
- No usar logotipos de empresas, agencias espaciales ni naves reales.

Medidas tomadas de la documentación de Steamworks el 25/12/2026: [cápsulas y capturas](https://partner.steamgames.com/doc/store/assets/standard), [biblioteca](https://partner.steamgames.com/doc/store/assets/libraryassets), [reglas](https://partner.steamgames.com/doc/store/assets/rules), [video](https://partner.steamgames.com/doc/store/trailer). Steam las cambió hace poco: si la página rechaza una medida, vale la que diga ahí.
