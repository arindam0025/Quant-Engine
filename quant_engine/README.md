# Hybrid Quant Engine (Python + C++)

High-performance US equity options framework for `SPY` / `AAPL`:

- Python: data ingestion, surface construction, visualization, orchestration
- C++17: pricing engines and calibration exposed through `pybind11`

## Structure

```text
quant_engine/
├── cpp/
│   ├── bs.cpp
│   ├── merton.cpp
│   ├── dupire.cpp
│   ├── calibration.cpp
│   ├── bindings.cpp
│   └── CMakeLists.txt
├── python/
│   ├── data.py
│   ├── surface.py
│   ├── backtest.py
│   ├── main.py
│   └── __init__.py
├── build.sh
├── one_click.ps1
└── README.md
```

## C++ Engine Coverage

- Black-Scholes (closed-form)
- Merton Jump Diffusion
  - Closed-form Poisson-mixture series
  - Monte Carlo with Poisson jumps + antithetic variates
- Dupire Local Volatility
  - Crank-Nicolson finite-difference PDE solver
  - Non-uniform strike grid (sinh clustering)
  - Local-vol Monte Carlo with Euler/log-Euler updates
- Calibration
  - Nonlinear least squares (damped Gauss-Newton / LM style)
  - Fits `lambda`, `mu_j`, `sigma_j` to option mid prices

## Build (Linux/macOS)

```bash
python3 -m pip install pybind11 numpy pandas scipy matplotlib yfinance
bash quant_engine/build.sh
```

## Build (Windows PowerShell)

```powershell
.\.venv\Scripts\python.exe -m pip install pybind11 numpy pandas scipy matplotlib yfinance
$pybind = .\.venv\Scripts\python.exe -m pybind11 --cmakedir
cmake -S quant_engine\cpp -B quant_engine\build -Dpybind11_DIR="$pybind" -DCMAKE_BUILD_TYPE=Release
cmake --build quant_engine\build --config Release
```

The extension module `quant_pricers` is emitted into `quant_engine/python`.

## One-Click (Windows PowerShell)

Run everything in one command (bootstrap deps, build C++, run backtest):

```powershell
.\quant_engine\one_click.ps1
```

Examples:

```powershell
.\quant_engine\one_click.ps1 -Symbol AAPL -MaxMaturities 3
.\quant_engine\one_click.ps1 -Symbol SPY -WithPlots
```

## Run Backtest

```bash
python -m quant_engine.python.main --symbol SPY
```

Or:

```bash
python -m quant_engine.python.main --symbol AAPL --no-plots
```

The backtest prints:

- RMSE / MAE for Black-Scholes, Merton, Local Vol
- execution time comparison for Python-only vs C++ engines

and plots:

- volatility smile
- 3D implied volatility surface
- pricing error heatmap
