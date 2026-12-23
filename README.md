# Electrical Studio
![Electrical Studio](captura.png)
Editor de esquemas eléctricos de mando y potencia con simulación en tiempo real.
Python + tkinter, sin dependencias externas. Se ejecuta sin web y puede
empaquetarse en un único `.exe` portable.

## Índice

- [Ejecutar desde el código](#ejecutar-desde-el-código)
- [Crear el .exe (en Windows)](#crear-el-exe-en-windows)
- [Espacio de trabajo](#espacio-de-trabajo)
- [Uso](#uso)
- [Varias hojas y simulación](#varias-hojas-y-simulación)
- [Componentes](#componentes)
- [Ejemplos (Archivo > Ejemplos)](#ejemplos-archivo--ejemplos)
- [Elementos neumáticos](#elementos-neumáticos)
- [Archivos de proyecto](#archivos-de-proyecto)
- [Estructura](#estructura)
- [Limitaciones y siguientes pasos](#limitaciones-y-siguientes-pasos)
- [Designaciones y nombres de terminal](#designaciones-y-nombres-de-terminal)
- [Alimentaciones](#alimentaciones)
- [Menús y ajustes del programa](#menús-y-ajustes-del-programa)
- [Imágenes (PNG y SVG)](#imágenes-png-y-svg)
- [Dispositivos de protección en la simulación](#dispositivos-de-protección-en-la-simulación)
- [Valores por defecto de la biblioteca](#valores-por-defecto-de-la-biblioteca)
- [Licencia y versión](#licencia-y-versión)
- [Dispositivos reales: temporizador ABB CT-MFS.21S](#dispositivos-reales-temporizador-abb-ct-mfs21s)
- [Dispositivo real: temporizador Schneider RE7ML11BU](#dispositivo-real-temporizador-schneider-re7ml11bu)
- [Dispositivo real: temporizador GEYA GRT8-M1](#dispositivo-real-temporizador-geya-grt8-m1)
- [Conexión con una instalación simulada (Modbus TCP)](#conexión-con-una-instalación-simulada-modbus-tcp)
- [Dispositivo real: temporizador digital GEYA GRT8-X1](#dispositivo-real-temporizador-digital-geya-grt8-x1)
- [Dispositivo real: temporizador digital GEYA GRT8-K1](#dispositivo-real-temporizador-digital-geya-grt8-k1)
- [Carpeta `devices/`](#carpeta-devices)
- [Carpeta `symbols/`](#carpeta-symbols)
- [Temporizador SAMWHA ERX-20](#temporizador-samwha-erx-20)
- [Temporizador SAMWHA MCB-10](#temporizador-samwha-mcb-10)
- [Temporizador VENGIM VG531T](#temporizador-vengim-vg531t)
- [Controlador de temperatura OMRON E5CN](#controlador-de-temperatura-omron-e5cn)
- [Controlador de temperatura CH702](#controlador-de-temperatura-ch702-taisuo--adajusa)
- [Contador OMRON H7CC-AD](#contador-omron-h7cc-ad)
- [Hoja de diagrama de contactos](#hoja-de-diagrama-de-contactos)
- [Hoja de diagrama de funciones](#hoja-de-diagrama-de-funciones)
- [Referencias cruzadas](#referencias-cruzadas)
- [Controlador de pesaje para células de carga](#controlador-de-pesaje-para-células-de-carga)
- [Simulación del transformador y de la fuente de alimentación](#simulación-del-transformador-y-de-la-fuente-de-alimentación)
- [Cortocircuito](#cortocircuito)
- [Cruces de cables sin nudo](#cruces-de-cables-sin-nudo)
- [Estructura del ciclo del programa](#estructura-del-ciclo-del-programa)
- [Detección de errores de la instrucción aritmética (4.4.33)](#detección-de-errores-de-la-instrucción-aritmética-4433)
- [Dispositivo LOGO! en varios ficheros](#dispositivo-logo-en-varios-ficheros)

## Ejecutar desde el código

    python main.py

`main.py` solo arranca la aplicación; la lógica está en los demás módulos.

## Crear el .exe (en Windows)

Doble clic en `crear_exe.bat`. El resultado es `dist\ElectricalStudio.exe`
(un solo archivo, sin instalador). Solo hace falta PyInstaller para
construirlo; el usuario final no necesita Python. Los iconos están dibujados
en código, así que no hay archivos de imagen que acompañar.

## Espacio de trabajo

    ┌──────────────────────────────────────────────────────────────┐
    │ barra de iconos en 6 grupos                                  │
    ├─────────┬──────────────────────────────────────┬─────────────┤
    │ Hojas   ◀            lienzo                    ▶ Panel       │
    │ (lista) │                                      │ derecho     │
    └─────────┴──────────────────────────────────────┴─────────────┘

**Paneles plegables.** Cada panel lateral tiene una pestaña oscura con un
triángulo pegada al lienzo, a media altura. Un clic en ella oculta el panel y
otro clic lo vuelve a mostrar. Los
iconos que usan el panel derecho lo abren si estaba oculto. El borde entre panel y
lienzo se arrastra para cambiar el ancho.

**Barra de iconos** (pasa el ratón por encima para ver su nombre; los botones que
no se pueden usar en ese momento aparecen atenuados):

| Grupo | Iconos |
|---|---|
| 1. Proyecto | Configuración · Nuevo · Abrir · Guardar · Exportar a PDF · Exportar a imagen |
| 2. Simulación | Simular · Parar · Pausar · Paso a paso |
| 3. Zoom | Acercar · Alejar · Ajustar a la ventana |
| 4. Edición | Deshacer · Rehacer · Copiar · Pegar |
| 5. Esquema | Seleccionar · Nuevo componente · Conexiones · Rotar · Voltear · Borrar |
| 6. Anotaciones | Texto · Línea · Rectángulo · Círculo · Imagen |

**Panel izquierdo: hojas.** Un proyecto puede tener varias hojas. Se pueden
crear, duplicar, renombrar, eliminar y reordenar. Cada hoja recuerda su zoom y
posición. Con doble clic en una hoja se renombra; con doble clic en un texto del esquema se edita.

**Panel derecho: cambia según el icono que pulses.**
- *Nuevo componente*: siete categorías (protección, mando, sensores, contactos, bobinas y señalización, motores, neumática); al abrir una, sus componentes salen con dibujo y nombre, tres por fila.
- *Nuevo componente > Bornas y conexiones*: bornas y borneros (L, N, PE, L1, L2, L3, +, −) y borneros de paso. Las conexiones de salida y de entrada entre hojas están en *Conexiones*.
- *Conexiones*: color y grosor de los cables nuevos (también se cambian en un cable
  ya dibujado al seleccionarlo). El puntero pasa a cruz mientras dibujas cables o
  anotaciones. En simulación los cables toman el color de su fase. Las herramientas de anotación muestran
  su ayuda en la página de propiedades de la hoja.
- Un clic sobre un elemento o sobre el fondo solo lo selecciona: el panel derecho no cambia
  (si estabas en Nuevo componente, Alimentaciones o Conexiones, se queda ahí). Las
  propiedades de un elemento se cambian con **doble clic**, que abre una ventana propia:
  un componente muestra etiqueta, tiempos (temporizadores) o valores ON/OFF/PV
  (contadores), nombres de terminales y los elementos enlazados por etiqueta, también de
  otras hojas, con un enlace para ir a ellos; un cable, su color y grosor; un texto, su
  contenido, tamaño y estilo. Los cambios se aplican con Intro, al salir del campo o al
  cerrar. También se abre desde Editar > Propiedades…. El panel derecho, sin otra
  herramienta, muestra las propiedades de la hoja.
- *Configuración*: datos del cajetín (título, empresa, autor...) y número de hojas.
- Durante la simulación: estado de bobinas, temporizadores (con el tiempo
  acumulado), motores y relés térmicos (clic para dispararlos o rearmarlos).

**Exportar.** El icono PDF guarda todas las hojas del proyecto (una por página, en
vectorial). El icono de imagen guarda la hoja actual como PNG. Ninguno incluye
cuadrícula ni selección. En el PNG las etiquetas usan una fuente de trazos simple en
mayúsculas; en el PDF el texto es Helvetica normal.

**Colores.** Las anotaciones usan los 20 colores básicos de Paint de Microsoft, una fila
de 10 huecos para colores propios y el botón «Editar colores…» (abre el selector de
colores de Windows y guarda el elegido en un hueco; los colores propios duran lo que
la sesión). Los cambios de estilo valen para las anotaciones nuevas de esa herramienta;
si seleccionas una anotación ya dibujada, cambian solo las suyas. Las anotaciones con
relleno se seleccionan también haciendo clic dentro.

**Tamaño de hoja.** Cada hoja es un A4 o un A3 horizontal (se elige en las propiedades
de la hoja: clic en el fondo). El papel se dibuja en blanco sobre la mesa de trabajo, con la
cuadrícula solo dentro de él. Un A4 tiene 89 × 63 cuadrículas y un A3 130 × 92; cada cuadrícula mide unos 3 mm en el
papel, de modo que el área útil se llena casi del todo y el margen inferior también queda
en 10 mm. «Ajustar a la ventana» (Ctrl+0)
muestra la hoja entera.

**PDF.** Una página por hoja, con el tamaño de papel de la hoja, márgenes de 10 mm (arriba,
abajo y derecha) y 20 mm (izquierda) y un marco fino alrededor del área útil. Lo que se
salga de la hoja no se imprime. La imagen PNG es la hoja actual entera, con su marco.

**Cajetín.** Cada hoja puede llevar un marco con referencias (letras arriba y abajo, números a
los lados: A–H y 1–5 en A4, A–L y 1–8 en A3) y un cajetín abajo. Se activa en las propiedades de
la hoja (clic en el fondo) con «Marco con referencias y cajetín». Todas las hojas nuevas lo llevan activado. Junto a él, la casilla «Incluir en índice del proyecto» (marcada por omisión en todas las hojas menos en las de diagrama de contactos y de funciones) decide si la hoja cuenta en la numeración: las hojas fuera del índice dejan vacía la casilla «Hoja x de X» del cajetín, no se cuentan en el total, no salen en la hoja de índice y, en las referencias cruzadas y en la lista de elementos, se citan por su nombre. Los datos salen de
Configuración > «Datos del proyecto (cajetín)»: título, empresa, autor, verificador, fecha de
elaboración, fecha de comprobación y versión (las fechas tienen un botón «Hoy»). El cajetín
muestra además el nombre de la hoja y su número («1 de 3») sin que tengas que escribirlos.
Sale también en el PDF y en la imagen.

**Al abrir**, el programa arranca maximizado.

## Uso

| Acción | Cómo |
|---|---|
| Colocar símbolo | Icono Nuevo componente, elegir y clic en el lienzo. R rota y F voltea antes de colocar |
| Cable | Conexiones (W): clic en cada punto (con Mayús pulsada, a partir del primer punto, el tramo sale recto: sobre la horizontal o la vertical del origen, sin codo; en ese caso Mayús no desplaza la vista). Un círculo azul marca los puntos de conexión (bornes y extremos de cables); al llegar a uno el cable termina. Si empiezas o terminas en mitad de otro cable, este se parte y se crea un nudo (punto negro) automáticamente. Esc o clic derecho también termina |
| Seleccionar / mover | Herramienta Seleccionar; arrastrar (los cables unidos siguen al componente) |
| Propiedades | Doble clic en un elemento, o Intro con un componente seleccionado |
| Rotar / voltear | R / F |
| Abrir la paleta | P: Nuevo componente (lista de categorías, la primera es Bornas y conexiones) |
| Borrar | Icono Borrar: el puntero se vuelve una cruz roja y cada clic elimina lo que haya debajo, hasta pulsar Esc o clic derecho. Supr borra la selección |
| Seleccionar varios | Arrastrar en una zona vacía dibuja un rectángulo; Ctrl+clic añade o quita elementos |
| Mover un cable | Arrastrarlo con Seleccionar: un cable horizontal sube o baja, uno vertical va a izquierda o derecha, y los cables unidos a sus extremos se estiran. Si el extremo está en el borne de un componente, se separa de él |
| Mover varios | Arrastrar uno de los seleccionados. Los cables unidos que no estén seleccionados se estiran |
| Cortar / copiar / pegar / duplicar | Ctrl+X / Ctrl+C / Ctrl+V / Ctrl+D (cortar no tiene icono). El portapapeles sirve entre hojas. Funcionan con una selección múltiple (componentes, cables y anotaciones a la vez). Al pegar, lo copiado sigue al ratón (la esquina superior izquierda del conjunto) y se coloca con un clic; Esc o clic derecho cancela |
| Deshacer / rehacer | Ctrl+Z / Ctrl+Y |
| Zoom | Ctrl + rueda (en el puntero); Ctrl+0 o el icono «Hoja completa» muestra la hoja entera. El icono «Ajustar zoom a ventana» permite dibujar un cuadro con el ratón y amplía esa zona (después vuelve a Seleccionar) |
| Desplazar | Rueda (los pasos seguidos se acumulan y se aplican con un solo redibujado de la vista, sin refrescar panel ni barra de herramientas): vertical · Mayús + rueda: horizontal · barras de desplazamiento · botón central o Mayús + arrastrar |
| Texto | Al elegir la herramienta, el panel derecho pide solo el tamaño (el texto nuevo es siempre «Texto»; se cambia luego con doble clic o en Propiedades, donde hay un campo de varias líneas); con el texto seleccionado, el cuadradito del borde derecho se arrastra para fijar el ancho de la caja y el texto se ajusta a él por palabras (sin ancho fijado, como máximo 40 espacios); en Propiedades están los botones de alineación izquierda, centro, derecha y justificado; clic donde quieras colocarlo (puedes colocar varios, Esc termina). Un texto ya colocado se edita con doble clic. También se elige fuente, negrita (N), cursiva (K), subrayado (S) y color |
| Línea, rectángulo, círculo | Arrastrar. Con Mayús: línea recta, cuadrado, círculo perfecto. Al elegir la herramienta, el panel derecho permite elegir color de línea, grosor y (rectángulo y círculo) relleno de color o transparente |
| Cambiar el tamaño de una forma | Selecciónala y arrastra los cuadrados de los extremos |
| Simular | F5 o icono Simular (con la simulación en marcha y sin pausa, F5 y el icono Simular vuelven a pulsarse como «Conectar todos los circuitos»: cierra de golpe todos los dispositivos de protección y rearma los disparados; en pausa, el icono reanuda). Durante la simulación los menús Archivo, Editar y Ver están desactivados. La ventana de mandos de un dispositivo se vuelve a abrir donde se cerró (hasta que se cambia de proyecto). El panel de simulación lista en «Bobinas y temporizadores» las bobinas, los contadores y los temporizadores sencillos; los controladores, los PLC y los temporizadores multifunción no aparecen (su estado se ve en su ventana). Mantener clic en pulsadores; clic en interruptores y seccionadores |
| Pausa / paso a paso | Pausar congela los temporizadores; Paso a paso los adelanta un segundo |
| Cambiar de hoja | Clic en la lista de hojas (también durante la simulación) |

Los atajos de una sola tecla (R, F, W, A, Supr, y 1 / 2 para pasar a la hoja anterior / siguiente) no actúan mientras escribes en un campo
del panel. Lo que escribes en un campo se aplica con Intro o al salir del campo.

**Voltear** espeja el símbolo respecto a su eje. Al voltear un componente con cables
ya conectados (contactor, motor...) los cables se quedan donde están, porque los
bornes ocupan las mismas posiciones.

## Varias hojas y simulación

La simulación abarca **todo el proyecto**. Los contactos, contactores y relés
térmicos se asocian a su bobina, temporizador o elemento de potencia **por
etiqueta**, esté en la hoja que esté: un contacto `K1` de la hoja 2 responde a
la bobina `K1` de la hoja 1. Las fuentes con el mismo nombre (L1, N...) son el
mismo potencial en todas las hojas. Los cables, en cambio, solo conectan dentro
de su propia hoja. Las anotaciones no influyen en la simulación.

## Componentes

- Fuentes: L, N, y fases L1, L2, L3.
- Mando: pulsadores NA/NC, setas de emergencia, pedales NA/NC (se accionan como un pulsador) y llaves NA/NC (un clic cambia su posición y se queda), interruptor/selector, conmutadores/selectores de 2 y 3 posiciones y conmutador de cruzamiento (en simulación, un clic pasa a la posición siguiente). Sensores: final de carrera NA/NC (se acciona en simulación como un pulsador), termostato NA en la subcategoría «Control de temperatura» y presostato NA en «Control de presión» (un clic los cierra y se quedan cerrados hasta el siguiente clic) y detectores inductivos de 2 y 3 hilos NA/NC (un clic los activa o desactiva; los de 3 hilos son PNP por defecto y se pueden pasar a NPN en sus propiedades). Todos los componentes tienen, en Propiedades, la casilla «Incluir en la lista de elementos» (marcada por omisión salvo en contactos, fuentes, conexiones y cruces) y un cuadro «Características» (no va a la lista) y casillas «Mostrar en el esquema» bajo Características, Fabricante y Referencia: esos datos se escriben en azul bajo la designación. Los elementos neumáticos tienen su sección más abajo («Elementos neumáticos»).
- Electrónica de potencia: diodo, puentes rectificadores y fuentes; las subcategorías «Variadores de frecuencia», «Arrancadores progresivos» y «Controladores motores paso-paso» están aún vacías y se muestran como un cuadrado con el texto «Próximamente».
- Bobinas y señalización: bobina, lámpara (color a elegir), telerruptor, relé biestable,
  electroválvula y zumbador.
- Temporizadores: a la conexión (TON), a la desconexión (TOFF), conexión-desconexión y relé
  intermitente. Sus contactos auxiliares temporizados (NA, NC y conmutado) solo responden a
  temporizadores del mismo tipo y etiqueta.
- Contadores ascendente/descendente: con entradas CU/CD o C/DIR, más LD (cargar PV) y RST
  (poner a cero). Se configuran ON, OFF y PV; la salida mueve los contactos con su etiqueta.
- Contactos: auxiliares NA/NC/conmutado, de potencia de 2, 3 y 4 polos y de señalización
  de disparo. Los contactos normales asociados a un temporizador cambian al alimentarse
  su bobina, sin esperar a la cuenta.
- Potencia y protección: fusible 1 y 3 polos, relé térmico de potencia, motor trifásico.

Colores en simulación: L rojo, N azul, L1 marrón, L2 verde, L3 violeta.
Dos fuentes distintas unidas entre sí se señalan como cortocircuito. El motor
gira (punto giratorio) cuando sus tres bornes están en L1, L2 y L3.

## Ejemplos (Archivo > Ejemplos)

- Marcha-paro con enclavamiento y piloto.

## Elementos neumáticos

Cuatro elementos en «Elementos neumáticos» de la paleta. Todos llevan dentro su válvula (y, según el caso, reguladores y detectores) en un solo símbolo,
sin terminales ni simulación del aire: la válvula obedece a las bobinas o salidas del PLC con las etiquetas de sus bobinas, y los detectores actúan,
como bobinas, sobre los contactos con su misma etiqueta (también los finales de carrera NA/NC/conmutado, los detectores inductivos, capacitivos y
magnéticos, las fotocélulas y la barrera reflex del esquema con esa etiqueta se accionan con ellos, y siguen pudiéndose accionar a mano).
Al simular, el vástago (o la pala) se mueve, se iluminan los detectores y el cuerpo de la válvula se desplaza un cuadro: las tomas no se mueven. Además, las líneas de aire se resaltan en simulación: en azul y más gruesas por donde entra aire al cilindro o actuador (también la presión que se mantiene al llegar al tope) y en negro y más gruesas por donde sale hacia un escape de la válvula (también con el vástago ya parado), según lo que marquen las vías internas de la válvula. Solo se quedan en negro y con el grosor normal las líneas que la válvula tiene bloqueadas (5/3 de vías bloqueadas sin órdenes). Con la 5/3 de salidas a escape y sin órdenes, las dos líneas van en negro grueso. En la ventosa, la línea de la válvula al eyector va en azul al aspirar y en negro grueso cuando la toma 2 está a escape.

- **Etiquetas de los elementos neumáticos.** Todos se llaman `-A`. Al colocar uno, sus detectores reciben etiquetas `-B1`, `-B2`, `-B3`... y las bobinas
  de su válvula `-Y1`, `-Y2`... (solo las que lleva), sin repetirse con las de otros elementos neumáticos (los números libres se reutilizan); una copia
  recibe etiquetas nuevas. Se pueden cambiar en Propiedades, y no cambian solas si cambia la etiqueta del elemento. Los proyectos antiguos conservan las suyas.
- **Cilindro de simple efecto.** Hasta seis detectores (magnéticos y finales de carrera de contraído, mitad y expandido, cada uno con su etiqueta y su
  casilla), «Retorno por muelle» o «Carrera por muelle» (normalmente expandido), velocidad de expandir y de contraer en % (con su regulador dibujado),
  segundos de una carrera completa y válvula 3/2 monoestable (vuelve sola con el muelle), 3/3 de vías bloqueadas (se detiene sin órdenes) o 3/2 biestable
  (recuerda la última orden), con las etiquetas de su bobina de expandir y de retraer.
- **Cilindro de doble efecto.** Igual, sin muelle y con un regulador a cada lado. Posición inicial contraído o expandido. Válvulas 4/2 monoestable, 5/2
  monoestable, 5/3 vías bloqueadas, 5/3 salidas a escape, 4/2 biestable y 5/2 biestable. Con una
  monoestable que arranca expandida las líneas de aire se cruzan y la única bobina retrae; con una biestable, la válvula arranca en la posición del vástago.
- **Actuador giratorio.** Como el de doble efecto (mismas válvulas, reguladores y posición inicial, aquí izquierda o derecha), pero solo con finales de
  carrera a izquierda, mitad y derecha; la pala gira de izquierda a derecha y aparta el rodillo del final de carrera al llegar.
- **Ventosa.** Válvula 3/2 monoestable o biestable, eyector y ventosa; sin detectores ni posición inicial. El cuerpo de la ventosa se rellena al aspirar. Opcionalmente lleva un vacuostato (casilla «Vacuostato» en Propiedades): un cuadro con una V unido a la línea del eyector a la ventosa, con su etiqueta (por omisión `-B1`); mientras aspira se pone rojo y cierra los contactos con esa etiqueta, como un detector del cilindro.

Los proyectos antiguos pierden los cables de las antiguas tomas de aire de los cilindros (formato 8 y 9). Código: `neumatica.py` (datos y lógica),
`symbols/sym_neumatica.py` (elementos) y `symbols/sym_neumatica_valvulas.py` (válvulas), `panel_props_neumatica.py` (Propiedades) y, en `tests/`,
`test_neumatica.py` (simple efecto y lo común), `test_neumatica_doble.py` y `test_neumatica_giratorio.py` (actuador giratorio y ventosa), con
ayudantes en `_neumatica_comun.py`.

## Archivos de proyecto

Se guardan con extensión `.pjt` (el contenido es JSON, formato versión 6: hojas, componentes con giro y volteo,
cables con color y grosor opcionales, y anotaciones). Los proyectos guardados con versiones anteriores se abren
sin problema; también se pueden abrir los `.json` antiguos.

## Estructura

- `main.py`: punto de entrada.
- `catalogo.py`: tipos de componente, terminales, categorías de la paleta y parámetros.
- `model.py`: hojas, proyecto, componentes, cables, anotaciones, JSON y recolocación de cables (reexporta el catálogo).
- `neumatica.py`: datos y lógica de los elementos neumáticos (cilindros, actuador giratorio y ventosa: detectores, válvula, velocidad); `symbols/sym_neumatica.py` los dibuja, `symbols/sym_neumatica_valvulas.py` dibuja sus válvulas y `panel_props_neumatica.py` es su panel de Propiedades. Más en «Elementos neumáticos».
- `migraciones.py`: adapta proyectos guardados con versiones antiguas del formato (`FORMAT_VERSION`); lo que se descarta o se cambia al abrir queda en `Document.avisos` y se muestra al abrir el archivo.
- `programa.py`: lo que hojas y proyecto saben de su programa del PLC (`HojaPrograma` y `DocumentoPrograma`, mezclados en `Project` y `Document`): opciones de asignación, nombres, redes analógicas (con memoria mientras no cambien cables ni elementos), bucles en el diagrama de funciones y qué hojas se simulan (`es_programa`, `simulada_en`).
- `referencias.py`: referencias cruzadas bajo las bobinas.
- `sim.py`: motor de simulación (sin interfaz, fácil de probar).
- `app.py`: ventana principal (construcción de la interfaz y atajos); el resto de su
  trabajo está repartido en módulos que se mezclan en la clase `App`:
  `panelctl.py` (panel derecho y barra), `canvasview.py` (zoom, desplazamiento),
  `actions.py` (deshacer y acciones sobre la selección), `sheetsops.py` (hojas),
  `filesio.py` (archivos y exportación), `mouse.py` (ratón y herramientas),
  `simctl.py` (control de la simulación) y `drawing.py` (dibujo del esquema).
- `consts.py`: colores y constantes de la interfaz.
- `symbols/__init__.py`: dibuja un componente completo (símbolo, designación, nombres de terminal y
  selección). Los símbolos están repartidos por familias: `symbols/symcore.py` (registro `@symbol`,
  `Painter` y ayudas comunes), `symbols/sym_fuentes.py`, `symbols/sym_contactos.py`, `symbols/sym_proteccion.py`,
  `symbols/sym_pasivos.py`, `symbols/sym_sensores.py`, `symbols/sym_cargas.py` y `symbols/sym_motores.py`. Para añadir un
  componente se define en `model.TYPES` y se registra su función de dibujo con
  `@symbol("TIPO")` en el módulo de su familia.
- `icons.py`: iconos de la barra y pestañas de triángulo, dibujados con primitivas de tkinter.
- `panels.py`: panel de hojas y estructura del panel derecho (desplazamiento, reconstrucción). Sus
  páginas están en `panel_palette.py` (paleta), `panel_tools.py` (cables, formas y texto),
  `panel_props.py` (propiedades de un componente), `panel_props_elemento.py` (las partes de su formulario y los bloques del programa), `panel_props_hoja.py` (varios elementos, cables, formas, hojas y configuración) y `panel_props_datos.py` y `panel_sim.py` (simulación); `panelconst.py`
  guarda sus fuentes y tablas.
- `propsdialog.py`: ventana de propiedades (doble clic). Su alto se ajusta al contenido del formulario: como máximo lo que cabe en la pantalla (360 a 660 px) y como mínimo la cuarta parte de ese máximo; se reajusta al reconstruir el formulario.
- `cajetin.py`: marco con referencias y cajetín (geometría y textos).
- `estilos.py`: paleta de colores y estilos de las anotaciones.
- `export.py`: exportación a PDF y PNG sin dependencias.
- `dialogs.py`: aviso de cambios sin guardar.
- `autoguardado.py`: copia automática cada 5 minutos (solo si hay cambios sin guardar) en `~/.electrical_studio_autoguardado/`; se ofrece recuperarla si el programa se cerró de golpe, y se borra al guardar, abrir otro proyecto o salir con normalidad. Solo hay una copia (la del último proyecto con cambios).
- `ejemplos.py` y `ejemplo_residuos.py`: proyectos de ejemplo (Archivo > Ejemplos: residuos urbanos y cilindros controlados por LOGO!, con su diagrama de contactos y su GRAFCET); `ejemplo_residuos.py` y `ejemplo_cilindros.py` guardan el proyecto comprimido.
- `modbus.py`: Modbus TCP propio, solo con sockets (servidor y cliente de bits); `enlace.py`: conexión del
  esquema con una instalación durante la simulación; `ventana_modbus.py`: ventana de relaciones.
- `modbus.py`, `enlace.py` y `ventana_modbus.py`: la conexión con una instalación simulada (Modbus TCP).
- `tests/test_modbus.py` y `tests/test_enlace.py`: pruebas del Modbus y del enlace.
- `tests/test_ct_mfs.py`: pruebas del temporizador CT-MFS.21S y del marco de dispositivos.
- `tests/test_funciones.py`: pruebas del diagrama de funciones.
- `tests/test_contactos.py`, `test_contactos_bloques.py`, `test_contactos_analogicos.py` y `test_contactos_modulos.py`: pruebas del diagrama de contactos
  (interfaz y programa básico, bloques de lógica, bloques analógicos y módulos); sus ayudantes (`_ejemplo`, `_ciclos`, `_dibuja`, `_con_am2`…) están en `tests/_circuitos.py`, que también tiene `Escalera`: construye el diagrama de contactos por filas (`E.linea(y, etiqueta, tipo, **ajustes)` pone raíl, contacto y bloque, y `E.fila`/`E.bloque` las partes sueltas) sin coordenadas ni cables a mano.
- `tests/test_circuitos.py`, `test_editor.py` y `test_documentos.py`: pruebas de la simulación eléctrica, del editor (volteo,
  anotaciones, copiar/pegar, paneles de Propiedades) y de los documentos (imágenes, listas, portada, PDF); sus ayudantes están en `tests/_sim_comun.py`
  y `tests/_panel_comun.py` (el panel de Propiedades con un tkinter de pega).
- `tests/test_hojas.py`: pruebas de las hojas (tipos, copia, numeración e índice del proyecto, referencias cruzadas, proyectos antiguos).
- `tests/test_interfaz.py`: pruebas de la interfaz (play y menús durante la simulación, posición de las ventanas de dispositivos, paleta).
- `tests/test_sim.py`: las ejecuta todas (`python tests/test_sim.py [texto]`).

## Limitaciones y siguientes pasos

1. Copiar y pegar trabajan con un solo elemento (la selección múltiple sirve para
   mover y borrar). Falta copiar/pegar grupos con sus cables.
2. Los colores propios del selector no se guardan entre sesiones.
3. El icono de configuración solo abre ajustes de vista y de simulación; no hay
   aún datos del proyecto (título, autor) ni exportación a PDF o imagen.
4. Si un terminal está apoyado en mitad de un cable (sin extremo propio), ese
   cable no sigue al componente al moverlo. En desplazamientos pequeños el
   recorrido automático de los cables puede quedar poco estético.
5. Faltan inversión de giro y arranque estrella-triángulo.

## Designaciones y nombres de terminal

- Las designaciones de los símbolos empiezan por «-» (-K1, -S1, -Q1...). Si escribes una
  etiqueta sin el guion, se lo pone solo; los proyectos antiguos se convierten al abrirlos.
  Las alimentaciones (L, N, L1...) no llevan guion.
- La designación se dibuja a la izquierda del símbolo y los nombres de los terminales a la
  derecha de cada patilla (A1/A2 en bobinas y temporizadores, 13-14 y 21-22 en contactos,
  1-2, 3-4, 5-6 en los polos, 95-96 en el térmico, U1/V1/W1 en el motor, X1/X2 en pilotos).
- En las propiedades del componente, la sección «Nombres de los terminales» permite
  cambiarlos (se guardan en el proyecto; dejar un nombre vacío lo oculta).

## Alimentaciones

La pestaña de alimentaciones ofrece la tierra y 12 borneros «-X»: L, N, PE, L N, L N PE,
L1 L2 L3 (con PE, con N, o con N y PE) y +, – y + –. Cada terminal aporta un potencial con
el nombre que lleva encima; los terminales con el mismo nombre son el mismo potencial en
todas las hojas, y unir dos potenciales distintos (por ejemplo L con PE) es un cortocircuito.
Los componentes antiguos (alimentaciones L, N, L1, L2, L3, interruptor, seccionador y fusibles
simples, relé térmico y contactor sencillos y el motor MOTOR3) se han eliminado: un proyecto
que los use se abre sin ellos.

## Menús y ajustes del programa

- *Simulación*: Iniciar (F5), Conectar todos los circuitos (F5 con la simulación en marcha), Pausar / reanudar (Espacio), Avanzar 1 s en pausa (Intro),
  Detener (Esc) y Velocidad de simulación (×0,5 a ×10; acelera los temporizadores, y el paso a
  paso siempre avanza un segundo).
- *Archivo*: Nuevo, Abrir, Guardar, Guardar como, Exportar PDF, Exportar imagen, Ejemplos y Salir.
- *Editar*: Deshacer, Rehacer, Cortar, Copiar, Pegar, Duplicar, Rotar, Voltear, Eliminar y
  Propiedades.
- *Ver*: **Mostrar cuadrícula**, **Mostrar conexiones** (un circulito azul en cada terminal de los componentes) y **Mostrar líneas auxiliares del cursor** (dos líneas
  discontinuas, horizontal y vertical, que cruzan todo el lienzo por el punto de la
  cuadrícula bajo el puntero). Son ajustes del programa, no del proyecto: se guardan en
  `.electrical_studio.json` en la carpeta personal del usuario y se recuerdan al reabrir.
  **Modo oscuro** pasa el lienzo, los paneles y la barra de herramientas a colores para fondo negro
  (la barra de menús y la del título las dibuja el sistema y no cambian). El PDF y el PNG exportados
  no cambian: siguen saliendo con la hoja blanca.


## Imágenes (PNG y SVG)

El botón *Insertar imagen* (último del grupo 6) abre un archivo `.png` o `.svg` y lo coloca en el
centro de la vista. Se mueve arrastrándola y se cambia de tamaño con los cuadrados de las
esquinas (mantiene las proporciones).

- **PNG:** se respeta la capa transparente (canal alfa, paleta con transparencia y `tRNS`).
  Se admiten todos los tipos de color, 1 a 16 bits y entrelazado. Límite: unos 6 megapíxeles; lo
  que pase de 1600 píxeles por lado se reduce al importar.
- **SVG:** se convierte a un mapa de bits (900 píxeles de lado mayor) con fondo transparente.
  Admite formas básicas, `path` (curvas y arcos), transformaciones, colores, grupos, `<use>` y
  texto sencillo. Degradados como color sólido; filtros, máscaras y recortes se ignoran.
- La imagen se guarda dentro del archivo del proyecto y sale en el PDF y en el PNG exportados.

## Dispositivos de protección en la simulación

- **Clic**: abre o cierra el dispositivo (magnetotérmicos, diferenciales, seccionadores, seccionadores fusible, protectores de sobretensiones). Los contactos auxiliares normales con su misma etiqueta siguen a su estado.
- **Doble clic con el dispositivo cerrado** (no en seccionadores ni fusibles): simula una sobreintensidad. Se abre, se pinta en rojo y se mueven sus contactos auxiliares de disparo. Hasta rearmarlo no se puede cerrar.
- **Clic en uno disparado**: lo rearma (queda abierto).
- **Fusibles**: un clic los funde (rojo, abiertos); otro clic los repone.
- **Seccionadores**: solo se abren y se cierran; no simulan fallo.
- Los relés térmicos funcionan como siempre.

## Valores por defecto de la biblioteca

`biblioteca.py` guarda, por tipo de componente, los datos (características, fabricante, referencia, descripción, localización y, si son comunes, el comentario y las casillas «Mostrar en el esquema») que se copian al colocar un componente nuevo desde la paleta. Los componentes ya dibujados, los que se cargan de un archivo y los que se pegan no se modifican.


## Licencia y versión

Versión 0.1.0 (Ayuda > Acerca de Electrical Studio). Copyright (c) 2026 José María Fernández Olmo
(josemaria.fernandez@fpelarenal.es). Licencia **PolyForm Noncommercial 1.0.0**
(<https://polyformproject.org/licenses/noncommercial/1.0.0>): uso, copia, modificación y reparto
libres para fines no comerciales; el uso comercial necesita permiso del autor. Ver el archivo `LICENSE`.
La versión está en `model.py` (`APP_VERSION`).

Al arrancar se muestra durante ~4 s una portada (`portada.py`): la imagen de fondo va incrustada sin texto y
el nombre, la versión, el año, el autor y la licencia se dibujan con los datos de `model.py`, así que se
actualizan solos al cambiar `APP_VERSION` o `APP_YEAR`.

Inspirado en CADe SIMU ®, desarrollado por Juan Luis Villanueva Montoro (2000-2020):
<https://canalplc.blogspot.com/>. Electrical Studio es un programa independiente y no está
afiliado a CADe SIMU.

## Dispositivos reales: temporizador ABB CT-MFS.21S

En «Temporizadores y contadores» hay un temporizador multifunción ABB CT-MFS.21S (con sus diez funciones): caja con A1, X1, Y1, Z1 / A2, Z2 y tres
indicadores (U/T, R1, R2). Sus contactos no van en la caja: al colocarlo se añaden a su derecha dos contactos
conmutados con su misma etiqueta (15-16-18 y 25-26-28). Cualquier contacto de la biblioteca con esa etiqueta
(normal, temporizado, de potencia) sigue a la salida R1, salvo los que empiezan por 2, que siguen a R2.
Al alimentar A1-A2 cuenta el tiempo ajustado (U/T parpadea) y al terminar se encienden R1 y R2 y
conmutan los contactos temporizados. En simulación, **doble clic** sobre el dispositivo abre su
frontal: el selector «T Range» (rueda del ratón o clic; clic derecho para bajar) y el potenciómetro
«Time» (arrastrar o rueda; avanza de 0,1 en 0,1, Mayús = de 1 en 1). «Function» elige la función A (retardo a la conexión; si al alimentar ya está unido Y1 con Z2 no empieza a contar hasta que se suelte, y unir X1 con Z2 pausa la cuenta) o B (retardo a la desconexión: con A1-A2 alimentado, al unir Y1 con Z2 conmutan los contactos y, al soltarse, siguen conmutados el tiempo ajustado; unir X1 con Z2 pausa la cuenta; clic o rueda sobre el dial para cambiar) , o AB (a la conexión y a la desconexión: con A1-A2 alimentado, al unir Y1 con Z2 cuenta el tiempo y conmutan los contactos; al soltarlo vuelve a contar el mismo tiempo y regresan a reposo; X1-Z2 pausa la cuenta) , u ON/OFF (sin temporización: los contactos cambian al alimentar A1-A2; con el rango «300 h» no se mueve ningún relé) , o CA (pulso a la conexión: los contactos conmutan al alimentar y vuelven a reposo al acabar el tiempo, o al quitar la alimentación; igual que en A, un Y1-Z2 unido al alimentar impide arrancar hasta que se suelte y X1-Z2 pausa la cuenta) , o CB (pulso a la desconexión: al soltarse Y1-Z2 los contactos conmutan durante el tiempo ajustado y vuelven a reposo; X1-Z2 pausa la cuenta) , o DA (intermitencia con inicio en ON: al alimentar, los contactos conmutan el tiempo ajustado, vuelven a reposo el mismo tiempo, y así sin parar; Y1-Z2 unido pausa y al soltarlo se reinicia; X1-Z2 no hace nada) , o DB (intermitencia con inicio en OFF: igual que DA, pero al alimentar los contactos siguen en reposo el tiempo ajustado y luego conmutan) , o H (pulso inicial: con A1-A2 alimentado, al unirse Y1-Z2 los contactos conmutan el tiempo ajustado; durante la cuenta nada la detiene salvo quitar la alimentación) , o FC (arranque estrella-triángulo por impulso: al alimentar conmutan los contactos temporizados «1» y empieza la cuenta; al acabar vuelven a reposo y 1 s después conmutan los «2», hasta quitar la alimentación; un contacto es «2» si el primer número de sus terminales empieza por 2, y en cualquier otro caso es «1»; X1-Z2 e Y1-Z2 no intervienen) y el dial «Inst. Del.» (clic o rueda) elige si R2 es instantáneo («I», sigue a la alimentación A1-A2) o temporizado («D», igual que R1); no afecta a ON/OFF ni a FC. Un dispositivo nuevo empieza en ON/OFF, con «T Range» en 300 min y «Time» en 6 (1 h) y el dial en «I». Los ajustes
se guardan en el proyecto y pueden usarse varios dispositivos a la vez. Ficheros: `devices/ct_mfs.py`
(todo el comportamiento del aparato: ajustes, una clase por función y su conexión con el simulador),
`devices/ct_mfs_win.py` (ventana, dibujada con primitivas del lienzo), `dispositivos_win.py` (base común de
las ventanas de mandos) y `symbols/sym_dispositivos.py` (símbolo). Pruebas: `tests/test_ct_mfs.py`.

## Dispositivo real: temporizador Schneider RE7ML11BU

Junto al ABB, en «Temporizadores y contadores», está el Zelio Time **RE7ML11BU** de Schneider (basado en su hoja
W9 1549891). Caja con A1, B1, B2, X1, Y1, Z1 (con un hueco más entre B2 y X1) / A2, Z2 y dos indicadores (U/T y R1). Está alimentado si hay tensión entre A2 y
cualquiera de A1, B1 o B2; al colocarlo se añade a su derecha un
contacto conmutado 15-16-18 con su misma etiqueta (solo tiene un relé: todo contacto con esa etiqueta lo sigue, sea
del tipo que sea y lleve los números que lleve). Doble clic en simulación abre su frontal: el ajuste fino «X…%»
(5 a 100 % del máximo del rango; arrastrar o rueda, de 1 en 1 %, con Mayús de 5 en 5), el selector de rango (diez:
1 s, 3 s, 10 s, 30 s, 100 s, 300 s, 30 min, 300 min, 30 h y 300 h; clic, clic derecho o rueda) y «Function» (clic,
clic derecho o rueda). El retardo es porcentaje x máximo del rango (30 % x 10 s = 3 s, el ejemplo de la hoja). Un
dispositivo nuevo empieza en la función D (intermitencia), rango 300 min y 20 % (1 h). Funciones, en el orden de la hoja:
**A** retardo a la conexión (si al alimentar ya está unido Y1-Z2, no cuenta hasta que se suelte); **H** pulso a la
conexión (conmutan al alimentar y vuelven al acabar el tiempo); **D** intermitencia empezando en reposo; **Di**
intermitencia empezando conmutado; **C** retardo a la desconexión con mando (al unir Y1-Z2 conmutan y, al soltarlo,
siguen el tiempo ajustado); **W** pulso a la desconexión con mando (al soltar Y1-Z2 conmutan el tiempo ajustado).
X1-Z2 es la parada parcial en todas: pausa la cuenta y continúa al soltarlo. Y1-Z2 solo interviene en A, C y W.
No se simula el potenciómetro externo (Z1-Z2); tampoco se distingue la tensión de cada entrada de alimentación. Ficheros:
`devices/re7ml.py` (ajustes, funciones y simulación; reutiliza las funciones de `devices/ct_mfs.py`), `devices/re7ml_win.py` (frontal,
dibujado a partir del SVG del fabricante) y `symbols/sym_dispositivos.py` (símbolo). Pruebas: `tests/test_re7ml.py`.

Con cualquiera de los dos temporizadores (y con todo dispositivo que traiga contactos de serie), al elegirlo en la
paleta la vista previa bajo el ratón dibuja el aparato y sus contactos en azul, antes de colocarlo.

Los símbolos que no son simétricos respecto a su origen (como el RE7ML11BU) declaran en su tipo `box_off`, el
desplazamiento del centro de su caja; de ahí salen el recuadro de selección, el clic y el área de la hoja.

## Dispositivo real: temporizador GEYA GRT8-M1

Tercer temporizador multifunción de «Temporizadores y contadores» (hoja GEYA GRT8-M). Caja con A1 y S arriba y A2
abajo, indicadores Un y R, y un contacto conmutado 15-16-18 que se añade a su derecha con su misma etiqueta (todo
contacto con esa etiqueta sigue al relé). Alimentación por A1-A2. **S es la entrada de disparo**: se considera
cerrada cuando S tiene un potencial distinto del de A1 o del de A2 (un pulsador que lleve a S el neutro o la fase).
El led Un parpadea mientras temporiza. Doble clic en
simulación abre su frontal, con tres selectores de diez posiciones: «Time Range» (1s, 10s, 1m, 10m, 1h, 10h, 1d, 10d,
ON y OFF; el máximo del rango), el ajuste fino de 10 % a 100 % (de diez en diez) y «Function» (A a J). El retardo es
porcentaje x máximo del rango (por ejemplo, 30 % x 10 s = 3 s). Con ON el relé conecta en cuanto se alimenta y con OFF
no conecta nunca, sea cual sea la función. Mandos: clic o arrastre sobre el selector lo lleva hacia donde se apunta;
clic derecho o rueda, una posición. Funciones: **A** retardo a la conexión; **B** intervalo a la conexión (conmuta al
alimentar y vuelve tras t); **C** intermitencia empezando en reposo; **D** intermitencia empezando conmutado;
**E** retardo a la desconexión con S (al abrir S siguen t; si se cierra antes, se reinicia); **F** un disparo con el
flanco de subida de S (durante la cuenta S se ignora); **G** un disparo con el flanco de bajada de S (no
redisparable; la hoja describe este modo como redisparable, pero su título y su diagrama dicen lo contrario y se ha
seguido el diagrama); **H** retardo a la conexión y a la desconexión (al cerrar S cuenta t y conmuta; al abrirla
siguen t más); **I** relé de enclavamiento (cada cierre de S cambia la salida); **J** generador de un impulso de
0,5 s pasado t desde la alimentación. En A, B, C, D y J, S no interviene. Un dispositivo nuevo empieza en la función
J, rango 1 h y 100 % (1 h). Ficheros: `devices/grt8.py` (ajustes, funciones nuevas y dispositivo; reutiliza las de
`devices/ct_mfs.py` y `devices/re7ml.py`), `devices/grt8_win.py` (frontal, dibujado a partir del SVG) y `symbols/sym_dispositivos.py` (símbolo).
Pruebas: `tests/test_grt8.py`. Para leer entradas con tensión, el marco de dispositivos pasa ahora a `entradas` la función
`fase(red)`.

### Añadir otro dispositivo real

`sim.py` no conoce ningún dispositivo concreto: usa el marco de `dispositivos.py`. Para añadir uno nuevo:
1. Dar de alta su tipo en `catalogo.py` (terminales, nombres, categoría de la paleta) y dibujar su
   símbolo en `symbols/sym_dispositivos.py`.
2. Escribir su módulo (como `devices/ct_mfs.py`, dentro de la carpeta `devices/`) con una clase que herede de `Dispositivo` y se registre con
   `@registrar(TIPO)`. Solo necesita redefinir lo que use: `entradas` (qué lee de la red), `salida`,
   `paso` (avance del tiempo), `etapa`/`contacto` (qué contactos de su etiqueta están accionados, si no siguen a una
   única salida), `texto`, `contando`, `indicadores` (los pilotos del símbolo) y `acompanantes` (contactos que se colocan con él). Su estado va en `sim.dev_state[id]`.
3. Importar el módulo en `sim.py`. Si tiene ventana de mandos, escribir una clase que herede de
   `VentanaDispositivo` (`dispositivos_win.py`: construye sus widgets, redefine `refrescar` y termina
   con `self.iniciar()`) y poner `ventana = "modulo:Clase"` en su dispositivo: el doble clic en
   simulación la abre solo, sin tocar `actions.py`.
Las pruebas se escriben como las de `tests/test_ct_mfs.py` (y `tests/test_sim.py` las ejecuta todas).

## Conexión con una instalación simulada (Modbus TCP)

Para clase, el esquema se puede relacionar con una instalación real simulada en otro programa (Electrical Simulator, que es un proyecto aparte, en su propia carpeta). Se comunican
por **Modbus TCP**: la instalación es el **servidor** (siempre activo) y Electrical Studio es el **cliente**,
que se conecta al iniciar la simulación (si entonces no la encuentra, no vuelve a buscarla; si una conexión ya
establecida se corta, se reconecta solo) (sin conexión, todas las
entradas pasan a cero). Solo se manejan bits. Los registros analógicos se piden con la función 04 y, si el servidor la rechaza, con la 03; la ventana «Configuración entradas/salidas» dice cuál sirve. Mientras haya conexión con un servidor, el E5CN y el controlador de pesaje ocultan su cuadro de valor propio. Si el esquema tiene un E5CN o un controlador de pesaje y la instalación no ofrece registros analógicos (como Electrical Simulator), la conexión sigue activa y esos dispositivos usan su valor propio (que ya no se puede cambiar desde el cuadro).

1. Abre el programa de la instalación (por ejemplo `ElectricalSimulator_Vagoneta.exe`) y déjalo abierto.
2. En Electrical Studio: *Simulación > Configuración entradas/salidas*. La ventana tiene huecos fijos:
   16 entradas y 16 salidas binarias, y 4 entradas y 4 salidas analógicas (estas todavía sin función). En cada
   hueco se escribe la etiqueta de un elemento (`-S1`, `-H1`...) o se elige de la lista con doble clic. La conexión es
   siempre con `127.0.0.1`, puerto `5020`, unidad 1. Todo se guarda con el proyecto y se
   puede deshacer; los huecos con un error (etiqueta que no existe, o un elemento en el bloque que no es el suyo)
   se ponen en rojo.
3. Inicia la simulación: el panel derecho y la ventana muestran «Conexión establecida» en verde (y nada si no
   hay conexión), y en la ventana los huecos cuyo bit vale 1 se ponen en verde. Se cierra con Aceptar o con Intro.

- **Entradas** (de la instalación al esquema): para los mandos (pulsadores, finales de carrera, interruptores).
  Se accionan mientras el bit vale 1, como si se pulsaran con el ratón (el ratón sigue funcionando). Son
  *entradas discretas* del servidor.
- **Salidas** (del esquema a la instalación): para las cargas (pilotos, bobinas, motores, electroválvulas). El
  bit vale 1 mientras la carga esté activa. Son *bobinas* del servidor.
- El hueco *n* es la dirección *n*−1 de su tabla; las entradas y las salidas se cuentan por separado.

Cada instalación es un programa independiente con su propio servidor Modbus; el usuario ajusta los huecos de
Electrical Studio a lo que muestre el menú *Simulación > Configuración entradas/salidas* de esa instalación.

## Dispositivo real: temporizador digital GEYA GRT8-X1

Cuarto temporizador de «Temporizadores y contadores» (hoja GEYA GRT8-X). Mismo símbolo que el GRT8-M1 (A1, S, A2 y
un contacto conmutado 15-16-18 que se coloca a su derecha), y S se lee igual (potencial distinto del de A1 o de A2).
Doble clic en simulación abre su frontal: display de dos cifras de siete segmentos, indicador R y los botones MD y ▲,
que funcionan como en el aparato: MD corta = «t.1» → valor de T1 → «t.2» → valor de T2 (▲ cambia, de 0 a 99, y
mantenida repite); MD larga (3 s) = «Fu» → función 01-20 → «b.1» y «b.2» (base de T1 y T2: S, n, H, d, 0.5, 0.n, 0.H,
0.d) → «tn» (U progresiva, d regresiva); otra pulsación larga sale; 60 s sin tocar nada también sale. En marcha el
display muestra «--» (sin tensión entre A1 y A2 el display se apaga y los botones no actúan) y, contando, el tiempo en la unidad de la base. Las 20 funciones y qué hace cada tiempo están
descritas en la cabecera de `devices/grt8x1.py`. Un nuevo dispositivo empieza en la función 20 con T1 = 5 s y T2 = 3 s. Ficheros:
`devices/grt8x1.py` (ajustes, funciones, menú y dispositivo), `devices/grt8x1_win.py` (frontal) y `tests/test_grt8x1.py`.

## Dispositivo real: temporizador digital GEYA GRT8-K1

Quinto temporizador de «Temporizadores y contadores» (hoja GEYA GRT8-K). Mismo símbolo que el GRT8-M1 y S se lee igual.
Cuatro funciones, las mismas A, B, E y F del GRT8-M1. En el frontal (doble clic en simulación) un clic pasa de lado cada
microinterruptor: los tres de «T» eligen la escala (0.1s-9.9s, 1s-99s, 0.1m-9.9m, 1m-99m, 0.1h-9.9h, 1h-99h, ON, OFF) y
los dos de «Fun» la función (A, B, E, F); las teclas − (arriba) y + (abajo) de cada una de las dos cifras (00-99) dan la
vuelta de 9 a 0 y de 0 a 9 y, mantenidas, repiten. El led verde Un parpadea mientras cuenta. Un nuevo dispositivo
empieza en la función F, escala 1h-99h y cifras 01 (1 hora). Ficheros: `devices/grt8k1.py`, `devices/grt8k1_win.py` y `tests/test_grt8k1.py`.

## Carpeta `devices/`

Los dispositivos reales de fabricante (CT-MFS.21S, RE7ML11BU, GRT8-M1, GRT8-X1 y GRT8-K1) viven en el paquete `devices/`:
un módulo por dispositivo y, junto a él, su ventana de mandos `*_win.py`. Lo común a todos (clase base, registro,
ventana base y símbolos) sigue en `dispositivos.py`, `dispositivos_win.py` y `symbols/sym_dispositivos.py`. `devices/__init__.py`
importa todos los módulos (eso los registra) y explica cómo añadir uno nuevo. Las pruebas están en `tests/` (`tests/_ruta.py`
añade la raíz del proyecto a `sys.path`) y se ejecutan todas con `python tests/test_sim.py`.

## Carpeta `symbols/`

El dibujo de los símbolos vive en el paquete `symbols/`: `__init__.py` (el distribuidor: elige la función de cada
componente y pinta texto, terminales y selección), `symcore.py` (registro `@symbol`, `Painter` y ayudas comunes) y un
`sym_*.py` por familia (cargas, contactos, dispositivos, fuentes, motores, pasivos, protección y sensores). Se sigue
usando como antes: `import symbols`.

En la paleta, «Temporizadores y contadores» tiene la subcategoría «Temporizadores multifunción» (CT-MFS.21S, RE7ML11BU,
GRT8-M1, GRT8-X1 y GRT8-K1); definida en `SUBCATEGORIES` de `catalogo.py`. Los temporizadores simples y los contadores
siguen sueltos en la categoría.

## Temporizador SAMWHA ERX-20

Relé temporizador multifunción con terminales A1, A2 y T y un contacto conmutado 1-2-3 (2 común, 1 en reposo, 3 al
activarse). El símbolo es el del GEYA con T en lugar de S. Se ajusta con tres selectores de diez posiciones: «Fn»
(función 1 a 10), «tm» (tiempo máximo, a..k: 1 s a 30 h) y «Xn» (multiplicador 0,1 a 1,0); el retardo es tm x Xn.
Frontal con indicadores ON, relé, S (T cerrada) y M (parpadea mientras cuenta). Un dispositivo nuevo empieza en la
función 8, tm 60 min y Xn 1,0 (1 hora). Las diez funciones están descritas en la cabecera de `devices/erx20.py`.
Ficheros: `devices/erx20.py`, `devices/erx20_win.py` y `tests/test_erx20.py`.

## Temporizador SAMWHA MCB-10

Relé temporizador digital multifunción: símbolo igual que el del ERX-20 (terminales A1, A2 y T; contacto 1-2-3 con
2 común, 1 en reposo y 3 al activarse). La entrada A3 (24 V) no está simulada. Diez funciones (A b C d E F G H L n),
tiempo hasta 999 h con las unidades S, M, H, S M (m:s) y H M (h:m) del menú En G, L y n hay ton y toff (toff usa la unidad de ton). Frontal
con pantalla LCD de siete segmentos y los botones SET y ADJ: pulsación larga (2 s) de SET o ADJ entra en el menú de
función, unidad, valor y sentido de la cuenta (▲ progresiva, ▼ regresiva). Un MCB-10 nuevo empieza en la función n,
1 h (ton y toff), cuenta ▲. Todo está descrito en la cabecera de `devices/mcb10.py`; pruebas en `tests/test_mcb10.py`.


## Temporizador VENGIM VG531T

Mismo aparato que el GEYA GRT8-M1 (terminales A1, A2 y S; contacto 15-16-18; rango «TIME» de 0,1 s a 10 días más ON y OFF,
ajuste fino de 10 a 100 %, led verde Un y led rojo de relé, mandos como los del GRT8-M1), con otro orden de las diez
funciones del selector «FUNC»: A retardo a la conexión, B intermitencia (inicio inactivo), C intervalo, D retardo a la
desconexión con S, E un disparo redisparable (watchdog: cada cierre de S reinicia la cuenta), F intermitencia (inicio
activo), G generador de impulsos de 0,5 s, H un disparo, I retardo a la conexión y a la desconexión y J relé de
enclavamiento. Un VG531T nuevo empieza en la función J, 1 h al 100 %. Pruebas en `tests/test_vg531t.py`.

## Controlador de temperatura OMRON E5CN

Está en «PLCs y controladores», subcategoría «Controladores». Se simulan el control ON/OFF en modo estándar (acción
inversa u directa), los niveles de operación, de ajuste y de selección inicial, y todos los tipos de alarma (0 a 11; el 12
y el 13 se pueden elegir pero no hacen nada). Pruebas en `tests/test_e5cn.py`, `tests/test_modbus.py` y
`tests/test_enlace.py`; prueba de humo con tkinter real (en un equipo con escritorio): `python tests/humo_e5cn_tk.py`. Prueba de humo de toda la aplicación con tkinter real (carga el ejemplo, coloca un elemento de cada tipo, abre su panel, crea hojas de cada tipo, simula, exporta, guarda y reabre): `python tests/humo_app_tk.py`. Banco de rendimiento sin pantalla (tiempos de guardar, cargar, simular, dibujar y exportar con esquemas grandes): `python3 tests/rendimiento.py [elementos_por_hoja [hojas]]`.

### Bornas y componentes asociados

- **9-10:** alimentación. Sin tensión la pantalla está apagada y las teclas no actúan.
- **3-4-5:** entrada del sensor (ver «Sensores»).
- **Contactos:** junto al aparato se colocan el contacto NA 1-2 (salida de control, relé) y el símbolo `CONT_SUB` (dos
  contactos NA con común 8 arriba, borna 7 a la izquierda y borna 6 a la derecha). El contacto 7 sigue a SUB1 (alarma 1)
  y el 6 a SUB2 (alarma 2).
- **Lienzo:** la designación y el SV no se mueven; al simular aparece el PV debajo. Tres cuadraditos OUT1, SUB1 y SUB2
  se encienden en rojo.

### Temperatura medida (PV)

- Con servidor Modbus: en «Configuración entradas/salidas», en las **entradas analógicas** (4 huecos; el hueco n es el
  registro n-1) se escribe la etiqueta del controlador (doble clic para elegirlo). El registro (entero de 16 bits con
  signo, funciones Modbus 04 o 03) vale la temperatura en décimas de grado: 1000 = 100,0 °C, -55 = -5,5 °C.
- Sin servidor: bajo el frontal hay un cuadro numérico estándar (`ttk.Spinbox`, ▲▼ de 1 en 1 o valor escrito) con el PV
  manual (25 °C por defecto). Si llega el valor de Modbus, el cuadro se oculta.
- `InS` (desplazamiento de la entrada) se suma al PV.

### Sensores

Los componentes `PT100` (A, B), `TERMOPAR` (-, +) y `LOADCELL` (célula de carga: puente de cuatro galgas blancas con las letras RD, WH, BK y GN de los colores de los cables; ver el controlador de pesaje; su etiqueta va dos cuadrículas más arriba) están en «Sensores y detectores». El controlador comprueba que el
sensor cableado corresponda a `IN-t`:

- **PT100:** entre la borna 3 y la 4, con la 4 y la 5 unidas por un puente (como en el esquema de Omron). Con `IN-t` 0-4.
- **Termopar:** «-» en la 4 y «+» en la 5. Con `IN-t` 5-18, 24 y 25.
- Se muestra `S.Err` (y la salida y las alarmas se desconectan) si no hay sensor, si no corresponde a `IN-t`, si está
  mal cableado o si `IN-t` es 19-23 (sin sensor asociado).

### Control

ON/OFF con histéresis `HYS`. Acción inversa (`oR-R`, calor): conecta con PV <= SV - HYS y desconecta con PV >= SV.
Acción directa (`oR-d`, frío): conecta con PV >= SV y desconecta con PV <= SV - HYS. Entre los dos valores mantiene su
estado y al alimentar empieza desconectada. Con `r-S` en `StoP` el control para, la salida se desconecta y se enciende
STOP. `SPRt` (rampa en °C/min; `oFF` = sin rampa) hace que el SV efectivo (`sp-m`) parta del PV al alimentar y avance
hacia el SV.

### Frontal, teclas y niveles

- **Aspecto:** PV en rojo anaranjado con el punto decimal rojo, SV en verde, indicadores SUB1-3 y HA en rojo anaranjado,
  OUT1, OUT2, STOP, CMW, MANU y el candado en ámbar. Se dibuja al 80 % del tamaño original (320 x 340 píxeles; constante
  `K` de `devices/e5cn_win.py`). Los indicadores apagados se ven muy tenues. Bajo el frontal, una línea indica el nivel,
  otra describe el parámetro, otra da «PV … SV …» y otra «OUT1 ON/OFF  SUB1 ON/OFF  SUB2 ON/OFF».
- **Tecla de nivel** (círculo): en operación, una pulsación corta pasa al nivel de ajuste; si se mantiene más de 1 s
  toda la pantalla parpadea (si se suelta, sigue en operación) y a los 3 s entra en el nivel de selección inicial (el
  control se para, la salida se desconecta y se enciende STOP; se muestra `cn-t` / 5). Desde ajuste, una pulsación corta
  vuelve a operación y mantenida 3 s (parpadea desde 1 s) pasa al nivel inicial. Desde el inicial, mantenida 1 s enciende
  todos los indicadores durante 1 s y vuelve a operación (el control se reanuda).
- **Tecla de modo:** siguiente parámetro del nivel (el último vuelve al primero; en ajuste, el bucle salta `L.AdJ`, que
  solo sale al entrar). Con la tecla mantenida (≥ 1 s) los parámetros retroceden de uno en uno cada segundo. La pantalla
  de arriba muestra el nombre (letras de 11 segmentos) y la de abajo el valor; ▲/▼ cambian el valor.
- **Botón «R»** (esquina superior derecha): pide confirmación y, si se acepta, enciende toda la pantalla 1 s y borra toda
  la configuración del usuario (vuelven los valores de fábrica y el nivel de operación).
- **Botón «?»** (a la izquierda del «R»): explica qué está implementado.
- Sin alimentación todo vuelve al nivel de operación.

### Valores y resolución

- `SL-H` y `SL-L` limitan el SV que se puede fijar (de 1 en 1, más deprisa al mantener ▲▼). El SV va de -200 a 2300 °C
  según el sensor.
- Los sensores 0, 5, 7, 9, 11-13 y 15-25 miden en grados enteros (PV, SV, `SL-H/L`, alarmas, `HYS`, `InS`… sin
  decimales y de grado en grado). Los 1, 2, 3, 4, 6, 8, 10 y 14 miden con 0,1 °C (un decimal entre -99,9 y 999,9; fuera,
  sin decimal). En el display se puede marcar de -199,9 a -100,0 encendiendo la línea central del primer dígito.

### Parámetros por nivel

**Operación:** PV/SV (▲▼ cambian el SV), `sp-m` (SV durante la rampa, solo si hay rampa; no editable), `r-S` (RUN / StoP)
y las alarmas: `AL-1` y `AL-2` (-99,9 a 999,9; 0 de fábrica). Con tipo de alarma 1, 4 o 5 se sustituyen por `AL1H` y
`AL1L` (límite superior e inferior), y lo mismo `AL2H`/`AL2L`. `AL-2` desaparece con `S-HC` = `H-C`.

**Ajuste** (según `CNTL` y `S-HC`):

| Control | Parámetros |
|---|---|
| ON/OFF estándar | `L.AdJ`, `InS`, `HYS`, `SPRt` |
| ON/OFF calor/frío | `L.AdJ`, `InS`, `C-db`, `HYS`, `CHYS`, `SPRt` |
| PID estándar | `L.AdJ`, `At`, `InS`, `P`, `I`, `d`, `SPRt` |
| PID calor/frío | `L.AdJ`, `At`, `InS`, `P`, `I`, `d`, `C-SC`, `C-db`, `SPRt`, `oL-H`, `oL-L`, `oRL` |

Rangos (de fábrica): `InS` -199,9 a 999,9 (0), `HYS` 0,1-999,9 (1,0), `CHYS` 0,1-999,9 (1,0), `C-db` -19,9 a 99,9 (0,0),
`P` 0,1-999,9 (8,0), `I` 0-3999 (233), `d` 0-3999 (40), `C-SC` 0,01-99,99 (1,00), `oL-H` -4,9 a 105,0 (105,0), `oL-L`
-105,0 a 104,9 (-5,0; -105,0 en calor/frío), `oRL` 0-100 (0), `SPRt` en °C/min.

**Inicial** (orden del aparato real):

- `in-t` tipo de entrada (0-25, 5 de fábrica) y `d-U` unidad (C/F).
- `SL-H` y `SL-L`: límites superior e inferior del SV. De fábrica son los extremos del rango del sensor `in-t` elegido
  (p. ej. K 1300/-200, Pt100 850/-200, R/S 1700/0, B 1800/100, W 2300/0, IR 90..260 /0; la tabla de 25 sensores está
  en `RANGO_ENTRADA`). `SL-H` se mueve entre max(0, mínimo) y el máximo del sensor y `SL-L` entre el mínimo y
  min(0, máximo); al cambiar `in-t` vuelven a su valor de fábrica.
- `CNTL` (`onof` o `pid`) y `S-HC` (`StNd` estándar o `H-C` calor/frío).
- `St` autocalibración (`oN` de fábrica u `oFF`; solo con PID y `S-HC` = `StNd`), `PtRN` patrón de programa (`oFF` de
  fábrica, `StoP` o `CoNt`), `CP` periodo de control de calor (1 a 20 s, 20; solo con PID) y `C-CP` periodo de control de
  frío (1 a 20 s, 20; solo con PID y `S-HC` = `H-C`).
- `oREV`: operación inversa `oR-R` (calor, de fábrica) o directa `oR-d` (frío).
- `ALt1`, `ALH1`, `ALt2` y `ALH2` (con el indicador °C encendido): tipo de alarma (0 a 13, 2 de fábrica) e histéresis de
  alarma (0,1 a 999,9; 0,2) de las alarmas 1 y 2. `ALt2` y `ALH2` desaparecen con `S-HC` = `H-C`.

### Alarmas 1 y 2 (SUB1 y SUB2)

Tipos 0 a 11: 1 fuera de [SV-L, SV+H], 2 superior (PV >= SV+X), 3 inferior (PV <= SV-X), 4 dentro del rango
(SV-L < PV < SV+H), 5/6/7 = 1/2/3 con secuencia de standby, 8/9 absolutas superior/inferior (PV >= X / PV <= X) y
10/11 = 8/9 con standby.

- **Histéresis `ALH`:** mantiene la alarma activa hasta salir de la zona en los tipos de un solo límite (2, 3, 6, 7, 8,
  9, 10 y 11). En los de dos niveles (1, 4 y 5) no se aplica, pero el parámetro sigue en el nivel inicial.
- **Standby** (tipos 5, 6, 7, 10, 11): impide que la alarma salte hasta que PV haya estado una vez fuera de la zona de
  alarma. Se rearma al alimentar, al llegar (o perderse) la lectura del sensor, al parar y volver a arrancar la
  simulación, al volver del nivel inicial y al cambiar el tipo o los valores de la alarma. Cambiar el SV no lo rearma.

## Hoja de diagrama de contactos

Es un tipo de hoja más (en «Nueva hoja»: «Hoja de diagrama de contactos»), pensada para simular un PLC. El tipo se guarda con
el proyecto (`kind` = `contactos`). En ella:

- El icono «Nuevo componente» de la barra de herramientas queda deshabilitado, y se habilita el icono del diagrama de contactos
  (contacto y bobina), justo después de la X de borrar. Este abre el panel **Diagrama de contactos**, que sustituye a la paleta de
  componentes (la tecla A también lo abre, y colocar un elemento lo mantiene abierto). Fuera de esa hoja el icono está deshabilitado y
  vuelve la paleta de siempre.
- Al crear la hoja se parte de una plantilla con marco y cajetín (se pueden quitar en las propiedades de la hoja; por omisión no entra en el índice del proyecto), con la **Alimentación** pegada a la izquierda (posición 80, 80; sin
  designación ni número, que se escriben en sus propiedades y se dibujan como `-X1:1`) y, desde ella, una línea roja gruesa que baja
  hasta casi el borde inferior (en A3 y en A4; con cajetín, hasta él).
- La plantilla se crea con la cuadrícula visible (cada hoja puede llevar la suya, `Project.grid`; la opción «Mostrar cuadrícula» del menú actúa sobre la hoja activa). El LOGO! se coloca con sus datos: fabricante Siemens, referencia «LOGO! 8 230RCE» y su descripción.
- Todo lo que se hace en esta hoja gira en torno a un PLC real, el **Siemens LOGO!8 230RCE**. El panel lista los elementos
  (`LADDER_ELEMENTS` en `catalogo.py`), tipos propios aparte de los del esquema: la **Alimentación** (`LD_P`), el **contacto
  normalmente abierto** (`LD_NO`), el **contacto normalmente cerrado** (`LD_NC`) y la **bobina** (`LD_COIL`, con un solo terminal,
  porque su otro lado va al negativo). Su etiqueta es la entrada o salida del LOGO! a la que se asignan (sin «-»), y se elige de una
  lista en las propiedades: los contactos, I1 a I8 y las salidas Q que ya tengan una bobina asignada (como con los bits de memoria); las bobinas, solo Q1 a Q4. Empiezan sin asignar y el nombre se dibuja
  encima del símbolo.
- **El programa se ejecuta** mientras el LOGO! está alimentado (`devices/logo.py`, función `ciclo`): en cada paso de la simulación
  lee las entradas (I1 a I8, activas con tensión entre ellas y N) y resuelve las hojas de diagrama de contactos. La alimentación
  (`LD_P`) da tensión al programa (no cuenta como fuente del esquema eléctrico); un contacto NA deja pasar si su entrada o salida
  está activa y el NC si no lo está; una bobina con tensión activa su salida Q. Los contactos con etiqueta Q usan el estado del
  ciclo anterior, así que valen para autorretenciones. Las salidas cierran los contactos Q1 a Q4 del LOGO! en el esquema eléctrico.
  En la hoja de contactos los cables con tensión se ven en rojo. Si hubiera varios LOGO!, todos ejecutan el mismo programa.
  En las propiedades del LOGO! se pone un nombre a cada entrada y salida (campo `io` del componente, p. ej. «Seta_Emergencia» para
  I1): los contactos y bobinas asignadas lo repiten en su símbolo (primera línea I1, debajo el nombre y debajo el símbolo; se copia
  al dibujar con `Document.sync_io_names`). Al colocar un contacto o una bobina se abre un listado para asignarle la entrada o salida
  (sin mensaje, con los nombres puestos; si se cancela, queda sin asignar y se
  elige después en propiedades). En simulación, con el LOGO! alimentado, su pantalla muestra un cuadradito con su letra por entrada (I1 a I8,
  arriba) y por salida (Q1 a Q4, abajo), relleno si está activa; y en la hoja de contactos se ven en rojo los contactos cerrados
  (el NA activo y el NC en reposo) y las bobinas con tensión.
  `tests/datos/ejemplo_plc.pjt` es el proyecto de ejemplo (pulsador en I1, I1 → Q1 y un piloto en la salida Q1).
- Las bobinas se asignan a una salida (Q1 a Q4) o a un bit de memoria (M1 a M64, `LOGO_MEMORIAS`); cada salida o bit de memoria admite
  **una sola bobina** (el listado y el desplegable solo ofrecen los libres; al pegar o duplicar, la copia queda sin asignar). Los
  contactos pueden asignarse a un bit de memoria en cuanto una bobina lo tiene. Una bobina con tensión activa su bit en el ciclo y los
  contactos lo leen en el siguiente, como con las salidas; sin alimentar el LOGO! se borran.
- El panel del diagrama tiene dos categorías (`LADDER_CATEGORIES`): «Contactos y bobinas» y «Temporizadores». Los temporizadores
  (`LD_TON` a la conexión, `LD_TOFF` a la desconexión y `LD_TONOFF` a la conexión-desconexión; caja blanca con su cronograma) tienen
  un solo terminal de entrada y se numeran T001, T002... sin repetir entre hojas; sus tiempos se ponen en propiedades (`delay` y
  `delay_off`). Su salida se usa con un contacto (NA o NC) asignado a su nombre: el listado de asignación de los contactos incluye
  los temporizadores que hay en el proyecto. Con la entrada alimentada: el de conexión activa su salida tras el retardo y la suelta
  al perder la entrada; el de desconexión la activa al momento y la suelta pasado el retardo; el de conexión-desconexión hace las
  dos cosas. Sin alimentar el LOGO! pierden la cuenta. Mientras cuenta, las líneas se ven en rojo (el relleno sigue blanco) y, con la cuenta terminada (salida activa), el relleno pasa a gris como en los temporizadores del esquema. Bajo la caja se ve el tiempo programado («2 s», «1/2 s» en el de
  conexión-desconexión) y, simulando, «transcurrido/total s» como en los temporizadores del esquema.
  El **temporizador a la conexión con memoria** (`LD_TONR`) tiene dos entradas: Trg (arriba), cuyo flanco de subida inicia la cuenta y a
  partir de ahí da igual lo que haga, y R (reset, abajo), que anula la cuenta y la salida y tiene prioridad (con R activo, Trg no
  arranca). Pasado el retardo la salida queda activa hasta que llegue R; para volver a arrancar hace falta un nuevo flanco de Trg.
  El **relé de barrido** (`LD_PULSO`) activa su salida con el flanco de subida de la entrada y la mantiene mientras siga la entrada, como
  mucho el tiempo configurado («Duración del impulso»); si la entrada cae antes, la salida cae con ella, y para repetir hace falta otro flanco.
  El **relé de barrido disparado por flancos** (`LD_FLANCO`) tiene dos tiempos, TL (pausa) y TH (impulso): el flanco de subida de la
  entrada inicia TL y, pasado, la salida se activa durante TH. Un nuevo flanco antes de TL + TH pone el tiempo a cero y reinicia la
  pausa. Se ve «TL/TH s» y, simulando, «transcurrido/total s» de la fase en curso.
  El **generador de impulsos asíncrono** (`LD_GENERADOR`) tiene dos entradas, En (arriba) e Inv, y dos tiempos, TL y TH: mientras En
  esté alimentada la salida alterna TH en alto y TL en bajo, empezando por el alto; con Inv alimentada la salida se invierte (solo con En).
  Sin En la salida es 0.
  El **interruptor para alumbrado de escalera** (`LD_ESCALERA`) tiene una entrada y tres tiempos (T, tiempo de preaviso y duración del
  impulso de aviso): cada flanco de subida activa la salida y reinicia T; cuando falta el tiempo de preaviso para acabar, la salida se
  apaga durante el impulso de aviso y vuelve a activarse hasta que se cumple T. Con preaviso 0 no hay impulso de aviso.
  El **interruptor bifuncional** (`LD_BIFUNCIONAL`) tiene dos entradas, Trg y R, y cuatro tiempos: T (retardo a la desconexión), TL
  (pulsación larga), T! (preaviso) y T!L (duración del aviso). Un flanco en Trg activa la salida con retardo a la desconexión T (y el
  mismo impulso de aviso que el de escalera); si Trg se mantiene TL, la salida queda activada de forma permanente (la caja se ve gris,
  como un temporizador terminado) y un nuevo flanco en Trg la apaga, también durante la cuenta. R anula el tiempo y la salida y manda
  sobre Trg.

- **Contadores** (segunda categoría del panel, tras «Temporizadores»): el **contador adelante/atrás** (`LD_CONTADOR`, C001, C002… en todo el
  proyecto) tiene tres entradas: R (reset), Cnt (cuenta) y Dir (dirección). Se configuran el valor inicial, ON y OFF. R pone el
  valor inicial; cada flanco de subida de Cnt suma (Dir sin tensión) o resta (Dir con tensión), entre -999999 y 999999. Con ON ≥ OFF la
  salida se activa con valor ≥ ON y se desactiva con valor < OFF (entre los dos se mantiene); con ON < OFF está activa con ON ≤ valor < OFF.
  Los contactos pueden asignarse a «C001»... Bajo la caja se ve el valor (el inicial o, simulando, el actual) y «ON / OFF»; la caja
  se pone gris con líneas rojas mientras la salida está activa. Sin alimentar el LOGO! los contadores vuelven al valor inicial.

- **Otros**: **AND (flanco)** y **NAND (flanco)** (`LD_ANDF`, `LD_NANDF`; se numeran SF001, SF002… entre los dos). Tienen cuatro entradas y una
  entrada sin conectar vale 1. La salida de la AND vale 1 durante exactamente un ciclo cuando todas las entradas pasan a 1 (alguna valía 0
  en el ciclo anterior); la de la NAND, durante un ciclo cuando, estando todas a 1, alguna pasa a 0. Tienen que volver a cambiar antes de
  repetir. Los contactos pueden asignarse a su nombre. Al empezar la simulación con todas las entradas a 1 la AND da un pulso.
  También van en «Otros»: el **relé autoenclavador** (`LD_RS`, entradas S y R: S activa la salida, que se mantiene, y R la desactiva y
  manda) y el **relé de impulsos** (`LD_RELE_IMP`, entradas Trg, S y R: cada flanco de subida de Trg cambia el estado de la salida, S la
  activa y R la desactiva; R manda sobre S y S sobre Trg). Se numeran SF001, SF002… con las puertas y una entrada sin conectar vale 0.
- Tamaños: la caja de la CPU mide 34 × 38 cuadrículas y la del módulo de ampliación 25 × 38, sin contar las patillas (3 cuadrículas por fuera de la caja).
- El **Siemens LOGO!8 12/24 RCE** (`LOGO24`, junto al anterior) es la CPU de 24 V AC/DC: mismo símbolo y mismo programa, pero arriba L+ y M, de I1 a I8 seguidas (sin borna vacía entre I4 e I5) y la última borna sin usar. Sus datos: comentario «CPU LOGO! 24 RCE», referencia 6ED1052-1CC08-0BA2.
- El **Siemens LOGO!** (`LOGO8`, en «PLCs y controladores» de los esquemas normales; se llama `-PLC1` por defecto) tiene 18 terminales con tres cuadrículas (60)
  entre ellos: arriba L1, N, I1 a I4, un hueco e I5 a I8, y abajo los dos contactos de cada salida Q1 a Q4. L1 y N lo alimentan;
  cada entrada Ik está activa con tensión entre ella y N; y cada salida de relé une sus dos terminales cuando está activada
  (`devices/logo.py`; el simulador lo ve a través de `Dispositivo.uniones`). Sin alimentación las cuatro salidas están abiertas.
  Todavía no hay programa que las gobierne.
- El **módulo de ampliación LOGO!8 DM8 230R** (`LOGO_EXP`, junto al LOGO! en «PLCs y controladores»; `-PLC2` si ya hay un `-PLC1` en la hoja) tiene arriba L1, N e
- El **Siemens LOGO!8 24 CE** (`LOGO24T`, a continuación) es la CPU de 24 V con **salidas a transistor**: igual que la 12/24 RCE (mismo programa, entradas y símbolo), pero abajo lleva por cada salida un terminal Q y otro M (Q1, M, Q2, M...) en vez de los contactos de relé. Con la salida activa, su Q y su M se comportan como una fuente de tensión continua (Q es + y M es −, como las salidas de una fuente de alimentación: `Dispositivo.fuentes`); inactiva, no dan nada. Referencia 6ED1052-1CC08-0BA2.
- El **módulo de ampliación LOGO!8 DM8 12/24R** (`LOGO_EXP24`, a continuación del anterior en «PLCs y controladores») es igual que el de 230 V (mismos terminales, símbolo y funcionamiento), pero arriba lleva L+ y M en vez de L1 y N. Referencia 6ED1055-1MB00-0BA2.
  I9 a I12 y abajo los dos contactos de cada salida de relé Q5 a Q8 (tres cuadrículas entre terminales). Mientras haya un módulo en
  el proyecto, los contactos de la hoja de diagrama de contactos pueden asignarse a I9..I12 y Q5..Q8, y las bobinas a Q5..Q8 (una
  bobina por salida, como siempre). El módulo solo funciona si está alimentado y existe la CPU (LOGO!, también alimentada); si no, sus
  entradas no se leen y sus salidas quedan abiertas. Se usa el primer módulo del proyecto. En simulación el lienzo muestra un cuadradito
  por entrada y por salida, relleno cuando están activas, y el indicador RUN. Sus nombres (I9..I12, Q5..Q8) se editan en las propiedades.
- **Frontal de la CPU en simulación**: con doble clic en el LOGO! se abre una ventana con su frontal (pantalla con un cuadradito por entrada y
  salida cuando está alimentado, y el teclado). Solo se pueden pulsar las cuatro teclas de cursor (mientras se mantiene el ratón); ESC y OK
  solo se dibujan. Las teclas son entradas del programa que se asignan a los contactos: `C1↑`, `C2↓`, `C3→` y `C4←` (en los listados salen como
  «(Tecla)»). Con el LOGO! sin alimentar no hacen nada. La ventana está en `devices/logo_win.py`.
- Los cables, las formas, el texto y las imágenes funcionan como en cualquier hoja, y la simulación es la de siempre.

## Hoja de diagrama de funciones

Segundo lenguaje de programación del LOGO!, junto al diagrama de contactos. Se crea como una hoja nueva («Diagrama de funciones») y se dibuja con la herramienta del icono de caja con salida a la derecha, que solo está activa en esas hojas.

- **Flujo de señal.** No hay carril de tensión: cada elemento tiene entradas a la izquierda y una salida a la derecha, y los cables llevan el valor de la salida hasta las entradas.
- **Elementos.** `FD_IN` (entradas I, salidas Q ya asignadas, teclas, `Hi` = 1 y `Lo` = 0, y la salida de temporizadores y contadores por su nombre), `FD_OUT` (salida Q o bit de memoria), `FD_AIN` y `FD_AOUT` (entradas y salidas analógicas AI y AQ), las puertas AND, NAND, OR, NOR, XOR y NOT, y una copia con salida de cada bloque del diagrama de contactos (temporizadores, contadores, relés, analógicos...). Los bloques tienen los mismos parámetros que sus equivalentes (`FD_BASE` los relaciona).
- **Entradas sin conectar.** Valen 1 en AND y NAND, y 0 en las demás puertas.
- **Simular hoja.** Las hojas de contactos y de funciones tienen la casilla «Simular hoja» (activa por defecto; solo se guarda cuando está desactivada). Si hay hojas de los dos lenguajes marcadas, al simular sale el aviso «Error: sólo se puede simular con un lenguaje de programación.»
- **Motor.** `devices/logo_funciones.py` resuelve las señales por pasadas hasta que no cambian y reutiliza las fases del ciclo de contactos (bloques con estado, analógicos, salidas). Las puertas responden en el mismo ciclo; los bloques con estado (temporizadores, contadores, relés) entregan su salida con un ciclo de retraso. La entrada de habilitación (En) se evalúa por nivel.

Las **conexiones de entrada y de salida** unen líneas con el mismo nombre. **Entre hojas** solo funcionan en los esquemas; en las hojas de los lenguajes de programación
(contactos, funciones y GRAFCET) la herramienta sigue en el panel de cables (como «Conexiones dentro de la hoja», sin el campo «Hoja») y une líneas de la misma hoja, también en el
GRAFCET (por ejemplo, para el lazo de vuelta a la etapa inicial); al simular, una conexión de una hoja de programa no se une con otra hoja.

Con la herramienta de cable (y con las de formas) **Mayús + clic** empieza un trazo recto, sin desplazar la vista; los atajos de una tecla (R, W, F, A…) funcionan también con Bloq Mayús activado.

## Hoja GRAFCET

Tercer lenguaje del programa del LOGO! (junto a contactos y funciones): **Nueva hoja > Hoja GRAFCET** (cuadrícula visible, sin cajetín). Su botón de la barra
de herramientas (una etapa con su transición) abre el panel de elementos, y el resto del dibujo (cables, textos, formas) funciona igual. «Simular hoja»
(Propiedades de la hoja, marcada por omisión) hace que se ejecute al simular; como los contactos y las funciones, solo se puede simular con un lenguaje a la vez.

- **Etapa inicial** (cuadrado doble) y **Etapa** (cuadrado): su número es una variable interna `X<n>` propia (no usa memorias del LOGO!), único en todo el
  proyecto: se numeran solos con el primer número libre y se cambian en Propiedades (si otra etapa ya lo tiene, no se cambia). Al renumerar, las condiciones
  que usaban `X<n>` se actualizan. Terminales: arriba, abajo y a la derecha (para las acciones).
- **Transición**: terminales arriba y abajo y, a su derecha, la **condición**. Se escribe en Propiedades (campo «Condición», con botones `+ O`, `* Y`, `! NO`,
  paréntesis y un desplegable «Insertar» con lo que existe). Operandos: entradas `I1…` (`I9…I12` con ampliación), memorias `M1…M64`, salidas `Q1…`
  (`Q5…Q8` con ampliación), temporizadores con su tiempo `T1#3s` (T1 a T16) y etapas `X1…`; constantes `1` y `0`. Orden: `!`, luego `*`, luego `+`; los paréntesis lo cambian. Un
  error de sintaxis (paréntesis sin cerrar, falta un operador u operando, carácter no permitido) o un operando inexistente se explica bajo el campo, y si la
  sintaxis está mal la condición se dibuja en rojo. Un clic sobre el texto de la condición también selecciona la transición.
- **Acción**: rectángulo con la salida `Q` o el bit de memoria `M` que activa (al colocarla pregunta cuál; no se ofrece M8; el GRAFCET es independiente de las bobinas de los
  diagramas de contactos y de funciones, y puede usar sus mismas salidas). Terminal a la izquierda, para unirlo a la etapa.
- **Acción temporizada**: rectángulo con una celda estrecha con la «T» y, a su lado, lo que activa. En Propiedades («Activa») se elige una **salida** Q, un
  **bit de memoria** M o uno de los **16 temporizadores** fijos `T1`…`T16` (cada temporizador, en una sola acción; las nuevas toman el primer libre). Con un
  temporizador, cuenta mientras la acción actúa (y vuelve a 0 al dejar de actuar) y su tiempo se usa en las transiciones: `T1#3s` (también `T1#500ms`
  o `T1#2,5s`) vale cuando `T1` llega a 3 s; un `T1` sin tiempo se marca como error. Con una salida o un bit, lo activa mientras actúa, como una
  acción normal. Los 16 temporizadores existen siempre: el desplegable «Insertar» de las transiciones los ofrece todos.
- **Acción de activación** y **Acción de desactivación** (Set y Reset): dibujadas como la temporizada, con una **S** o una **R** y la salida Q o el bit M que ponen a 1 o a 0. Mientras
  actúan (su etapa está activa) el valor se queda memorizado aunque la etapa se desactive, hasta que otra acción lo cambie; si coinciden, la de desactivación gana.
- **Acción de pulso**: dibujada como la temporizada, con una **P** y la salida Q o el bit M que activa. Solo actúa en el instante en que la acción pasa a actuar
  (al activarse su etapa, o al cumplirse la condición de una acción condicionada que tenga delante): da un pulso de un ciclo, o de los segundos de «Duración (s)»
  de Propiedades si se pone una. Después se apaga aunque la etapa siga activa; para otro pulso hay que volver a activarla.
- **Acción condicionada**: caja con la salida Q o el bit M que activa (se elige al colocarla y en Propiedades, «Activa», con la condición debajo) y, siempre,
  un palito hacia arriba con su condición encima (por omisión `I1`; se escribe igual que la de una transición, y si se deja vacía nunca se cumple). La letra **C** queda
  reservada para las acciones de contador. Solo actúa mientras su etapa está
  activa **y** se cumple la condición, y lo mismo las acciones que se **encadenan a su derecha** (pegadas o con cable): sin la condición ni siquiera cuenta la
  temporización de una acción temporizada que vaya detrás. Con flancos sirve para acciones por evento: `[P]X3` es «al activarse la etapa 3» y `[N]X3` «al
  desactivarse»; junto a una acción de activación o de desactivación memoriza el resultado.
- **Acción de conteo**: caja con una **C** y la operación sobre uno de los **16 contadores** fijos `C1`…`C16` (empiezan en 0). En Propiedades: «Contador», «Operación»
  (*Establecer contador a*, *Incrementar contador en* o *Decrementar contador en*) y el cuadro «Valor» (entero). En el lienzo sale `C1 := 0`, `C1 := C1 + 3` o
  `C1 := C1 - 1`. La operación se hace **una sola vez, al pasar a actuar la acción** (al entrar en su etapa o, si va tras una condicionada, cuando se cumple la
  condición); aunque la etapa siga activa no vuelve a contar. Simulando, debajo sale el valor del contador (`C1 = 3`).
- **Contadores en las condiciones**: se comparan con un número entero: `C1=5`, `C1<3`, `C1>3`, `C1>=1`, `C1<=1` (también con negativos, con `[P]`/`[N]` delante y
  combinados con `*`, `+` y `!`). Un `C1` sin comparar es un error. En Propiedades de la transición, «Insertar» ofrece los 16 contadores y hay una fila de botones
  `=`, `<`, `>`, `<=` y `>=`.
- **Etapas en paralelo** (categoría propia; las etapas y la transición van directamente en la raíz del panel, sin categoría): **Comienzo** (la transición arriba y las etapas debajo) y **Fin** (las etapas arriba y la transición debajo). Son la
  doble línea del GRAFCET, con un enlace corto hacia la transición. En el comienzo la línea de abajo y en el fin la de arriba están sobre el origen del componente, que
  cae en la cuadrícula. Al colocarlos traen de ejemplo la transición y dos etapas, ya unidas a la doble línea. Su **Ancho** se da en cuadrículas en Propiedades (de 2 a 60,
  10 por omisión). Funcionan como un cable: con la herramienta de cable, el aro azul aparece al pasar el ratón por los puntos de la cuadrícula sobre la línea donde se puede terminar un cable; la unión sin límite de etapas, y también las etapas cuyos terminales tocan la banda de una cuadrícula por arriba o por abajo. Simulando, la doble línea del **fin** sale en rojo cuando todas las etapas que llegan a ella están activas y falta que se cumpla la transición de salida. Se selecciona
  con un clic sobre las dos líneas (el área de selección es solo la de ellas). La simulación no cambia: una transición con varias etapas debajo las activa todas a la vez y una con varias
  etapas encima espera a que estén activas todas. Con una sola etapa funciona igual que siempre.
- **Flancos** en las condiciones: `[P]I1` (flanco positivo: el ciclo en que pasa de 0 a 1) y `[N]I1` (flanco negativo: de 1 a 0); el corchete va **delante** del operando. También con memorias,
  salidas, etapas y temporizadores (`[P]T1#3s`). Si el operando ya vale 1 al arrancar no hay flanco. En Propiedades de la transición, primero el
  desplegable «Insertar» y debajo los botones OR, AND, NOT (primera fila) y `(`, `)`, «Flanco ↑» y «Flanco ↓» (segunda).
- Simulando, la acción temporizada muestra debajo los segundos que lleva contando.
- Se unen con cables (finos y del color normal en esta hoja). Al copiar y pegar, las etapas y los temporizadores reciben un número nuevo y las transiciones
  conservan su condición.
- **Ejecución** (`devices/logo_grafcet.py`): la estructura sale de los cables (terminal de abajo de una etapa → arriba de una transición → arriba de la
  etapa siguiente; el terminal de la derecha de la etapa → la acción). Las etapas iniciales están activas al arrancar la CPU. En cada ciclo los temporizadores
  cuentan mientras su etapa está activa (y se ponen a 0 al salir de ella); se dispara cada transición con todas sus etapas anteriores activas y su condición
  cumplida (condición vacía = nunca; si dos compiten por una etapa gana la de arriba); y las acciones de las etapas activas ponen a 1 su salida Q o bit M mientras
  la etapa sigue activa. Las condiciones leen entradas, memorias y salidas del ciclo anterior. Simulando, las etapas y acciones activas se ven con el borde rojo y el fondo gris, y la raya de una transición sale roja cuando su condición se cumple.
  Dos acciones se **encadenan** pegándolas (el terminal derecho de una con el izquierdo de la siguiente) o uniéndolas con un cable: la de la derecha actúa cuando
  actúa la de su izquierda (también las temporizadas).
  Todavía no hay acciones por evento, divergencias en paralelo, macroetapas ni órdenes de forzado.
- Código: `grafcet.py` (analizador de condiciones: `analiza`, `evalua`, `a_texto`, `revisa`; numeración y renombrado), `symbols/sym_grafcet.py` (símbolos),
  `panel_props_grafcet.py` (propiedades), tipos `GR_*` y `GRAFCET_CATEGORIES` en `catalogo.py`. Pruebas: `tests/test_grafcet.py`.

## Referencias cruzadas

En las propiedades de cada hoja, la casilla «Habilitar referencias cruzadas» (encima de «Marco con referencias y cajetín») dibuja bajo las bobinas y temporizadores de esa hoja una tabla con sus contactos (`CONT_*` y los contactos temporizados de la misma etiqueta) y dónde están: `1.C2` es hoja 1, columna C, fila 2 del marco (si la hoja no tiene marco, solo el número de hoja). El conmutado sale como un NA y un NC.

A la izquierda de cada contacto salen los números de sus terminales (`13-14`, `21-22`, `11-12-14`; los de los temporizados, los suyos). El conmutado ocupa una sola fila, con una cuchilla poco inclinada desde la patilla izquierda hasta el contacto de arriba y el de abajo a la derecha. En los controladores (pesaje, E5CN) y los temporizadores multifunción la tabla va ajustada al borde derecho del símbolo (`XREF_DERECHA` en `symbols/symcore.py`); en el temporizador ABB CT-MFS.21S y en el RE7ML11BU, con su línea justo a la mitad del cuerpo (`XREF_CENTRO`); en las bobinas, bajo su centro. Los contactos de potencia (`CONT_P2`, `CONT_P3` y `CONT_P4`) no llevan números y salen con un símbolo propio: el NA con un arco sobre la patilla derecha. La tabla de cada bobina es un objeto propio del esquema: se selecciona con un clic (recuadro de puntos), se arrastra a otro sitio —se guarda como un desplazamiento respecto a su símbolo, así que si mueves el símbolo la tabla va con él— y se borra con Supr o con la goma. «Actualizar» las vuelve a crear y las devuelve a su sitio de siempre. Las hojas de esquema nuevas las llevan habilitadas (en las demás tipos y en los proyectos antiguos hay que marcar la casilla). Las referencias no se recalculan al mover o cambiar contactos: se guardan en la bobina (`xref`, ver `referencias.py`) y se actualizan con el botón «Actualizar» del panel de hojas (que se activa en cuanto alguna hoja las tiene habilitadas) o al marcar la casilla. Se guardan en el proyecto, aparecen también en las imágenes exportadas y se pueden deshacer con Ctrl+Z.

## Controlador de pesaje para células de carga

Bajo las líneas de neto, bruto y relés, la ventana muestra qué se está ajustando (por ejemplo `C1.SyS: Ajustes del sistema`
o `101.GA: Ajuste de ganancia`). El indicador OUT parpadea mientras su salida cuenta el retardo `3xx.tn` antes de desactivarse.
El modo hiGh usa el límite superior `h`, el modo LoW el límite inferior `L` y los de banda (iNraN y outrN) los dos; la segunda
pantalla enseña siempre el límite superior. Los seis parámetros de cada relé se ven en el menú sea cual sea el modo.

En la esquina superior derecha del frontal hay dos botones, como en el E5CN: «?» con la información del dispositivo y «R», que tras confirmar devuelve los valores de fábrica y enciende toda la pantalla durante 1 s.

Está en «PLCs y controladores», subcategoría «Controladores» (tipo `WCTRL`, módulos `devices/pesaje.py` y
`devices/pesaje_win.py`, pruebas en `tests/test_pesaje.py`). Es un controlador de pesaje de 96 x 48 mm con doble pantalla
de 5 cifras, tres relés y una entrada de conmutación; se ha hecho a partir de su manual (alimentación de 10-28 V CC o
85-265 V CA).

### Bornas y componentes asociados

- **20 y 19:** alimentación. Sin tensión la pantalla está apagada y las teclas no actúan.
- **3 y 4:** entrada de conmutación DI. Al unirlas (con un cable o un contacto) se ejecuta la acción elegida en `110.di`
  (de fábrica, `SZEro`) una vez por cada cierre.
- **8, 7, 6 y 5:** célula de carga (S+, S-, E-, E+). El peso no se lee de ella: llega por Modbus o de la ventana, pero la célula (componente `LOADCELL`, en «Sensores y detectores») tiene que estar cableada: RD (rojo) a la 5, BK (negro) a la 6, WH (blanco) a la 7 y GN (verde) a la 8. Si falta o está mal cableada, la pantalla de peso muestra 0 y la segunda pantalla `Err`, y todo el aparato trabaja con peso 0.
- **Salidas:** al colocarlo se añaden el contacto conmutado de OUT1 (17 común, 18 en reposo y 16 accionado), el de OUT2
  (14 común, 15 y 13) y el contacto NA de OUT3 (11-12), con la etiqueta del aparato. Cada contacto sigue a su relé según
  su primera borna (17, 14 u 11).
- **Lienzo:** debajo de la designación se ve el peso neto («1.234 kg») al simular y los cuadraditos OUT1, OUT2 y OUT3
  se encienden en rojo.

### Peso medido

- Con servidor Modbus: en «Configuración entradas/salidas», en las **entradas analógicas**, se escribe la etiqueta del
  controlador. El registro (entero de 16 bits con signo, funciones 04 o 03) vale el **peso en gramos** (de -32768 a 32767).
  Las entradas analógicas del E5CN siguen dándose en décimas de grado.
- Sin servidor: bajo el frontal hay un cuadro numérico estándar (`ttk.Spinbox`, ▲▼ de 1 g o valor escrito) con el peso
  manual. Si llega el valor de Modbus, el cuadro se oculta.
- **Lectura sin calibrar:** lo que muestra el aparato no coincide con los gramos aplicados. De fábrica la célula da una lectura
  con offset: 0 g se ve como 145 y 100 g como 1480 (13,35 cuentas por gramo; con el decimal de fábrica, `145.0` y `1480.0`).
  El cero (tecla, DI o `200.ZE`) resta esos 145, y la calibración con pesa (`202.WE` = 100 con la pesa de 100 g puesta, tras el
  cero) ajusta el factor de calibración (≈ 0,0749, que `206.rV` muestra) para que el peso salga correcto. Las constantes están en `CERO_CELULA` y `SENS_CELULA`
  (`devices/pesaje.py`).
- La unidad de `105.uN` (de fábrica KG) es solo el rótulo de la pantalla y del lienzo: el valor no se convierte. El valor se
  muestra con el punto decimal de `106.bi` (de fábrica uno) y redondeado al valor de índice `107.dV`.

- **Grupos 4, 5, 6 y 9:** se recorren y se editan con los nombres, valores de fábrica y opciones del manual, pero no se simula nada de ellos
  (ni el cero al encender, ni el cero automático, ni el rango de cero visible, ni `405.Zr`, ni la comunicación), salvo la salida de tensión
  del grupo 6. Los interruptores (`404.SV`, `406.PZ`, `409.AZ`, `504.AS`) muestran `CLoSE` (de fábrica) y `oPEN`.

- **Alarmas en la pantalla secundaria:** `AL.oL` mientras el peso bruto supera `109.ro` (sobrecarga) y `AL.PEL` si la tara se rechaza
  (peso negativo o alguna salida activa); este último se ve 3 s (`AVISO_S`). El peso sigue arriba.

- **Parámetros en cuentas de pantalla** (`109.ro`, `111.M2`, `202.WE`, `300`-`317` límites...): se
  escriben con el punto decimal de `106.bi`, así que con un decimal `50` se ve `5.0` (no `50.0`) y actúa como 5,0.

### Pantallas, teclas y menús

- **Pantalla principal:** peso neto (bruto menos tara). Entre -9999 y 99999. **Pantalla secundaria:** de fábrica la unidad;
  la tecla **ENT** la cambia entre unidad, peso total (bruto), límite superior de OUT1 y peso pico (`104.ds` fija la de partida).
- **Fn (verde), mantenida 2 s:** abre el punto decimal (`106.bi`): se enciende todo el display, ▲ mueve el punto a la izquierda y > a la derecha, y ENT acepta.
- **Fn (verde):** entra en los menús: abajo aparece `C1.SyS` y arriba sigue el peso (también al recorrer los parámetros `100.SP`, `101.GA`...). Con ENT se edita el parámetro: abajo su nombre parpadea y arriba sale el valor; > y ▲ lo cambian, y ENT o Fn lo aceptan y vuelven a la lista con el peso arriba. ▲ pasa al menú siguiente (`C2.CAL`...) y > al anterior (desde C1, el `C9.iNF`, que muestra la versión). Mantenida 1 s, elige el punto decimal (▲ o > cambian, ENT confirma, Fn cancela).
- **> (0V):** pasa a la opción o al parámetro anterior y, en la edición de un número, mueve el cursor.
  Desde la pantalla de medida abre la calibración (menú C2). Mantenida 2 s, calibra el cero y lo guarda (`CZEro`).
- **▲ (T):** pasa a la opción o parámetro siguiente y, en la edición, aumenta la cifra del cursor. Mantenida 2 s, abre el menú de tara: ▲ o > pasan por
  `tPEEL` (tara sin guardar), `SPEEL` (tara guardada) y `CPEEL` (quita la tara), ENT la ejecuta y Fn sale (si se rechaza sale `AL.PEL`).
- **ENT:** confirma. **Fn** vuelve atrás sin guardar. Dentro de un parámetro, abajo se ve su nombre (`104.ds`) y arriba su valor.
- **Cero y tara:** el cero se acepta siempre; la tara (`tPEEL` y `SPEEL`) no se acepta con peso bruto
  negativo ni con alguna salida activa; entonces sale `AL.PEL`. No se simula la estabilidad de la medida: se considera siempre estable. Lo «guardado» se conserva al apagar y volver a encender; lo demás, no.

### Parámetros

Están todos los del manual, en su orden y con sus códigos (`100.SP`, `101.GA`, `102.ME`...); en cada menú, ▲ pasa al
siguiente y > al anterior.

| Menú | Parámetros |
|---|---|
| C1.SyS | `100.SP` muestreo (10h, 40h, 640h, 1280h), `101.GA` ganancia (1b, 2b, 64b, 128b), `102.ME` filtro de mediana, `103.AU` filtro de promedio (1-50; se editan solo las dos cifras de la derecha: parpadea la de la derecha, ▲ la cambia y > pasa a la de la izquierda), `104.ds` segunda pantalla (bruto, pico, unidad, OUT1-3), `105.uN` unidad (G, KG, t, N, pa...; ▲ avanza y > retrocede), `106.bi` punto decimal (0-4, de fábrica 1: se enciende todo el display y ▲ mueve el punto a la izquierda y > a la derecha), `107.dV` redondeo (valor de índice) (1, 2, 5, 10, 20, 50, 100), `108.dM` (sin efecto en el simulador; su significado no figura en el manual), `109.ro` peso máximo (por encima sale AL.oL), `110.di` función de entrada digital (ninguna, tPEEL, SPEEL, CPEEL, SZEro, CZEro, rEMAX), `111.M2` umbral detección de pico (de fábrica 50: con un decimal se ve 5.0), `112.MN` intervalo de detección del pico (0,5 s), `113.br` brillo de la pantalla, `114.uP` tiempo de actualización de pantalla, `115.bp` copia de seguridad de parámetros (se edita, pero no hace nada), `117.FA` restablecer configuración de fábrica (no existe el 116) |
| C2.CAL (solo `200.ZE` y `202.WE` intervienen en el funcionamiento; el resto son parámetros editables) | `200.ZE` calibración del punto cero (ENT sobre él hace parpadear el nombre y ▲ toma el valor que haya en pantalla como cero y lo guarda; Fn sale sin hacer nada), `201.Mo` modo de calibración (Load o Data; con Load se ve `202` y no `203` a `206`, y con Data al revés; en el simulador solo se usa Load), `202.WE` valor de peso patrón, `203.rA` capacidad/rango del sensor, `204.SE` sensibilidad del sensor, `205.rE` tensión de excitación, `206.rV` factor de corrección de rango (0,010-2,000; lo escribe la calibración), `207.mE` habilitar corrección multipunto (`CLoSE` u `oPEN`), `208.mC` calibración multipunto, `209.Mr` puntos de calibración |
| C3.rEL | por relé (`300`-`305` OUT1, `306`-`311` OUT2, `312`-`317` OUT3): modo (`NoNE`, `hiGh`, `LoW`, `iNraN`, `outrN`), dato (bruto, neto o pico), histéresis (0-1; fracción del límite), retardo (0-9999 s), límite superior y límite inferior |
| C4.AdV | `400.CV` a `413.Wt`, con los nombres, valores de fábrica y opciones del manual (`CLoSE`/`oPEN` en `404.SV`, `406.PZ`, `409.AZ`; de fábrica `405.Zr` y `408.Pr` valen 50000 y `400.CV` 0). Todos se editan y ninguno hace nada en la simulación |
| C5.CoN (solo se editan) | `500.Ar` dirección (1-253), `501.br` velocidad (código 0-15, de fábrica 2), `502.Vb` paridad, `503.so` bits de parada, `504.AS` modo de transmisión activa (`CLoSE`/`oPEN`) y `505.AF` frecuencia (0-9), que solo aparece con `504.AS` = `oPEN` |
| C6.aNa | `600.At` a `608.Vh`. Solo interviene la salida de tensión (borna 10, ver arriba); los demás se editan y no hacen nada. `605.CL` y `606.Ch` solo se ven con `601.As` = `Curr`, y `607.VL` y `608.Vh` con `601.As` = `VoLt` |
| C7.LoG | `700.oP` contraseña, `701.PW` cambiar contraseña |
| C8.FAC | de fábrica, sin parámetros |
| C9.iNF | `900.VE` versión de software (3.001, solo lectura) y `901.id` identificador único del equipo (solo lectura) |

- **Calibración con pesa:** con la pesa puesta, al confirmar `202.WE` el factor `206.rV` se ajusta para que el peso bruto sea el
  escrito (el cero y la tara guardados se reescalan igual).
- **Detección del pico:** al encender o al borrar el pico se toma como referencia el peso neto de ese momento. Un pico nuevo se
  capta cuando el neto supera la referencia en más de `111.M2` (en cuentas de pantalla) y se mantiene así `112.MN` segundos
  seguidos; entonces el mayor valor de ese tramo pasa a ser el pico si supera al anterior. Los picos más breves que `MN` o que no
  superan el umbral se descartan.
- **Pico:** ENT alterna la segunda pantalla entre unidad, peso total (bruto) y pico. Mientras se ve el pico, PEAK está encendido;
  al encender la primera medida es el pico; si se borra se ve `-----`, y PEAK parpadea siempre que no haya pico guardado, se vea o no la pantalla del pico. ENT mantenida 3 s (o `110.di` = `rEMAX` por DI)
  limpia el pico y vuelve a `-----`. Los relés pueden seguirlo (dato `pEAK`; sin pico valen 0).

Los límites, `dZ`, `Zr` y `Pr` se escriben en cuentas, con el punto decimal de `106.bi`. De fábrica, las tres salidas
son iguales: modo desactivado, señal peso neto, histéresis 0, retardo 0 s, límite superior 9000 e inferior 1000.

**Relés:** `hiGh` conecta con valor >= límite superior; `LoW` con valor <= límite inferior; `iNraN` dentro del intervalo;
`outrN` fuera. Una vez conectado, la diferencia de retorno lo mantiene hasta que el valor se aleja esa fracción del límite;
la activación es instantánea y el retardo solo se aplica a la desactivación (si la condición vuelve antes de que acabe, el relé no se desactiva).

## Controlador de temperatura CH702 (TAISUO / Adajusa)

Controladores > «Controlador de temperatura CH702» (`devices/ch702.py`, ventana en `devices/ch702_win.py`). Bornas: `1`-`2` alimentación
(100-240 V CA; sin tensión la pantalla se apaga), `16`-`17`-`18` entrada del sensor (Pt100 de tres hilos: A en la 16 y B en la 17 y la 18
unidas; de dos hilos: A en la 16 y B en la 18; termopar: «+» en la 17 y «-» en la 18), `4` y `3` sin función. Al colocarlo se añaden a la
derecha el contacto NA `5`-`6` (salida OUT1) y los contactos `12`-`11`-`10` (común 12; el 11 sigue a ALM1 y el 10 a ALM2).

La temperatura (PV) llega por una entrada analógica Modbus (1000 = 100,0 °C) o, sin servidor, del valor manual de la ventana (25 °C).
Se simula el control ON/OFF con una banda fija de 5 °C centrada en el SV (calor o frío según la última cifra de `SL 6`), las alarmas 1 y 2
con su valor `AL 1`/`AL 2` y los modos de `SL 4` y `SL 5` (sin alarma, desviación superior, superior/inferior, proceso superior, desviación
inferior, banda y proceso inferior, con o sin retención), la lógica de los relés de alarma (`SL 7`), el tipo de entrada `SL 1` (si no corresponde
al sensor cableado el PV muestra `^^^^`, como el `oooo` del aparato) el protector `LCK` y la marcha/paro con `<` mantenida 1,5 s (última cifra de `SL 8` a 1; en paro la salida de control se desconecta y el SV muestra `stop`). Con sensor de Pt100 (`SL 1` = 1000) el PV, el SV, `AL 1` y `AL 2` llevan un decimal (con su punto en el display; por debajo de -99,9 se muestra entero); con termopar son enteros. El resto de parámetros (el nivel 4 entero, `SL 2`…)
se pueden recorrer y editar como en el aparato, pero no afectan a la simulación.

Al entrar en un parámetro (y en `Cod`) su edición empieza ya: la cifra de las unidades queda fija y el resto del display de abajo parpadea; `<` cambia de cifra. Teclas (como en el manual): SET corto edita el SV (`<` elige la cifra, ▼ y ▲ la cambian, SET guarda); SET 1,5 s abre el nivel 2 (AL 1, AL 2, ATU,
P, I, d, Ar, T, Pc, t, Pb, LCK; SET avanza y da la vuelta; SET 1,5 s guarda y sale). Con `LCK` = 1000, SET y `<` a la vez (desde la pantalla normal o desde la pantalla `LCK`) dan `Cod` (la misma combinación sale de `Cod` y de los niveles 3 y 4): 0000
abre el nivel 3 (SL 1 a SL b), 0001 el nivel 4 (SLH, SLL, dP, oH, AH 1, AH 2, ATP, dF). Con el
ratón, SET y `<` a la vez se hacen dejando una tecla retenida (se suelta el botón con el ratón fuera de ella y otro clic la libera; al pulsar otra tecla se suelta sola) y pulsando la otra. Las pulsaciones largas son de 1,5 s (3 s en el aparato real). Arriba a la izquierda, `R` restablece los valores de
fábrica y `?` muestra la información.

## Contador OMRON H7CC-AD

Controladores > «Contador OMRON H7CC-AD» (`devices/h7cc.py`, ventana en `devices/h7cc_win.py`; basado en el manual M094-E1-13). Contador digital de seis cifras, 48 x 48 mm,
un valor de ajuste (1 etapa) y salida de relé conmutada, a 24 V CA o 12 a 48 V CC. Bornas: `1` y `2` alimentación (sin tensión todo se apaga), `7` reset (RST), `8` CP2,
`9` CP1, `10` reset total (TR), `6` 0 V de las entradas y `11` +12 V para sensores. Al colocarlo se añade a la derecha el contacto conmutado `3` (común), `5` (en reposo) y `4`
(con la salida activada), que se coloca como los de otros aparatos con la etiqueta del contador. (En el símbolo, 2, 11, 7, 8, 9 y 10 van arriba y 1 y 6 abajo.)

- **Entradas** (simplificadas): una entrada está activa al unirla a un positivo, es decir, a la borna 11 o a la alimentación (con su negativo en la 6) mediante un contacto o un sensor de salida PNP,
  que la une al positivo. Unirla a la 6 (salida NPN) no la activa. `imod` se puede cambiar pero no afecta a la simulación. Solo cuentan los flancos de subida, y durante 0,3 s tras alimentarlo no se acepta ninguna.
- **Configuración** (UP1+UP6 o DW1+DW6, 2 s; ▲/▼ de la cifra 1 eligen): `1cnt` preset de 1 etapa, `tcnt` contador total y preset (UP1+UP3 alterna SET y TOTAL; TR pone el total a 0).
- **Modos de entrada** `cntm`: up, down, ud-a a ud-f (en down, ud-d, ud-e y ud-f la cuenta empieza en el valor de ajuste). **Modos de salida** `outm`: n, f, c, r, k-1, p, q,
  a, k-2, d y l, con su tiempo `otim` (0,01 a 99,99 s). También `dp`, `pscl`, `sl-h`, `ot-i`, `bkup`, `h7an`, `indc` y el protector de teclas (candado en el frontal, niveles KP-1 a KP-7).
- **De fábrica** el valor de ajuste y la cuenta son 0, así que la salida conecta al alimentar y se apaga con el primer reset (así lo dice el manual).
- **Teclas** (seis cifras, la 1 es la de la derecha): ▲/▼ de cada cifra; RST (UP6+DW6) 1 s hace el reset; MODE (UP1+UP3 o DW1+DW3) cambia de pantalla o de parámetro y 2 s entra y sale
  del modo de ajuste de funciones (orden: cntm, outm, otim, cnts, iflt, dp, pscl, imod, sl-h, kypt, ot-i, bkup, h7an, indc, on-a, on-c, ot-a, ot-c, ver). Con el ratón, un clic en RST (mantenido) o en MODE
  (izquierdo = UP1+UP3: parámetro anterior; derecho = DW1+DW3: siguiente) hace la combinación; las demás se hacen dejando una tecla retenida.
- No afectan a la simulación: `imod`, `cnts`, `iflt`, `on-a`, `ot-a`, y los monitores `on-c`, `ot-c` y `ver`.

## Acondicionador de señal RTD (Weidmüller WTZ4 PT100/3 0-10V)

Controladores > «Acondicionador de señal RTD» (`devices/rtd.py`, ventana en `devices/rtd_win.py`). Bornas: a la derecha `+24V` y `0V`
(alimentación de 24 V CC) y `0-10V` (salida analógica, con la `0V` de común); a la izquierda `1`, `2` y `2` (la `2` se dibuja una sola vez, entre sus dos bornas; sonda PT100 de tres hilos).
- **Salida:** 0 V a la temperatura «Temperatura correspondiente a 0V» y 10 V a la «Temperatura correspondiente a 10V» (propiedades; de
  fábrica 0 °C y 100 °C, entre -200 y 850 °C), proporcional entre las dos y saturada en 0 y 10 V. Sin alimentación no da tensión.
- **Temperatura:** la de la entrada analógica Modbus asignada a su etiqueta (1000 = 100,0 °C, como el E5CN) o, sin servidor, la fijada a mano en
  su ventana (25 °C de fábrica; doble clic al simular), que solo tiene los botones ▲ y ▼ (1 °C por pulsación, repite al mantener).
- **Sonda (conexión estricta a tres hilos):** la PT100 con un extremo en la borna 1 y el otro en las dos bornas 2, que deben ir unidas entre sí. Con las 2 sin unir, con la sonda en otras bornas o sin sonda marca 0 °C.
- Datos de biblioteca: Weidmuller, WTZ4 PT100/3 0-10V. Se guarda en el componente `rtd_t0`, `rtd_t10` y `pvm`.

## Simulación del transformador y de la fuente de alimentación

- **Transformadores TR1 y TR3:** dejan pasar el potencial terminal a terminal, del primario (arriba) al secundario
  (abajo) y al revés: en el TR1, 1↔3 y 2↔4; en el TR3, 1↔4, 2↔5 y 3↔6. Si por el 2 entra neutro, por el 4 sale neutro. De
  momento no hay relación de transformación ni tensiones numéricas. Los autotransformadores (AT1, AT3) siguen sin simular.
- **Fuentes de alimentación PSU1 y PSU3:** cuando tienen tensión en la entrada (PSU1: dos potenciales distintos en 1 y 2;
  PSU3: L1, L2 y L3 en 1, 2 y 3) dan «+» por el terminal 3 y «−» por el 4 (PSU1), o por el 4 y el 5 (PSU3), como las
  bornas X_P y X_M. Sin tensión de entrada no dan nada. Pruebas: `tests/test_transformador.py`.

## Cortocircuito

Si dos potenciales distintos quedan unidos (L con N, + con N, + con L, − con N, − con L, + con −, entre fases...),
la simulación se **detiene** y aparece una ventana de error que dice «Cortocircuito». Se comprueba en cada paso
de la simulación, al arrancar y tras cada clic sobre un elemento. Pruebas: `tests/test_transformador.py`.

## Cruces de cables sin nudo

Un cable solo forma nudo si empieza o acaba sobre otro cable (o en un borne). Los cables que quedan partidos en un
punto sin conexión real (restos de un cable anterior) se funden en uno antes de empezar el siguiente, de modo que
un cable que pase por encima ya no dibuja un nudo ahí. Pruebas: `tests/test_cables.py`.
- En la simulación del diagrama de contactos solo cuenta la primera CPU del proyecto (la CPU1): si hay otras, no ejecutan el programa y sus salidas no se activan.
- Bits especiales de la CPU: **M8** (arranque) solo se puede usar en contactos y vale 1 únicamente en el primer ciclo tras alimentar la CPU; no se asigna a bobinas. **M25**, **M28** y **M29**, activados por una bobina, retroiluminan la pantalla de la ventana frontal en blanco, ámbar y rojo respectivamente. En el listado de asignación aparecen como «(Arranque)», «(Retroiluminación blanco)», «(Retroiluminación ámbar)» y «(Retroiluminación rojo)».
- Si dos bloques (temporizadores, contadores o funciones especiales) llevan la misma etiqueta, al iniciar la simulación sale «Hay bloques con la misma etiqueta. No es posible simular» y la simulación no arranca.
- **Señales analógicas (0-10 V).** El controlador de pesaje (`WCTRL`) tiene ahora las bornas **10** (señal) y **9** (común) arriba, a la derecha de la 3 y la 4; el símbolo es más ancho y las bornas de las células (8, 7, 6, 5) están en su nuevo borde derecho. Con `601.AS` = 1 (VoLt) y un dato en `600.At` (GroSS, NEt o pEAK), la borna 10 da una tensión proporcional al dato: `603.Ai` es el valor que da 0 V (`607.VL`) y `602.Ax` el que da 10 V (`608.Vh`); fuera de ese margen se satura. En simulación las redes con señal analógica se dibujan en **morado**. Nuevo componente **Voltímetro** (`VOLT`, categoría «Instrumentos de medida»): marca la diferencia de señal analógica entre sus bornas + y -; una red sin señal analógica vale 0 V.
- **Entradas analógicas del LOGO!.** En las propiedades de la CPU (`LOGO8` y `LOGO24`), tras los nombres de entradas y salidas, hay un desplegable: 0 entradas analógicas, 2 (AI1 = I7, AI2 = I8) o 4 (además AI3 = I1, AI4 = I2). Para que lean, A0+ del controlador de pesaje debe ir a una entrada habilitada y A0- a la borna N (230 V) o M (12/24 V) de la CPU. Simulando, el valor (V) de cada AI se ve en la pantalla de su ventana frontal (doble clic). El símbolo del controlador muestra ahora el número de cada borna con su función (DC+, DI+, DI-, A0+, A0-, S+, S-, E-, E+), con DI+ (4) y DI- (3) en ese orden.
- **Analógicos del LOGO! (categoría «Analógicos» del panel del diagrama de contactos).** Las entradas AI del LOGO! valen de 0 a 1000 internos (0 a 10 V); la ventana frontal muestra ese valor. El **contacto analógico** (`LD_AI`, asignado a AI1..AI4 según las que habilite la CPU) se habilita con la señal normal de su entrada y da en su salida la señal analógica de esa entrada. El **conmutador analógico de valor umbral** (`LD_UMBRAL`, SF001...; manual 4.4.18) lee esa señal en Ax: valor = Ax·A + B; con On ≥ Off, Q = 1 si valor > On y Q = 0 si valor ≤ Off; con On < Off, Q = 1 si On ≤ valor < Off. Sus parámetros A, B, On y Off se editan en las propiedades, y su salida se usa con un contacto normal asignado a su nombre. En simulación las redes con señal analógica se dibujan en morado. El voltímetro está ahora con los controladores.
- En el diagrama de contactos las señales analógicas (salida del contacto analógico y entrada Ax del umbral) se dibujan con cable y patilla tres veces más gruesos. No se pueden unir señales analógicas y normales: el cable que las mezcla no se dibuja (aviso en la barra) y, si el proyecto ya las mezcla, no se simula. Simulando, bajo el umbral se ve la señal Ax (0 a 1000) y, si la ganancia o el offset la cambian, el «Valor» con el que compara.
- **Amplificador analógico** (`LD_AMP`, manual 4.4.22; categoría «Analógicos»): AQ = Ax·A + B, saturado a ±32767, con A (de -10 a 10) y B (de -10000 a 10000) en las propiedades. Tiene solo la entrada Ax (patilla gruesa); su nombre (SF001...) se asigna a un **contacto analógico**, que da AQ en su salida (así se encadenan amplificadores y umbrales). No se ofrece en los contactos normales. Simulando, bajo el bloque se ven Ax y AQ.
- **Instrucción aritmética** (`LD_MATE`, manual 4.4.32; categoría «Analógicos»): entrada En (señal normal) y salida AQ analógica. Cuatro operandos V1..V4 (un número o, con «Referencia», la salida de otro bloque con salida analógica: amplificador u otra instrucción; no se pueden usar directamente las AI), tres operadores (+, -, *, /) y su prioridad H, M o L (H se resuelve primero; a igual prioridad, de izquierda a derecha). AQ se redondea y se satura a -32768..32767; dividir por cero da 32767. Con En = 0, AQ vale 0 o conserva su último valor si se marca «Con En = 0 conservar el último valor». Su AQ se asigna a un contacto analógico, no a los normales. El conmutador analógico de valor umbral es una cuadrícula menos alto.
- **Comparador analógico** (`LD_COMP`, manual 4.4.20) y **vigilancia de valor analógico** (`LD_VIGILA`, 4.4.21), en «Analógicos». Comparador: entradas Ax y Ay analógicas; cada una se corrige con A y B y Q depende de la diferencia Ax - Ay y de On/Off, igual que el umbral (con On ≥ Off, Q = 1 si Δ > On y Q = 0 si Δ ≤ Off; con On < Off, Q = 1 si On ≤ Δ < Off). Vigilancia: En (normal) y Ax (analógica); un flanco de subida de En guarda Aen; con En = 1, Q = 1 si Ax sale de Aen - Δ2 .. Aen + Δ1 (Δ1 y Δ2 de 0 a 20000) y Q = 0 dentro del margen o al bajar En. Sin señal en una entrada analógica, Q = 0. Sus Q se usan con contactos normales asignados a su nombre; simulando, debajo se ven los valores (Ax, Ay y Δ; Ax y Aen).
- **Tipo de bloque en las listas de asignación**: al asignar un contacto (normal o analógico), cada etiqueta de bloque muestra entre paréntesis su tipo, p. ej. «SF001   (Comparador analógico)».
- **Umbral 1 (superior) y Umbral 2 (inferior)** en la vigilancia de valor analógico (antes Δ1 y Δ2).
- **Referencia en los umbrales**: On y Off del conmutador de umbral y del comparador, y Umbral 1 y 2 de la vigilancia, admiten un número o, con el botón «Referencia», la salida de un amplificador o de una instrucción aritmética (su valor actual en cada ciclo; sin señal vale 0).
- **Conmutador analógico de valor umbral diferencial** (`LD_DIFUM`, manual 4.4.19), en «Analógicos»: entrada Ax analógica, parámetros A, B, On y Delta (-20000 a 20000), sin referencias. Off = On + Delta: con Delta negativo (On ≥ Off) Q = 1 si el valor > On y Q = 0 si ≤ Off; con Delta positivo, Q = 1 si On ≤ valor < Off.
- **Multiplexor analógico** (`LD_MUX`, manual 4.4.28), en «Analógicos»: entradas En, S1 y S2 (normales; sin conectar valen 0) y cuatro valores V1 (S1=0; S2=0), V2 (0; 1), V3 (1; 0) y V4 (1; 1), cada uno un número (-32768 a 32767) o, con «Referencia», la salida de otro bloque analógico. Con En = 1 su salida AQ vale el valor elegido y con En = 0 vale 0. AQ es analógica: se asigna a contactos analógicos y se puede usar como referencia en V de otros bloques y en los umbrales. Los nombres de la paleta de los conmutadores de umbral pasan a «Conmutador de valor umbral» y «Conmutador de valor umbral diferencial».
- **Rampa analógica** (`LD_RAMPA`, manual 4.4.29), en «Analógicos»: entradas En, Sel y St (normales; sin conectar valen 0) y parámetros Velocidad de cambio (1 a 10000 pasos/s), Valor de salida máximo, Offset de arranque/parada (StSp), Nivel 1 y Nivel 2 (-10000 a 20000; cada uno un número o, con «Referencia», la salida de otro bloque analógico), Ganancia A (0 a 10) y Offset B. Con En = 1 el nivel actual vale B + StSp durante 100 ms y luego cambia a la velocidad indicada hasta el nivel 1 (Sel = 0) o el 2 (Sel = 1), sin pasar del máximo; el nivel se actualiza cada 100 ms. St lo baja hasta B + StSp, lo mantiene 100 ms y lo pone en B (AQ = 0); no se puede arrancar otra vez hasta que St y En vuelvan a 0. Con En = 0, AQ = 0. Salida AQ = (nivel - B) / A, de 0 a 32767, analógica (contactos analógicos y referencias). Su AQ llega a los demás bloques con un ciclo de retraso.
- **Modulador de ancho de pulso, PWM** (`LD_PWM`, manual 4.4.31), en «Analógicos»: entrada En (normal) y Ax (analógica), parámetros Ganancia A, Offset B, Rango mín., Rango máx. y Tiempo periódico T (en segundos). Con valor = Ax·A + B, Q = 1 durante la parte (valor - Mín) / (Máx - Mín) de cada periodo T (de 0 a 1) y Q = 0 el resto; el periodo empieza con En = 1 por la parte a 1. Con En = 0 o sin señal en Ax, Q = 0. Q es una salida normal (contactos asignados a su nombre); simulando se ve debajo Ax y el porcentaje con Q = 1. T no admite referencia ni base de tiempo.
- **Filtro analógico** (`LD_FILTRO`, 4.4.34), **Máx./Mín.** (`LD_MAXMIN`, 4.4.35) y **Valor medio** (`LD_MEDIO`, 4.4.36), en «Analógicos». Su salida AQ es analógica (contactos analógicos y referencias) y llega a los demás bloques con un ciclo de retraso.
  - Filtro (Ax): AQ = media de Ax en las últimas Sn muestras (una por ciclo; Sn = 8, 16, 32, 64, 128 o 256, se toma la más cercana). Sin señal en Ax no hay salida.
  - Máx./Mín. (En, S1, Ax): con En = 1 anota el menor y el mayor valor de Ax; Modo 0: AQ = mínimo, 1: máximo, 2: mínimo con S1 = 0 y máximo con S1 = 1, 3: valor actual de Ax. Con En = 0, ERst = 1 pone AQ a 0 y borra lo anotado, y ERst = 0 conserva AQ.
  - Valor medio (En, R, Ax): con En = 1 toma Sn muestras en St segundos (una cada St / Sn) y AQ es la media de las últimas Sn; con En = 0 conserva AQ y R = 1 lo pone a 0 y borra las muestras. St en segundos; con St hasta 59 s, Sn va de 1 a St·100.
  - Sin retentividad, sin modo con referencia y sin las bases de tiempo m, h y d.
- Ajustes de estos bloques: el número de muestras Sn del filtro se elige en un desplegable; el modo del Máx./Mín. admite un número (0 a 3) o, con «Referencia», la salida de otro bloque analógico, y la casilla «Cuando Activar = 0, reset Máx/Mín» es ERst. Los símbolos ya no llevan «Par».
- **Salida invertida** (`LD_QINV`), en «Contactos y bobinas»: como la bobina, pero su salida Q (o bit de memoria) está activa cuando NO le llega corriente; sin conectar no se activa. Cada salida o bit de memoria admite una sola bobina, directa o invertida.
- **Salida analógica** (`LD_AQ`), en «Analógicos»: entrada analógica (cable grueso) asignada a AQ1 o AQ2 (una por cada una). De momento solo guarda y muestra su valor al simular: no actúa sobre nada hasta que exista un módulo con salidas analógicas.
- **Módulo de ampliación LOGO!8 AM2** (`LOGO_AM2`, 6ED1055-1MA00-0BA2: «Módulo de ampliación para LOGO!8 con 2 salidas analógicas 0 a 10V, 0/4 a 20mA»), en «PLCs y controladores» → PLC. Mismo cuerpo y ancho que los otros módulos de ampliación. Terminales: L+ y M (dos parejas arriba, unidas por dentro) y abajo U1+, M1, I1, U2+, M2 e I2 (I1 e I2, las entradas de corriente, no se usan). Con un AM2 en el proyecto ya existen AQ1 y AQ2 para el bloque «Salida analógica» (sin módulo no hay nada a lo que asignarlo). U1+ da el valor que llega a AQ1 y U2+ el de AQ2, de 0 a 1000 = 0 a 10 V (se satura), 0 V sin señal; hace falta que el módulo esté alimentado y que la CPU exista y esté alimentada. Un voltímetro se conecta con el positivo a U+ y el negativo al M correspondiente (M1 o M2); las señales se ven en morado, como las del controlador de pesaje. Solo se simulan las salidas de tensión.
- El AM2 muestra, durante la simulación, el valor de AQ1 y AQ2 (en V) sobre sus bornas U1+ y U2+.
- **Módulo de ampliación LOGO!8 AM2** (`LOGO_AM2_EA`, 6ED1055-1MA00-0BA2: «Módulo de ampliación, 2 entradas analógicas de 0 a 10 V o de 0 a 20 mA, resolución de 10 bits»), en «PLCs y controladores» → PLC. Mismo cuerpo y ancho que los otros módulos; terminales L+ y M (dos parejas arriba, unidas por dentro) y abajo I1, M1, U1, I2, M2 y U2 (I1 e I2, de corriente, no se usan). Con uno en el proyecto ya existen AI5 y AI6 para el contacto analógico: AI5 es U1 respecto a M1 y AI6 es U2 respecto a M2 (0 a 10 V = 0 a 1000). Como las entradas analógicas de la CPU, para que funcionen hay que conectar M1 o M2 a una señal negativa o M común (A0- del controlador, por ejemplo) y la entrada a A0+; hace falta el módulo alimentado y la CPU alimentada.
- El módulo de salidas analógicas pasa a llamarse **LOGO!8 AM2 AQ** y su referencia, la real de Siemens, **6ED1055-1MM00-0BA2** (la 6ED1055-1MA00-0BA2 es la del AM2 de entradas analógicas).
- Durante la simulación, el AM2 muestra sobre U1 y U2 los valores de AI5 y AI6 (en V) y, en el diagrama de contactos, el contacto analógico y la salida analógica muestran debajo su valor (0 a 1000 = 0 a 10 V; «--» sin señal), como los demás bloques.

### Mantenimiento: cómo añadir una función del programa
Los datos de cada bloque viven en `catalogo.py` y de ahí se derivan las demás listas: `TYPES` (terminales y tamaño), `TIMER_PARAMS` y `COUNTER_DEFAULTS` (parámetros que se editan y su valor por omisión; de ellos sale `CLAVES_AJUSTES`, lo que se copia al pegar), `RANGOS_PARAMETROS` (márgenes de cada parámetro entero), `TERMINALES_ANALOGICOS` (cables gruesos) y `LD_FUNCIONES_ANALOGICAS` (las funciones que `ciclo()` evalúa aparte). Después solo hacen falta su lógica en `devices/logo.py`, su símbolo en `symbols/sym_logo.py` y el nombre de la paleta en `panel_palette.py`. `tests/test_calidad.py` revisa que no quede ningún nombre sin definir ni tabla incoherente.


## Estructura del ciclo del programa

`devices/logo.py::ciclo` queda en un bucle sobre las hojas que llama, por orden, a `_cierra_contactos`, `_senales_analogicas`, `_avanza_bloques_con_estado`, `_bloques_con_salida_normal`, `_salidas_y_temporizadores` y `_marca_redes`. El estado compartido está en `_Ciclo` (todo el ciclo) y `_Hoja` (redes, tensión y señales de la hoja).

## Detección de errores de la instrucción aritmética (4.4.33)

Bloque `LD_ERRMATE` (En, R y Q). Se refiere a una instrucción aritmética por su nombre (`em_ref`), vigila ZD, OF o ZD/OF (`em_err`) y tiene la casilla «Reset automático» (`em_auto`, AutoRst del manual): con ella Q sigue al error de cada ejecución y sin ella se mantiene hasta R. La instrucción aritmética deja sus indicadores `zd` y `of` en su estado; sin En se borran. Q se asigna a contactos normales como la de cualquier otro bloque.


## Dispositivo LOGO! en varios ficheros


- La pantalla de su frontal, sus páginas y el bloque «Texto de aviso» están descritos en [docs/logo_pantalla.md](docs/logo_pantalla.md) (`devices/logo_pantalla.py`, `logo_avisos.py`, `logo_lcd.py` y `logo_win.py`).
`devices/logo_base.py` (constantes, CPU y módulo), `devices/logo_bloques.py` (funciones de cada bloque y textos bajo ellos), `devices/logo_ciclo.py` (el ciclo del programa por fases) y `devices/logo.py` (las clases de los dispositivos: CPU y módulos). La ventana del frontal, `devices/logo_win.py`, se carga por nombre y va como `--hidden-import` en `crear_exe.bat`.

La imagen de fondo de la portada (PNG en base64) está en `portada_imagen.py`; `portada.py` solo tiene los textos y la ventana.
