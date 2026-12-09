<#
Mangekyo Console - instalador para Windows PowerShell 5.1 y PowerShell 7.

Desde internet, con un solo comando (descarga, instala y lo deja guardado):

    irm https://raw.githubusercontent.com/r3xyzz/Mangekyo-Console/Master/instalar.ps1 | iex

Con opciones:

    & ([scriptblock]::Create((irm https://raw.githubusercontent.com/r3xyzz/Mangekyo-Console/Master/instalar.ps1))) -Ojo azar

Desde la carpeta del proyecto ya descargado:

    .\instalar.ps1

Opciones:
    -Estatico     al abrir PowerShell solo imprime el ojo y los datos, sin esperar a Enter
    -Ojo N        diseno inicial: 0 (normal) a 10, o azar
    -Estilo X     simbolos o bloques (a todo color)
    -SinInicio    no sale al abrir PowerShell; solo queda el comando 'mangekyo'
    -Carpeta X    donde instalarlo al descargarlo (por defecto %LOCALAPPDATA%\Mangekyo-Console)
    -Quitar       lo quita del inicio de PowerShell (y borra la carpeta descargada)

Este archivo es solo ASCII a proposito: asi se lee igual desde disco con
PowerShell 5.1 que descargado con irm.
#>
param(
    [switch]$Estatico,
    [switch]$Quitar,
    [switch]$SinInicio,
    [string]$Ojo = "0",
    [ValidateSet("simbolos", "bloques")][string]$Estilo = "simbolos",
    [string]$Carpeta = (Join-Path $env:LOCALAPPDATA "Mangekyo-Console")
)

# Todo va dentro de un bloque para no dejar variables ni ajustes en la sesion
# cuando se ejecuta con "irm ... | iex".
& {
    $ErrorActionPreference = "Stop"
    $ProgressPreference = "SilentlyContinue"  # la barra de progreso hace lentisimas las descargas en 5.1
    $repo = "r3xyzz/Mangekyo-Console"
    $rama = "Master"
    $inicio = "# >>> Mangekyo Console >>>"
    $fin = "# <<< Mangekyo Console <<<"

    function Write-Paso([string]$texto) { Write-Host "==> $texto" -ForegroundColor Red }

    function Get-Perfil {
        if (Test-Path $PROFILE) { [string](Get-Content -Raw $PROFILE) } else { "" }
    }

    function Set-Perfil([string]$texto) {
        New-Item -ItemType Directory -Force -Path (Split-Path $PROFILE) | Out-Null
        # UTF-8 con BOM: PowerShell 5.1 lee como ANSI los archivos sin BOM.
        [IO.File]::WriteAllText($PROFILE, $texto, (New-Object Text.UTF8Encoding $true))
    }

    function Remove-Bloque([string]$texto) {
        $patron = "(?s)(\r?\n)*" + [regex]::Escape($inicio) + ".*?" + [regex]::Escape($fin) + "\r?\n?"
        [regex]::Replace($texto, $patron, "").TrimEnd()
    }

    function Find-Python {
        # El lanzador py, python del PATH y, por si el PATH aun no se ha
        # actualizado, las instalaciones de usuario de python.org/winget.
        $candidatos = @("py -3", "python", "python3")
        $candidatos += @(Get-ChildItem "$env:LOCALAPPDATA\Programs\Python\Python3*\python.exe" -ErrorAction SilentlyContinue |
            Sort-Object Name -Descending | ForEach-Object { $_.FullName })
        foreach ($candidato in $candidatos) {
            $partes = if (Test-Path $candidato) { @($candidato) } else { @($candidato -split " ") }
            if (-not (Get-Command $partes[0] -ErrorAction SilentlyContinue)) { continue }
            $extra = @($partes | Select-Object -Skip 1)
            try {
                $salida = @(& $partes[0] @extra -c "import sys; print(sys.version_info >= (3, 10)); print(sys.executable)" 2>$null)
            } catch {
                continue
            }
            if ($LASTEXITCODE -eq 0 -and $salida.Count -ge 2 -and $salida[0] -eq "True") { return $salida[1] }
        }
        return $null
    }

    $local = [bool]$PSScriptRoot -and (Test-Path (Join-Path $PSScriptRoot "main.py"))
    $destino = if ($local) { $PSScriptRoot } else { $Carpeta }

    # --- Desinstalar -------------------------------------------------------
    if ($Quitar) {
        $actual = Get-Perfil
        $limpio = Remove-Bloque $actual
        if ($limpio -ne $actual.TrimEnd()) {
            Set-Perfil $limpio
            Write-Host "Quitado del inicio de PowerShell ($PROFILE)."
        } else {
            Write-Host "No estaba en el inicio de PowerShell."
        }
        # Solo se borra la carpeta descargada por este instalador, nunca la del proyecto.
        if (-not $local -and (Test-Path (Join-Path $Carpeta "main.py"))) {
            Remove-Item -Recurse -Force $Carpeta
            Write-Host "Borrada la carpeta $Carpeta."
        }
        return
    }

    # --- 1. Descargar el proyecto (si no se ejecuta desde su carpeta) ------
    if (-not $local) {
        if ((Test-Path $Carpeta) -and (Get-ChildItem -Force $Carpeta) -and -not (Test-Path (Join-Path $Carpeta "main.py"))) {
            throw "La carpeta $Carpeta ya existe y no es de Mangekyo Console. Elige otra con -Carpeta."
        }
        Write-Paso "Descargando Mangekyo Console en $Carpeta"
        [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
        $temporal = Join-Path ([IO.Path]::GetTempPath()) ("mangekyo-" + [guid]::NewGuid())
        New-Item -ItemType Directory -Path $temporal | Out-Null
        try {
            $zip = Join-Path $temporal "mangekyo.zip"
            Invoke-WebRequest "https://github.com/$repo/archive/refs/heads/$rama.zip" -OutFile $zip -UseBasicParsing
            Expand-Archive $zip -DestinationPath $temporal
            $extraido = Get-ChildItem -Directory $temporal | Select-Object -First 1
            # Al actualizar se reemplaza todo menos el entorno de Python (.venv).
            New-Item -ItemType Directory -Force -Path $Carpeta | Out-Null
            Get-ChildItem -Force $Carpeta | Where-Object Name -ne ".venv" | Remove-Item -Recurse -Force
            Copy-Item (Join-Path $extraido.FullName "*") $Carpeta -Recurse -Force
        } finally {
            Remove-Item -Recurse -Force $temporal -ErrorAction SilentlyContinue
        }
    }

    # --- 2. Python y dependencias -------------------------------------------
    $venvPython = Join-Path $destino ".venv\Scripts\python.exe"
    if (-not (Test-Path $venvPython)) {
        $python = Find-Python
        if (-not $python -and (Get-Command winget -ErrorAction SilentlyContinue)) {
            Write-Paso "No encuentro Python 3.10 o superior: lo instalo con winget"
            winget install --exact --id Python.Python.3.13 --scope user
            $env:Path = [Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [Environment]::GetEnvironmentVariable("Path", "User")
            $python = Find-Python
        }
        if (-not $python) {
            throw "Hace falta Python 3.10 o superior. Instalalo desde https://www.python.org/downloads/ (marca 'Add python.exe to PATH') y vuelve a ejecutar el instalador."
        }
        Write-Paso "Creando el entorno de Python con $python"
        & $python -m venv (Join-Path $destino ".venv")
        if ($LASTEXITCODE -ne 0) { throw "No se pudo crear el entorno de Python." }
    }
    Write-Paso "Instalando dependencias"
    & $venvPython -m pip install --disable-pip-version-check --quiet -r (Join-Path $destino "requirements.txt")
    if ($LASTEXITCODE -ne 0) { throw "No se pudieron instalar las dependencias." }

    # --- 3. Dejarlo guardado en el perfil de PowerShell ----------------------
    $pythonPerfil = $venvPython.Replace("'", "''")
    $mainPerfil = (Join-Path $destino "main.py").Replace("'", "''")
    $opciones = "--fetch --ojo $Ojo --estilo $Estilo"
    if ($Estatico) { $opciones += " --estatico" }

    $lineas = @(
        $inicio,
        "# Escribe 'mangekyo' para abrir el ojo ('mangekyo --fetch', 'mangekyo --ojo 3', ...).",
        "function mangekyo { & '$pythonPerfil' '$mainPerfil' @args }"
    )
    if (-not $SinInicio) {
        $lineas += @(
            "# Al abrir una consola interactiva (no en scripts ni con la salida redirigida).",
            "if (`$Host.Name -eq 'ConsoleHost' -and -not [Console]::IsOutputRedirected) {",
            "    `$mangekyoShell = if (`$PSVersionTable.PSEdition -eq 'Core') { 'PowerShell' } else { 'Windows PowerShell' }",
            "    `$mangekyoShell += "" `$(`$PSVersionTable.PSVersion.Major).`$(`$PSVersionTable.PSVersion.Minor)""",
            "    mangekyo $opciones --shell `$mangekyoShell",
            "    Remove-Variable mangekyoShell",
            "}"
        )
    }
    $lineas += $fin
    $bloque = $lineas -join "`r`n"

    $limpio = Remove-Bloque (Get-Perfil)
    Set-Perfil $(if ($limpio) { $limpio + "`r`n`r`n" + $bloque + "`r`n" } else { $bloque + "`r`n" })
    Write-Paso "Guardado en tu perfil de PowerShell ($PROFILE)"

    # Con la politica por defecto de Windows (Restricted), PowerShell no carga el perfil.
    if ((Get-ExecutionPolicy) -in @("Restricted", "AllSigned")) {
        Write-Host ""
        Write-Host "PowerShell tiene bloqueados los scripts, asi que no cargaria tu perfil."
        Write-Host "Se puede permitir solo los scripts locales para tu usuario (Set-ExecutionPolicy -Scope CurrentUser RemoteSigned)."
        $respuesta = Read-Host "Permitirlo ahora? [S/n]"
        if ($respuesta -notmatch "^[nN]") {
            try {
                Set-ExecutionPolicy -Scope CurrentUser RemoteSigned -Force
                Write-Host "Hecho."
            } catch {
                Write-Warning "No se pudo cambiar (puede que lo controle tu empresa): $($_.Exception.Message)"
            }
        } else {
            Write-Warning "Sin ese permiso el ojo no saldra al abrir PowerShell."
        }
    }

    Write-Host ""
    Write-Host "Listo. Abre una ventana nueva de PowerShell para verlo." -ForegroundColor Green
    Write-Host "Desde ahi, escribe 'mangekyo' para abrir el ojo cuando quieras."
}
