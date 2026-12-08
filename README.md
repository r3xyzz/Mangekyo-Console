# Mangekyo-Console

Un ojo rojo dibujado en la consola con símbolos del teclado. Si pasas el cursor
por encima, la pupila lo sigue; si el cursor se va del ojo, vuelve suavemente al
centro. Tiene 10 diseños de iris: al cambiar de uno a otro el ojo se cierra, se
abre con el nuevo diseño y le cae una lágrima de sangre.

```
                   ____----------------____
              __---..........    ..........---__
          ..--..........  ++++++      ..........--..
        .-..........:: +++  ++@@@++     ::..........-.
     .-'.......:::::  ++ +@@+     +@@+    :::::.......'-.
   .'.......:::::::  %  @@  +%%%%%+  +@    :::::::.......'.
 /'......:::::::::: ++ +@  %%     +%+ +@   ::::::::::......'\
<.......:::::::::::+%+ +@ +%+   #+ +@ +@+  :::::::::::.......>
  -.......::::::::: %+ +@+ +#++##  +@ +@+  :::::::::.......-
    '-......::::::: +%+ +@+   +   +@  +@   :::::::......-'
       '-.......:::: +%+  +@@@@@@@+  @@   ::::.......-'
          '-........:  +%@+       +@@+   :........-'
             '-__......   ++%@@@@++    ......__-'
                 ---___....        ....___---
                       ----------------
```

## Requisitos

- Python 3.10 o superior
- Una terminal con soporte de ratón y color real: **Windows Terminal** (la de
  Windows 11), la terminal de VS Code, o cualquier terminal moderna de Linux/macOS.
  La consola clásica de `cmd.exe` (conhost) no envía los movimientos del ratón.

## Instalación

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Uso

```powershell
python main.py
```

- Mueve el cursor sobre el ojo: la pupila se coloca bajo el cursor (sin salirse del ojo).
- Saca el cursor del ojo: vuelve al centro.
- `1` a `9` y `0` (el 10): cambian el diseño del ojo. `n` vuelve al ojo normal.
- `m` cambia entre el ojo de símbolos y el ojo a todo color (medios bloques `▀`).
- `q` o `Esc` para salir.

Agrandar o achicar la ventana redimensiona el ojo.

### Los diseños

| Tecla | Diseño |
|---|---|
| `1` | Espiral |
| `2` | Tres brazos |
| `3` | Guadañas |
| `4` | Anillo de tomoe |
| `5` | Shuriken |
| `6` | Molinete |
| `7` | Tomoe y puntos |
| `8` | Flor |
| `9` | Trébol |
| `0` | Estrella |
| `n` | Ojo normal |

## Cómo funciona

- [`ojo/simbolos.py`](ojo/simbolos.py): el ojo con caracteres. Los párpados se
  trazan con `_ - . ' / \ |` según la inclinación de la curva, el blanco con `.`
  y `:`, el iris con fibras `- \ | /` que salen de la pupila, un anillo de `*` y
  el borde con `#`.
  En los diseños, el rojo se rellena con `# % @` y el negro queda como hueco.
- [`ojo/patrones.py`](ojo/patrones.py): los 10 diseños del iris. Cada uno es una
  función que dice si un punto del iris es negro o rojo; se calcula una vez por
  tamaño y se guarda como una tabla.
- [`ojo/dibujo.py`](ojo/dibujo.py): la geometría (párpados, iris, pupila) y los
  colores, compartidos por los dos estilos. El estilo a color pinta cada celda con
  `▀` y dos colores, así que vale por dos píxeles verticales. Los párpados tienen
  una `apertura` de 0 (cerrado) a 1 (abierto).
- [`ojo/lagrima.py`](ojo/lagrima.py): la lágrima de sangre: asoma bajo el párpado,
  cae acelerando con un rastro y se desvanece a los pocos segundos.
- [`ojo/app.py`](ojo/app.py): la app de [Textual](https://textual.textualize.io/).
  Recibe el ratón y las teclas, anima la pupila a 40 fps y hace el parpadeo al
  cambiar de diseño (se cierra, cambia con el ojo cerrado y se abre).

Para ajustar el comportamiento:

- `MARGEN_ZONA` en `dibujo.py`: cuánto margen alrededor del ojo cuenta como "encima".
- `SUAVIZADO` y `FPS` en `app.py`: velocidad y fluidez del movimiento.
- `CERRAR`, `CERRADO` y `ABRIR` en `app.py`: duración del parpadeo.
- Velocidad, gravedad y duración de la lágrima: al principio de `lagrima.py`.
- Los colores están al principio de `dibujo.py` (y el del contorno en `simbolos.py`).
- El estilo con el que arranca: `Ojo(modo=...)` en `app.py` (`"simbolos"` o `"bloques"`).

## Pruebas

```powershell
pip install pytest
python -m pytest
```
