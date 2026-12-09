"""Aplicación de consola: muestra el ojo, hace que siga al cursor y cambia de diseño."""

from __future__ import annotations

import time

from rich.color import Color as ColorRich
from rich.segment import Segment
from rich.style import Style
from textual import events
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.strip import Strip
from textual.widget import Widget
from textual.widgets import Static

from .dibujo import FONDO, Color, Geometria, PintorOjo
from .lagrima import Lagrima, pintar_celdas, pintar_pixeles
from .patrones import NOMBRES
from .simbolos import PintorSimbolos

MEDIO_BLOQUE = "▀"
COLOR_FONDO: Color = (int(FONDO[0]), int(FONDO[1]), int(FONDO[2]))

SIMBOLOS = "simbolos"  # el ojo hecho con caracteres del teclado
BLOQUES = "bloques"  # el ojo a todo color con medios bloques

# Parpadeo al cambiar de diseño (segundos)
CERRAR = 0.18
CERRADO = 0.15
ABRIR = 0.3
PASOS_APERTURA = 16  # cuántas posiciones intermedias de los párpados se dibujan


def _suave(t: float) -> float:
    t = 0.0 if t < 0.0 else 1.0 if t > 1.0 else t
    return t * t * (3.0 - 2.0 * t)


class Ojo(Widget):
    """Widget que dibuja el ojo, mueve la pupila hacia el cursor y parpadea al cambiar de diseño."""

    DEFAULT_CSS = """
    Ojo {
        width: 1fr;
        height: 1fr;
    }
    """

    FPS = 40
    SUAVIZADO = 0.25  # fracción del camino que recorre la pupila en cada fotograma

    def __init__(self, modo: str = SIMBOLOS, patron: int = 0, **kwargs) -> None:
        super().__init__(**kwargs)
        self.modo = modo
        self.geo: Geometria | None = None
        self.mirada: tuple[float, float] = (0.0, 0.0)  # desplazamiento actual de la pupila (px)
        self.objetivo: tuple[float, float] = (0.0, 0.0)  # a dónde quiere ir
        self.patron = patron  # diseño que se ve: 0 = normal, 1..10
        self.apertura = 1.0  # 1 = abierto, 0 = cerrado
        self.fase: str | None = None  # None, "cerrando", "cerrado" o "abriendo"
        self.lagrima: Lagrima | None = None
        self.pedido = patron  # último diseño pedido
        self._inicio_fase = 0.0
        self._ahora = time.monotonic()
        # Pintores del ojo abierto (uno por estilo) y el del paso actual del parpadeo.
        self._pintores: dict[str, PintorSimbolos | PintorOjo] = {}
        self._pintor_parpadeo: tuple[tuple[str, int], PintorSimbolos | PintorOjo] | None = None
        self._fotograma: list | None = None
        self._estilos: dict[tuple[Color, Color], Style] = {}

    def on_mount(self) -> None:
        self.set_interval(1 / self.FPS, self._animar)

    def on_resize(self, event: events.Resize) -> None:
        # Ambos estilos usan la misma geometría: cada celda vale 1x2 píxeles.
        self.geo = Geometria.para(event.size.width, event.size.height * 2)
        self._pintores.clear()
        self._pintor_parpadeo = None
        self._fotograma = None
        self.refresh()

    def cambiar_modo(self) -> None:
        self.modo = BLOQUES if self.modo == SIMBOLOS else SIMBOLOS
        self._fotograma = None
        self.refresh()

    def elegir(self, patron: int) -> None:
        """Pide otro diseño: el ojo se cierra, cambia y se abre llorando sangre."""
        self.pedido = patron
        if self.fase is None and patron != self.patron:
            self._empezar_fase("cerrando")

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
        self._ahora = time.monotonic()
        cambio = self._mover_mirada()
        if self.fase is not None:
            self._avanzar_parpadeo()
            cambio = True
        if self.lagrima is not None:
            if self.lagrima.terminada(self._ahora):
                self.lagrima = None
            cambio = True
        if cambio:
            self._fotograma = None
            self.refresh()

    def _mover_mirada(self) -> bool:
        (mx, my), (ox, oy) = self.mirada, self.objetivo
        if (mx, my) == (ox, oy):
            return False
        nx = mx + (ox - mx) * self.SUAVIZADO
        ny = my + (oy - my) * self.SUAVIZADO
        if abs(ox - nx) < 0.05 and abs(oy - ny) < 0.05:
            nx, ny = ox, oy
        self.mirada = (nx, ny)
        return True

    def _empezar_fase(self, fase: str) -> None:
        self.fase = fase
        self._inicio_fase = time.monotonic()

    def _avanzar_parpadeo(self) -> None:
        t = self._ahora - self._inicio_fase
        if self.fase == "cerrando":
            self.apertura = 1.0 - _suave(t / CERRAR)
            if t >= CERRAR:
                # Con el ojo cerrado, cambiamos de diseño.
                self.apertura = 0.0
                self.patron = self.pedido
                self._empezar_fase("cerrado")
        elif self.fase == "cerrado":
            if t >= CERRADO:
                self._empezar_fase("abriendo")
        elif self.fase == "abriendo":
            self.apertura = _suave(t / ABRIR)
            if t >= ABRIR:
                self.apertura = 1.0
                self.fase = None
                self._llorar()
                if self.pedido != self.patron:  # se pidió otro mientras parpadeaba
                    self._empezar_fase("cerrando")

    def _llorar(self) -> None:
        """Hace brotar una lágrima de sangre bajo el iris."""
        if self.geo is None:
            return
        x = self.geo.cx - self.geo.semi_ancho * 0.15
        _, y_parpado = self.geo.parpados(x)
        self.lagrima = Lagrima(x=x, y=y_parpado, inicio=self._ahora)

    # --- Dibujo ----------------------------------------------------------------

    def _pintor(self) -> PintorSimbolos | PintorOjo:
        paso = round(self.apertura * PASOS_APERTURA)
        if paso == PASOS_APERTURA:
            pintor = self._pintores.get(self.modo)
            if pintor is None:
                pintor = self._pintores[self.modo] = self._crear_pintor(self.geo)
            return pintor
        # Durante el parpadeo solo guardamos el paso actual: guardar todos ocuparía
        # mucha memoria en terminales grandes.
        clave = (self.modo, paso)
        if self._pintor_parpadeo is None or self._pintor_parpadeo[0] != clave:
            geo = self.geo.con_apertura(paso / PASOS_APERTURA)
            self._pintor_parpadeo = (clave, self._crear_pintor(geo))
        return self._pintor_parpadeo[1]

    def _crear_pintor(self, geo: Geometria) -> PintorSimbolos | PintorOjo:
        ancho, alto = self.size.width, self.size.height
        if self.modo == SIMBOLOS:
            return PintorSimbolos(ancho, alto, geo)
        return PintorOjo(ancho, alto * 2, geo)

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
                self._fotograma = pintor.celdas(*self.mirada, patron=self.patron)
                if self.lagrima is not None:
                    pintar_celdas(self._fotograma, self.lagrima, self._ahora)
            else:
                self._fotograma = pintor.imagen(*self.mirada, patron=self.patron)
                if self.lagrima is not None:
                    pintar_pixeles(self._fotograma, self.lagrima, self._ahora)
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
        *(Binding(str(n % 10), f"elegir_ojo({n})", NOMBRES[n], show=False) for n in range(1, 11)),
        Binding("n", "elegir_ojo(0)", "Ojo normal"),
        Binding("m", "cambiar_modo", "Cambiar estilo"),
        Binding("q", "quit", "Salir"),
        Binding("escape", "quit", "Salir"),
    ]

    FINAL_AYUDA = "q salir"

    def __init__(self, patron: int = 0, modo: str = SIMBOLOS) -> None:
        super().__init__()
        self.patron_inicial = patron
        self.modo_inicial = modo

    def texto_ayuda(self, patron: int) -> str:
        nombre = "Ojo normal" if patron == 0 else f"Ojo {patron}: {NOMBRES[patron]}"
        return f"{nombre}  ·  1-9 y 0 cambian de ojo  ·  n normal  ·  m estilo  ·  {self.FINAL_AYUDA}"

    def compose(self) -> ComposeResult:
        yield Ojo(modo=self.modo_inicial, patron=self.patron_inicial)
        yield Static(self.texto_ayuda(self.patron_inicial), id="ayuda")

    def action_elegir_ojo(self, patron: int) -> None:
        self.query_one(Ojo).elegir(patron)
        self.query_one("#ayuda", Static).update(self.texto_ayuda(patron))

    def action_cambiar_modo(self) -> None:
        self.query_one(Ojo).cambiar_modo()

    def on_app_blur(self, event: events.AppBlur) -> None:
        # Si la terminal pierde el foco, el ojo vuelve a mirar al frente.
        self.query_one(Ojo).volver_al_centro()
