param([string]$MsysRoot)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$runtime = Join-Path $root 'runtime'
$revision = '5f22d59de902a3ce41c24ad76780ae5b97a53ce1'
New-Item -ItemType Directory -Path $runtime -Force | Out-Null

function Invoke-Checked([string]$Program, [string[]]$Arguments) {
    & $Program @Arguments
    if ($LASTEXITCODE -ne 0) { throw "$Program exited with code $LASTEXITCODE" }
}

function Get-Archive([string]$Url, [string]$Target) {
    if (Test-Path -LiteralPath $Target) { return }
    $pending = "$Target.download"
    Invoke-WebRequest -UseBasicParsing -Uri $Url -OutFile $pending -TimeoutSec 300
    Move-Item -LiteralPath $pending -Destination $Target -Force
}

if (!$MsysRoot) {
    $MsysRoot = Join-Path $runtime 'msys64'
    if (!(Test-Path (Join-Path $MsysRoot 'usr\bin\bash.exe'))) {
        $archive = Join-Path $runtime 'msys2-base.tar.xz'
        Get-Archive 'https://repo.msys2.org/distrib/x86_64/msys2-base-x86_64-20261120.tar.xz' $archive
        Invoke-Checked 'py.exe' @((Join-Path $PSScriptRoot 'extract-msys.py'), $archive, $runtime)
        Remove-Item -LiteralPath $archive
    }
}
$bash = Join-Path $MsysRoot 'usr\bin\bash.exe'
if (!(Test-Path -LiteralPath $bash)) { throw "MSYS2 bash.exe not found: $bash" }

$sourceRoot = Join-Path $runtime 'source'
$source = Join-Path $sourceRoot 'uxplay-candidate'
if (!(Test-Path -LiteralPath (Join-Path $source 'CMakeLists.txt'))) {
    throw "Apple Cast patched UxPlay source ($revision) not found: $source"
}

$env:MSYSTEM = 'UCRT64'
$env:CHERE_INVOKING = '1'
$env:APPLE_CAST_SOURCE = $source
$env:APPLE_CAST_MSYS = $MsysRoot
Invoke-Checked $bash @('--login', '-c', 'pacman -Syu --noconfirm')
Invoke-Checked $bash @('--login', '-c', 'pacman -Syu --noconfirm')
Invoke-Checked $bash @('--login', '-c', 'pacman -S --needed --noconfirm mingw-w64-ucrt-x86_64-{gcc,cmake,ninja,pkgconf,openssl,libplist,gstreamer,gst-plugins-base,gst-plugins-good,gst-plugins-bad,gst-libav}')
Invoke-Checked $bash @('--login', '-c', 'set -e; src=$(cygpath -u "$APPLE_CAST_SOURCE"); cmake -S "$src" -B "$src/build" -G Ninja -DUSE_DNS_SD=OFF -DNO_MARCH_NATIVE=ON -DCMAKE_BUILD_TYPE=Release; cmake --build "$src/build"; cmake --install "$src/build" --prefix "$(cygpath -am "$APPLE_CAST_MSYS")/ucrt64"')

$engine = Join-Path $MsysRoot 'ucrt64\bin\uxplay.exe'
if (!(Test-Path -LiteralPath $engine)) { throw "UxPlay executable not found: $engine" }
Invoke-Checked $engine @('-v')
if (Test-Path -LiteralPath (Join-Path $source 'renderers/apple_cast_window.c')) {
    $projectEngine = Join-Path $MsysRoot 'ucrt64\bin\uxplay-animated.exe'
    if (Test-Path -LiteralPath $projectEngine) {
        $pending = [IO.Path]::ChangeExtension($projectEngine, '.next')
        Copy-Item -LiteralPath $engine -Destination $pending -Force
        Write-Host "Project engine update staged: $pending"
    } else {
        Copy-Item -LiteralPath $engine -Destination $projectEngine
        $engine = $projectEngine
    }
}
Write-Host $engine
