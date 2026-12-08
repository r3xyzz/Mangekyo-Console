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

from .dibujo import Color, PintorOjo

MEDIO_BLOQUE = "▀"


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

    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        self._pintor: PintorOjo | None = None
        self._imagen: list[list[Color]] | None = None
        self._estilos: dict[tuple[Color, Color], Style] = {}
        self.mirada: tuple[float, float] = (0.0, 0.0)  # desplazamiento actual de la pupila (px)
        self.objetivo: tuple[float, float] = (0.0, 0.0)  # a dónde quiere ir

    def on_mount(self) -> None:
        self.set_interval(1 / self.FPS, self._animar)

    def on_resize(self, event: events.Resize) -> None:
        self._pintor = PintorOjo(event.size.width, event.size.height * 2)
        self._imagen = None
        self.refresh()

    # --- Ratón -----------------------------------------------------------------

    def on_mouse_move(self, event: events.MouseMove) -> None:
        if self._pintor is None:
            return
        # Centro de la celda bajo el cursor, en píxeles (cada celda = 1x2 píxeles).
        x, y = event.x + 0.5, event.y * 2 + 1.0
        self.objetivo = self._pintor.geo.objetivo(x, y)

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
        self._imagen = None
        self.refresh()

    # --- Dibujo ----------------------------------------------------------------

    def _estilo(self, arriba: Color, abajo: Color) -> Style:
        clave = (arriba, abajo)
        estilo = self._estilos.get(clave)
        if estilo is None:
            if len(self._estilos) > 50_000:
                self._estilos.clear()
            estilo = Style(color=ColorRich.from_rgb(*arriba), bgcolor=ColorRich.from_rgb(*abajo))
            self._estilos[clave] = estilo
        return estilo

    def render_line(self, y: int) -> Strip:
        ancho = self.size.width
        if self._pintor is None:
            return Strip.blank(ancho)
        if self._imagen is None:
            self._imagen = self._pintor.imagen(*self.mirada)
        fila_px = y * 2
        if fila_px + 1 >= len(self._imagen):
            return Strip.blank(ancho)
        arriba, abajo = self._imagen[fila_px], self._imagen[fila_px + 1]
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
        ("q", "quit", "Salir"),
        ("escape", "quit", "Salir"),
    ]

    def compose(self) -> ComposeResult:
        yield Ojo()
        yield Static("Pasa el cursor sobre el ojo  ·  q para salir", id="ayuda")

    def on_app_blur(self, event: events.AppBlur) -> None:
        # Si la terminal pierde el foco, el ojo vuelve a mirar al frente.
        self.query_one(Ojo).volver_al_centro()
