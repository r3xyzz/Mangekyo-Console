# Mangekyo-Console

Un ojo rojo dibujado en la consola con símbolos del teclado. Si pasas el cursor
por encima, la pupila lo sigue; si el cursor se va del ojo, vuelve suavemente al
centro.

```
               ____--------------____
           __--........######........--__
       ..-'........###\||||||/###........'-..
     .-.......:::##\\\\\****/////##:::.......-.
   -'.....::::::##\\\@@*||||***///##::::::.....'-
/.'....:::::::::#---**\      /**---#:::::::::....'.\
<......:::::::::#---*-        -*---#:::::::::......>
  '......:::::::#---**/      \**---#:::::::......'
    '-......::::##///***||||***\\\##::::......-'
       '-.......:##/////****\\\\\##:.......-'
           '-__....###/||||||\###....__-'
               --____..######..____--
                     ----------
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
- `m` cambia entre el ojo de símbolos y el ojo a todo color (medios bloques `▀`).
- `q` o `Esc` para salir.

Agrandar o achicar la ventana redimensiona el ojo.

## Cómo funciona

- [`ojo/simbolos.py`](ojo/simbolos.py): el ojo con caracteres. Los párpados se
  trazan con `_ - . ' / \ |` según la inclinación de la curva, el blanco con `.`
  y `:`, el iris con fibras `- \ | /` que salen de la pupila, un anillo de `*` y
  el borde con `#`.
- [`ojo/dibujo.py`](ojo/dibujo.py): la geometría (párpados, iris, pupila) y los
  colores, compartidos por los dos estilos. El estilo a color pinta cada celda con
  `▀` y dos colores, así que vale por dos píxeles verticales.
- [`ojo/app.py`](ojo/app.py): la app de [Textual](https://textual.textualize.io/).
  Recibe los movimientos del ratón, decide a dónde mirar y anima la pupila a 40 fps.

Para ajustar el comportamiento:

- `MARGEN_ZONA` en `dibujo.py`: cuánto margen alrededor del ojo cuenta como "encima".
- `SUAVIZADO` y `FPS` en `app.py`: velocidad y fluidez del movimiento.
- Los colores están al principio de `dibujo.py` (y el del contorno en `simbolos.py`).
- El estilo con el que arranca: `Ojo(modo=...)` en `app.py` (`"simbolos"` o `"bloques"`).

## Pruebas

```powershell
pip install pytest
python -m pytest
```
