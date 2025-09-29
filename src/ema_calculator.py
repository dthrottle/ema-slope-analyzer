"""
EMA Calculator Module

This module provides functions for calculating Exponential Moving Averages (EMA),
slope calculations, and inflection point forecasting using linear regression.
"""

import numpy as np
import pandas as pd
from typing import Tuple, Optional, Union


def compute_ema(prices: pd.Series, length: int = 50) -> pd.Series:
    """
    Calculate Exponential Moving Average (EMA) for a price series.
    
    Formula: EMA_t = α * P_t + (1-α) * EMA_{t-1}
    Where α = 2 / (length + 1)
    
    Args:
        prices: Pandas Series of price data
        length: Number of periods for EMA calculation (default: 50)
        
    Returns:
        Pandas Series containing EMA values
    """
    if len(prices) < length:
        raise ValueError(f"Price series length ({len(prices)}) is less than EMA length ({length})")
    
    return prices.ewm(span=length, adjust=False).mean()


def compute_slope(ema_series: pd.Series) -> pd.Series:
    """
    Calculate the slope of EMA series (first difference).
    
    Formula: slope_t = EMA_t - EMA_{t-1}
    
    Args:
        ema_series: Pandas Series of EMA values
        
    Returns:
        Pandas Series containing slope values
    """
    return ema_series.diff()


def forecast_inflection(slope_series: pd.Series, lookback: int = 10) -> Tuple[float, float, float]:
    """
    Forecast when the slope may turn negative using linear regression.
    
    Uses the last 'lookback' slope values to fit a linear regression:
    slope_forecast(k) = a + b*k
    
    Solves for k where slope = 0: k = -a/b
    
    Args:
        slope_series: Pandas Series of slope values
        lookback: Number of most recent slope values for regression (default: 10)
        
    Returns:
        Tuple containing:
        - inflection_days: Days until slope turns negative (float('inf') if not predicted)
        - regression_slope: The slope coefficient 'b' from linear regression
        - regression_intercept: The intercept coefficient 'a' from linear regression
    """
    if len(slope_series) < lookback:
        return float('inf'), 0.0, 0.0
    
    # Get the last 'lookback' slope values, excluding NaN
    recent_slopes = slope_series.dropna().tail(lookback)
    
    if len(recent_slopes) < 2:
        return float('inf'), 0.0, 0.0
    
    # Create x values (time indices)
    x = np.arange(len(recent_slopes))
    y = recent_slopes.values
    
    # Fit linear regression
    try:
        coefficients = np.polyfit(x, y, 1)
        regression_slope, regression_intercept = coefficients
        
        # Calculate when slope will cross zero
        if regression_slope == 0:
            inflection_days = float('inf')
        else:
            # Solve for x when y = 0: 0 = a + b*x => x = -a/b
            k = -regression_intercept / regression_slope
            # k is relative to the end of our lookback period
            inflection_days = k if k > 0 else float('inf')
            
    except (np.linalg.LinAlgError, np.RankWarning):
        # Handle edge cases where regression fails
        inflection_days = float('inf')
        regression_slope = 0.0
        regression_intercept = 0.0
    
    return inflection_days, regression_slope, regression_intercept


def get_regression_line(slope_series: pd.Series, lookback: int = 10, 
                       extend_periods: int = 20) -> Tuple[np.ndarray, np.ndarray]:
    """
    Generate regression line data for visualization.
    
    Args:
        slope_series: Pandas Series of slope values
        lookback: Number of recent slope values for regression
        extend_periods: Number of periods to extend the regression line forward
        
    Returns:
        Tuple of (x_values, y_values) for plotting the regression line
    """
    if len(slope_series) < lookback:
        return np.array([]), np.array([])
    
    recent_slopes = slope_series.dropna().tail(lookback)
    
    if len(recent_slopes) < 2:
        return np.array([]), np.array([])
    
    # Get regression coefficients
    _, regression_slope, regression_intercept = forecast_inflection(slope_series, lookback)
    
    # Create extended x values
    start_idx = len(slope_series) - lookback
    end_idx = len(slope_series) + extend_periods
    x_values = np.arange(start_idx, end_idx)
    
    # Calculate y values using regression equation
    # Adjust for the fact that our regression was fit on indices 0 to lookback-1
    x_adjusted = x_values - start_idx
    y_values = regression_intercept + regression_slope * x_adjusted
    
    return x_values, y_values


def calculate_rolling_slope_analysis(prices: pd.Series, ema_length: int = 50, 
                                    lookback: int = 10, analysis_interval: int = 10) -> pd.DataFrame:
    """
    Perform rolling slope analysis at specified intervals throughout the time series.
    
    Args:
        prices: Pandas Series of price data with DatetimeIndex
        ema_length: EMA calculation period
        lookback: Lookback period for regression analysis
        analysis_interval: Interval (in days) between slope analyses
        
    Returns:
        DataFrame containing rolling analysis results with columns:
        - date: Analysis date
        - price: Price at analysis date
        - ema: EMA value at analysis date
        - current_slope: Slope at analysis date
        - inflection_days: Forecasted days until negative slope
        - regression_slope: Linear regression slope coefficient
        - regression_intercept: Linear regression intercept
    """
    # Calculate EMA and slope for entire series
    ema = compute_ema(prices, ema_length)
    slope = compute_slope(ema)
    
    # Determine analysis points
    min_required_periods = ema_length + lookback
    if len(prices) < min_required_periods:
        raise ValueError(f"Insufficient data: need at least {min_required_periods} periods")
    
    # Start analysis after we have enough data for EMA and lookback
    start_idx = min_required_periods - 1
    analysis_points = []
    
    # Generate analysis points at specified intervals
    for i in range(start_idx, len(prices), analysis_interval):
        analysis_date = prices.index[i]
        
        # Get data up to this point
        current_prices = prices.iloc[:i+1]
        current_ema = ema.iloc[:i+1]
        current_slope = slope.iloc[:i+1]
        
        # Forecast inflection based on data up to this point
        inflection_days, reg_slope, reg_intercept = forecast_inflection(current_slope, lookback)
        
        # Get current values
        current_slope_value = current_slope.dropna().iloc[-1] if len(current_slope.dropna()) > 0 else 0.0
        
        analysis_points.append({
            'date': analysis_date,
            'price': current_prices.iloc[-1],
            'ema': current_ema.iloc[-1],
            'current_slope': current_slope_value,
            'inflection_days': inflection_days,
            'regression_slope': reg_slope,
            'regression_intercept': reg_intercept
        })
    
    return pd.DataFrame(analysis_points)


def calculate_ema_analysis(prices: pd.Series, ema_length: int = 50, 
                          lookback: int = 10) -> dict:
    """
    Perform complete EMA analysis including slope and inflection forecast.
    
    Args:
        prices: Pandas Series of price data
        ema_length: EMA calculation period
        lookback: Lookback period for regression analysis
        
    Returns:
        Dictionary containing:
        - ema: EMA series
        - slope: Slope series  
        - current_slope: Most recent slope value
        - inflection_days: Forecasted days until negative slope
        - regression_slope: Linear regression slope coefficient
        - regression_intercept: Linear regression intercept
    """
    # Calculate EMA
    ema = compute_ema(prices, ema_length)
    
    # Calculate slope
    slope = compute_slope(ema)
    
    # Forecast inflection
    inflection_days, reg_slope, reg_intercept = forecast_inflection(slope, lookback)
    
    # Get current slope (most recent non-NaN value)
    current_slope = slope.dropna().iloc[-1] if len(slope.dropna()) > 0 else 0.0
    
    return {
        'ema': ema,
        'slope': slope,
        'current_slope': current_slope,
        'inflection_days': inflection_days,
        'regression_slope': reg_slope,
        'regression_intercept': reg_intercept
    }