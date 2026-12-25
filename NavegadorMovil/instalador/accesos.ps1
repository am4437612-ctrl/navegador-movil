param(
    [switch]$Instalar,
    [switch]$Desinstalar,
    [string]$Origen = ""
)

$ErrorActionPreference = 'Stop'
$AppId = 'NavegadorMovil'
$Nombre = 'Navegador Móvil'
$Version = '1.2.0'
$Destino = Join-Path $env:LOCALAPPDATA "Programs\$AppId"
$Exe = Join-Path $Destino "$AppId.exe"
$Datos = Join-Path $env:APPDATA $AppId

function New-AccesoDirecto([string]$Ruta, [string]$DestinoAcceso, [string]$DirectorioTrabajo, [string]$Descripcion, [string]$Icono) {
    $shell = New-Object -ComObject WScript.Shell
    $lnk = $shell.CreateShortcut($Ruta)
    $lnk.TargetPath = $DestinoAcceso
    $lnk.WorkingDirectory = $DirectorioTrabajo
    $lnk.IconLocation = "$Icono,0"
    $lnk.Description = $Descripcion
    $lnk.Save()
}

function Install-App {
    if (-not $Origen) { throw 'Falta el parámetro -Origen.' }
    $Origen = (Resolve-Path $Origen).Path
    $OrigenExe = Join-Path $Origen "$AppId.exe"
    if (-not (Test-Path $OrigenExe)) { throw "No se encuentra $AppId.exe en $Origen." }

    Write-Host "Instalando $Nombre $Version para el usuario $env:USERNAME ..."
    Get-Process -Name $AppId -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
    Start-Sleep -Milliseconds 400
    if (Test-Path $Destino) { Remove-Item $Destino -Recurse -Force }
    New-Item -ItemType Directory -Path $Destino -Force | Out-Null
    Copy-Item (Join-Path $Origen '*') $Destino -Recurse -Force
    Copy-Item $PSCommandPath (Join-Path $Destino 'accesos.ps1') -Force

    # Desinstalador dentro de la carpeta instalada (se copia a %TEMP% al ejecutarse).
    $Desinstalador = Join-Path $Destino 'Desinstalar.bat'
    $lineas = @(
        '@echo off',
        'setlocal',
        'set "DESTINO=%LOCALAPPDATA%\Programs\NavegadorMovil"',
        'if not exist "%DESTINO%\accesos.ps1" (',
        '  echo Navegador Movil no esta instalado para este usuario.',
        '  pause',
        '  exit /b 1',
        ')',
        'set "TMPPS=%TEMP%\navegador_movil_desinstalar.ps1"',
        'copy /y "%DESTINO%\accesos.ps1" "%TMPPS%" >nul',
        'powershell -NoProfile -ExecutionPolicy Bypass -File "%TMPPS%" -Desinstalar',
        'set "RC=%ERRORLEVEL%"',
        'del "%TMPPS%" >nul 2>&1',
        'echo.',
        'pause',
        'exit /b %RC%'
    )
    [System.IO.File]::WriteAllText($Desinstalador, ($lineas -join "`r`n") + "`r`n", [System.Text.Encoding]::ASCII)

    # Accesos directos: escritorio y menú Inicio.
    $Escritorio = [Environment]::GetFolderPath('Desktop')
    $MenuProgramas = [Environment]::GetFolderPath('Programs')
    $CarpetaMenu = Join-Path $MenuProgramas $Nombre
    if (-not (Test-Path $CarpetaMenu)) { New-Item -ItemType Directory -Path $CarpetaMenu -Force | Out-Null }

    New-AccesoDirecto -Ruta (Join-Path $Escritorio "$Nombre.lnk") -DestinoAcceso $Exe -DirectorioTrabajo $Destino -Descripcion 'Navegador web con aspecto movil para PC' -Icono $Exe
    New-AccesoDirecto -Ruta (Join-Path $CarpetaMenu "$Nombre.lnk") -DestinoAcceso $Exe -DirectorioTrabajo $Destino -Descripcion 'Navegador web con aspecto movil para PC' -Icono $Exe
    New-AccesoDirecto -Ruta (Join-Path $CarpetaMenu "Desinstalar $Nombre.lnk") -DestinoAcceso $Desinstalador -DirectorioTrabajo $Destino -Descripcion "Desinstalar $Nombre" -Icono $Exe

    # Entrada en Aplicaciones instaladas (Panel de control / Configuración).
    $Reg = "HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\$AppId"
    New-Item -Path $Reg -Force | Out-Null
    $tamanoKb = [int]((Get-ChildItem $Destino -Recurse -File | Measure-Object Length -Sum).Sum / 1KB)
    Set-ItemProperty -Path $Reg -Name DisplayName -Value $Nombre
    Set-ItemProperty -Path $Reg -Name DisplayVersion -Value $Version
    Set-ItemProperty -Path $Reg -Name Publisher -Value 'NavegadorMovil'
    Set-ItemProperty -Path $Reg -Name InstallLocation -Value $Destino
    Set-ItemProperty -Path $Reg -Name DisplayIcon -Value "$Exe,0"
    Set-ItemProperty -Path $Reg -Name UninstallString -Value "`"$Desinstalador`""
    Set-ItemProperty -Path $Reg -Name NoModify -Value 1 -Type DWord
    Set-ItemProperty -Path $Reg -Name NoRepair -Value 1 -Type DWord
    Set-ItemProperty -Path $Reg -Name EstimatedSize -Value $tamanoKb -Type DWord

    Write-Host ''
    Write-Host "Instalado en: $Destino"
    Write-Host 'Se han creado accesos directos en el escritorio y en el menu Inicio.'
    Write-Host "Tambien puedes desinstalarlo desde Configuracion > Aplicaciones > Aplicaciones instaladas."
}

function Uninstall-App {
    Write-Host "Desinstalando $Nombre..."
    Get-Process -Name $AppId -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
    Start-Sleep -Milliseconds 400

    $Escritorio = [Environment]::GetFolderPath('Desktop')
    $MenuProgramas = [Environment]::GetFolderPath('Programs')
    $Lnk = Join-Path $Escritorio "$Nombre.lnk"
    if (Test-Path $Lnk) { Remove-Item $Lnk -Force }
    $CarpetaMenu = Join-Path $MenuProgramas $Nombre
    if (Test-Path $CarpetaMenu) { Remove-Item $CarpetaMenu -Recurse -Force }
    $Reg = "HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\$AppId"
    if (Test-Path $Reg) { Remove-Item $Reg -Recurse -Force }

    if (Test-Path $Datos) {
        $resp = Read-Host '¿Quieres borrar también el historial, los marcadores y los ajustes? (S/N)'
        if ($resp -match '^[SsYy]') {
            Remove-Item $Datos -Recurse -Force -ErrorAction SilentlyContinue
            Write-Host 'Datos del navegador eliminados.'
        } else {
            Write-Host "Se conservan tus datos en $Datos"
        }
    }

    Set-Location $env:TEMP
    if (Test-Path $Destino) {
        Remove-Item $Destino -Recurse -Force -ErrorAction SilentlyContinue
        if (Test-Path $Destino) {
            Start-Process -FilePath 'cmd.exe' -ArgumentList '/c', "timeout /t 2 /nobreak >nul & rmdir /s /q `"$Destino`"" -WindowStyle Hidden
        }
    }
    Write-Host 'Listo.'
}

try {
    if ($Instalar) {
        Install-App
        exit 0
    } elseif ($Desinstalar) {
        Uninstall-App
        exit 0
    } else {
        Write-Host 'Uso: accesos.ps1 -Instalar -Origen <carpeta> | -Desinstalar'
        exit 2
    }
} catch {
    Write-Host "ERROR: $($_.Exception.Message)"
    exit 1
}
