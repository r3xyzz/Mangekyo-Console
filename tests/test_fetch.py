import asyncio
import io

from rich.console import Console

from ojo.app import Ojo
from ojo.fetch import FetchApp, imprimir, texto_info, texto_ojo
from ojo.sistema import duracion, limpiar_cpu, limpiar_fabricante, recopilar, uso


def test_formatos():
    assert duracion(59) == "0 min"
    assert duracion(3600 + 5 * 60) == "1 hora, 5 min"
    assert duracion(2 * 86400 + 3 * 3600) == "2 días, 3 horas, 0 min"
    assert uso(2 * 1024**3, 8 * 1024**3) == "2,0 GiB / 8,0 GiB (25%)"
    assert limpiar_cpu("Intel(R) Core(TM) i7-8565U CPU @ 1.80GHz") == "Intel Core i7-8565U @ 1.80GHz"
    assert limpiar_fabricante("Micro-Star International Co., Ltd.") == "MSI"


def test_recopilar_da_titulo_y_datos():
    titulo, datos = recopilar(shell="Shell de prueba")
    assert "@" in titulo
    etiquetas = dict(datos)
    assert etiquetas["Shell"] == "Shell de prueba"
    assert "SO" in etiquetas and "Python" in etiquetas
    assert all(valor for _, valor in datos)


def test_resumen_tiene_ojo_y_datos_lado_a_lado():
    salida = io.StringIO()
    consola = Console(file=salida, width=120, color_system=None)
    imprimir("ana@pc", [("SO", "Prueba OS"), ("CPU", "Una CPU")], patron=2, modo="simbolos",
             consola=consola)
    texto = salida.getvalue()
    assert "ana@pc" in texto and "CPU: Una CPU" in texto
    # En la línea del dato "SO:" hay parte del ojo a su izquierda.
    linea = next(linea for linea in texto.splitlines() if "SO:" in linea)
    assert linea[: linea.index("SO:")].strip()


def test_texto_ojo_en_los_dos_estilos():
    simbolos = texto_ojo(3, "simbolos", 44, 13)
    bloques = texto_ojo(3, "bloques", 44, 13)
    assert "<" in simbolos.plain and ">" in simbolos.plain
    assert "▀" in bloques.plain
    # Título, raya, dato, línea en blanco y las dos filas de la paleta de colores.
    info = texto_info("a@b", [("X", "y")])
    assert info.plain.splitlines() == ["a@b", "---", "X: y", "", " " * 24, " " * 24]


def test_fetch_interactivo_continua_con_enter():
    async def principal():
        app = FetchApp(patron=4, shell="Prueba")
        async with app.run_test(size=(130, 32)) as pilot:
            ojo = app.query_one(Ojo)
            assert ojo.patron == 4
            assert ojo.region.right <= app.query_one("#info").region.x  # ojo a la izquierda
            await pilot.press("7")  # cambiar de ojo también funciona aquí
            await pilot.press("enter")
        return app.return_value

    assert asyncio.run(principal()) == (7, "simbolos")
