param(
    [ValidateSet("SPY", "AAPL")]
    [string]$Symbol = "SPY",
    [int]$MaxMaturities = 4,
    [switch]$WithPlots
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$quantDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$rootDir = Split-Path -Parent $quantDir
$venvDir = Join-Path $rootDir ".venv"
$pythonExe = Join-Path $venvDir "Scripts\python.exe"
$cmakeExe = Join-Path $venvDir "Scripts\cmake.exe"
$ninjaExe = Join-Path $venvDir "Scripts\ninja.exe"
$zigExe = Join-Path $venvDir "Scripts\python-zig.exe"
$buildDir = Join-Path $quantDir "build"
$cppDir = Join-Path $quantDir "cpp"

if (-not (Test-Path $pythonExe)) {
    Write-Host "Creating .venv ..."
    if (Get-Command py -ErrorAction SilentlyContinue) {
        py -3 -m venv $venvDir
    } elseif (Get-Command python -ErrorAction SilentlyContinue) {
        python -m venv $venvDir
    } else {
        throw "Python not found. Install Python 3.11+ and retry."
    }
}

Write-Host "Installing Python dependencies ..."
& $pythonExe -m pip install --upgrade pip
& $pythonExe -m pip install cmake pybind11 ninja ziglang numpy pandas scipy matplotlib yfinance

$pybindDir = & $pythonExe -m pybind11 --cmakedir

Write-Host "Configuring C++ build ..."
& $cmakeExe -S $cppDir -B $buildDir -G Ninja `
    -Dpybind11_DIR="$pybindDir" `
    -DCMAKE_BUILD_TYPE=Release `
    -DCMAKE_MAKE_PROGRAM="$ninjaExe" `
    -DCMAKE_CXX_COMPILER="$zigExe" `
    -DCMAKE_CXX_COMPILER_ARG1=c++ `
    -Wno-dev

Write-Host "Building C++ extension ..."
& $cmakeExe --build $buildDir --config Release -j

Write-Host "Running backtest ..."
$runArgs = @("-m", "quant_engine.python.main", "--symbol", $Symbol, "--max-maturities", "$MaxMaturities")
if (-not $WithPlots) {
    $runArgs += "--no-plots"
}
& $pythonExe @runArgs

Write-Host ""
Write-Host "Done. Re-run with:"
Write-Host ".\quant_engine\one_click.ps1 -Symbol $Symbol -MaxMaturities $MaxMaturities"
