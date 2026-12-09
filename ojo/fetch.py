"""Modo "fetch": el ojo a un lado y los datos del sistema al otro, como neofetch.

Pensado para el inicio de la consola:

1. Se abre a pantalla completa con el ojo interactivo (sigue al cursor, 1-9/0
   cambian de diseño, m cambia el estilo) y los datos del sistema al lado.
2. Al pulsar Enter se cierra y deja impreso un resumen fijo (ojo + datos), y
   debajo aparece el prompt normal.

Con `estatico=True` se salta el paso 1 y solo imprime el resumen.
"""

from __future__ import annotations

from rich.color import Color as ColorRich
from rich.console import Console
from rich.style import Style
from rich.table import Table
from rich.text import Text
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical
from textual.widgets import Static

from .app import BLOQUES, MEDIO_BLOQUE, SIMBOLOS, Ojo, OjoApp
from .dibujo import Geometria, PintorOjo
from .simbolos import PintorSimbolos
from .sistema import recopilar

ESTILO_ETIQUETA = Style(color=ColorRich.from_rgb(225, 30, 40), bold=True)


def texto_info(titulo: str, datos: list[tuple[str, str]]) -> Text:
    """usuario@equipo, una raya, los datos y la paleta de colores de la terminal."""
    texto = Text()
    usuario, _, equipo = titulo.partition("@")
    texto.append(usuario, ESTILO_ETIQUETA)
    texto.append("@")
    texto.append(equipo, ESTILO_ETIQUETA)
    texto.append("\n" + "-" * len(titulo) + "\n")
    for etiqueta, valor in datos:
        texto.append(f"{etiqueta}: ", ESTILO_ETIQUETA)
        texto.append(f"{valor}\n")
    for fila in (range(0, 8), range(8, 16)):
        texto.append("\n")
        for color in fila:
            # Ojo: son espacios con fondo de color, así que no se puede usar rstrip().
            texto.append("   ", Style(bgcolor=ColorRich.from_ansi(color)))
    return texto


def texto_ojo(patron: int = 0, modo: str = SIMBOLOS, columnas: int = 56, filas: int = 17) -> Text:
    """El ojo como texto con color, recortado a las filas que ocupa."""
    geo = Geometria.para(columnas, filas * 2)
    primera = max(0, int((geo.cy - geo.semi_alto) / 2) - 1)
    ultima = min(filas, int((geo.cy + geo.semi_alto * 0.9) / 2) + 2)
    estilos: dict = {}

    def estilo(color, fondo=None) -> Style:
        clave = (color, fondo)
        if clave not in estilos:
            estilos[clave] = Style(
                color=ColorRich.from_rgb(*color),
                bgcolor=ColorRich.from_rgb(*fondo) if fondo else None,
            )
        return estilos[clave]

    texto = Text()
    if modo == BLOQUES:
        imagen = PintorOjo(columnas, filas * 2).imagen(patron=patron)
        for f in range(primera, ultima):
            for arriba, abajo in zip(imagen[2 * f], imagen[2 * f + 1]):
                texto.append(MEDIO_BLOQUE, estilo(arriba, abajo))
            texto.append("\n")
    else:
        celdas = PintorSimbolos(columnas, filas).celdas(patron=patron)
        for f in range(primera, ultima):
            for caracter, color in celdas[f]:
                texto.append(caracter, estilo(color) if caracter != " " else None)
            texto.append("\n")
    texto.rstrip()
    return texto


def imprimir(titulo: str, datos: list[tuple[str, str]], patron: int, modo: str,
             consola: Console | None = None) -> None:
    """Imprime el resumen fijo: el ojo a la izquierda y los datos a la derecha."""
    consola = consola or Console()
    ancho = consola.width
    columnas = 56 if ancho >= 110 else 44 if ancho >= 90 else 36
    ojo, info = texto_ojo(patron, modo, columnas, round(columnas * 0.3)), texto_info(titulo, datos)
    consola.print()
    if ancho < 80:  # no caben uno al lado del otro
        consola.print(ojo)
        consola.print(info)
    else:
        tabla = Table.grid(padding=(0, 3))
        tabla.add_column(vertical="middle")
        tabla.add_column(vertical="middle")
        tabla.add_row(ojo, info)
        consola.print(tabla)
    consola.print()


class FetchApp(OjoApp):
    """El ojo interactivo con los datos del sistema al lado. Enter para continuar."""

    FINAL_AYUDA = "Enter continuar"
    CSS = OjoApp.CSS + """
    #fila {
        height: 1fr;
    }
    #lado {
        width: auto;
        height: 1fr;
        align: left middle;
        padding: 0 4 0 2;
    }
    #info {
        width: auto;
        height: auto;
    }
    """
    BINDINGS = [
        Binding("enter", "continuar", "Continuar"),
        Binding("q", "continuar", "Continuar", show=False),
        Binding("escape", "continuar", "Continuar", show=False),
    ]

    def __init__(self, patron: int = 0, modo: str = SIMBOLOS, shell: str | None = None) -> None:
        super().__init__(patron, modo)
        self.titulo, self.datos = recopilar(shell)

    def compose(self) -> ComposeResult:
        with Horizontal(id="fila"):
            yield Ojo(modo=self.modo_inicial, patron=self.patron_inicial)
            with Vertical(id="lado"):
                yield Static(texto_info(self.titulo, self.datos), id="info")
        yield Static(self.texto_ayuda(self.patron_inicial), id="ayuda")

    def action_continuar(self) -> None:
        ojo = self.query_one(Ojo)
        self.exit((ojo.pedido, ojo.modo))


def ejecutar(patron: int = 0, modo: str = SIMBOLOS, shell: str | None = None,
             estatico: bool = False) -> None:
    if estatico:
        titulo, datos = recopilar(shell)
    else:
        app = FetchApp(patron, modo, shell)
        resultado = app.run()
        if resultado:
            patron, modo = resultado
        titulo, datos = app.titulo, app.datos
    imprimir(titulo, datos, patron, modo)
