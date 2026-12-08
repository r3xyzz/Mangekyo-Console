"""Lágrima de sangre: asoma bajo el párpado inferior, cae dejando un rastro y se desvanece."""

from __future__ import annotations

import math
from dataclasses import dataclass

from .dibujo import Color

SANGRE: Color = (200, 0, 14)
SANGRE_OSCURA: Color = (120, 0, 8)
RASTRO_SIMBOLOS: Color = (170, 0, 12)  # un carácter fino necesita un rojo más vivo

ASOMAR = 0.6  # segundos que tarda la gota en formarse bajo el párpado
VELOCIDAD = 6.0  # píxeles por segundo al empezar a caer
GRAVEDAD = 18.0  # aceleración, en píxeles por segundo al cuadrado
VISIBLE = 5.0  # segundos hasta que empieza a desvanecerse
DESVANECER = 1.5  # segundos que tarda en desaparecer
RADIO_GOTA = 1.3  # píxeles


def _limitar01(v: float) -> float:
    return 0.0 if v < 0.0 else 1.0 if v > 1.0 else v


def _mezclar(a: Color, b: Color, t: float) -> Color:
    return (
        int(a[0] + (b[0] - a[0]) * t + 0.5),
        int(a[1] + (b[1] - a[1]) * t + 0.5),
        int(a[2] + (b[2] - a[2]) * t + 0.5),
    )


@dataclass(frozen=True)
class Lagrima:
    x: float  # columna (en píxeles) por la que cae
    y: float  # altura (en píxeles) del párpado inferior en esa columna
    inicio: float  # instante (time.monotonic) en que empieza a asomar

    def estado(self, ahora: float) -> tuple[float, float, float] | None:
        """(cuánto ha caído en píxeles, radio de la gota, opacidad), o None si no se ve."""
        t = ahora - self.inicio
        if t < 0 or self.terminada(ahora):
            return None
        opacidad = 1.0 - _limitar01((t - VISIBLE) / DESVANECER)
        if t < ASOMAR:
            return 0.0, RADIO_GOTA * t / ASOMAR, opacidad
        tc = t - ASOMAR
        return VELOCIDAD * tc + 0.5 * GRAVEDAD * tc * tc, RADIO_GOTA, opacidad

    def terminada(self, ahora: float) -> bool:
        return ahora - self.inicio > VISIBLE + DESVANECER


def pintar_pixeles(imagen: list[list[Color]], lagrima: Lagrima, ahora: float) -> None:
    """Dibuja la lágrima sobre una imagen de píxeles (estilo a color)."""
    estado = lagrima.estado(ahora)
    if estado is None or not imagen:
        return
    caida, radio, opacidad = estado
    alto, ancho = len(imagen), len(imagen[0])
    col = int(lagrima.x)
    if not 0 <= col < ancho:
        return
    inicio = int(lagrima.y) + 1
    gota_y = min(alto - 1 - radio, inicio + caida + radio)
    # Rastro: una línea de sangre desde el párpado hasta la gota.
    for py in range(inicio, int(gota_y)):
        if 0 <= py < alto:
            imagen[py][col] = _mezclar(imagen[py][col], SANGRE_OSCURA, 0.9 * opacidad)
    # Gota: un óvalo algo alargado, con bordes suaves.
    for py in range(int(gota_y - radio * 1.4) - 1, int(gota_y + radio * 1.4) + 2):
        for px in range(col - 2, col + 3):
            if 0 <= py < alto and 0 <= px < ancho:
                d = math.hypot(px - col, (py + 0.5 - gota_y) / 1.4)
                cobertura = _limitar01(radio - d + 0.5)
                if cobertura > 0.0:
                    imagen[py][px] = _mezclar(imagen[py][px], SANGRE, cobertura * opacidad)


def pintar_celdas(celdas: list[list[tuple[str, Color]]], lagrima: Lagrima, ahora: float) -> None:
    """Dibuja la lágrima sobre una rejilla de caracteres (estilo de símbolos)."""
    estado = lagrima.estado(ahora)
    if estado is None or not celdas:
        return
    caida, radio, opacidad = estado
    filas, columnas = len(celdas), len(celdas[0])
    col = int(lagrima.x)
    if not 0 <= col < columnas:
        return
    inicio = int(lagrima.y / 2) + 1  # la fila justo debajo del párpado
    fila_gota = min(filas - 1, inicio + int(caida / 2))
    rastro = _mezclar((0, 0, 0), RASTRO_SIMBOLOS, opacidad)
    for f in range(inicio, fila_gota):
        celdas[f][col] = ("|", rastro)
    if inicio <= fila_gota:
        caracter = "." if radio < RADIO_GOTA * 0.5 else "o"
        celdas[fila_gota][col] = (caracter, _mezclar((0, 0, 0), SANGRE, opacidad))
