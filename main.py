#!/usr/bin/env python3
"""
EMA Slope Analyzer - Main Application

A standalone application for analyzing EMA slope trends and forecasting
inflection points for risk assessment and strategy planning.

Usage:
    python main.py [options]
    
Options:
    --config CONFIG_FILE    Path to configuration file (default: config/config.json)
    --ticker TICKER         Analyze single ticker (overrides config)
    --output OUTPUT_DIR     Output directory (default: output)
    --no-charts            Skip chart generation
    --no-reports           Skip report generation
    --verbose              Enable verbose logging
"""

import argparse
import json
import logging
import sys
from pathlib import Path
from datetime import datetime, timezone
from typing import Dict, List, Any, Optional

# Import our modules  
from src.data_handler import DataHandler, generate_sample_data
from src.ema_calculator import calculate_ema_analysis, calculate_rolling_slope_analysis
from src.risk_classifier import analyze_risk_profile, get_risk_recommendations
from src.charts import ChartGenerator
from src.report_generator import ReportGenerator

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('ema_analyzer.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)


class EMAAnalyzer:
    """Main EMA Slope Analyzer application."""
    
    def __init__(self, config_path: str = "config/config.json"):
        """
        Initialize the EMA Analyzer.
        
        Args:
            config_path: Path to configuration file
        """
        self.config = self.load_configuration(config_path)
        self.data_handler = None
        self.chart_generator = None
        self.report_generator = None
        self.results = {}
        
        self._setup_components()
    
    def load_configuration(self, config_path: str) -> Dict[str, Any]:
        """Load configuration from JSON file."""
        try:
            with open(config_path, 'r') as f:
                config = json.load(f)
            logger.info(f"Loaded configuration from {config_path}")
            return config
        except FileNotFoundError:
            logger.error(f"Configuration file not found: {config_path}")
            raise
        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON in configuration file: {e}")
            raise
    
    def _setup_components(self):
        """Initialize application components."""
        # Data handler
        data_settings = self.config.get('data_settings', {})
        self.data_handler = DataHandler(
            data_directory=data_settings.get('data_directory', 'data'),
            date_column=data_settings.get('date_column', 'date'),
            price_column=data_settings.get('price_column', 'close'),
            data_source_type=data_settings.get('data_source_type', 'csv'),
            yahoo_settings=data_settings.get('yahoo_settings', {})
        )
        
        # Chart generator
        if self.config.get('output_settings', {}).get('generate_charts', True):
            viz_settings = self.config.get('visualization_settings', {})
            output_settings = self.config.get('output_settings', {})
            
            self.chart_generator = ChartGenerator(
                figure_size=tuple(viz_settings.get('figure_size', [12, 8])),
                dpi=output_settings.get('chart_dpi', 300),
                output_format=output_settings.get('chart_format', 'png'),
                risk_colors=viz_settings.get('risk_colors', {})
            )
        
        # Report generator
        if self.config.get('output_settings', {}).get('generate_reports', True):
            output_dir = self.config.get('output_settings', {}).get('output_directory', 'output')
            self.report_generator = ReportGenerator(output_dir)
    
    def analyze_ticker(self, ticker: str) -> Dict[str, Any]:
        """
        Perform complete analysis for a single ticker.
        
        Args:
            ticker: Stock ticker symbol
            
        Returns:
            Dictionary containing analysis results
        """
        logger.info(f"Starting analysis for {ticker}")
        
        try:
            # Load price data
            prices = self.data_handler.get_price_series(ticker)
            if prices is None or len(prices) == 0:
                logger.error(f"No price data available for {ticker}")
                return None
            
            # Validate data quality
            analysis_settings = self.config.get('analysis_settings', {})
            min_periods = analysis_settings.get('ema_length', 50) + analysis_settings.get('lookback', 10)
            
            validation = self.data_handler.validate_data_quality(ticker, min_periods)
            if not validation['valid']:
                logger.warning(f"Data quality issues for {ticker}: {validation['issues']}")
            
            # Perform EMA analysis
            ema_length = analysis_settings.get('ema_length', 50)
            lookback = analysis_settings.get('lookback', 10)
            analysis_interval = analysis_settings.get('slope_analysis_interval', 10)
            
            # Perform rolling slope analysis
            rolling_analysis = calculate_rolling_slope_analysis(
                prices, ema_length, lookback, analysis_interval
            )
            
            # Also perform traditional single-point analysis for backward compatibility
            analysis_results = calculate_ema_analysis(prices, ema_length, lookback)
            
            # Perform risk analysis on the most recent analysis point
            projection_horizon = analysis_settings.get('projection_horizon', 15)
            risk_thresholds = self.config.get('risk_thresholds', {})
            
            risk_analysis = analyze_risk_profile(
                analysis_results,
                projection_horizon,
                risk_thresholds.get('low_risk_min_horizon', 10)
            )
            
            # Add recommendations
            risk_analysis['recommendations'] = get_risk_recommendations(
                risk_analysis['risk_level'],
                risk_analysis['current_slope'],
                risk_analysis['inflection_days']
            )
            
            logger.info(f"Analysis completed for {ticker} - Risk Level: {risk_analysis['risk_level'].value}")
            
            return {
                'ticker': ticker,
                'analysis': analysis_results,
                'rolling_analysis': rolling_analysis,
                'risk_analysis': risk_analysis,
                'prices': prices,
                'validation': validation
            }
            
        except Exception as e:
            logger.error(f"Error analyzing {ticker}: {str(e)}")
            return None
    
    def analyze_multiple_tickers(self, tickers: List[str]) -> Dict[str, Dict]:
        """
        Analyze multiple tickers.
        
        Args:
            tickers: List of ticker symbols
            
        Returns:
            Dictionary mapping tickers to analysis results
        """
        results = {}
        
        for ticker in tickers:
            result = self.analyze_ticker(ticker)
            if result is not None:
                results[ticker] = result
        
        self.results = results
        return results
    
    def generate_visualizations(self, results: Dict[str, Dict] = None) -> List[str]:
        """
        Generate all visualizations.
        
        Args:
            results: Analysis results (uses self.results if None)
            
        Returns:
            List of generated chart file paths
        """
        if self.chart_generator is None:
            logger.info("Chart generation disabled")
            return []
        
        if results is None:
            results = self.results
        
        if not results:
            logger.warning("No results available for visualization")
            return []
        
        chart_paths = []
        timestamp = datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')
        
        try:
            # Generate individual ticker charts
            for ticker, result in results.items():
                logger.info(f"Generating charts for {ticker}")
                
                # Price and EMA chart
                fig1 = self.chart_generator.create_price_ema_chart(
                    result['prices'],
                    result['analysis']['ema'],
                    ticker,
                    result['risk_analysis']['risk_level']
                )
                
                path1 = self.chart_generator.save_chart(
                    fig1, f"{ticker}_price_ema_{timestamp}"
                )
                chart_paths.append(path1)
                
                # Slope analysis chart
                fig2 = self.chart_generator.create_slope_analysis_chart(
                    result['analysis']['slope'],
                    ticker,
                    result['analysis']['regression_slope'],
                    result['analysis']['regression_intercept'],
                    result['analysis']['inflection_days']
                )
                
                path2 = self.chart_generator.save_chart(
                    fig2, f"{ticker}_slope_analysis_{timestamp}"
                )
                chart_paths.append(path2)
                
                # Risk dashboard
                fig3 = self.chart_generator.create_risk_dashboard(
                    result['analysis'],
                    result['risk_analysis'],
                    ticker
                )
                
                path3 = self.chart_generator.save_chart(
                    fig3, f"{ticker}_risk_dashboard_{timestamp}"
                )
                chart_paths.append(path3)
            
            # Generate multi-ticker summary if multiple tickers
            if len(results) > 1:
                logger.info("Generating multi-ticker summary chart")
                fig4 = self.chart_generator.create_multi_ticker_summary(results)
                path4 = self.chart_generator.save_chart(
                    fig4, f"multi_ticker_summary_{timestamp}"
                )
                chart_paths.append(path4)
            
            logger.info(f"Generated {len(chart_paths)} charts")
            
        except Exception as e:
            logger.error(f"Error generating visualizations: {str(e)}")
        
        return chart_paths
    
    def generate_reports(self, results: Dict[str, Dict] = None) -> List[str]:
        """
        Generate all reports.
        
        Args:
            results: Analysis results (uses self.results if None)
            
        Returns:
            List of generated report file paths
        """
        if self.report_generator is None:
            logger.info("Report generation disabled")
            return []
        
        if results is None:
            results = self.results
        
        if not results:
            logger.warning("No results available for reporting")
            return []
        
        report_paths = []
        timestamp = datetime.now(timezone.utc)
        
        try:
            # Generate individual ticker reports
            for ticker, result in results.items():
                # Generate traditional analysis report
                path = self.report_generator.generate_analysis_report(
                    ticker,
                    result['analysis'],
                    result['risk_analysis'],
                    result['prices'],
                    timestamp
                )
                report_paths.append(path)
                
                # Generate rolling analysis report if available
                if 'rolling_analysis' in result:
                    rolling_path = self.report_generator.generate_rolling_analysis_report(
                        ticker,
                        result['rolling_analysis'],
                        timestamp
                    )
                    report_paths.append(rolling_path)
            
            # Generate summary report
            summary_path = self.report_generator.generate_summary_report(results, timestamp)
            report_paths.append(summary_path)
            
            # Generate risk alerts if any
            alert_path = self.report_generator.generate_risk_alert_report(results, timestamp=timestamp)
            if alert_path:
                report_paths.append(alert_path)
            
            # Update historical tracking
            historical_path = self.report_generator.update_historical_tracking(results, timestamp)
            report_paths.append(historical_path)
            
            # Export configuration snapshot
            config_path = self.report_generator.export_configuration_snapshot(self.config, timestamp)
            report_paths.append(config_path)
            
            logger.info(f"Generated {len(report_paths)} reports")
            
        except Exception as e:
            logger.error(f"Error generating reports: {str(e)}")
        
        return report_paths
    
    def run_analysis(self, tickers: List[str] = None) -> Dict[str, Any]:
        """
        Run complete analysis workflow.
        
        Args:
            tickers: List of tickers to analyze (uses config if None)
            
        Returns:
            Dictionary with analysis summary
        """
        if tickers is None:
            tickers = self.config.get('data_settings', {}).get('tickers', [])
        
        if not tickers:
            logger.error("No tickers specified for analysis")
            return {}
        
        logger.info(f"Starting EMA slope analysis for tickers: {', '.join(tickers)}")
        
        # Perform analysis
        results = self.analyze_multiple_tickers(tickers)
        
        if not results:
            logger.error("No successful analyses completed")
            return {}
        
        # Generate outputs
        chart_paths = self.generate_visualizations(results)
        report_paths = self.generate_reports(results)
        
        # Prepare summary
        summary = {
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'analyzed_tickers': list(results.keys()),
            'total_tickers_requested': len(tickers),
            'successful_analyses': len(results),
            'generated_charts': len(chart_paths),
            'generated_reports': len(report_paths),
            'chart_paths': chart_paths,
            'report_paths': report_paths,
            'risk_summary': {}
        }
        
        # Add risk summary
        for risk_level in ['High', 'Medium', 'Low']:
            count = sum(1 for r in results.values() 
                       if r['risk_analysis']['risk_level'].value == risk_level)
            summary['risk_summary'][risk_level] = count
        
        logger.info(f"Analysis completed successfully for {len(results)} tickers")
        logger.info(f"Risk summary: {summary['risk_summary']}")
        
        return summary


def create_sample_data_if_missing(config: Dict[str, Any]):
    """Create sample data files if they don't exist."""
    data_settings = config.get('data_settings', {})
    data_dir = data_settings.get('data_directory', 'data')
    tickers = data_settings.get('tickers', ['AAPL', 'MSFT', 'GOOGL', 'TSLA', 'SPY'])
    
    data_path = Path(data_dir)
    data_path.mkdir(exist_ok=True)
    
    for ticker in tickers:
        csv_file = data_path / f"{ticker}.csv"
        if not csv_file.exists():
            logger.info(f"Generating sample data for {ticker}")
            generate_sample_data(ticker, days=300, output_dir=data_dir)


def main():
    """Main application entry point."""
    parser = argparse.ArgumentParser(description='EMA Slope Analyzer')
    parser.add_argument('--config', default='config/config.json',
                       help='Configuration file path')
    parser.add_argument('--ticker', help='Analyze single ticker')
    parser.add_argument('--output', help='Output directory')
    parser.add_argument('--no-charts', action='store_true',
                       help='Skip chart generation')
    parser.add_argument('--no-reports', action='store_true',
                       help='Skip report generation')
    parser.add_argument('--verbose', action='store_true',
                       help='Enable verbose logging')
    
    args = parser.parse_args()
    
    # Set logging level
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    try:
        # Initialize analyzer
        analyzer = EMAAnalyzer(args.config)
        
        # Override configuration with command line arguments
        if args.output:
            analyzer.config['output_settings']['output_directory'] = args.output
        
        if args.no_charts:
            analyzer.config['output_settings']['generate_charts'] = False
            analyzer.chart_generator = None
        
        if args.no_reports:
            analyzer.config['output_settings']['generate_reports'] = False
            analyzer.report_generator = None
        
        # Create sample data if missing
        create_sample_data_if_missing(analyzer.config)
        
        # Determine tickers to analyze
        tickers = None
        if args.ticker:
            tickers = [args.ticker.upper()]
        
        # Run analysis
        summary = analyzer.run_analysis(tickers)
        
        if summary:
            print("\n" + "="*50)
            print("EMA SLOPE ANALYSIS SUMMARY")
            print("="*50)
            print(f"Analysis completed at: {summary['timestamp']}")
            print(f"Tickers analyzed: {', '.join(summary['analyzed_tickers'])}")
            print(f"Success rate: {summary['successful_analyses']}/{summary['total_tickers_requested']}")
            print(f"Generated charts: {summary['generated_charts']}")
            print(f"Generated reports: {summary['generated_reports']}")
            print("\nRisk Distribution:")
            for level, count in summary['risk_summary'].items():
                print(f"  {level} Risk: {count} ticker(s)")
            print(f"\nOutput directory: {analyzer.config['output_settings']['output_directory']}")
            print("="*50)
        else:
            print("Analysis failed. Check logs for details.")
            sys.exit(1)
    
    except Exception as e:
        logger.error(f"Application error: {str(e)}")
        sys.exit(1)


if __name__ == "__main__":
    main()