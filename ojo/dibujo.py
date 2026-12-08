"""Dibujo del ojo: geometría y colores (no depende de Textual).

Trabajamos en "píxeles": cada celda de la consola vale 1 píxel de ancho y 2 de
alto, porque se pinta con el carácter "▀" (color del texto = píxel de arriba,
color de fondo = píxel de abajo). Así los píxeles quedan casi cuadrados.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, replace

from .patrones import textura

Color = tuple[int, int, int]
ColorF = tuple[float, float, float]

# Paleta
FONDO: ColorF = (10, 6, 8)
RESPLANDOR: ColorF = (150, 0, 12)
CONTORNO: ColorF = (28, 4, 8)
ESCLERA: ColorF = (236, 226, 216)
ESCLERA_ROJIZA: ColorF = (215, 120, 120)
IRIS_CENTRO: ColorF = (255, 45, 35)
IRIS_BORDE: ColorF = (170, 0, 12)
IRIS_ANILLO: ColorF = (255, 140, 70)
LIMBO: ColorF = (40, 0, 6)
PUPILA: ColorF = (6, 0, 2)
REFLEJO: ColorF = (255, 246, 240)
ROJO_PATRON: ColorF = (215, 10, 14)
ROJO_PATRON_OSCURO: ColorF = (125, 0, 8)
NEGRO_PATRON: ColorF = (10, 0, 3)

GROSOR_CONTORNO = 0.7  # mitad del grosor de la línea de los párpados, en píxeles
MARGEN_ZONA = (3.0, 2.0)  # margen extra (x, y) alrededor del ojo donde aún se sigue al cursor


def _limitar01(v: float) -> float:
    return 0.0 if v < 0.0 else 1.0 if v > 1.0 else v


def _suave(a: float, b: float, v: float) -> float:
    t = _limitar01((v - a) / (b - a))
    return t * t * (3.0 - 2.0 * t)


def _mezclar(a: ColorF, b: ColorF, t: float) -> ColorF:
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)


def _escalar(c: ColorF, f: float) -> ColorF:
    return (c[0] * f, c[1] * f, c[2] * f)


def _entero(c: ColorF) -> Color:
    return (
        min(255, max(0, int(c[0] + 0.5))),
        min(255, max(0, int(c[1] + 0.5))),
        min(255, max(0, int(c[2] + 0.5))),
    )


def _componer(fondo: ColorF, interior: ColorF, cobertura: float, contorno: float) -> ColorF:
    """Interior del ojo sobre el fondo y, encima, la línea de los párpados."""
    return _mezclar(_mezclar(fondo, interior, cobertura), CONTORNO, contorno)


@dataclass(frozen=True)
class Geometria:
    """Medidas del ojo en píxeles, calculadas a partir del tamaño del lienzo."""

    cx: float
    cy: float
    semi_ancho: float
    semi_alto: float
    radio_iris: float
    radio_pupila: float
    max_dx: float  # cuánto puede desplazarse el iris desde el centro
    max_dy: float
    apertura: float = 1.0  # 1 = ojo abierto, 0 = cerrado

    @classmethod
    def para(cls, ancho: int, alto: int) -> Geometria:
        # El ojo queda algo por encima del centro para dejar sitio a la lágrima.
        semi_ancho = max(4.0, min(ancho * 0.40, alto * 0.66))
        semi_alto = semi_ancho * 0.5
        radio_iris = semi_alto * 0.82
        return cls(
            cx=ancho / 2,
            cy=alto * 0.42,
            semi_ancho=semi_ancho,
            semi_alto=semi_alto,
            radio_iris=radio_iris,
            radio_pupila=radio_iris * 0.36,
            max_dx=max(0.5, semi_ancho - radio_iris * 1.1),
            max_dy=max(0.5, semi_alto * 0.45),
        )

    def con_apertura(self, apertura: float) -> Geometria:
        """La misma geometría con los párpados más o menos cerrados."""
        return replace(self, apertura=apertura)

    def parpados(self, x: float) -> tuple[float, float]:
        """Altura (y) del párpado superior e inferior en la columna x."""
        u = (x - self.cx) / self.semi_ancho
        k = max(0.0, 1.0 - u * u)
        sup = self.cy - self.semi_alto * k**0.8
        inf = self.cy + self.semi_alto * 0.9 * k**1.1
        if self.apertura < 1.0:
            # Al cerrarse, los dos párpados van hacia una curva algo por debajo del
            # centro (el de arriba recorre más camino, como en un parpadeo real).
            cerrado = self.cy + self.semi_alto * 0.3 * k
            a = max(0.0, self.apertura)
            sup = cerrado + (sup - cerrado) * a
            inf = cerrado + (inf - cerrado) * a
        return sup, inf

    def distancias(self, x: float, y: float) -> tuple[float, float]:
        """Distancia aproximada a cada párpado (superior, inferior).

        Positiva = dentro del ojo, negativa = fuera.
        """
        u = (x - self.cx) / self.semi_ancho
        if abs(u) >= 1.0:
            esquina_x = self.cx + math.copysign(self.semi_ancho, u)
            d = -math.hypot(x - esquina_x, y - self.cy)
            return d, d
        sup, inf = self.parpados(x)
        sup_izq, inf_izq = self.parpados(x - 0.5)
        sup_der, inf_der = self.parpados(x + 0.5)
        d_sup = (y - sup) / math.sqrt(1.0 + (sup_der - sup_izq) ** 2)
        d_inf = (inf - y) / math.sqrt(1.0 + (inf_der - inf_izq) ** 2)
        return d_sup, d_inf

    def sombra(self, d_sup: float, d_inf: float) -> float:
        """Factor de luz (0..1) dentro del ojo: más oscuro junto a los párpados."""
        profundidad = _limitar01(min(d_sup, d_inf) / (self.semi_alto * 0.7))
        sombra = 0.5 + 0.5 * math.sqrt(profundidad)
        return sombra * (1.0 - 0.4 * math.exp(-max(0.0, d_sup) / (self.semi_alto * 0.15)))

    def en_zona(self, x: float, y: float) -> bool:
        """¿Está el punto encima del ojo (o muy cerca)?"""
        mx, my = MARGEN_ZONA
        return abs(x - self.cx) <= self.semi_ancho + mx and abs(y - self.cy) <= self.semi_alto + my

    def objetivo(self, x: float, y: float) -> tuple[float, float]:
        """A dónde debe mirar el iris si el cursor está en (x, y).

        Dentro de la zona, la pupila va bajo el cursor (limitada al borde del ojo).
        Fuera de la zona, vuelve al centro.
        """
        if not self.en_zona(x, y):
            return 0.0, 0.0
        dx, dy = x - self.cx, y - self.cy
        k = math.hypot(dx / self.max_dx, dy / self.max_dy)
        if k > 1.0:
            dx, dy = dx / k, dy / k
        return dx, dy


def color_esclera(g: Geometria, x: float, sombra: float) -> ColorF:
    """Blanco del ojo, algo rojizo hacia las esquinas."""
    u = (x - g.cx) / g.semi_ancho
    return _escalar(_mezclar(ESCLERA, ESCLERA_ROJIZA, 0.6 * u**4), sombra)


def color_iris(g: Geometria, rx: float, ry: float) -> tuple[ColorF, float] | None:
    """Color del iris en (rx, ry) relativo a su centro, y cuánto lo cubre."""
    r = math.hypot(rx, ry)
    cobertura = _limitar01(g.radio_iris - r + 0.5)
    if cobertura <= 0.0:
        return None
    t = r / g.radio_iris
    c = _mezclar(IRIS_CENTRO, IRIS_BORDE, _suave(0.3, 0.95, t))
    # Fibras radiales
    a = math.atan2(ry, rx)
    c = _escalar(c, 0.8 + 0.1 * (1.0 + math.sin(a * 23.0 + 2.0 * math.sin(a * 6.0))))
    # Anillo interior más brillante y borde (limbo) oscuro
    c = _mezclar(c, IRIS_ANILLO, 0.35 * math.exp(-(((t - 0.52) / 0.07) ** 2)))
    c = _mezclar(c, LIMBO, _suave(0.8, 1.0, t))
    # Pupila
    c = _mezclar(c, PUPILA, _limitar01(g.radio_pupila - r + 0.5))
    return c, cobertura


def color_patron(g: Geometria, rx: float, ry: float, patron: int) -> tuple[ColorF, float] | None:
    """Color de un iris con diseño (1..10) en (rx, ry), y cuánto lo cubre."""
    r = math.hypot(rx, ry)
    cobertura = _limitar01(g.radio_iris - r + 0.5)
    if cobertura <= 0.0:
        return None
    t = r / g.radio_iris
    rojo = _mezclar(ROJO_PATRON_OSCURO, ROJO_PATRON, math.exp(-(((t - 0.6) / 0.32) ** 2)))
    tinta = textura(patron, g.radio_iris).cobertura(rx, ry)
    return _mezclar(rojo, NEGRO_PATRON, tinta), cobertura


class PintorOjo:
    """Genera la imagen del ojo para un lienzo de `ancho` x `alto` píxeles.

    La parte fija (fondo, párpados, esclera) se calcula una vez; en cada
    fotograma solo se repintan los píxeles que cubre el iris.
    """

    def __init__(self, ancho: int, alto: int, geo: Geometria | None = None) -> None:
        self.ancho = max(1, ancho)
        self.alto = max(1, alto)
        self.geo = geo or Geometria.para(self.ancho, self.alto)
        self._preparar()

    def _preparar(self) -> None:
        g = self.geo
        self._fondo: list[list[ColorF]] = []
        self._cobertura: list[list[float]] = []
        self._contorno: list[list[float]] = []
        self._sombra: list[list[float]] = []
        self._esclera: list[list[ColorF]] = []
        self._base: list[list[Color]] = []

        for py in range(self.alto):
            y = py + 0.5
            filas = ([], [], [], [], [], [])
            fondo_f, cob_f, cont_f, sombra_f, escl_f, base_f = filas
            for px in range(self.ancho):
                x = px + 0.5
                d_sup, d_inf = g.distancias(x, y)
                d = min(d_sup, d_inf)
                cobertura = _limitar01(d + 0.5)
                contorno = _limitar01(GROSOR_CONTORNO + 0.5 - abs(d))

                # Fondo oscuro con un resplandor rojo alrededor del ojo.
                resplandor = 0.5 * math.exp(-max(0.0, -d) / (g.semi_alto * 0.45))
                fondo = _mezclar(FONDO, RESPLANDOR, resplandor)

                sombra = 0.0
                esclera: ColorF = (0.0, 0.0, 0.0)
                if cobertura > 0.0:
                    sombra = g.sombra(d_sup, d_inf)
                    esclera = color_esclera(g, x, sombra)

                fondo_f.append(fondo)
                cob_f.append(cobertura)
                cont_f.append(contorno)
                sombra_f.append(sombra)
                escl_f.append(esclera)
                base_f.append(_entero(_componer(fondo, esclera, cobertura, contorno)))

            self._fondo.append(fondo_f)
            self._cobertura.append(cob_f)
            self._contorno.append(cont_f)
            self._sombra.append(sombra_f)
            self._esclera.append(escl_f)
            self._base.append(base_f)

    def imagen(self, dx: float = 0.0, dy: float = 0.0, patron: int = 0) -> list[list[Color]]:
        """Imagen completa (filas de colores RGB) con el iris desplazado (dx, dy).

        `patron` = 0 es el ojo normal; 1..10, los diseños de `patrones.py`.
        """
        g = self.geo
        filas = [list(fila) for fila in self._base]
        icx, icy = g.cx + dx, g.cy + dy
        radio = g.radio_iris
        radio_reflejo = max(1.2, radio * 0.13)
        rfx, rfy = -radio * 0.38, -radio * 0.42  # posición del brillo dentro del iris

        x0 = max(0, int(icx - radio - 1))
        x1 = min(self.ancho, int(icx + radio + 2))
        y0 = max(0, int(icy - radio - 1))
        y1 = min(self.alto, int(icy + radio + 2))

        for py in range(y0, y1):
            cobertura_f = self._cobertura[py]
            for px in range(x0, x1):
                cobertura = cobertura_f[px]
                if cobertura <= 0.0:
                    continue
                rx, ry = px + 0.5 - icx, py + 0.5 - icy
                iris = color_iris(g, rx, ry) if patron == 0 else color_patron(g, rx, ry, patron)
                if iris is None:
                    continue
                color, cob_iris = iris
                interior = _mezclar(
                    self._esclera[py][px], _escalar(color, self._sombra[py][px]), cob_iris
                )
                brillo = _limitar01(radio_reflejo - math.hypot(rx - rfx, ry - rfy) + 0.5)
                if brillo > 0.0 and patron == 0:  # los diseños van sin brillo
                    interior = _mezclar(interior, REFLEJO, 0.9 * brillo * cob_iris)
                filas[py][px] = _entero(
                    _componer(self._fondo[py][px], interior, cobertura, self._contorno[py][px])
                )
        return filas
