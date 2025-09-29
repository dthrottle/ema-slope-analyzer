#!/usr/bin/env python3
"""
Generate sample data for EMA Slope Analyzer testing.
"""

import sys
sys.path.append('.')

from src.data_handler import generate_sample_data
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def main():
    """Generate sample data for all configured tickers."""
    tickers = ['AAPL', 'MSFT', 'GOOGL', 'TSLA', 'SPY']
    
    # Different characteristics for each ticker to demonstrate various scenarios
    ticker_configs = {
        'AAPL': {'days': 300, 'start_price': 150.0, 'volatility': 0.025, 'trend': 0.0008},  # Moderate uptrend
        'MSFT': {'days': 300, 'start_price': 300.0, 'volatility': 0.020, 'trend': 0.0005},  # Steady growth
        'GOOGL': {'days': 300, 'start_price': 2500.0, 'volatility': 0.030, 'trend': 0.0003}, # Low growth, high vol
        'TSLA': {'days': 300, 'start_price': 200.0, 'volatility': 0.045, 'trend': -0.0001}, # High vol, slight decline
        'SPY': {'days': 300, 'start_price': 400.0, 'volatility': 0.015, 'trend': 0.0004}   # Market index - stable
    }
    
    for ticker in tickers:
        config = ticker_configs.get(ticker, {})
        logger.info(f"Generating sample data for {ticker} with config: {config}")
        
        file_path = generate_sample_data(
            ticker=ticker,
            days=config.get('days', 300),
            start_price=config.get('start_price', 100.0),
            volatility=config.get('volatility', 0.02),
            trend=config.get('trend', 0.0005),
            output_dir='data'
        )
        
        logger.info(f"Generated: {file_path}")
    
    logger.info("Sample data generation completed!")

if __name__ == "__main__":
    main()