import asyncio
import math

from ojo.app import Ojo, OjoApp
from ojo.dibujo import Geometria, PintorOjo
from ojo.simbolos import PintorSimbolos

TAMANO = (100, 30)  # columnas x filas de la terminal simulada


def _celda(px: float, py: float) -> tuple[int, int]:
    """Celda de la consola que contiene el píxel (px, py)."""
    return int(px), int(py // 2)


def test_objetivo_sigue_al_cursor_y_se_limita_al_ojo():
    g = Geometria.para(100, 58)
    # Cerca del centro: la pupila va justo bajo el cursor.
    assert g.objetivo(g.cx + 3, g.cy - 2) == (3, -2)
    # En el borde del ojo: se queda dentro del límite.
    dx, dy = g.objetivo(g.cx + g.semi_ancho, g.cy)
    assert math.isclose(dx, g.max_dx) and dy == 0
    # Fuera del ojo: vuelve al centro.
    assert g.objetivo(1, 1) == (0, 0)


def test_imagen_tiene_pupila_oscura_y_esclera_clara():
    p = PintorOjo(100, 58)
    img = p.imagen()
    assert len(img) == 58 and all(len(fila) == 100 for fila in img)
    g = p.geo
    pupila = img[int(g.cy)][int(g.cx)]
    esclera = img[int(g.cy)][int(g.cx - g.semi_ancho * 0.75)]
    assert sum(pupila) < 60
    assert min(esclera) > 150


def test_ojo_de_simbolos_usa_solo_caracteres_del_teclado():
    p = PintorSimbolos(100, 29)
    celdas = p.celdas()
    assert len(celdas) == 29 and all(len(fila) == 100 for fila in celdas)
    texto = "".join(c for fila in celdas for c, _ in fila)
    assert texto.isascii() and texto.isprintable()
    assert "<" in texto and ">" in texto  # esquinas del ojo
    assert "@" in texto  # brillo de la pupila
    g = p.geo
    fila = int(g.cy / 2)
    assert celdas[fila][int(g.cx)][0] == " "  # pupila en el centro
    # Al mirar a la derecha, la pupila se mueve con el iris.
    movido = p.celdas(g.max_dx, 0)
    assert movido[fila][int(g.cx)][0] != " "
    assert movido[fila][int(g.cx + g.max_dx)][0] == " "


def _correr(prueba):
    async def principal():
        app = OjoApp()
        async with app.run_test(size=TAMANO) as pilot:
            await prueba(pilot, app.query_one(Ojo))

    asyncio.run(principal())


def test_la_pupila_sigue_al_cursor_sobre_el_ojo():
    async def prueba(pilot, ojo):
        g = ojo.geo
        await pilot.hover(ojo, offset=_celda(g.cx + 15, g.cy))
        await pilot.pause(0.6)
        dx, dy = ojo.mirada
        assert dx > 10 and abs(dy) < 2

    _correr(prueba)


def test_vuelve_al_centro_al_salir_del_ojo():
    async def prueba(pilot, ojo):
        g = ojo.geo
        await pilot.hover(ojo, offset=_celda(g.cx - 15, g.cy - 6))
        await pilot.pause(0.6)
        assert ojo.mirada != (0.0, 0.0)
        # Cursor en una esquina de la consola, lejos del ojo.
        await pilot.hover(ojo, offset=(0, 0))
        await pilot.pause(0.6)
        assert ojo.mirada == (0.0, 0.0)

    _correr(prueba)


def test_vuelve_al_centro_al_salir_del_widget():
    async def prueba(pilot, ojo):
        g = ojo.geo
        await pilot.hover(ojo, offset=_celda(g.cx + 10, g.cy + 4))
        await pilot.pause(0.6)
        assert ojo.mirada != (0.0, 0.0)
        # Cursor sobre la línea de ayuda (otro widget): el ojo recibe "Leave".
        await pilot.hover("#ayuda")
        await pilot.pause(0.6)
        assert ojo.mirada == (0.0, 0.0)

    _correr(prueba)


def test_tecla_m_cambia_entre_simbolos_y_bloques():
    async def prueba(pilot, ojo):
        fila = ojo.size.height // 2
        assert ojo.modo == "simbolos"
        assert "<" in ojo.render_line(fila).text
        await pilot.press("m")
        assert ojo.modo == "bloques"
        assert "▀" in ojo.render_line(fila).text
        await pilot.press("m")
        assert ojo.modo == "simbolos"

    _correr(prueba)
