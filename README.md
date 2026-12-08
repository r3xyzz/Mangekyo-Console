# Mangekyo-Console

Un ojo rojo dibujado en la consola. Si pasas el cursor por encima, la pupila lo
sigue; si el cursor se va del ojo, vuelve suavemente al centro.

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
- `q` o `Esc` para salir.

Agrandar o achicar la ventana redimensiona el ojo.

## Cómo funciona

- [`ojo/dibujo.py`](ojo/dibujo.py): la geometría (párpados, iris, pupila) y los
  colores. Cada celda de la consola se pinta con `▀` usando dos colores, así que
  vale por dos píxeles verticales y el ojo sale casi el doble de nítido.
- [`ojo/app.py`](ojo/app.py): la app de [Textual](https://textual.textualize.io/).
  Recibe los movimientos del ratón, decide a dónde mirar y anima la pupila a 40 fps.

Para ajustar el comportamiento:

- `MARGEN_ZONA` en `dibujo.py`: cuánto margen alrededor del ojo cuenta como "encima".
- `SUAVIZADO` y `FPS` en `app.py`: velocidad y fluidez del movimiento.
- Los colores están al principio de `dibujo.py`.

## Pruebas

```powershell
pip install pytest
python -m pytest
```
