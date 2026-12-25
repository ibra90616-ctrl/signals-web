# Publicar el juego en Steam, paso a paso

Pensado para leerlo desde el teléfono y hacerlo de a poco. Los pasos 1, 2, 3, 9 y 12 los tenés que hacer vos, porque llevan tu firma, tu banco y tu decisión. En los demás te puede ayudar otra persona.

**Cuánto cuesta:** 100 dólares por juego.
**Cuánto tarda:** contá entre 5 y 7 semanas desde que pagás hasta que sale.

Lo marcado con **(confirmar)** no lo pude leer en la página oficial y hay que mirarlo ahí. Al final está la lista completa con los enlaces.

---

## Calendario

| Semana | Qué pasa |
|---|---|
| 1 | Cuenta, tarifa, datos fiscales y del banco. Empieza la espera obligatoria |
| 1 a 2 | Steam verifica tus datos (2 a 7 días hábiles) |
| 2 a 3 | Cargás la página de la tienda y la mandás a revisar (3 a 5 días hábiles) |
| 3 a 5 | Página «Próximamente» a la vista, 2 semanas como mínimo. La gente la agrega a su lista de deseados |
| 3 a 4 | Subís el juego y lo mandás a revisar (1 a 5 días) |
| 5 a 7 | Apretás el botón y sale |

La espera obligatoria entre pagar y poder publicar es de **21 días** según la página en inglés; la versión latinoamericana de la misma página dice **30**. Contá con 30.

---

## Paso 1. Crear la cuenta de desarrollador

1. Necesitás una cuenta de Steam común, con la aplicación del teléfono activada (Steam Guard). Usá una tuya que no vayas a perder.
2. Entrá a <https://partner.steamgames.com/steamdirect> y tocá el botón para empezar.
3. Poné tu **nombre legal completo**, igual que en tu documento y en tu cuenta del banco. Si los nombres no coinciden, el pago se traba.
4. Si no tenés empresa, elegí que sos una persona (*sole proprietor / individual*).
5. Leé y aceptá los acuerdos. Son contratos: si algo no te cierra, consultalo antes de aceptar.

## Paso 2. Pagar la tarifa

- Son **100 dólares por juego**, con los medios de pago de tu cuenta de Steam.
- No se devuelven, pero Steam te los reintegra cuando el juego junta **1000 dólares** de ingresos.
- Guardá el comprobante: desde ese día corre la espera obligatoria.

## Paso 3. Datos del banco y de impuestos

1. **Banco:** el titular tiene que ser la misma persona del paso 1. Vas a necesitar los datos para recibir transferencias del exterior en dólares (número de cuenta y código SWIFT; te los da tu banco).
2. **Impuestos:** hay un cuestionario en la misma página, de 5 a 10 minutos. Si vivís fuera de Estados Unidos y no sos ciudadano de ahí, completa el formulario **W-8BEN**. Tené a mano tu número de identificación fiscal (en Argentina, el CUIT o CUIL).
3. Steam revisa todo en 2 a 7 días hábiles. Puede pedirte una foto del documento.

**Para tener en cuenta**

- Steam se queda con una parte de cada venta: 30 % **(confirmar en el contrato)**.
- Sobre las ventas hechas en Estados Unidos puede retener impuestos según tu país. Sin convenio entre los dos países suele ser el 30 % de esa parte **(confirmar)**.
- Antes de la primera venta hablá con un contador: hay que declarar ingresos del exterior.

## Paso 4. Crear el juego

1. En Steamworks elegí crear una aplicación nueva, tipo **Game**, con el nombre **Backyard to Mars**.
2. Steam te da un número: el **AppID**. Anotalo, lo pide todo lo demás.
3. También crea los **depots**, que son las cajas donde van los archivos. Hacen falta dos: uno para Windows y otro para Linux. Lo normal es que sean AppID+1 y AppID+2.
4. En *Installation → General*, creá las opciones de arranque:
   - Windows: ejecutable `delpatioamarte.exe`
   - Linux: ejecutable `delpatioamarte`
5. En los depots, marcá para qué sistema es cada uno.

## Paso 5. La página de la tienda

- **Textos, etiquetas y requisitos:** `tienda/PAGINA-DE-LA-TIENDA.md`, para copiar y pegar.
- **Imágenes:** `tienda/IMAGENES.md`. Un programa las arma con las medidas justas a partir de capturas.
- **Video:** hace falta al menos uno, con el juego de verdad desde los primeros segundos. Un minuto alcanza.
- **Contacto de ayuda:** Steam pide un correo o una página para los jugadores. Usá uno que revises, y mejor si no es tu correo personal, porque queda a la vista.

## Paso 6. El cuestionario de contenido

Está contestado en `tienda/CUESTIONARIO.md`, con la declaración de lo que se hizo con ayuda de inteligencia artificial. Steam la pide y la muestra en la página. Leela entera antes de mandarla: tiene que ser verdad el día que la envíes.

Cuando los pasos 5 y 6 están completos, tocá **Mark as ready for review** en la parte de la tienda. Mandala **al menos 7 días hábiles antes** de cuando la querés publicada. Aprobada, publicá la página en modo **Próximamente** (*Coming Soon*): tiene que estar a la vista dos semanas como mínimo. Cuanto antes, mejor: cada persona que la agrega a deseados recibe un aviso cuando el juego sale.

## Paso 7. Subir el juego

**Primero se arma la versión de Steam** (lo hace quien compila, en Linux). La biblioteca de Steam sale del SDK de Steamworks, que se baja de tu cuenta de desarrollador; su carpeta `redistributable_bin` se copia adentro de `juego/steam`.

```
herramientas/empaquetar.sh todo --steam TU_APPID
herramientas/subir_steam.sh TU_APPID              (ensayo: revisa y no sube nada)
herramientas/subir_steam.sh TU_APPID --de-verdad
```

**Si la subís vos desde Windows**

1. Bajá el **SDK de Steamworks** y descomprimilo.
2. En la carpeta `tienda/steam` están los tres guiones (`app_build.vdf`, `depot_windows.vdf`, `depot_linux.vdf`). Abrilos con el Bloc de notas y cambiá los números de ejemplo **9999990, 9999991 y 9999992** por los tuyos.
3. Hacé doble clic en `tienda/steam/subir.bat` y seguí lo que dice. La clave la escribís ahí mismo: no queda guardada en ningún archivo.
4. La primera vez dejá `"Preview" "1"`, que es un ensayo. Si termina sin errores, cambialo a `"0"` y repetí.

**Después, en la web:** *SteamPipe → Builds*. Vas a ver la versión nueva. Elegí la rama **default** y confirmá.

**Consejos**

- Subí desde una cuenta de Steam aparte que solo tenga permiso para subir versiones, no desde la principal.
- La parte de Linux conviene subirla desde Linux, para que el archivo conserve el permiso de ejecución **(confirmar)**.
- Instalá el juego desde Steam y **jugalo al menos 5 minutos**. Steam lo exige, dentro de los 7 días anteriores a mandarlo a revisar.

## Paso 8. Logros, nube y lo demás

**Logros.** En *Stats & Achievements*:

1. Creá las estadísticas de `tienda/logros/estadisticas.csv` (son 10). Los nombres tienen que quedar idénticos.
2. En la pestaña de importación masiva, arrastrá `logros_definiciones.csv`, `logros_textos.csv` y todos los archivos de la carpeta `iconos`.
3. Si la importación se queja del formato, exportá primero un archivo desde ahí mismo y copiá los datos en esas columnas.
4. Publicá los cambios (*Publish*). Sin eso no se ven.

**Textos para la lista de amigos.** En *Community → Rich Presence* cargá `tienda/steam/presencia.vdf`.

**Guardado en la nube.** En *Cloud*, usá *Auto-Cloud*, que no necesita programar nada:

| Sistema | Raíz | Carpeta | Archivos |
|---|---|---|---|
| Windows | `WinAppDataRoaming` | `Ignis/DelPatioAMarte/naves` | `*` |
| Windows | `WinAppDataRoaming` | `Ignis/DelPatioAMarte/partidas` | `*` |
| Linux | `LinuxXdgDataHome` **(confirmar)** | las mismas | `*` |

Tope sugerido: 200 MB y 1000 archivos. No agregues la carpeta `cache`: pesa cientos de megas y se rehace sola.

**Workshop** (compartir cohetes entre jugadores). Está programado, pero no se probó con Steam de verdad. Dejalo apagado en la primera versión.

**Steam Deck.** El juego reconoce la consola y pide el teclado en pantalla cuando hace falta. No marques nada: Valve lo revisa por su cuenta y pone la calificación.

## Paso 9. El precio

- Lo elegís vos. El mínimo que permite Steam es 0,99 dólares.
- Ponés el precio en dólares y Steam te propone los demás países. Aceptá la propuesta y después mirá uno por uno los que te importan. Argentina y buena parte de la región usan una lista propia en dólares, más barata (*LATAM*).
- **Descuento de lanzamiento:** se puede hasta 40 %; Steam sugiere entre 10 y 15 %. Dura de 7 a 14 días.
- Después del lanzamiento, y después de cada aumento de precio, hay 30 días sin poder hacer descuentos.
- El precio también se revisa. Cargalo con tiempo.

## Paso 10. Revisión del juego

Con la página aprobada, tocá **Mark as ready for review** en la parte de la versión (*Build*). Tarda entre 1 y 5 días. Una persona de Steam instala el juego y mira que:

- abra en todos los sistemas que marcaste;
- tenga todo lo que la página promete: mando, logros, nube, idiomas;
- sea el juego completo y no una demo;
- no pida reseñas ni muestre publicidad.

Si lo rechazan no pasa nada: te dicen qué corregir, lo arreglás y lo mandás de nuevo.

## Paso 11. La última semana

- [ ] El juego arranca desde Steam en una computadora que nunca lo tuvo instalado.
- [ ] Un logro se activa y aparece el aviso.
- [ ] Guardar, cerrar y volver a abrir funciona.
- [ ] Se ve bien en español y en inglés.
- [ ] El precio está aprobado en todos los países.
- [ ] La declaración de IA sigue siendo cierta.
- [ ] Pasaron los días de espera desde el pago, y las 2 semanas de «Próximamente».

## Paso 12. Publicar

El juego **no sale solo** al llegar la fecha: tenés que entrar y apretar el botón de lanzamiento. Buen momento: de martes a jueves, a la mañana, con el resto del día libre para leer lo que dice la gente.

## Después

- **Arreglar algo:** se arma la versión nueva, se sube como en el paso 7 y se pasa a la rama *default*. Las actualizaciones no esperan revisión **(confirmar)**.
- **Cobrar:** Steam paga antes del día 30 del mes siguiente, si juntaste 100 dólares o más. Si no llegás, se acumula para el otro mes.
- **Devoluciones:** en general, cualquier jugador puede devolver el juego si lo usó menos de 2 horas y lo compró hace menos de 14 días **(confirmar)**. Es normal.
- **Informes de fallo:** si alguien dice que se cierra solo, pedile la carpeta `fallos` (el LÉEME explica dónde está). Con ese archivo y los símbolos de `dist/simbolos` se encuentra el renglón exacto. Guardá los símbolos de cada versión que publiques.

---

## Qué está verificado y qué no

La página de Steamworks no se podía abrir desde donde se preparó esto. Los datos salen de un buscador que lee la documentación oficial, consultado el 25/12/2026. Antes de pagar o de poner una fecha, abrí los enlaces.

**Leído en la documentación, por medio del buscador**

- Tarifa de 100 dólares y su reintegro a los 1000: [tarifa por juego](https://partner.steamgames.com/doc/gettingstarted/appfee)
- Espera de 21 días (30 en la versión latinoamericana), y verificación de datos en 2 a 7 días hábiles: [primeros pasos](https://partner.steamgames.com/doc/gettingstarted/onboarding)
- Formulario W-8BEN y retenciones: [impuestos](https://partner.steamgames.com/doc/finance/taxfaq)
- Dos semanas de «Próximamente»: [próximamente](https://partner.steamgames.com/doc/store/coming_soon)
- Revisión de la página en 3 a 5 días hábiles, y de la versión en 1 a 5 días: [revisión](https://partner.steamgames.com/doc/store/review_process)
- Los 5 minutos jugados desde Steam, y el botón de publicar: [lanzamiento](https://partner.steamgames.com/doc/store/releasing)
- Precio mínimo y listas por región: [precios](https://partner.steamgames.com/doc/store/pricing)
- Límites de los descuentos: [descuentos](https://partner.steamgames.com/doc/marketing/discounts)
- Pago mensual y mínimo de 100 dólares: [pagos](https://partner.steamgames.com/doc/finance/payments_salesreporting/faq)
- Importación masiva de logros: [logros](https://partner.steamgames.com/doc/features/achievements/ach_guide)
- Guiones para subir: [subir a Steam](https://partner.steamgames.com/doc/sdk/uploading)
- Declaración de IA: [cuestionario](https://partner.steamgames.com/doc/gettingstarted/contentsurvey)
- Medidas de las imágenes: enlaces en `IMAGENES.md`

**De memoria, sin confirmar**

- La parte de cada venta que se queda Steam (30 %).
- La retención exacta para tu país.
- Las condiciones de las devoluciones (2 horas y 14 días).
- Que las actualizaciones no pasan por revisión.
- El permiso de ejecución al subir la parte de Linux desde Windows.
- Los nombres exactos de algunos menús y de las raíces de *Auto-Cloud*.

**Lo que no se pudo probar sin una cuenta**

- La conexión real con Steam: logros, nube, capturas, teclado en pantalla y Workshop. Se probó con una biblioteca de mentira que cuenta las llamadas, así que el paso 11 importa.
- Los tres guiones de subida contra `steamcmd`. Por eso vienen en modo ensayo.
