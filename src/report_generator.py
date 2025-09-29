"""
Report Generator Module

This module provides functions for generating various types of reports
from EMA slope analysis results including CSV exports, summaries, and historical tracking.
"""

import pandas as pd
import json
from pathlib import Path
from datetime import datetime, timezone
from typing import Dict, List, Any, Optional
import logging

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ReportGenerator:
    """Generate reports and export analysis results."""
    
    def __init__(self, output_directory: str = "output"):
        """
        Initialize ReportGenerator.
        
        Args:
            output_directory: Directory for output files
        """
        self.output_directory = Path(output_directory)
        self.output_directory.mkdir(exist_ok=True)
    
    def generate_analysis_report(self, ticker: str, 
                               analysis_results: Dict[str, Any],
                               risk_analysis: Dict[str, Any],
                               prices: pd.Series,
                               timestamp: Optional[datetime] = None) -> str:
        """
        Generate comprehensive analysis report for a single ticker.
        
        Args:
            ticker: Stock ticker symbol
            analysis_results: Results from EMA analysis
            risk_analysis: Results from risk analysis
            prices: Original price series
            timestamp: Analysis timestamp (defaults to current time)
            
        Returns:
            Path to generated CSV report
        """
        if timestamp is None:
            timestamp = datetime.now(timezone.utc)
        
        # Prepare data for export
        ema = analysis_results['ema']
        slope = analysis_results['slope']
        
        # Create comprehensive DataFrame
        report_data = pd.DataFrame(index=prices.index)
        report_data['ticker'] = ticker
        report_data['date'] = report_data.index
        report_data['price'] = prices
        report_data['ema'] = ema
        report_data['slope'] = slope
        
        # Add analysis metadata to the last row
        last_idx = report_data.index[-1]
        report_data.loc[last_idx, 'current_slope'] = analysis_results['current_slope']
        report_data.loc[last_idx, 'inflection_days'] = analysis_results['inflection_days']
        report_data.loc[last_idx, 'regression_slope'] = analysis_results['regression_slope']
        report_data.loc[last_idx, 'regression_intercept'] = analysis_results['regression_intercept']
        report_data.loc[last_idx, 'risk_level'] = risk_analysis['risk_level'].value
        report_data.loc[last_idx, 'risk_score'] = risk_analysis['risk_score']
        report_data.loc[last_idx, 'slope_trend'] = risk_analysis['slope_trend']
        report_data.loc[last_idx, 'analysis_timestamp'] = timestamp.isoformat()
        
        # Save to CSV
        filename = f"{ticker}_analysis_{timestamp.strftime('%Y%m%d_%H%M%S')}.csv"
        filepath = self.output_directory / filename
        
        report_data.to_csv(filepath, index=False, float_format='%.6f')
        logger.info(f"Generated analysis report: {filepath}")
        
        return str(filepath)
    
    def generate_rolling_analysis_report(self, ticker: str, 
                                       rolling_analysis: pd.DataFrame,
                                       timestamp: Optional[datetime] = None) -> str:
        """
        Generate rolling slope analysis report showing analysis at intervals.
        
        Args:
            ticker: Stock ticker symbol
            rolling_analysis: DataFrame from calculate_rolling_slope_analysis
            timestamp: Analysis timestamp (defaults to current time)
            
        Returns:
            Path to generated CSV report
        """
        if timestamp is None:
            timestamp = datetime.now(timezone.utc)
        
        # Create comprehensive rolling analysis report
        report_data = rolling_analysis.copy()
        report_data['ticker'] = ticker
        report_data['analysis_timestamp'] = timestamp.isoformat()
        
        # Reorder columns for better readability
        column_order = [
            'ticker', 'date', 'price', 'ema', 'current_slope', 
            'inflection_days', 'regression_slope', 'regression_intercept',
            'analysis_timestamp'
        ]
        report_data = report_data[column_order]
        
        # Save to CSV
        filename = f"{ticker}_rolling_analysis_{timestamp.strftime('%Y%m%d_%H%M%S')}.csv"
        filepath = self.output_directory / filename
        
        report_data.to_csv(filepath, index=False, float_format='%.6f')
        logger.info(f"Generated rolling analysis report: {filepath}")
        
        return str(filepath)
    
    def generate_summary_report(self, results: Dict[str, Dict],
                               timestamp: Optional[datetime] = None) -> str:
        """
        Generate summary report for multiple tickers.
        
        Args:
            results: Dictionary of analysis results for multiple tickers
            timestamp: Analysis timestamp (defaults to current time)
            
        Returns:
            Path to generated CSV summary report
        """
        if timestamp is None:
            timestamp = datetime.now(timezone.utc)
        
        summary_data = []
        
        for ticker, result in results.items():
            analysis = result['analysis']
            risk_analysis = result['risk_analysis']
            
            # Get latest price if available
            latest_price = None
            if 'prices' in result and len(result['prices']) > 0:
                latest_price = result['prices'].iloc[-1]
            elif len(analysis['ema']) > 0:
                latest_price = analysis['ema'].iloc[-1]
            
            summary_data.append({
                'ticker': ticker,
                'analysis_timestamp': timestamp.isoformat(),
                'latest_price': latest_price,
                'current_slope': analysis['current_slope'],
                'inflection_days': analysis['inflection_days'],
                'regression_slope': analysis['regression_slope'],
                'regression_intercept': analysis['regression_intercept'],
                'risk_level': risk_analysis['risk_level'].value,
                'risk_score': risk_analysis['risk_score'],
                'risk_description': risk_analysis['risk_description'],
                'slope_trend': risk_analysis['slope_trend']
            })
        
        # Create DataFrame and save
        summary_df = pd.DataFrame(summary_data)
        
        filename = f"summary_report_{timestamp.strftime('%Y%m%d_%H%M%S')}.csv"
        filepath = self.output_directory / filename
        
        summary_df.to_csv(filepath, index=False, float_format='%.6f')
        logger.info(f"Generated summary report: {filepath}")
        
        return str(filepath)
    
    def generate_risk_alert_report(self, results: Dict[str, Dict],
                                  alert_threshold: float = 15.0,
                                  timestamp: Optional[datetime] = None) -> Optional[str]:
        """
        Generate alert report for high-risk tickers.
        
        Args:
            results: Dictionary of analysis results for multiple tickers
            alert_threshold: Days threshold for alerts (default: 15)
            timestamp: Analysis timestamp (defaults to current time)
            
        Returns:
            Path to generated alert report or None if no alerts
        """
        if timestamp is None:
            timestamp = datetime.now(timezone.utc)
        
        alerts = []
        
        for ticker, result in results.items():
            analysis = result['analysis']
            risk_analysis = result['risk_analysis']
            
            # Check alert conditions
            is_high_risk = risk_analysis['risk_level'].value == 'High'
            near_inflection = (analysis['inflection_days'] != float('inf') and 
                             analysis['inflection_days'] <= alert_threshold)
            negative_slope = analysis['current_slope'] < 0
            
            if is_high_risk or near_inflection or negative_slope:
                alert_reasons = []
                
                if is_high_risk:
                    alert_reasons.append("High risk classification")
                if near_inflection:
                    alert_reasons.append(f"Inflection in {analysis['inflection_days']:.1f} days")
                if negative_slope:
                    alert_reasons.append("Negative slope detected")
                
                alerts.append({
                    'ticker': ticker,
                    'alert_timestamp': timestamp.isoformat(),
                    'risk_level': risk_analysis['risk_level'].value,
                    'risk_score': risk_analysis['risk_score'],
                    'current_slope': analysis['current_slope'],
                    'inflection_days': analysis['inflection_days'],
                    'alert_reasons': '; '.join(alert_reasons),
                    'recommendations': '; '.join(risk_analysis.get('recommendations', []))
                })
        
        if not alerts:
            logger.info("No alerts generated - all tickers within normal parameters")
            return None
        
        # Create alert DataFrame and save
        alerts_df = pd.DataFrame(alerts)
        
        filename = f"risk_alerts_{timestamp.strftime('%Y%m%d_%H%M%S')}.csv"
        filepath = self.output_directory / filename
        
        alerts_df.to_csv(filepath, index=False, float_format='%.6f')
        logger.info(f"Generated risk alert report with {len(alerts)} alerts: {filepath}")
        
        return str(filepath)
    
    def update_historical_tracking(self, results: Dict[str, Dict],
                                  timestamp: Optional[datetime] = None) -> str:
        """
        Update historical tracking file with current analysis results.
        
        Args:
            results: Dictionary of analysis results for multiple tickers
            timestamp: Analysis timestamp (defaults to current time)
            
        Returns:
            Path to updated historical tracking file
        """
        if timestamp is None:
            timestamp = datetime.now(timezone.utc)
        
        historical_file = self.output_directory / "historical_tracking.csv"
        
        # Prepare current data
        current_data = []
        for ticker, result in results.items():
            analysis = result['analysis']
            risk_analysis = result['risk_analysis']
            
            current_data.append({
                'timestamp': timestamp.isoformat(),
                'ticker': ticker,
                'current_slope': analysis['current_slope'],
                'inflection_days': analysis['inflection_days'],
                'regression_slope': analysis['regression_slope'],
                'risk_level': risk_analysis['risk_level'].value,
                'risk_score': risk_analysis['risk_score']
            })
        
        current_df = pd.DataFrame(current_data)
        
        # Load existing data if file exists
        if historical_file.exists():
            try:
                historical_df = pd.read_csv(historical_file)
                # Append new data
                updated_df = pd.concat([historical_df, current_df], ignore_index=True)
            except Exception as e:
                logger.warning(f"Error reading historical file: {e}. Creating new file.")
                updated_df = current_df
        else:
            updated_df = current_df
        
        # Save updated data
        updated_df.to_csv(historical_file, index=False, float_format='%.6f')
        logger.info(f"Updated historical tracking: {historical_file}")
        
        return str(historical_file)
    
    def generate_trend_analysis_report(self, days_back: int = 30) -> Optional[str]:
        """
        Generate trend analysis report from historical data.
        
        Args:
            days_back: Number of days to analyze
            
        Returns:
            Path to trend analysis report or None if insufficient data
        """
        historical_file = self.output_directory / "historical_tracking.csv"
        
        if not historical_file.exists():
            logger.warning("No historical data available for trend analysis")
            return None
        
        try:
            df = pd.read_csv(historical_file)
            df['timestamp'] = pd.to_datetime(df['timestamp'])
            
            # Filter recent data
            cutoff_date = datetime.now(timezone.utc) - pd.Timedelta(days=days_back)
            recent_df = df[df['timestamp'] >= cutoff_date]
            
            if len(recent_df) < 2:
                logger.warning("Insufficient historical data for trend analysis")
                return None
            
            # Analyze trends by ticker
            trend_analysis = []
            
            for ticker in recent_df['ticker'].unique():
                ticker_data = recent_df[recent_df['ticker'] == ticker].sort_values('timestamp')
                
                if len(ticker_data) < 2:
                    continue
                
                # Calculate trends
                slope_trend = ticker_data['current_slope'].iloc[-1] - ticker_data['current_slope'].iloc[0]
                risk_score_trend = ticker_data['risk_score'].iloc[-1] - ticker_data['risk_score'].iloc[0]
                
                # Count risk level changes
                risk_changes = (ticker_data['risk_level'] != ticker_data['risk_level'].shift()).sum() - 1
                
                trend_analysis.append({
                    'ticker': ticker,
                    'analysis_period_days': days_back,
                    'data_points': len(ticker_data),
                    'first_analysis': ticker_data['timestamp'].iloc[0].isoformat(),
                    'last_analysis': ticker_data['timestamp'].iloc[-1].isoformat(),
                    'current_slope': ticker_data['current_slope'].iloc[-1],
                    'slope_trend': slope_trend,
                    'current_risk_score': ticker_data['risk_score'].iloc[-1],
                    'risk_score_trend': risk_score_trend,
                    'current_risk_level': ticker_data['risk_level'].iloc[-1],
                    'risk_level_changes': risk_changes,
                    'avg_inflection_days': ticker_data['inflection_days'].replace([float('inf')], None).mean()
                })
            
            # Create trend analysis DataFrame
            trend_df = pd.DataFrame(trend_analysis)
            
            timestamp = datetime.now(timezone.utc)
            filename = f"trend_analysis_{timestamp.strftime('%Y%m%d_%H%M%S')}.csv"
            filepath = self.output_directory / filename
            
            trend_df.to_csv(filepath, index=False, float_format='%.6f')
            logger.info(f"Generated trend analysis report: {filepath}")
            
            return str(filepath)
            
        except Exception as e:
            logger.error(f"Error generating trend analysis: {e}")
            return None
    
    def export_configuration_snapshot(self, config: Dict[str, Any],
                                    timestamp: Optional[datetime] = None) -> str:
        """
        Export configuration snapshot for reproducibility.
        
        Args:
            config: Configuration dictionary
            timestamp: Analysis timestamp (defaults to current time)
            
        Returns:
            Path to configuration snapshot file
        """
        if timestamp is None:
            timestamp = datetime.now(timezone.utc)
        
        # Add metadata
        config_snapshot = {
            'snapshot_timestamp': timestamp.isoformat(),
            'configuration': config
        }
        
        filename = f"config_snapshot_{timestamp.strftime('%Y%m%d_%H%M%S')}.json"
        filepath = self.output_directory / filename
        
        with open(filepath, 'w') as f:
            json.dump(config_snapshot, f, indent=2, default=str)
        
        logger.info(f"Exported configuration snapshot: {filepath}")
        return str(filepath)
    
    def list_reports(self, report_type: Optional[str] = None) -> List[str]:
        """
        List generated reports in the output directory.
        
        Args:
            report_type: Filter by report type (optional)
            
        Returns:
            List of report file paths
        """
        if report_type:
            pattern = f"*{report_type}*.csv"
        else:
            pattern = "*.csv"
        
        reports = list(self.output_directory.glob(pattern))
        return [str(r) for r in sorted(reports, reverse=True)]
    
    def cleanup_old_reports(self, days_to_keep: int = 30) -> int:
        """
        Clean up old report files.
        
        Args:
            days_to_keep: Number of days of reports to keep
            
        Returns:
            Number of files cleaned up
        """
        cutoff_time = datetime.now().timestamp() - (days_to_keep * 24 * 3600)
        cleaned_count = 0
        
        for file_path in self.output_directory.glob("*.csv"):
            if file_path.stat().st_mtime < cutoff_time:
                file_path.unlink()
                cleaned_count += 1
        
        logger.info(f"Cleaned up {cleaned_count} old report files")
        return cleaned_count