"""
EMA Slope Analyzer Package

A comprehensive tool for analyzing Exponential Moving Average (EMA) slope trends,
forecasting inflection points, and assessing market risk levels.
"""

__version__ = "1.0.0"
__author__ = "EMA Slope Analyzer"
__description__ = "EMA Slope Analysis & Inflection Forecast Tool"

from .data_handler import DataHandler, generate_sample_data
from .ema_calculator import (
    compute_ema,
    compute_slope, 
    forecast_inflection,
    calculate_ema_analysis
)
from .risk_classifier import (
    RiskLevel,
    classify_risk,
    analyze_risk_profile,
    get_risk_recommendations
)
from .charts import ChartGenerator
from .report_generator import ReportGenerator

__all__ = [
    'DataHandler',
    'generate_sample_data',
    'compute_ema',
    'compute_slope',
    'forecast_inflection', 
    'calculate_ema_analysis',
    'RiskLevel',
    'classify_risk',
    'analyze_risk_profile',
    'get_risk_recommendations',
    'ChartGenerator',
    'ReportGenerator'
]