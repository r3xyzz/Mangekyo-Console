# Mangekyo-Console

Un ojo rojo dibujado en la consola con símbolos del teclado. Si pasas el cursor
por encima, la pupila lo sigue; si el cursor se va del ojo, vuelve suavemente al
centro. Tiene 10 diseños de iris: al cambiar de uno a otro el ojo se cierra, se
abre con el nuevo diseño y le cae una lágrima de sangre.

```
                   ____----------------____
              __---..........    ..........---__
          ..--..........  ++++++      ..........--..
        .-..........:: +++  ++@@@++     ::..........-.
     .-'.......:::::  ++ +@@+     +@@+    :::::.......'-.
   .'.......:::::::  %  @@  +%%%%%+  +@    :::::::.......'.
 /'......:::::::::: ++ +@  %%     +%+ +@   ::::::::::......'\
<.......:::::::::::+%+ +@ +%+   #+ +@ +@+  :::::::::::.......>
  -.......::::::::: %+ +@+ +#++##  +@ +@+  :::::::::.......-
    '-......::::::: +%+ +@+   +   +@  +@   :::::::......-'
       '-.......:::: +%+  +@@@@@@@+  @@   ::::.......-'
          '-........:  +%@+       +@@+   :........-'
             '-__......   ++%@@@@++    ......__-'
                 ---___....        ....___---
                       ----------------
```

## Requisitos

- **Windows 10 u 11** (está probado en Windows 11).
- **Python 3.10 o superior.**
- **Una terminal moderna**, con ratón y color real: **Windows Terminal** (la que
  trae Windows 11), la terminal de VS Code, o cualquier terminal actual de
  Linux/macOS. La consola clásica de `cmd.exe` (la ventana negra sin pestañas) no
  envía los movimientos del ratón, así que ahí el ojo no te sigue.

## Descargar e instalar en tu PC

### Instalación rápida (un solo comando)

Abre **PowerShell** (menú Inicio → busca "Terminal" o "PowerShell"), pega esto y
pulsa Enter:

```powershell
irm https://raw.githubusercontent.com/r3xyzz/Mangekyo-Console/Master/instalar.ps1 | iex
```

Eso hace todo solo:

1. Busca Python 3.10 o superior. Si no lo tienes, lo instala con `winget`.
2. Descarga el proyecto en `%LOCALAPPDATA%\Mangekyo-Console`.
3. Le crea su propio entorno de Python e instala lo que necesita (no toca el
   resto de tu Python).
4. Lo deja guardado en tu perfil de PowerShell: el ojo sale cada vez que abres
   PowerShell, y además tienes el comando `mangekyo` para abrirlo cuando quieras.
5. Si PowerShell tiene bloqueados los scripts (pasa en muchos Windows), te
   pregunta si permitir los scripts locales de tu usuario, que hace falta para
   que PowerShell cargue el perfil.

Cuando termine, **abre una ventana nueva de PowerShell** y ya sale el ojo.

**Con opciones** (las mismas que en
[Al abrir PowerShell](#al-abrir-powershell-estilo-neofetch)):

```powershell
& ([scriptblock]::Create((irm https://raw.githubusercontent.com/r3xyzz/Mangekyo-Console/Master/instalar.ps1))) -Ojo azar -Estatico
```

**Actualizar:** vuelve a ejecutar el mismo comando de instalación.

**Desinstalar** (lo quita del inicio de PowerShell y borra la carpeta descargada):

```powershell
& ([scriptblock]::Create((irm https://raw.githubusercontent.com/r3xyzz/Mangekyo-Console/Master/instalar.ps1))) -Quitar
```

### Instalación manual

Si prefieres hacerlo paso a paso, o tener el proyecto en una carpeta tuya:

1. **Python 3.10 o superior.** Compruébalo con `python --version`. Si no lo
   tienes, instálalo desde [python.org/downloads](https://www.python.org/downloads/)
   (marca **"Add python.exe to PATH"**) o con `winget install Python.Python.3.13`,
   y vuelve a abrir PowerShell.
2. **Descarga el proyecto**, con Git:

   ```powershell
   git clone https://github.com/r3xyzz/Mangekyo-Console.git
   ```

   o desde GitHub con **Code → Download ZIP**, y descomprímelo. Después entra en
   la carpeta (en el Explorador: clic derecho dentro → **Abrir en Terminal**).
3. **Instálalo** desde esa carpeta. Crea el entorno de Python, instala lo
   necesario y lo deja en el inicio de PowerShell, igual que la instalación rápida:

   ```powershell
   .\instalar.ps1
   ```

   Si lo descargaste como ZIP y PowerShell no deja ejecutarlo, primero:

   ```powershell
   Unblock-File .\instalar.ps1
   ```

   Si dice que "la ejecución de scripts está deshabilitada", permite los scripts
   locales de tu usuario (no necesita administrador):

   ```powershell
   Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
   ```

   Si solo quieres el comando `mangekyo`, sin que salga al abrir PowerShell, usa
   `.\instalar.ps1 -SinInicio`.

El perfil apunta a esa carpeta: si la mueves, vuelve a ejecutar `.\instalar.ps1`.
Para actualizar, `git pull` (o descarga el ZIP de nuevo) y otra vez
`.\instalar.ps1`. Para desinstalar, `.\instalar.ps1 -Quitar` y borra la carpeta.

### Linux y macOS (sin probar)

El código está pensado para funcionar también ahí, pero no se ha probado, y el
modo `--fetch` muestra menos datos. `instalar.ps1` es solo para PowerShell.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python main.py
```

Para verlo al abrir la terminal, añade al final de tu `~/.bashrc` o `~/.zshrc`
(cambia la ruta por la de tu carpeta):

```bash
[ -t 1 ] && ~/Mangekyo-Console/.venv/bin/python ~/Mangekyo-Console/main.py --fetch
```

## Uso

Si lo instalaste con el instalador, desde cualquier carpeta:

```powershell
mangekyo
```

Desde la carpeta del proyecto, sin instalar, también vale
`.venv\Scripts\python main.py` (con las mismas opciones).

- Mueve el cursor sobre el ojo: la pupila se coloca bajo el cursor (sin salirse del ojo).
- Saca el cursor del ojo: vuelve al centro.
- `1` a `9` y `0` (el 10): cambian el diseño del ojo. `n` vuelve al ojo normal.
- `m` cambia entre el ojo de símbolos y el ojo a todo color (medios bloques `▀`).
- `q` o `Esc` para salir.

Agrandar o achicar la ventana redimensiona el ojo.

### Los diseños

| Tecla | Diseño |
|---|---|
| `1` | Espiral |
| `2` | Tres brazos |
| `3` | Guadañas |
| `4` | Anillo de tomoe |
| `5` | Shuriken |
| `6` | Molinete |
| `7` | Tomoe y puntos |
| `8` | Flor |
| `9` | Trébol |
| `0` | Estrella |
| `n` | Ojo normal |

## Al abrir PowerShell (estilo neofetch)

Con `--fetch` el ojo sale a la izquierda y los datos del sistema a la derecha
(usuario@equipo, SO, equipo, tiempo encendido, shell, terminal, CPU, GPU,
memoria, disco, Python y la paleta de colores de la terminal):

1. Primero, a pantalla completa, el ojo es **interactivo**: sigue al cursor y
   `1`-`9`/`0`, `n` y `m` funcionan igual que en el modo normal.
2. Al pulsar **Enter** (o `q`/`Esc`) queda impreso un resumen fijo con el ojo que
   hayas elegido y los datos, y debajo aparece el prompt como siempre.

```powershell
.venv\Scripts\python main.py --fetch              # interactivo y luego el resumen
.venv\Scripts\python main.py --fetch --estatico   # solo el resumen, sin esperar
.venv\Scripts\python main.py --fetch --ojo azar   # un diseño al azar (o del 0 al 10)
```

Las mismas opciones `--ojo` y `--estilo simbolos|bloques` sirven también sin
`--fetch`.

Para que salga cada vez que abres PowerShell, `instalar.ps1` lo añade a tu
perfil (`$PROFILE`), entre dos líneas de comentario `# >>> Mangekyo Console >>>`
y `# <<< Mangekyo Console <<<`, sin tocar lo que ya tengas. También añade el
comando `mangekyo` (`mangekyo`, `mangekyo --fetch`, `mangekyo --ojo 3`...).

```powershell
.\instalar.ps1                    # interactivo (Enter para continuar)
.\instalar.ps1 -Estatico          # solo el resumen, sin esperar
.\instalar.ps1 -Ojo azar -Estilo bloques
.\instalar.ps1 -SinInicio         # solo el comando mangekyo
.\instalar.ps1 -Quitar            # lo quita del perfil
```

Las mismas opciones sirven con la instalación rápida (ver
[arriba](#instalación-rápida-un-solo-comando)).

Solo se ejecuta en consolas interactivas: no en scripts ni cuando la salida está
redirigida. Volver a ejecutar el instalador con otras opciones reemplaza la
instalación anterior.

## Cómo funciona

- [`ojo/simbolos.py`](ojo/simbolos.py): el ojo con caracteres. Los párpados se
  trazan con `_ - . ' / \ |` según la inclinación de la curva, el blanco con `.`
  y `:`, el iris con fibras `- \ | /` que salen de la pupila, un anillo de `*` y
  el borde con `#`.
  En los diseños, el rojo se rellena con `# % @` y el negro queda como hueco.
- [`ojo/patrones.py`](ojo/patrones.py): los 10 diseños del iris. Cada uno es una
  función que dice si un punto del iris es negro o rojo; se calcula una vez por
  tamaño y se guarda como una tabla.
- [`ojo/dibujo.py`](ojo/dibujo.py): la geometría (párpados, iris, pupila) y los
  colores, compartidos por los dos estilos. El estilo a color pinta cada celda con
  `▀` y dos colores, así que vale por dos píxeles verticales. Los párpados tienen
  una `apertura` de 0 (cerrado) a 1 (abierto).
- [`ojo/lagrima.py`](ojo/lagrima.py): la lágrima de sangre: asoma bajo el párpado,
  cae acelerando con un rastro y se desvanece a los pocos segundos.
- [`ojo/fetch.py`](ojo/fetch.py) y [`ojo/sistema.py`](ojo/sistema.py): el modo
  `--fetch`. Los datos se leen del registro y de la API de Windows, sin
  dependencias extra; si alguno no se puede leer, no aparece.
- [`ojo/app.py`](ojo/app.py): la app de [Textual](https://textual.textualize.io/).
  Recibe el ratón y las teclas, anima la pupila a 40 fps y hace el parpadeo al
  cambiar de diseño (se cierra, cambia con el ojo cerrado y se abre).

Para ajustar el comportamiento:

- `MARGEN_ZONA` en `dibujo.py`: cuánto margen alrededor del ojo cuenta como "encima".
- `SUAVIZADO` y `FPS` en `app.py`: velocidad y fluidez del movimiento.
- `CERRAR`, `CERRADO` y `ABRIR` en `app.py`: duración del parpadeo.
- Velocidad, gravedad y duración de la lágrima: al principio de `lagrima.py`.
- Los colores están al principio de `dibujo.py` (y el del contorno en `simbolos.py`).
- El estilo con el que arranca: `Ojo(modo=...)` en `app.py` (`"simbolos"` o `"bloques"`).

## Pruebas

```powershell
.venv\Scripts\python -m pip install pytest
```

```powershell
.venv\Scripts\python -m pytest
```
