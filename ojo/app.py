"""Aplicación de consola: muestra el ojo y hace que siga al cursor."""

from __future__ import annotations

from rich.color import Color as ColorRich
from rich.segment import Segment
from rich.style import Style
from textual import events
from textual.app import App, ComposeResult
from textual.strip import Strip
from textual.widget import Widget
from textual.widgets import Static

from .dibujo import FONDO, Color, Geometria, PintorOjo
from .simbolos import PintorSimbolos

MEDIO_BLOQUE = "▀"
COLOR_FONDO: Color = (int(FONDO[0]), int(FONDO[1]), int(FONDO[2]))

SIMBOLOS = "simbolos"  # el ojo hecho con caracteres del teclado
BLOQUES = "bloques"  # el ojo a todo color con medios bloques


class Ojo(Widget):
    """Widget que dibuja el ojo y mueve la pupila hacia el cursor."""

    DEFAULT_CSS = """
    Ojo {
        width: 1fr;
        height: 1fr;
    }
    """

    FPS = 40
    SUAVIZADO = 0.25  # fracción del camino que recorre la pupila en cada fotograma

    def __init__(self, modo: str = SIMBOLOS, **kwargs) -> None:
        super().__init__(**kwargs)
        self.modo = modo
        self.geo: Geometria | None = None
        self._pintores: dict[str, PintorSimbolos | PintorOjo] = {}
        self._fotograma: list | None = None
        self._estilos: dict[tuple[Color, Color], Style] = {}
        self.mirada: tuple[float, float] = (0.0, 0.0)  # desplazamiento actual de la pupila (px)
        self.objetivo: tuple[float, float] = (0.0, 0.0)  # a dónde quiere ir

    def on_mount(self) -> None:
        self.set_interval(1 / self.FPS, self._animar)

    def on_resize(self, event: events.Resize) -> None:
        # Ambos estilos usan la misma geometría: cada celda vale 1x2 píxeles.
        self.geo = Geometria.para(event.size.width, event.size.height * 2)
        self._pintores.clear()
        self._fotograma = None
        self.refresh()

    def cambiar_modo(self) -> None:
        self.modo = BLOQUES if self.modo == SIMBOLOS else SIMBOLOS
        self._fotograma = None
        self.refresh()

    # --- Ratón -----------------------------------------------------------------

    def on_mouse_move(self, event: events.MouseMove) -> None:
        if self.geo is None:
            return
        # Centro de la celda bajo el cursor, en píxeles (cada celda = 1x2 píxeles).
        x, y = event.x + 0.5, event.y * 2 + 1.0
        self.objetivo = self.geo.objetivo(x, y)

    def on_leave(self, event: events.Leave) -> None:
        self.volver_al_centro()

    def volver_al_centro(self) -> None:
        self.objetivo = (0.0, 0.0)

    # --- Animación -------------------------------------------------------------

    def _animar(self) -> None:
        (mx, my), (ox, oy) = self.mirada, self.objetivo
        if (mx, my) == (ox, oy):
            return
        nx = mx + (ox - mx) * self.SUAVIZADO
        ny = my + (oy - my) * self.SUAVIZADO
        if abs(ox - nx) < 0.05 and abs(oy - ny) < 0.05:
            nx, ny = ox, oy
        self.mirada = (nx, ny)
        self._fotograma = None
        self.refresh()

    # --- Dibujo ----------------------------------------------------------------

    def _pintor(self) -> PintorSimbolos | PintorOjo:
        pintor = self._pintores.get(self.modo)
        if pintor is None:
            ancho, alto = self.size.width, self.size.height
            if self.modo == SIMBOLOS:
                pintor = PintorSimbolos(ancho, alto)
            else:
                pintor = PintorOjo(ancho, alto * 2)
            self._pintores[self.modo] = pintor
        return pintor

    def _estilo(self, color: Color, fondo: Color) -> Style:
        clave = (color, fondo)
        estilo = self._estilos.get(clave)
        if estilo is None:
            if len(self._estilos) > 50_000:
                self._estilos.clear()
            estilo = Style(color=ColorRich.from_rgb(*color), bgcolor=ColorRich.from_rgb(*fondo))
            self._estilos[clave] = estilo
        return estilo

    def render_line(self, y: int) -> Strip:
        ancho = self.size.width
        if self.geo is None:
            return Strip.blank(ancho)
        if self._fotograma is None:
            pintor = self._pintor()
            if isinstance(pintor, PintorSimbolos):
                self._fotograma = pintor.celdas(*self.mirada)
            else:
                self._fotograma = pintor.imagen(*self.mirada)
        if self.modo == SIMBOLOS:
            return self._linea_simbolos(y, ancho)
        return self._linea_bloques(y, ancho)

    def _linea_simbolos(self, y: int, ancho: int) -> Strip:
        if y >= len(self._fotograma):
            return Strip.blank(ancho)
        # Junta en un solo segmento los caracteres seguidos del mismo color.
        segmentos: list[Segment] = []
        texto, color_actual = "", None
        for caracter, color in self._fotograma[y][:ancho]:
            if color != color_actual and texto:
                segmentos.append(Segment(texto, self._estilo(color_actual, COLOR_FONDO)))
                texto = ""
            texto += caracter
            color_actual = color
        if texto:
            segmentos.append(Segment(texto, self._estilo(color_actual, COLOR_FONDO)))
        return Strip(segmentos, ancho)

    def _linea_bloques(self, y: int, ancho: int) -> Strip:
        fila_px = y * 2
        if fila_px + 1 >= len(self._fotograma):
            return Strip.blank(ancho)
        arriba, abajo = self._fotograma[fila_px], self._fotograma[fila_px + 1]
        segmentos = [
            Segment(MEDIO_BLOQUE, self._estilo(a, b)) for a, b in zip(arriba[:ancho], abajo[:ancho])
        ]
        return Strip(segmentos, ancho)


class OjoApp(App):
    """Mangekyo Console: un ojo rojo que te sigue con la mirada."""

    TITLE = "Mangekyo Console"
    CSS = """
    Screen {
        background: rgb(10, 6, 8);
    }
    #ayuda {
        dock: bottom;
        width: 1fr;
        height: 1;
        text-align: center;
        color: rgb(150, 60, 60);
        background: rgb(10, 6, 8);
    }
    """
    BINDINGS = [
        ("m", "cambiar_modo", "Cambiar estilo"),
        ("q", "quit", "Salir"),
        ("escape", "quit", "Salir"),
    ]

    def compose(self) -> ComposeResult:
        yield Ojo()
        yield Static(
            "Pasa el cursor sobre el ojo  ·  m cambia el estilo  ·  q para salir", id="ayuda"
        )

    def action_cambiar_modo(self) -> None:
        self.query_one(Ojo).cambiar_modo()

    def on_app_blur(self, event: events.AppBlur) -> None:
        # Si la terminal pierde el foco, el ojo vuelve a mirar al frente.
        self.query_one(Ojo).volver_al_centro()
