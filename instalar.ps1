<#
.SYNOPSIS
    Añade Mangekyo Console al perfil de PowerShell: al abrir la consola aparece el ojo
    con los datos del sistema, al estilo de neofetch.

.EXAMPLE
    .\instalar.ps1                 # ojo interactivo; Enter para continuar a la consola
    .\instalar.ps1 -Estatico       # solo imprime el ojo y los datos, sin esperar
    .\instalar.ps1 -Ojo azar       # un diseño al azar cada vez (o un número del 0 al 10)
    .\instalar.ps1 -Estilo bloques # el ojo a todo color
    .\instalar.ps1 -Quitar         # lo quita del perfil
#>
param(
    [switch]$Estatico,
    [switch]$Quitar,
    [string]$Ojo = "0",
    [ValidateSet("simbolos", "bloques")][string]$Estilo = "simbolos"
)
$ErrorActionPreference = "Stop"

$inicio = "# >>> Mangekyo Console >>>"
$fin = "# <<< Mangekyo Console <<<"
$python = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
$main = Join-Path $PSScriptRoot "main.py"

# Contenido actual del perfil, sin el bloque de una instalación anterior.
$actual = if (Test-Path $PROFILE) { [IO.File]::ReadAllText($PROFILE) } else { "" }
$anterior = "(?s)(\r?\n)*" + [regex]::Escape($inicio) + ".*?" + [regex]::Escape($fin) + "\r?\n?"
$limpio = [regex]::Replace($actual, $anterior, "").TrimEnd()

if ($Quitar) {
    if ($limpio -eq $actual.TrimEnd()) {
        Write-Host "Mangekyo Console no estaba en $PROFILE"
    } else {
        Set-Content -Path $PROFILE -Value $limpio -Encoding UTF8
        Write-Host "Quitado de $PROFILE"
    }
    return
}

if (-not (Test-Path $python)) {
    throw "No encuentro $python. Crea antes el entorno: python -m venv .venv; .venv\Scripts\pip install -r requirements.txt"
}

$opciones = "--fetch --ojo $Ojo --estilo $Estilo"
if ($Estatico) { $opciones += " --estatico" }

$bloque = @"
$inicio
# Solo en una consola interactiva (no en scripts ni con la salida redirigida).
if (`$Host.Name -eq 'ConsoleHost' -and -not [Console]::IsOutputRedirected) {
    `$mangekyoShell = if (`$PSVersionTable.PSEdition -eq 'Core') { 'PowerShell' } else { 'Windows PowerShell' }
    `$mangekyoShell += " `$(`$PSVersionTable.PSVersion.Major).`$(`$PSVersionTable.PSVersion.Minor)"
    & '$python' '$main' $opciones --shell `$mangekyoShell
    Remove-Variable mangekyoShell
}
$fin
"@

$nuevo = if ($limpio) { $limpio + "`r`n`r`n" + $bloque } else { $bloque }
New-Item -ItemType Directory -Force -Path (Split-Path $PROFILE) | Out-Null
Set-Content -Path $PROFILE -Value $nuevo -Encoding UTF8
Write-Host "Listo. Añadido a $PROFILE"
Write-Host "Abre una consola nueva de PowerShell para verlo."
