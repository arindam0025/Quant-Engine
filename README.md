# Quant Finance Framework

Python quantitative finance framework for SPY/AAPL options analysis:

- Historical volatility (rolling + EWMA)
- Implied volatility inversion
- Black-Scholes and Merton Jump-Diffusion pricing
- Dupire local volatility extraction
- Implied volatility surface construction
- Model-vs-market pricing comparison with RMSE/MAE
- Vol smile, 3D vol surface, error heatmap visualization

## Structure

- `qf_framework/data.py`
- `qf_framework/models.py`
- `qf_framework/calibration.py`
- `qf_framework/surface.py`
- `qf_framework/backtest.py`
- `run_framework.py`

## Run

```bash
pip install -r requirements.txt
python run_framework.py
```

To switch ticker:

```python
from qf_framework.backtest import run_backtest
result = run_backtest(symbol="AAPL", save_plots=True)
print(result.metrics)
```
