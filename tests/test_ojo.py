import asyncio
import math

import pytest

from ojo.app import Ojo, OjoApp
from ojo.dibujo import Geometria, PintorOjo
from ojo.lagrima import ASOMAR, DESVANECER, VISIBLE, Lagrima, pintar_celdas
from ojo.patrones import BORDE, PATRONES, textura
from ojo.simbolos import PintorSimbolos

TAMANO = (100, 30)  # columnas x filas de la terminal simulada


def _celda(px: float, py: float) -> tuple[int, int]:
    """Celda de la consola que contiene el píxel (px, py)."""
    return int(px), int(py // 2)


# --- Dibujo ------------------------------------------------------------------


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


@pytest.mark.parametrize("patron", sorted(PATRONES))
def test_cada_diseno_tiene_rojo_negro_y_borde(patron):
    tex = textura(patron, 16.0)
    muestras = [tex.tinta(16 * r * math.cos(a), 16 * r * math.sin(a))
                for r in (0.1, 0.3, 0.5, 0.7, 0.85) for a in range(0, 360, 15)]
    assert min(muestras) < 0.5 < max(muestras)  # hay rojo y hay negro
    assert tex.tinta(16 * (BORDE + 0.05), 0) == 1.0  # anillo negro exterior
    # Se dibuja en los dos estilos.
    celdas = PintorSimbolos(100, 29).celdas(patron=patron)
    assert "".join(c for fila in celdas for c, _ in fila).isascii()
    assert len(PintorOjo(100, 58).imagen(patron=patron)) == 58


def test_ojo_cerrado_no_deja_ver_el_iris():
    g = Geometria.para(100, 58).con_apertura(0.0)
    sup, inf = g.parpados(g.cx)
    assert sup == inf
    celdas = PintorSimbolos(100, 29, g).celdas(patron=3)
    # Solo quedan las líneas del párpado: nada rojo.
    assert all(color[1] > 100 for fila in celdas for c, color in fila if c != " ")


def test_lagrima_asoma_cae_y_se_desvanece():
    lagrima = Lagrima(x=40.0, y=30.0, inicio=0.0)
    caida, radio, opacidad = lagrima.estado(ASOMAR / 2)
    assert caida == 0 and 0 < radio and opacidad == 1
    caida_1, _, _ = lagrima.estado(ASOMAR + 0.5)
    caida_2, _, _ = lagrima.estado(ASOMAR + 1.0)
    assert 0 < caida_1 < caida_2
    assert lagrima.estado(VISIBLE + DESVANECER / 2)[2] < 1
    assert lagrima.estado(VISIBLE + DESVANECER + 0.1) is None
    # En la rejilla de símbolos deja un rastro | y una gota o.
    celdas = [[(" ", (0, 0, 0))] * 80 for _ in range(29)]
    pintar_celdas(celdas, lagrima, ASOMAR + 1.0)
    columna = "".join(fila[40][0] for fila in celdas)
    assert "|" in columna and "o" in columna


# --- Aplicación --------------------------------------------------------------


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
        fila = int(ojo.geo.cy / 2)
        assert ojo.modo == "simbolos"
        assert "<" in ojo.render_line(fila).text
        await pilot.press("m")
        assert ojo.modo == "bloques"
        assert "▀" in ojo.render_line(fila).text
        await pilot.press("m")
        assert ojo.modo == "simbolos"

    _correr(prueba)


def test_cambiar_de_ojo_cierra_abre_y_llora_sangre():
    async def prueba(pilot, ojo):
        await pilot.press("3")
        assert ojo.fase == "cerrando" and ojo.patron == 0
        await pilot.pause(0.25)
        assert ojo.apertura < 0.5 and ojo.patron == 3  # cambió con el ojo cerrado
        await pilot.pause(0.6)
        assert ojo.fase is None and ojo.apertura == 1.0
        assert ojo.lagrima is not None
        # Pulsar el mismo ojo no hace nada; 0 es el diseño 10; n vuelve al normal.
        await pilot.press("3")
        assert ojo.fase is None
        await pilot.press("0")
        await pilot.pause(0.9)
        assert ojo.patron == 10
        await pilot.press("n")
        await pilot.pause(0.9)
        assert ojo.patron == 0

    _correr(prueba)


def test_pedir_otro_ojo_mientras_parpadea_se_respeta():
    async def prueba(pilot, ojo):
        await pilot.press("2")
        await pilot.press("5")  # durante el parpadeo
        await pilot.pause(1.8)
        assert ojo.patron == 5 and ojo.fase is None

    _correr(prueba)
