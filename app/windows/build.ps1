$ErrorActionPreference = 'Stop'

$ProjectRoot = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$BuildEnv = Join-Path $PSScriptRoot '.build-env'
$WorkDir = Join-Path $PSScriptRoot '.build-work'
$Executable = Join-Path $PSScriptRoot 'Gluecksrad.exe'
$Archive = Join-Path $PSScriptRoot 'Gluecksrad-windows-x64.zip'

try {
    if (Get-Command py -ErrorAction SilentlyContinue) {
        & py -3 -m venv $BuildEnv
    } else {
        & python -m venv $BuildEnv
    }
    if ($LASTEXITCODE -ne 0) { throw 'Die virtuelle Python-Umgebung konnte nicht erstellt werden.' }

    $Python = Join-Path $BuildEnv 'Scripts\python.exe'
    & $Python -m pip install --upgrade pip pyinstaller vdf
    if ($LASTEXITCODE -ne 0) { throw 'PyInstaller konnte nicht installiert werden.' }

    $Arguments = @(
        '--noconfirm', '--clean', '--onefile', '--windowed',
        '--name', 'Gluecksrad',
        '--distpath', $PSScriptRoot,
        '--workpath', $WorkDir,
        '--specpath', $WorkDir,
        '--paths', $ProjectRoot
    )
    $SoundFile = Join-Path $ProjectRoot 'win.wav'
    if (Test-Path $SoundFile) {
        $Arguments += @('--add-data', "$SoundFile;.")
    }

    Remove-Item $Executable, $Archive -Force -ErrorAction SilentlyContinue
    New-Item -ItemType Directory -Force -Path $WorkDir | Out-Null
    & $Python -m PyInstaller @Arguments (Join-Path $ProjectRoot 'glücksrad.py')
    if ($LASTEXITCODE -ne 0) { throw 'PyInstaller konnte das Windows-Programm nicht erstellen.' }

    Compress-Archive -Path $Executable, (Join-Path $PSScriptRoot 'README.md') -DestinationPath $Archive -Force
    Write-Host "Windows-Paket erstellt: $Archive"
} finally {
    Remove-Item $BuildEnv, $WorkDir -Recurse -Force -ErrorAction SilentlyContinue
}
