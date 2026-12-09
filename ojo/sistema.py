"""Datos básicos del sistema, al estilo de neofetch.

En Windows se leen del registro y de la API de Windows (sin dependencias
extra). En Linux/macOS se muestra lo que se pueda leer de forma sencilla.
Si algún dato no se puede leer, simplemente no aparece.
"""

from __future__ import annotations

import getpass
import os
import platform
import shutil
import sys
from typing import Callable

WINDOWS = sys.platform == "win32"

GIB = 1024**3


def duracion(segundos: float) -> str:
    """1 día, 2 horas, 5 min"""
    minutos = int(segundos // 60)
    dias, minutos = divmod(minutos, 60 * 24)
    horas, minutos = divmod(minutos, 60)
    partes = []
    if dias:
        partes.append(f"{dias} día" + ("s" if dias != 1 else ""))
    if horas:
        partes.append(f"{horas} hora" + ("s" if horas != 1 else ""))
    partes.append(f"{minutos} min")
    return ", ".join(partes)


def uso(usado: float, total: float) -> str:
    """5,6 GiB / 15,9 GiB (35%)"""
    def gib(v: float) -> str:
        return f"{v / GIB:.1f}".replace(".", ",")

    return f"{gib(usado)} GiB / {gib(total)} GiB ({round(100 * usado / total)}%)"


FABRICANTES = {
    "micro-star": "MSI",
    "asustek": "ASUS",
    "gigabyte": "Gigabyte",
    "hewlett-packard": "HP",
    "lenovo": "Lenovo",
    "dell": "Dell",
    "acer": "Acer",
}


def limpiar_fabricante(nombre: str) -> str:
    """'Micro-Star International Co., Ltd.' -> 'MSI'"""
    for clave, corto in FABRICANTES.items():
        if nombre.lower().startswith(clave):
            return corto
    return nombre


def limpiar_cpu(nombre: str) -> str:
    for basura in ("(R)", "(TM)", "(tm)", " CPU", " Processor"):
        nombre = nombre.replace(basura, "")
    return " ".join(nombre.split())


# --- Windows -----------------------------------------------------------------

if WINDOWS:
    import ctypes
    import winreg
    from ctypes import wintypes

    def _registro(ruta: str, valor: str):
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, ruta) as clave:
            return winreg.QueryValueEx(clave, valor)[0]

    def _so() -> str:
        ruta = r"SOFTWARE\Microsoft\Windows NT\CurrentVersion"
        nombre = _registro(ruta, "ProductName")
        build = _registro(ruta, "CurrentBuild")
        if int(build) >= 22000:  # el registro sigue diciendo "Windows 10" en Windows 11
            nombre = nombre.replace("Windows 10", "Windows 11")
        try:
            nombre += " " + _registro(ruta, "DisplayVersion")
        except OSError:
            pass
        arquitectura = {"AMD64": "x64", "ARM64": "ARM64", "x86": "x86"}.get(
            platform.machine(), platform.machine()
        )
        return f"{nombre} (build {build}) {arquitectura}"

    def _equipo() -> str | None:
        ruta = r"HARDWARE\DESCRIPTION\System\BIOS"
        partes = [_registro(ruta, "SystemManufacturer"), _registro(ruta, "SystemProductName")]
        relleno = ("system manufacturer", "system product name", "to be filled by o.e.m.", "default string")
        partes = [p.strip() for p in partes if p and p.strip().lower() not in relleno]
        if partes:
            partes[0] = limpiar_fabricante(partes[0])
        return " ".join(partes) or None

    def _encendido() -> str:
        tick = ctypes.windll.kernel32.GetTickCount64
        tick.restype = ctypes.c_ulonglong
        return duracion(tick() / 1000)

    def _cpu() -> str:
        nombre = _registro(r"HARDWARE\DESCRIPTION\System\CentralProcessor\0", "ProcessorNameString")
        return f"{limpiar_cpu(nombre)} ({os.cpu_count()} hilos)"

    def _gpu() -> str | None:
        ruta = r"SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}"
        nombres: list[str] = []
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, ruta) as clase:
            for i in range(winreg.QueryInfoKey(clase)[0]):
                try:
                    sub = winreg.EnumKey(clase, i)
                    with winreg.OpenKey(clase, sub) as clave:
                        nombre = winreg.QueryValueEx(clave, "DriverDesc")[0]
                except OSError:
                    continue
                if any(p in nombre.lower() for p in ("basic", "remote", "virtual", "mirror", "indirect")):
                    continue  # adaptadores que no son una tarjeta gráfica de verdad
                if nombre not in nombres:
                    nombres.append(nombre)
        return ", ".join(nombres) or None

    class _EstadoMemoria(ctypes.Structure):
        _fields_ = [
            ("dwLength", wintypes.DWORD),
            ("dwMemoryLoad", wintypes.DWORD),
            ("ullTotalPhys", ctypes.c_ulonglong),
            ("ullAvailPhys", ctypes.c_ulonglong),
            ("ullTotalPageFile", ctypes.c_ulonglong),
            ("ullAvailPageFile", ctypes.c_ulonglong),
            ("ullTotalVirtual", ctypes.c_ulonglong),
            ("ullAvailVirtual", ctypes.c_ulonglong),
            ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
        ]

    def _memoria() -> str:
        estado = _EstadoMemoria()
        estado.dwLength = ctypes.sizeof(estado)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(estado))
        return uso(estado.ullTotalPhys - estado.ullAvailPhys, estado.ullTotalPhys)

    class _Proceso(ctypes.Structure):
        _fields_ = [
            ("dwSize", wintypes.DWORD),
            ("cntUsage", wintypes.DWORD),
            ("th32ProcessID", wintypes.DWORD),
            ("th32DefaultHeapID", ctypes.c_void_p),
            ("th32ModuleID", wintypes.DWORD),
            ("cntThreads", wintypes.DWORD),
            ("th32ParentProcessID", wintypes.DWORD),
            ("pcPriClassBase", ctypes.c_long),
            ("dwFlags", wintypes.DWORD),
            ("szExeFile", ctypes.c_wchar * 260),
        ]

    def _procesos() -> dict[int, tuple[int, str]]:
        """pid -> (pid del padre, nombre del ejecutable)"""
        k32 = ctypes.windll.kernel32
        k32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
        foto = k32.CreateToolhelp32Snapshot(0x2, 0)  # TH32CS_SNAPPROCESS
        procesos: dict[int, tuple[int, str]] = {}
        try:
            entrada = _Proceso()
            entrada.dwSize = ctypes.sizeof(entrada)
            ok = k32.Process32FirstW(foto, ctypes.byref(entrada))
            while ok:
                procesos[entrada.th32ProcessID] = (entrada.th32ParentProcessID, entrada.szExeFile)
                ok = k32.Process32NextW(foto, ctypes.byref(entrada))
        finally:
            k32.CloseHandle(foto)
        return procesos

    def _antepasados() -> list[str]:
        """Nombres de los procesos padre, del más cercano al más lejano."""
        procesos = _procesos()
        nombres, pid = [], os.getpid()
        for _ in range(12):
            if pid not in procesos:
                break
            pid = procesos[pid][0]
            if pid in procesos:
                nombres.append(procesos[pid][1].lower())
        return nombres

    def _shell() -> str | None:
        conocidos = {
            "powershell.exe": "Windows PowerShell",
            "pwsh.exe": "PowerShell 7",
            "cmd.exe": "cmd",
            "bash.exe": "bash",
            "nu.exe": "nushell",
        }
        for nombre in _antepasados():
            if nombre in conocidos:
                return conocidos[nombre]
        return None

    def _terminal() -> str:
        if os.environ.get("WT_SESSION"):
            return "Windows Terminal"
        if os.environ.get("TERM_PROGRAM") == "vscode":
            return "VS Code"
        if "windowsterminal.exe" in _antepasados():
            return "Windows Terminal"
        return "Consola de Windows"

    def _disco() -> tuple[str, str]:
        unidad = os.environ.get("SystemDrive", "C:")
        total, usado, _ = shutil.disk_usage(unidad + "\\")
        return f"Disco ({unidad})", uso(usado, total)


# --- Linux / macOS -----------------------------------------------------------

else:

    def _leer(ruta: str) -> str:
        with open(ruta, encoding="utf-8") as f:
            return f.read()

    def _so() -> str:
        try:
            for linea in _leer("/etc/os-release").splitlines():
                if linea.startswith("PRETTY_NAME="):
                    return f"{linea.split('=', 1)[1].strip(chr(34))} {platform.machine()}"
        except OSError:
            pass
        return f"{platform.system()} {platform.release()} {platform.machine()}"

    def _equipo() -> str | None:
        return None

    def _encendido() -> str:
        return duracion(float(_leer("/proc/uptime").split()[0]))

    def _cpu() -> str:
        for linea in _leer("/proc/cpuinfo").splitlines():
            if linea.startswith("model name"):
                return f"{limpiar_cpu(linea.split(':', 1)[1])} ({os.cpu_count()} hilos)"
        return f"{platform.processor()} ({os.cpu_count()} hilos)"

    def _gpu() -> str | None:
        return None

    def _memoria() -> str:
        datos = {}
        for linea in _leer("/proc/meminfo").splitlines():
            clave, valor = linea.split(":", 1)
            datos[clave] = int(valor.split()[0]) * 1024
        return uso(datos["MemTotal"] - datos["MemAvailable"], datos["MemTotal"])

    def _shell() -> str | None:
        return os.path.basename(os.environ.get("SHELL", "")) or None

    def _terminal() -> str:
        return os.environ.get("TERM_PROGRAM") or os.environ.get("TERM") or "desconocida"

    def _disco() -> tuple[str, str]:
        total, usado, _ = shutil.disk_usage("/")
        return "Disco (/)", uso(usado, total)


# --- Todo junto --------------------------------------------------------------


def _intentar(funcion: Callable[[], str | None]) -> str | None:
    try:
        return funcion()
    except Exception:  # un dato que no se puede leer no debe romper el inicio de la consola
        return None


def recopilar(shell: str | None = None) -> tuple[str, list[tuple[str, str]]]:
    """Devuelve ("usuario@equipo", [(etiqueta, valor), ...])."""
    usuario = _intentar(getpass.getuser) or "usuario"
    titulo = f"{usuario}@{platform.node() or 'equipo'}"
    disco = _intentar(_disco)
    datos = [
        ("SO", _intentar(_so)),
        ("Equipo", _intentar(_equipo)),
        ("Encendido", _intentar(_encendido)),
        ("Shell", shell or _intentar(_shell)),
        ("Terminal", _intentar(_terminal)),
        ("CPU", _intentar(_cpu)),
        ("GPU", _intentar(_gpu)),
        ("Memoria", _intentar(_memoria)),
        (disco[0], disco[1]) if disco else ("Disco", None),
        ("Python", platform.python_version()),
    ]
    return titulo, [(etiqueta, valor) for etiqueta, valor in datos if valor]
