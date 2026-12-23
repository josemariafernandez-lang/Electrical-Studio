# Pantalla y textos de aviso del LOGO!

Frontal del LOGO! (ventana que se abre con doble clic en la CPU al simular) y el bloque «Texto de aviso». Ficheros:

| Fichero | Qué tiene |
|---|---|
| `devices/logo_pantalla.py` | Modelo (sin tkinter) de la pantalla de 16 x 6 caracteres: `pantalla(...)` devuelve las seis líneas, las casillas en vídeo inverso y el recuadro de la tabla |
| `devices/logo_avisos.py` | Textos de aviso activos y su orden (`avisos_activos`), valores de los bloques para `{nombre}` (`valores_para_avisos`, `con_valores`) |
| `devices/logo_lcd.py` | `Lcd`: dibuja la pantalla en un Canvas repintando solo la fila, el recuadro o el fondo que han cambiado |
| `devices/logo_win.py` | La ventana: carcasa, teclas (con ESC enclavable), reloj y datos que se pasan al modelo |

## Páginas de la pantalla

Al alimentar la CPU se ve la fecha y la hora (empieza en Dom. 00:00, 2020-03-01 y avanza con el tiempo). Las teclas derecha e izquierda cambian de página (circular):

- 1/9 entradas I1..I12 (I9..I12 con módulo de ampliación) y 2/9 salidas Q1..Q8 (Q5..Q8 con módulo): la activa, en vídeo inverso.
- 3/9 y 4/9 entradas analógicas AI1..AI8 (las del módulo AM2 de entradas analógicas se numeran a continuación de las que habilita la CPU: sin AI en la CPU son AI1 y AI2, con dos AI3 y AI4, con cuatro AI5 y AI6); 5/9 y 6/9 salidas analógicas AQ1..AQ8 (0 a 1000 = 0 a 10 V).
- 7/9 y 8/9 bits de memoria M1..M64, en vídeo inverso los activos.
- 9/9 teclas de cursor: un clic en ESC la enclava (otro la suelta) y, en esta página, las flechas valen como entradas del programa (C1↑, C2↓, C3→, C4←) mientras se mantiene el botón. Con ESC suelta solo cambian de página.

## Texto de aviso (`LD_TEXTO` / `FD_TEXTO`)

Categoría «Otros» de los diagramas de contactos y de funciones (manual 4.4.25). Entrada En y salida Q (Q = En).

- **Parámetros:** prioridad (0 a 127, `tx_pri`) y el texto, una rejilla de 6 líneas x 16 casillas (`tx_l1`..`tx_l6`) que se rellena en el panel de propiedades, una letra por casilla.
- **Pantalla:** con En a 1 el aviso sustituye a la pantalla, sea cual sea la página. Si hay varios activos se ve el de mayor prioridad (a igual prioridad, el que lleva más tiempo activo) y las teclas arriba y abajo recorren todos los activos. Con ESC enclavada y un aviso en pantalla, las flechas valen como entradas del programa.
- **Valores en el texto:** `{nombre}` se sustituye por el valor del bloque con esa etiqueta: cuenta del contador, tiempo contado (s, siempre con un decimal y hasta el tiempo programado) del temporizador o salida AQ de los bloques analógicos; también `{AI1}`..`{AI6}` (0 a 1000). Si no existe, `--`. El resto de la línea se desplaza si cambia el número de cifras.
- **Dónde se guardan:** `ciclo` deja los avisos en `dev_state[id]['tim']['avisos']`.
- **No implementado:** acuse de recibo (Ack), desplazamiento (tick), destino BM/TDE y Web Show.

## Rendimiento

`refrescar` (cada 100 ms) no toca el canvas si nada ha cambiado: las teclas se repintan solo al cambiar las pulsadas y `Lcd` solo borra y dibuja la parte cuya firma cambia (una fila, el recuadro o la retroiluminación). El reloj cambia una vez por minuto.
