import traceback
from qf_framework.backtest import run_backtest
import sys

try:
    print("Starting backtest...")
    res = run_backtest('SPY', max_maturities=4, min_open_interest=500, save_plots=False)
    print("Metrics:")
    print(res.metrics)
    print("Number of options scored:", len(res.options_scored))
except Exception as e:
    print("Exception occurred:", type(e))
    traceback.print_exc()
    sys.exit(1)
