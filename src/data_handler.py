"""
Data Handler Module

This module provides functions for loading and processing financial data
from various sources (CSV files, APIs) for EMA slope analysis.
"""

import pandas as pd
import numpy as np
import yfinance as yf
from pathlib import Path
from typing import Dict, List, Optional, Union, Tuple
import os
from datetime import datetime, timedelta
import logging

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class DataHandler:
    """Handle loading and processing of financial data."""
    
    def __init__(self, data_directory: str = "data", 
                 date_column: str = "date",
                 price_column: str = "close",
                 data_source_type: str = "csv",
                 yahoo_settings: Optional[Dict] = None):
        """
        Initialize DataHandler.
        
        Args:
            data_directory: Directory containing data files
            date_column: Name of date column in CSV files
            price_column: Name of price column to use for analysis
            data_source_type: Data source type ('csv' or 'yahoo')
            yahoo_settings: Settings for Yahoo Finance API
        """
        self.data_directory = Path(data_directory)
        self.date_column = date_column
        self.price_column = price_column
        self.data_source_type = data_source_type
        self.yahoo_settings = yahoo_settings or {}
        self.loaded_data = {}
    
    def load_ticker_data(self, ticker: str) -> Optional[pd.DataFrame]:
        """
        Load data for a single ticker from CSV file.
        
        Expected CSV format:
        date,open,high,low,close,volume
        2023-01-01,100.0,102.0,99.0,101.0,1000000
        ...
        
        Args:
            ticker: Stock ticker symbol
            
        Returns:
            DataFrame with processed price data or None if file not found
        """
        csv_file = self.data_directory / f"{ticker}.csv"
        
        if not csv_file.exists():
            logger.warning(f"Data file not found: {csv_file}")
            return None
        
        try:
            df = pd.read_csv(csv_file)
            
            # Validate required columns
            if self.date_column not in df.columns:
                logger.error(f"Date column '{self.date_column}' not found in {csv_file}")
                return None
                
            if self.price_column not in df.columns:
                logger.error(f"Price column '{self.price_column}' not found in {csv_file}")
                return None
            
            # Process date column
            df[self.date_column] = pd.to_datetime(df[self.date_column])
            
            # Sort by date
            df = df.sort_values(self.date_column)
            
            # Set date as index
            df.set_index(self.date_column, inplace=True)
            
            # Remove any duplicate dates (keep last)
            df = df[~df.index.duplicated(keep='last')]
            
            # Validate price data
            if df[self.price_column].isnull().all():
                logger.error(f"All price values are null in {csv_file}")
                return None
            
            logger.info(f"Loaded {len(df)} records for {ticker}")
            return df
            
        except Exception as e:
            logger.error(f"Error loading data for {ticker}: {str(e)}")
            return None
    
    def load_multiple_tickers(self, tickers: List[str]) -> Dict[str, pd.DataFrame]:
        """
        Load data for multiple tickers.
        
        Args:
            tickers: List of ticker symbols
            
        Returns:
            Dictionary mapping ticker symbols to DataFrames
        """
        data = {}
        
        for ticker in tickers:
            df = self.load_ticker_data(ticker)
            if df is not None:
                data[ticker] = df
                self.loaded_data[ticker] = df
        
        logger.info(f"Successfully loaded data for {len(data)} out of {len(tickers)} tickers")
        return data
    
    def fetch_yahoo_data(self, ticker: str, 
                        period: str = "1y",
                        start_date: Optional[str] = None,
                        end_date: Optional[str] = None) -> Optional[pd.DataFrame]:
        """
        Fetch historical data from Yahoo Finance using yfinance.
        
        Args:
            ticker: Stock ticker symbol
            period: Period to download (1d, 5d, 1mo, 3mo, 6mo, 1y, 2y, 5y, 10y, ytd, max)
            start_date: Start date in YYYY-MM-DD format (overrides period)
            end_date: End date in YYYY-MM-DD format
            
        Returns:
            DataFrame with historical price data or None if error
        """
        try:
            logger.info(f"Fetching Yahoo Finance data for {ticker}")
            
            # Create yfinance ticker object
            yf_ticker = yf.Ticker(ticker)
            
            # Download historical data
            if start_date and end_date:
                df = yf_ticker.history(start=start_date, end=end_date)
                logger.info(f"Fetching data from {start_date} to {end_date}")
            elif start_date:
                df = yf_ticker.history(start=start_date)
                logger.info(f"Fetching data from {start_date}")
            else:
                df = yf_ticker.history(period=period)
                logger.info(f"Fetching data for period: {period}")
            
            if df.empty:
                logger.error(f"No data returned for ticker {ticker}")
                return None
            
            # Reset index to make Date a column, then set it back properly
            df.reset_index(inplace=True)
            df.rename(columns={'Date': 'date'}, inplace=True)
            
            # Rename columns to match our expected format
            column_mapping = {
                'Open': 'open',
                'High': 'high', 
                'Low': 'low',
                'Close': 'close',
                'Volume': 'volume'
            }
            df.rename(columns=column_mapping, inplace=True)
            
            # Set date as index
            df['date'] = pd.to_datetime(df['date'])
            df.set_index('date', inplace=True)
            
            # Remove timezone info for consistency
            df.index = df.index.tz_localize(None)
            
            # Sort by date
            df = df.sort_index()
            
            # Remove any rows with null close prices
            df = df.dropna(subset=['close'])
            
            logger.info(f"Successfully fetched {len(df)} records for {ticker}")
            return df
            
        except Exception as e:
            logger.error(f"Error fetching Yahoo Finance data for {ticker}: {str(e)}")
            return None
    
    def load_ticker_data_yahoo(self, ticker: str, **kwargs) -> Optional[pd.DataFrame]:
        """
        Load ticker data from Yahoo Finance (convenience method).
        
        Args:
            ticker: Stock ticker symbol
            **kwargs: Additional arguments for fetch_yahoo_data
            
        Returns:
            DataFrame with historical price data
        """
        return self.fetch_yahoo_data(ticker, **kwargs)
    
    def load_multiple_tickers_yahoo(self, tickers: List[str], **kwargs) -> Dict[str, pd.DataFrame]:
        """
        Load data for multiple tickers from Yahoo Finance.
        
        Args:
            tickers: List of ticker symbols
            **kwargs: Additional arguments for fetch_yahoo_data
            
        Returns:
            Dictionary mapping ticker symbols to DataFrames
        """
        data = {}
        
        for ticker in tickers:
            df = self.fetch_yahoo_data(ticker, **kwargs)
            if df is not None:
                data[ticker] = df
                self.loaded_data[ticker] = df
        
        logger.info(f"Successfully loaded Yahoo Finance data for {len(data)} out of {len(tickers)} tickers")
        return data
    
    def get_price_series(self, ticker: str, 
                        start_date: Optional[str] = None,
                        end_date: Optional[str] = None) -> Optional[pd.Series]:
        """
        Get price series for a ticker with optional date filtering.
        
        Args:
            ticker: Stock ticker symbol
            start_date: Start date in 'YYYY-MM-DD' format (optional)
            end_date: End date in 'YYYY-MM-DD' format (optional)
            
        Returns:
            Pandas Series of prices or None if not available
        """
        if ticker not in self.loaded_data:
            # Load data based on configured source type
            if self.data_source_type.lower() == "yahoo":
                df = self.fetch_yahoo_data(ticker, **self.yahoo_settings)
            else:
                df = self.load_ticker_data(ticker)
            
            if df is None:
                return None
            self.loaded_data[ticker] = df
        
        df = self.loaded_data[ticker]
        prices = df[self.price_column]
        
        # Apply date filtering if specified
        if start_date or end_date:
            if start_date:
                start_date = pd.to_datetime(start_date)
                prices = prices[prices.index >= start_date]
            
            if end_date:
                end_date = pd.to_datetime(end_date)
                prices = prices[prices.index <= end_date]
        
        return prices.dropna()
    
    def validate_data_quality(self, ticker: str, min_periods: int = 100) -> Dict[str, any]:
        """
        Validate data quality for a ticker.
        
        Args:
            ticker: Stock ticker symbol
            min_periods: Minimum number of data points required
            
        Returns:
            Dictionary with validation results
        """
        validation_results = {
            'ticker': ticker,
            'valid': False,
            'total_records': 0,
            'null_prices': 0,
            'date_range': None,
            'issues': []
        }
        
        prices = self.get_price_series(ticker)
        
        if prices is None:
            validation_results['issues'].append("Could not load price data")
            return validation_results
        
        validation_results['total_records'] = len(prices)
        validation_results['null_prices'] = prices.isnull().sum()
        
        if len(prices) > 0:
            validation_results['date_range'] = (
                prices.index.min().strftime('%Y-%m-%d'),
                prices.index.max().strftime('%Y-%m-%d')
            )
        
        # Check minimum periods
        if len(prices) < min_periods:
            validation_results['issues'].append(
                f"Insufficient data: {len(prices)} records (minimum: {min_periods})")
        
        # Check for null values
        if validation_results['null_prices'] > 0:
            validation_results['issues'].append(
                f"Contains {validation_results['null_prices']} null price values")
        
        # Check for non-positive prices
        if (prices <= 0).any():
            validation_results['issues'].append("Contains non-positive price values")
        
        # Check for extreme price changes (potential data errors)
        if len(prices) > 1:
            price_changes = prices.pct_change().abs()
            extreme_changes = (price_changes > 0.5).sum()  # >50% daily change
            if extreme_changes > 0:
                validation_results['issues'].append(
                    f"Contains {extreme_changes} extreme price changes (>50%)")
        
        # Data is valid if no issues found
        validation_results['valid'] = len(validation_results['issues']) == 0
        
        return validation_results
    
    def get_data_summary(self, tickers: List[str] = None) -> pd.DataFrame:
        """
        Get summary statistics for loaded data.
        
        Args:
            tickers: List of tickers to summarize (None for all loaded)
            
        Returns:
            DataFrame with summary statistics
        """
        if tickers is None:
            tickers = list(self.loaded_data.keys())
        
        summary_data = []
        
        for ticker in tickers:
            prices = self.get_price_series(ticker)
            
            if prices is not None and len(prices) > 0:
                summary_data.append({
                    'ticker': ticker,
                    'records': len(prices),
                    'start_date': prices.index.min().strftime('%Y-%m-%d'),
                    'end_date': prices.index.max().strftime('%Y-%m-%d'),
                    'min_price': prices.min(),
                    'max_price': prices.max(),
                    'latest_price': prices.iloc[-1],
                    'avg_price': prices.mean(),
                    'price_std': prices.std(),
                    'null_values': prices.isnull().sum()
                })
        
        return pd.DataFrame(summary_data)
    
    def save_processed_data(self, ticker: str, data: pd.DataFrame, 
                           output_dir: str = "output") -> str:
        """
        Save processed data to CSV file.
        
        Args:
            ticker: Stock ticker symbol
            data: Processed DataFrame to save
            output_dir: Output directory
            
        Returns:
            Path to saved file
        """
        output_path = Path(output_dir)
        output_path.mkdir(exist_ok=True)
        
        filename = f"{ticker}_processed.csv"
        filepath = output_path / filename
        
        data.to_csv(filepath)
        logger.info(f"Saved processed data to {filepath}")
        
        return str(filepath)


def generate_sample_data(ticker: str, days: int = 252, 
                        start_price: float = 100.0,
                        volatility: float = 0.02,
                        trend: float = 0.0005,
                        output_dir: str = "data") -> str:
    """
    Generate sample price data for testing.
    
    Args:
        ticker: Stock ticker symbol
        days: Number of days of data to generate
        start_price: Starting price
        volatility: Daily volatility (standard deviation)
        trend: Daily trend (mean return)
        output_dir: Directory to save generated data
        
    Returns:
        Path to generated CSV file
    """
    # Generate dates
    end_date = datetime.now()
    dates = pd.date_range(end=end_date, periods=days, freq='D')
    
    # Generate price series using geometric Brownian motion
    np.random.seed(42)  # For reproducible results
    returns = np.random.normal(trend, volatility, days)
    
    # Calculate cumulative prices
    prices = [start_price]
    for i in range(1, days):
        new_price = prices[-1] * (1 + returns[i])
        prices.append(max(new_price, 0.01))  # Ensure positive prices
    
    # Create OHLC data (simplified)
    data = []
    for i, (date, price) in enumerate(zip(dates, prices)):
        # Generate realistic OHLC from close price
        volatility_factor = np.random.uniform(0.5, 1.5)
        daily_range = price * volatility * volatility_factor
        
        high = price + np.random.uniform(0, daily_range)
        low = max(price - np.random.uniform(0, daily_range), 0.01)
        open_price = low + np.random.uniform(0, high - low)
        
        # Ensure OHLC relationships are valid
        high = max(high, open_price, price)
        low = min(low, open_price, price)
        
        volume = int(np.random.uniform(500000, 2000000))
        
        data.append({
            'date': date.strftime('%Y-%m-%d'),
            'open': round(open_price, 2),
            'high': round(high, 2),
            'low': round(low, 2),
            'close': round(price, 2),
            'volume': volume
        })
    
    # Save to CSV
    df = pd.DataFrame(data)
    output_path = Path(output_dir)
    output_path.mkdir(exist_ok=True)
    
    csv_file = output_path / f"{ticker}.csv"
    df.to_csv(csv_file, index=False)
    
    logger.info(f"Generated {days} days of sample data for {ticker}: {csv_file}")
    return str(csv_file)