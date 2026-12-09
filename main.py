import argparse
import random

from ojo.app import BLOQUES, SIMBOLOS, OjoApp


def _ojo(valor: str) -> int:
    if valor == "azar":
        return random.randint(1, 10)
    numero = int(valor)
    if not 0 <= numero <= 10:
        raise argparse.ArgumentTypeError("el ojo va del 0 (normal) al 10")
    return numero


def main() -> None:
    parser = argparse.ArgumentParser(description="Un ojo rojo en la consola que sigue al cursor.")
    parser.add_argument("--fetch", action="store_true",
                        help="ojo + datos del sistema, para el inicio de la consola")
    parser.add_argument("--estatico", action="store_true",
                        help="con --fetch: solo imprime el resumen, sin la parte interactiva")
    parser.add_argument("--ojo", type=_ojo, default=0, metavar="N",
                        help="diseño inicial: 0 (normal) a 10, o 'azar'")
    parser.add_argument("--estilo", choices=[SIMBOLOS, BLOQUES], default=SIMBOLOS,
                        help="símbolos del teclado o colores con medios bloques")
    parser.add_argument("--shell", help="nombre del shell a mostrar (si no, se detecta)")
    args = parser.parse_args()

    if args.fetch:
        from ojo.fetch import ejecutar

        ejecutar(args.ojo, args.estilo, args.shell, args.estatico)
    else:
        OjoApp(args.ojo, args.estilo).run()


if __name__ == "__main__":
    main()
