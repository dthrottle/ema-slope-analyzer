# 📄 Standalone Application Specification: EMA Slope Analysis & Inflection Forecast

## 1. Purpose

A self-contained application to:

* Calculate the EMA of a market instrument.
* Track and visualize the slope of the EMA.
* Forecast when the slope may turn negative using linear regression.
* Classify market risk levels (low/medium/high) for research and strategy planning.

This tool is **not directly trading**—it’s a decision support and analysis application.

---

## 2. Inputs

* **Price Data**: CSV or API feed containing OHLC or close prices.
* **EMA_length (int)**: Number of periods for EMA calculation (default: 50).
* **lookback (int)**: Number of most recent slope values for regression (default: 10).
* **update_frequency (str)**: “daily” or “weekly” recalculation.
* **projection_horizon (int)**: Max days to project inflection (default: 10–20).
* **Tickers / Instruments**: One or multiple symbols for batch analysis.

---

## 3. Core Calculations

1. **EMA Calculation**
   [
   EMA_t = \alpha P_t + (1-\alpha) EMA_{t-1}, \quad \alpha = \frac{2}{EMA_length+1}
   ]

2. **Slope Calculation**
   [
   slope_t = EMA_t - EMA_{t-1}
   ]

3. **Inflection Forecast (Linear Regression)**

* Use last `lookback` slope values.
* Fit linear regression:
  [
  slope_{forecast}(k) = a + bk
  ]
* Solve for (k) where slope = 0:
  [
  k = -a / b
  ]

4. **Risk Classification**

* **Low Risk** → slope > 0 AND projected inflection > projection_horizon.
* **Medium Risk** → slope > 0 AND projected inflection ≤ projection_horizon.
* **High Risk** → slope < 0 OR projected inflection imminent.

---

## 4. Outputs

* **Visualizations**:

  * Price chart with EMA overlay.
  * Slope time series with regression line and projected zero-crossing point.
  * Risk-level indicator (color-coded: green = low, yellow = medium, red = high).

* **Reports / Logs**:

  * Daily CSV export of slope, regression forecast, projected inflection day, and risk classification.
  * Optionally store historical projections for trend analysis.

* **Alerts** (optional in future):

  * Notify when slope is projected to turn negative within `projection_horizon`.

---

## 5. User Interface

* **Standalone Desktop / Web Dashboard**:

  * **Ticker selection panel**.
  * **EMA & slope settings**.
  * **Interactive charts** with zoom/pan.
  * **Risk summary panel** (current slope, projected inflection days, risk level).
  * **Export button** for CSV/Excel reports.

* **CLI Mode** (optional):

  * Run analysis on one or multiple tickers from a CSV → output charts and risk summary.

---

## 6. Extensions / Future Enhancements

* Multi-EMA comparison (20, 50, 200).
* Overlay multiple instruments for correlation analysis.
* Probabilistic slope forecasting (Monte Carlo price paths).
* Integration with external data (volume, volatility, macro indicators).
* Export charts as images/PDFs for reports.
* Configurable alerts (email, Slack, push notification).

---

## 7. Pseudocode Skeleton

```python
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

def compute_ema(prices, length=50):
    return prices.ewm(span=length).mean()

def compute_slope(ema_series):
    return ema_series.diff()

def forecast_inflection(slope_series, lookback=10):
    y = slope_series[-lookback:].values
    x = np.arange(len(y))
    a, b = np.polyfit(x, y, 1)
    if b == 0:
        return float("inf")
    k = -a / b
    return k if k > 0 else float("inf")

def classify_risk(current_slope, inflection_days, horizon=10):
    if current_slope < 0 or inflection_days <= 0:
        return "High"
    elif inflection_days < horizon:
        return "Medium"
    else:
        return "Low"

# Example workflow
prices = pd.read_csv("prices.csv")["close"]
ema = compute_ema(prices)
slope = compute_slope(ema)
inflection_days = forecast_inflection(slope, lookback=10)
risk = classify_risk(slope.iloc[-1], inflection_days, horizon=10)
```
