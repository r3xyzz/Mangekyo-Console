"""Diseños del iris, del 1 al 10.

Cada diseño es una función `tinta(x, y)` que dice cuánto negro hay en un punto
del iris: 0 = rojo, 1 = negro (valores intermedios = rojo oscuro). Las
coordenadas están normalizadas: el centro del iris es (0, 0), su borde está a
distancia 1, y la y crece hacia abajo (como en la pantalla).
"""

from __future__ import annotations

import math
from functools import lru_cache
from typing import Callable

TAU = math.tau
BORDE = 0.9  # a partir de aquí, anillo negro alrededor del iris

Tinta = Callable[[float, float], float]


def _rad(grados: float) -> float:
    return math.radians(grados)


def _dif_angulo(a: float, b: float) -> float:
    """Diferencia absoluta entre dos ángulos (0..pi)."""
    return abs((a - b + math.pi) % TAU - math.pi)


def _ejes(x: float, y: float, angulo: float) -> tuple[float, float]:
    """Coordenadas del punto a lo largo de una dirección y perpendicular a ella."""
    c, s = math.cos(angulo), math.sin(angulo)
    return x * c + y * s, -x * s + y * c


# --- Los diseños -------------------------------------------------------------


def espiral(x: float, y: float) -> float:
    """1. Una línea negra en espiral desde el centro hasta el borde."""
    r = math.hypot(x, y)
    if r < 0.08:
        return 1.0
    paso = 0.28  # separación entre vueltas
    th = math.atan2(y, x)
    vuelta = round((r * TAU / paso - th) / TAU)
    phi = th + TAU * vuelta
    return 1.0 if phi > 0 and abs(r - paso * phi / TAU) < 0.055 else 0.0


def tres_brazos(x: float, y: float) -> float:
    """2. Disco negro con tres brazos rectos hasta el borde y un punto rojo en el centro."""
    r = math.hypot(x, y)
    if r < 0.13:
        return 0.0
    if r < 0.55:
        return 1.0
    for grados in (-90, 30, 150):
        a, b = _ejes(x, y, _rad(grados))
        if a > 0 and abs(b) < 0.17:
            return 1.0
    return 0.0


def guadanas(x: float, y: float) -> float:
    """3. Tres hojas curvas que salen de la pupila y terminan en punta."""
    r = math.hypot(x, y)
    if r < 0.2:
        return 0.0
    if r < 0.32:
        return 1.0
    th = math.atan2(y, x)
    avance = (r - 0.32) / 0.6
    for k in range(3):
        centro = _rad(-90 + 120 * k) + 1.3 * avance
        ancho = 0.75 * max(0.0, 1.0 - avance) ** 0.9
        if _dif_angulo(th, centro) < ancho:
            return 1.0
    return 0.0


def anillo_tomoe(x: float, y: float) -> float:
    """4. Tres círculos rojos con borde negro unidos por una banda negra."""
    r = math.hypot(x, y)
    if r < 0.18:
        return 1.0
    th = math.atan2(y, x)
    for grados in (-80, 40, 160):
        ang = _rad(grados)
        d = math.hypot(x - 0.66 * math.cos(ang), y - 0.66 * math.sin(ang))
        if d < 0.14:
            return 0.0
        if d < 0.2:
            return 1.0
    for grados in (-80, 40, 160):
        recorrido = ((th - _rad(grados)) % TAU) / (TAU / 3)  # 0 junto al círculo, 1 en el siguiente
        interior = 0.56 + 0.16 * recorrido
        if interior < r < 0.8:
            return 1.0
    return 0.0


def _molinete(x: float, y: float, aspas: int, minimo: float, maximo: float, curva: float) -> bool:
    """Forma de sierra/molinete: cada aspa empieza en punta y se curva hacia dentro."""
    r = math.hypot(x, y)
    sector = TAU / aspas
    alfa = (math.atan2(y, x) % sector) / sector  # 0..1 dentro de cada aspa
    return r < minimo + (maximo - minimo) * (1.0 - alfa) ** curva


def shuriken(x: float, y: float) -> float:
    """5. Estrella de cuatro aspas en forma de gancho con un anillo rojo en el centro."""
    r = math.hypot(x, y)
    if r < 0.09:
        return 1.0
    if r < 0.26:
        return 0.0
    return 1.0 if _molinete(x, y, 4, 0.38, 0.88, 1.6) else 0.0


def molinete(x: float, y: float) -> float:
    """6. Tres aspas curvas unidas en el centro, con la pupila roja oscura."""
    r = math.hypot(x, y)
    if r < 0.14:
        return 0.35
    return 1.0 if _molinete(-x, y, 3, 0.42, 0.92, 2.2) else 0.0


def tomoe_y_puntos(x: float, y: float) -> float:
    """7. Tres tomoe con cola sobre un anillo fino, y tres puntos negros."""
    r = math.hypot(x, y)
    if r < 0.1:
        return 0.0
    if r < 0.3:
        return 1.0
    th = math.atan2(y, x)
    for grados in (-150, -30, 90):
        ang = _rad(grados)
        d = math.hypot(x - 0.42 * math.cos(ang), y - 0.42 * math.sin(ang))
        if d < 0.065:
            return 0.0
        if d < 0.15:
            return 1.0
        if 0.42 < r < 0.95:
            avance = (r - 0.42) / 0.53
            centro = ang - 1.1 * avance
            if _dif_angulo(th, centro) * r < 0.08 * (1.0 - avance):
                return 1.0
    if abs(r - 0.42) < 0.025:
        return 1.0
    for grados in (-60, 60, 180):
        ang = _rad(grados)
        if math.hypot(x - 0.74 * math.cos(ang), y - 0.74 * math.sin(ang)) < 0.09:
            return 1.0
    return 0.0


def flor(x: float, y: float) -> float:
    """8. Flor de seis pétalos: tres óvalos en punta cruzados, con contorno negro."""
    r = math.hypot(x, y)
    if r < 0.13:
        return 1.0
    dentro = False
    for grados in (90, 30, 150):
        a, b = _ejes(x, y, _rad(grados))
        if abs(a) >= 0.97:
            continue
        ancho = 0.36 * (1.0 - (a / 0.97) ** 2)
        if abs(abs(b) - ancho) < 0.035:
            return 1.0
        if abs(b) < ancho:
            dentro = True
    return 0.0 if dentro else 1.0


def trebol(x: float, y: float) -> float:
    """9. Tres pétalos redondeados separados por radios negros, con un anillo oscuro."""
    r = math.hypot(x, y)
    if r < 0.16:
        return 1.0
    th = math.atan2(y, x)
    desvio = min(_dif_angulo(th, _rad(g)) for g in (-90, 30, 150))  # 0..60 grados
    if r > 0.92 * (1.0 - 0.42 * (desvio / _rad(60)) ** 2):
        return 1.0
    for grados in (-30, 90, 210):
        a, b = _ejes(x, y, _rad(grados))
        if a > 0 and abs(b) < 0.035 + 0.05 * r:
            return 1.0
    if abs(r - 0.52) < 0.025:
        return 0.6
    return 0.0


def estrella(x: float, y: float) -> float:
    """10. Ocho triángulos negros alrededor de un disco rojo."""
    r = math.hypot(x, y)
    if r < 0.19:
        return 1.0
    for k in range(8):
        a, b = _ejes(x, y, _rad(-90 + 45 * k))
        if 0.46 < a < 0.9 and abs(b) < 0.16 * (0.9 - a) / 0.44:
            return 1.0
    return 0.0


PATRONES: dict[int, tuple[str, Tinta]] = {
    1: ("Espiral", espiral),
    2: ("Tres brazos", tres_brazos),
    3: ("Guadañas", guadanas),
    4: ("Anillo de tomoe", anillo_tomoe),
    5: ("Shuriken", shuriken),
    6: ("Molinete", molinete),
    7: ("Tomoe y puntos", tomoe_y_puntos),
    8: ("Flor", flor),
    9: ("Trébol", trebol),
    10: ("Estrella", estrella),
}

NOMBRES: dict[int, str] = {0: "Normal", **{n: nombre for n, (nombre, _) in PATRONES.items()}}


# --- Textura precalculada ----------------------------------------------------


class Textura:
    """Un diseño ya calculado para un iris de `radio` píxeles.

    Se evalúa una vez en una rejilla de medio píxel (con suavizado), y después
    cada fotograma solo consulta la tabla.
    """

    PASO = 0.5

    def __init__(self, tinta: Tinta, radio: float) -> None:
        self.radio = radio
        self.n = int(radio / self.PASO) + 2
        sub = (-0.25 * self.PASO, 0.25 * self.PASO)
        borde2 = BORDE * BORDE
        self._datos: list[list[float]] = []
        for j in range(-self.n, self.n + 1):
            fila: list[float] = []
            for i in range(-self.n, self.n + 1):
                total = 0.0
                for sx in sub:
                    for sy in sub:
                        x = (i * self.PASO + sx) / radio
                        y = (j * self.PASO + sy) / radio
                        total += 1.0 if x * x + y * y >= borde2 else tinta(x, y)
                fila.append(total / 4)
            self._datos.append(fila)

    def tinta(self, rx: float, ry: float) -> float:
        """Tinta en (rx, ry) píxeles desde el centro del iris."""
        i = round(rx / self.PASO) + self.n
        j = round(ry / self.PASO) + self.n
        if 0 <= j < len(self._datos) and 0 <= i < len(self._datos):
            return self._datos[j][i]
        return 1.0

    def cobertura(self, rx: float, ry: float, alto: float = 1.0) -> float:
        """Tinta media en una celda de 1 x `alto` píxeles centrada en (rx, ry)."""
        total, cuenta = 0.0, 0
        y = ry - alto / 2 + 0.25
        while y < ry + alto / 2:
            total += self.tinta(rx - 0.25, y) + self.tinta(rx + 0.25, y)
            cuenta += 2
            y += 0.5
        return total / cuenta


@lru_cache(maxsize=32)
def textura(patron: int, radio: float) -> Textura:
    return Textura(PATRONES[patron][1], radio)
