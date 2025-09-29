# 📈 EMA Slope Analyzer

A comprehensive standalone application for analyzing Exponential Moving Average (EMA) slopes, forecasting inflection points, and assessing market risk levels for research and strategic planning.

## 🎯 Purpose

This tool provides:
- **EMA Calculation**: Accurate exponential moving average computation
- **Slope Analysis**: Track and visualize EMA slope trends over time  
- **Inflection Forecasting**: Predict when slopes may turn negative using linear regression
- **Risk Classification**: Categorize market conditions as Low/Medium/High risk
- **Visual Reports**: Generate comprehensive charts and analytical reports
- **Historical Tracking**: Maintain analysis history for trend monitoring

**⚠️ Important**: This is a decision support and analysis tool, **not for direct trading**.

## 🚀 Quick Start

### Installation

1. **Clone the repository**:
```bash
git clone <repository-url>
cd ema-slope-analyzer
```

2. **Install dependencies**:
```bash
pip install -r requirements.txt
```

3. **Generate sample data** (for testing):
```bash
python generate_sample_data.py
```

4. **Run analysis**:
```bash
python main.py
```

### Basic Usage

```bash
# Analyze all configured tickers
python main.py

# Analyze a single ticker
python main.py --ticker AAPL

# Use custom configuration
python main.py --config my_config.json

# Skip chart generation (faster)
python main.py --no-charts

# Verbose output
python main.py --verbose
```

## 📁 Project Structure

```
ema-slope-analyzer/
├── main.py                    # Main application entry point
├── config/
│   └── config.json           # Configuration parameters
├── src/
│   ├── __init__.py
│   ├── data_handler.py       # Data loading and validation
│   ├── ema_calculator.py     # EMA and slope calculations
│   ├── risk_classifier.py    # Risk assessment logic
│   ├── charts.py             # Visualization generation
│   └── report_generator.py   # Report and export functions
├── data/                     # Price data CSV files
├── output/                   # Generated charts and reports
├── requirements.txt          # Python dependencies
├── generate_sample_data.py   # Sample data generator
└── README.md
```

## ⚙️ Configuration

The application uses a JSON configuration file (`config/config.json`) with the following structure:

```json
{
  "analysis_settings": {
    "ema_length": 50,           # EMA calculation period
    "lookback": 10,             # Periods for regression analysis
    "update_frequency": "daily", # Analysis frequency
    "projection_horizon": 15    # Risk assessment horizon (days)
  },
  "data_settings": {
    "tickers": ["AAPL", "MSFT", "GOOGL", "TSLA", "SPY"],
    "data_source_type": "csv",
    "data_directory": "data",
    "price_column": "close",
    "date_column": "date"
  },
  "output_settings": {
    "output_directory": "output",
    "generate_charts": true,
    "generate_reports": true,
    "chart_format": "png",
    "chart_dpi": 300
  }
}
```

### Key Parameters

- **ema_length**: Number of periods for EMA calculation (default: 50)
- **lookback**: Recent slope values used for linear regression (default: 10)  
- **projection_horizon**: Days ahead to assess risk levels (default: 15)
- **tickers**: List of stock symbols to analyze

## 📊 Data Format

Price data should be in CSV format with the following columns:

```csv
date,open,high,low,close,volume
2023-01-01,100.0,102.0,99.0,101.0,1000000
2023-01-02,101.0,103.0,100.5,102.5,1200000
...
```

- **date**: Date in YYYY-MM-DD format
- **close**: Closing price (used for EMA calculation)
- Other OHLC columns are optional but recommended

## 🔬 Analysis Methodology

### 1. EMA Calculation
```
EMA_t = α × P_t + (1-α) × EMA_{t-1}
where α = 2/(EMA_length + 1)
```

### 2. Slope Calculation  
```
slope_t = EMA_t - EMA_{t-1}
```

### 3. Inflection Forecasting
- Uses linear regression on recent slope values
- Solves for when slope = 0: `k = -a/b`
- Projects future inflection points

### 4. Risk Classification

| Risk Level | Criteria |
|------------|----------|
| **Low** | Positive slope AND inflection > projection_horizon |
| **Medium** | Positive slope AND inflection ≤ projection_horizon |  
| **High** | Negative slope OR imminent inflection |

## 📈 Outputs

### Charts Generated
1. **Price & EMA Chart**: Price series with EMA overlay and risk indicator
2. **Slope Analysis**: Slope trends with regression line and inflection forecast
3. **Risk Dashboard**: Comprehensive multi-panel analysis view
4. **Multi-Ticker Summary**: Comparative analysis across tickers

### Reports Generated
1. **Individual Analysis Reports**: Detailed CSV for each ticker
2. **Summary Report**: Cross-ticker risk and metrics summary
3. **Risk Alerts**: High-priority warnings and recommendations
4. **Historical Tracking**: Time-series analysis history
5. **Configuration Snapshots**: Reproducibility documentation

## 🔧 Advanced Usage

### Custom Analysis
```python
from src import DataHandler, calculate_ema_analysis, analyze_risk_profile

# Load data
handler = DataHandler()
prices = handler.get_price_series('AAPL')

# Perform analysis
analysis = calculate_ema_analysis(prices, ema_length=50, lookback=10)
risk = analyze_risk_profile(analysis, projection_horizon=15)

print(f"Risk Level: {risk['risk_level'].value}")
print(f"Inflection Days: {analysis['inflection_days']:.1f}")
```

### Batch Processing
```bash
# Process multiple tickers with custom settings
python main.py --config batch_config.json --output batch_results/
```

### Historical Analysis
The application automatically maintains historical tracking in `output/historical_tracking.csv` for trend analysis over time.

## 🎨 Visualization Features

- **Interactive Charts**: High-resolution PNG/PDF export
- **Risk Color Coding**: Green (Low), Yellow (Medium), Red (High)  
- **Regression Lines**: Visual inflection point forecasting
- **Multi-Panel Dashboards**: Comprehensive analysis views
- **Customizable Styling**: Configurable colors and formatting

## 🔍 Troubleshooting

### Common Issues

1. **Missing Data**: 
   - Ensure CSV files exist in the data directory
   - Run `python generate_sample_data.py` for testing

2. **Import Errors**:
   - Install requirements: `pip install -r requirements.txt`
   - Check Python version (3.7+ recommended)

3. **Insufficient Data**:
   - Ensure at least `ema_length + lookback` data points
   - Default minimum: 60 data points

4. **Chart Generation Fails**:
   - Use `--no-charts` flag to skip visualization
   - Check matplotlib backend compatibility

### Logging
Application logs are written to `ema_analyzer.log` and console. Use `--verbose` for detailed output.

## 🔮 Future Enhancements

- Multi-timeframe analysis (daily, weekly, monthly)
- Monte Carlo simulation for probabilistic forecasting  
- Integration with real-time data APIs
- Web-based dashboard interface
- Email/Slack alert notifications
- Portfolio-level risk aggregation

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📞 Support

For questions, issues, or feature requests, please:
1. Check the troubleshooting section above
2. Review existing issues in the repository
3. Create a new issue with detailed information

---

**Disclaimer**: This tool is for educational and research purposes only. It does not constitute financial advice. Always conduct your own research and consult with financial professionals before making investment decisions.