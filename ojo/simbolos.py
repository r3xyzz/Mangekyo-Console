"""El ojo dibujado con caracteres del teclado.

Cada celda de la consola elige su carácter según la parte del ojo que le toca:

- Párpados:  _ - . ' / \\ |  según lo inclinada que esté la curva.
- Blanco del ojo:  : y .  (más denso donde hay más luz).
- Iris: fibras  - \\ | /  que salen de la pupila, un anillo de  *  y el borde con  #.
- Pupila: un hueco negro, con un brillo hecho de  @  blancos.
- Esquinas:  <  y  >.
- Diseños 1..10: el rojo con  # % @  y el negro del diseño como hueco.

Los colores salen de `dibujo.py`, así que el iris sigue siendo rojo.
"""

from __future__ import annotations

import math

from .dibujo import (
    REFLEJO,
    ROJO_PATRON,
    ROJO_PATRON_OSCURO,
    Color,
    ColorF,
    Geometria,
    color_esclera,
    color_iris,
)
from .patrones import textura

COLOR_CONTORNO: Color = (225, 200, 190)

Celda = tuple[str, Color]
VACIA: Celda = (" ", (0, 0, 0))


def _realzar(c: ColorF, minimo: float = 0.0) -> Color:
    """Un carácter solo cubre parte de la celda: subimos su color para que no se apague.

    `minimo` (0..1) es el brillo mínimo que tendrá el color resultante.
    """
    brillo = max(c) / 255
    if brillo <= 0.0:
        return 0, 0, 0
    factor = max(brillo**0.5, minimo) / brillo
    r, g, b = (min(255, int(v * factor + 0.5)) for v in c)
    return r, g, b


def caracter_contorno(pendiente: float, altura: float) -> str:
    """Carácter de línea para una curva.

    `pendiente` en filas por columna (negativa = sube hacia la derecha) y
    `altura` dentro de la celda (0 = arriba, 1 = abajo).
    """
    p = abs(pendiente)
    if p < 0.25:
        return "_" if altura >= 0.5 else "-"
    if p < 0.7:
        return "." if altura >= 0.6 else "-" if altura >= 0.3 else "'"
    if p < 3.0:
        return "/" if pendiente < 0 else "\\"
    return "|"


def caracter_fibra(rx: float, ry: float) -> str:
    """Línea que apunta desde el centro del iris hacia (rx, ry)."""
    grados = math.degrees(math.atan2(ry, rx)) % 180
    if grados < 22.5 or grados >= 157.5:
        return "-"
    if grados < 67.5:
        return "\\"
    if grados < 112.5:
        return "|"
    return "/"


class PintorSimbolos:
    """Genera el ojo como una rejilla de `columnas` x `filas` caracteres con color.

    Usa la misma geometría que el dibujo a color: cada celda equivale a 1x2 píxeles.
    """

    def __init__(self, columnas: int, filas: int, geo: Geometria | None = None) -> None:
        self.columnas = max(1, columnas)
        self.filas = max(1, filas)
        self.geo = geo or Geometria.para(self.columnas, self.filas * 2)
        self.contorno = self._trazar_contorno()
        self._preparar()

    def _trazar_contorno(self) -> dict[tuple[int, int], str]:
        """Celdas (fila, columna) por las que pasan los párpados y su carácter."""
        g = self.geo
        izq, der = g.cx - g.semi_ancho, g.cx + g.semi_ancho
        marcas: dict[tuple[int, int], str] = {}
        for col in range(self.columnas):
            xa, xb = max(col, izq), min(col + 1, der)
            if xb <= xa:
                continue
            for lado in (0, 1):  # 0 = párpado superior, 1 = inferior
                ya = g.parpados(xa)[lado] / 2  # de píxeles a filas
                yb = g.parpados(xb)[lado] / 2
                pendiente = (yb - ya) / (xb - xa)
                if abs(pendiente) < 0.7:
                    ym = g.parpados((xa + xb) / 2)[lado] / 2
                    marcas[(int(ym), col)] = caracter_contorno(pendiente, ym - int(ym))
                else:
                    caracter = caracter_contorno(pendiente, 0.5)
                    for fila in range(int(min(ya, yb)), int(max(ya, yb) - 1e-9) + 1):
                        marcas[(fila, col)] = caracter
        # Esquinas del ojo, donde se juntan los dos párpados.
        fila_esquina = int(g.cy / 2)
        marcas[(fila_esquina, int(izq))] = "<"
        marcas[(fila_esquina, int(der - 1e-9))] = ">"
        return {
            k: v for k, v in marcas.items() if 0 <= k[0] < self.filas and 0 <= k[1] < self.columnas
        }

    def _preparar(self) -> None:
        """Parte fija: párpados y blanco del ojo (el iris se pinta encima en cada fotograma)."""
        g = self.geo
        self._sombra: list[list[float | None]] = []  # None = fuera del ojo o en el párpado
        self._base: list[list[Celda]] = []
        for f in range(self.filas):
            y = f * 2 + 1.0
            fila_sombra: list[float | None] = []
            fila_base: list[Celda] = []
            for col in range(self.columnas):
                x = col + 0.5
                marca = self.contorno.get((f, col))
                d_sup, d_inf = g.distancias(x, y)
                if marca is not None:
                    fila_sombra.append(None)
                    fila_base.append((marca, COLOR_CONTORNO))
                elif min(d_sup, d_inf) > 0:
                    sombra = g.sombra(d_sup, d_inf)
                    fila_sombra.append(sombra)
                    caracter = ":" if sombra > 0.8 else "."
                    fila_base.append((caracter, _realzar(color_esclera(g, x, sombra))))
                else:
                    fila_sombra.append(None)
                    fila_base.append(VACIA)
            self._sombra.append(fila_sombra)
            self._base.append(fila_base)

    def celdas(self, dx: float = 0.0, dy: float = 0.0, patron: int = 0) -> list[list[Celda]]:
        """Filas de (carácter, color) con el iris desplazado (dx, dy) píxeles.

        `patron` = 0 es el ojo normal; 1..10, los diseños de `patrones.py`.
        """
        g = self.geo
        resultado = [list(fila) for fila in self._base]
        icx, icy = g.cx + dx, g.cy + dy
        radio = g.radio_iris
        radio_reflejo = max(1.2, radio * 0.13)
        rfx, rfy = -radio * 0.38, -radio * 0.42  # posición del brillo dentro del iris
        blanco = _realzar(REFLEJO)
        diseno = textura(patron, radio) if patron else None

        c0, c1 = max(0, int(icx - radio)), min(self.columnas, int(icx + radio) + 1)
        f0, f1 = max(0, int((icy - radio) / 2)), min(self.filas, int((icy + radio) / 2) + 1)
        for f in range(f0, f1):
            y = f * 2 + 1.0
            fila_sombra = self._sombra[f]
            for col in range(c0, c1):
                sombra = fila_sombra[col]
                if sombra is None:
                    continue
                rx, ry = col + 0.5 - icx, y - icy
                r = math.hypot(rx, ry)
                if r > radio:
                    continue
                if diseno is not None:
                    resultado[f][col] = self._celda_diseno(diseno, rx, ry, r, sombra)
                elif math.hypot(rx - rfx, ry - rfy) <= radio_reflejo:
                    resultado[f][col] = ("@", blanco)
                elif r <= g.radio_pupila:
                    resultado[f][col] = VACIA  # la pupila es un hueco negro
                else:
                    t = r / radio
                    if t > 0.85:
                        caracter = "#"
                    elif abs(t - 0.52) < 0.08:
                        caracter = "*"
                    else:
                        caracter = caracter_fibra(rx, ry)
                    color, _ = color_iris(g, rx, ry)  # type: ignore[misc]
                    sombreado = (color[0] * sombra, color[1] * sombra, color[2] * sombra)
                    resultado[f][col] = (caracter, _realzar(sombreado, minimo=0.45))
        return resultado

    def _celda_diseno(self, diseno, rx: float, ry: float, r: float, sombra: float) -> Celda:
        """Celda de un iris con diseño: el negro es un hueco, el rojo se rellena."""
        tinta = diseno.cobertura(rx, ry, alto=2.0)
        if tinta > 0.5:
            return VACIA
        brillo = math.exp(-(((r / self.geo.radio_iris - 0.6) / 0.32) ** 2))
        rojo = ROJO_PATRON_OSCURO
        color = tuple(
            (o + (c - o) * brillo) * sombra * (1.0 - tinta) for o, c in zip(rojo, ROJO_PATRON)
        )
        if tinta > 0.2:
            caracter = "+"  # borde de una forma negra
        else:
            caracter = "@" if brillo > 0.7 else "%" if brillo > 0.35 else "#"
        return caracter, _realzar(color, minimo=0.45)
