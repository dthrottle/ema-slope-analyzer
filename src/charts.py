"""
Visualization Module

This module provides functions for creating charts and visualizations
for EMA slope analysis including price charts, slope analysis, and risk indicators.
"""

import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import pandas as pd
import numpy as np
from pathlib import Path
from typing import Dict, Tuple, Optional, List, Any
from datetime import datetime
import seaborn as sns

from .ema_calculator import get_regression_line
from .risk_classifier import RiskLevel, get_risk_color

# Set style for better-looking plots
plt.style.use('seaborn-v0_8')
sns.set_palette("husl")


class ChartGenerator:
    """Generate charts and visualizations for EMA slope analysis."""
    
    def __init__(self, figure_size: Tuple[int, int] = (12, 8),
                 dpi: int = 300, 
                 output_format: str = 'png',
                 risk_colors: Dict[str, str] = None):
        """
        Initialize ChartGenerator.
        
        Args:
            figure_size: Default figure size (width, height)
            dpi: Resolution for saved images
            output_format: Image format ('png', 'pdf', 'svg')
            risk_colors: Custom risk level colors
        """
        self.figure_size = figure_size
        self.dpi = dpi
        self.output_format = output_format
        
        # Default risk colors
        self.risk_colors = risk_colors or {
            'Low': '#28a745',
            'Medium': '#ffc107', 
            'High': '#dc3545'
        }
    
    def create_price_ema_chart(self, prices: pd.Series, ema: pd.Series,
                              ticker: str, risk_level: RiskLevel,
                              save_path: Optional[str] = None) -> plt.Figure:
        """
        Create price chart with EMA overlay and risk indicator.
        
        Args:
            prices: Price series
            ema: EMA series
            ticker: Stock ticker symbol
            risk_level: Current risk level
            save_path: Path to save chart (optional)
            
        Returns:
            Matplotlib Figure object
        """
        fig, ax = plt.subplots(figsize=self.figure_size, dpi=self.dpi)
        
        # Plot price and EMA
        ax.plot(prices.index, prices.values, label=f'{ticker} Price', 
                color='#2E86AB', linewidth=1.5, alpha=0.8)
        ax.plot(ema.index, ema.values, label=f'EMA', 
                color='#A23B72', linewidth=2)
        
        # Add risk level indicator
        risk_color = self.risk_colors.get(risk_level.value, '#000000')
        ax.axhspan(ax.get_ylim()[0], ax.get_ylim()[1], 
                  alpha=0.1, color=risk_color, 
                  label=f'Risk Level: {risk_level.value}')
        
        # Formatting
        ax.set_title(f'{ticker} - Price and EMA Analysis\nRisk Level: {risk_level.value}', 
                    fontsize=16, fontweight='bold', pad=20)
        ax.set_xlabel('Date', fontsize=12)
        ax.set_ylabel('Price ($)', fontsize=12)
        ax.legend(loc='upper left', frameon=True, fancybox=True, shadow=True)
        ax.grid(True, alpha=0.3)
        
        # Format x-axis dates
        ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m-%d'))
        ax.xaxis.set_major_locator(mdates.MonthLocator(interval=1))
        plt.setp(ax.xaxis.get_majorticklabels(), rotation=45)
        
        plt.tight_layout()
        
        if save_path:
            fig.savefig(save_path, format=self.output_format, 
                       dpi=self.dpi, bbox_inches='tight')
        
        return fig
    
    def create_slope_analysis_chart(self, slope: pd.Series, ticker: str,
                                   regression_slope: float, regression_intercept: float,
                                   inflection_days: float, lookback: int = 10,
                                   extend_periods: int = 20,
                                   save_path: Optional[str] = None) -> plt.Figure:
        """
        Create slope analysis chart with regression line and inflection point.
        
        Args:
            slope: Slope series
            ticker: Stock ticker symbol
            regression_slope: Linear regression slope coefficient
            regression_intercept: Linear regression intercept
            inflection_days: Days until inflection
            lookback: Lookback periods for regression
            extend_periods: Periods to extend regression line
            save_path: Path to save chart (optional)
            
        Returns:
            Matplotlib Figure object
        """
        fig, ax = plt.subplots(figsize=self.figure_size, dpi=self.dpi)
        
        # Plot slope
        slope_clean = slope.dropna()
        ax.plot(slope_clean.index, slope_clean.values, 
               label='EMA Slope', color='#2E86AB', linewidth=2, alpha=0.8)
        
        # Add zero line
        ax.axhline(y=0, color='black', linestyle='--', alpha=0.5, label='Zero Line')
        
        # Add regression line if valid
        if len(slope_clean) >= lookback and not np.isnan(regression_slope):
            x_reg, y_reg = get_regression_line(slope, lookback, extend_periods)
            
            if len(x_reg) > 0:
                # Convert x indices to dates
                reg_dates = []
                for i, x_idx in enumerate(x_reg):
                    if x_idx < len(slope_clean):
                        reg_dates.append(slope_clean.index[int(x_idx)])
                    else:
                        # Extend dates for future projections
                        last_date = slope_clean.index[-1]
                        days_ahead = int(x_idx - len(slope_clean) + 1)
                        future_date = last_date + pd.Timedelta(days=days_ahead)
                        reg_dates.append(future_date)
                
                # Plot regression line
                ax.plot(reg_dates, y_reg, label='Regression Line', 
                       color='#F18F01', linewidth=2, linestyle='--', alpha=0.8)
                
                # Mark inflection point if valid
                if inflection_days != float('inf') and inflection_days > 0:
                    inflection_idx = len(slope_clean) - 1 + inflection_days
                    if inflection_idx < len(reg_dates):
                        inflection_date = reg_dates[int(inflection_idx)]
                        ax.plot(inflection_date, 0, 'ro', markersize=10, 
                               label=f'Predicted Inflection ({inflection_days:.1f} days)')
        
        # Shade positive/negative regions
        ax.axhspan(0, ax.get_ylim()[1], alpha=0.1, color='green', label='Positive Slope')
        ax.axhspan(ax.get_ylim()[0], 0, alpha=0.1, color='red', label='Negative Slope')
        
        # Formatting
        ax.set_title(f'{ticker} - EMA Slope Analysis\nInflection Forecast: {inflection_days:.1f} days', 
                    fontsize=16, fontweight='bold', pad=20)
        ax.set_xlabel('Date', fontsize=12)
        ax.set_ylabel('Slope', fontsize=12)
        ax.legend(loc='upper left', frameon=True, fancybox=True, shadow=True)
        ax.grid(True, alpha=0.3)
        
        # Format x-axis dates
        ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m-%d'))
        ax.xaxis.set_major_locator(mdates.MonthLocator(interval=1))
        plt.setp(ax.xaxis.get_majorticklabels(), rotation=45)
        
        plt.tight_layout()
        
        if save_path:
            fig.savefig(save_path, format=self.output_format, 
                       dpi=self.dpi, bbox_inches='tight')
        
        return fig
    
    def create_risk_dashboard(self, analysis_results: Dict[str, Any],
                             risk_analysis: Dict[str, Any],
                             ticker: str,
                             save_path: Optional[str] = None) -> plt.Figure:
        """
        Create comprehensive risk dashboard with multiple panels.
        
        Args:
            analysis_results: Results from EMA analysis
            risk_analysis: Results from risk analysis
            ticker: Stock ticker symbol
            save_path: Path to save chart (optional)
            
        Returns:
            Matplotlib Figure object
        """
        fig = plt.figure(figsize=(16, 12), dpi=self.dpi)
        
        # Create subplots
        gs = fig.add_gridspec(3, 2, height_ratios=[2, 2, 1], hspace=0.3, wspace=0.3)
        
        # 1. Price and EMA (top left)
        ax1 = fig.add_subplot(gs[0, 0])
        prices = analysis_results.get('prices', pd.Series())
        ema = analysis_results['ema']
        
        if len(prices) > 0:
            ax1.plot(prices.index, prices.values, label=f'{ticker} Price', 
                    color='#2E86AB', linewidth=1.5, alpha=0.8)
        ax1.plot(ema.index, ema.values, label='EMA', 
                color='#A23B72', linewidth=2)
        
        ax1.set_title(f'{ticker} - Price & EMA', fontweight='bold')
        ax1.set_ylabel('Price ($)')
        ax1.legend()
        ax1.grid(True, alpha=0.3)
        
        # 2. Slope Analysis (top right)
        ax2 = fig.add_subplot(gs[0, 1])
        slope = analysis_results['slope'].dropna()
        
        ax2.plot(slope.index, slope.values, label='EMA Slope', 
                color='#2E86AB', linewidth=2)
        ax2.axhline(y=0, color='black', linestyle='--', alpha=0.5)
        ax2.axhspan(0, ax2.get_ylim()[1], alpha=0.1, color='green')
        ax2.axhspan(ax2.get_ylim()[0], 0, alpha=0.1, color='red')
        
        ax2.set_title('EMA Slope Trend', fontweight='bold')
        ax2.set_ylabel('Slope')
        ax2.legend()
        ax2.grid(True, alpha=0.3)
        
        # 3. Risk Level Indicator (middle left)
        ax3 = fig.add_subplot(gs[1, 0])
        risk_level = risk_analysis['risk_level']
        risk_score = risk_analysis['risk_score']
        
        # Create risk gauge
        colors = ['#28a745', '#ffc107', '#dc3545']
        levels = ['Low', 'Medium', 'High']
        risk_idx = levels.index(risk_level.value)
        
        bars = ax3.bar(levels, [33.33, 33.33, 33.34], 
                      color=[colors[i] if i == risk_idx else '#e9ecef' for i in range(3)],
                      alpha=0.8)
        
        # Highlight current risk level
        bars[risk_idx].set_alpha(1.0)
        bars[risk_idx].set_edgecolor('black')
        bars[risk_idx].set_linewidth(2)
        
        ax3.set_title(f'Risk Level: {risk_level.value}\nRisk Score: {risk_score:.1f}/100', 
                     fontweight='bold')
        ax3.set_ylabel('Risk Distribution')
        ax3.set_ylim(0, 40)
        
        # 4. Key Metrics (middle right)
        ax4 = fig.add_subplot(gs[1, 1])
        ax4.axis('off')
        
        metrics_text = f"""
        Key Metrics:
        
        Current Slope: {analysis_results['current_slope']:.6f}
        Inflection Days: {analysis_results['inflection_days']:.1f}
        Regression Slope: {analysis_results['regression_slope']:.6f}
        
        Risk Assessment:
        Level: {risk_level.value}
        Score: {risk_score:.1f}/100
        Trend: {risk_analysis['slope_trend'].title()}
        
        Latest Price: ${ema.iloc[-1]:.2f}
        EMA Period: 50 days
        """
        
        ax4.text(0.1, 0.9, metrics_text, transform=ax4.transAxes, 
                fontsize=12, verticalalignment='top', fontfamily='monospace',
                bbox=dict(boxstyle="round,pad=0.3", facecolor='lightgray', alpha=0.3))
        
        # 5. Recommendations (bottom spanning both columns)
        ax5 = fig.add_subplot(gs[2, :])
        ax5.axis('off')
        
        recommendations = risk_analysis.get('recommendations', [])
        if recommendations:
            rec_text = "Recommendations:\n" + "\n".join([f"• {rec}" for rec in recommendations])
        else:
            rec_text = "No specific recommendations at this time."
        
        ax5.text(0.05, 0.95, rec_text, transform=ax5.transAxes,
                fontsize=11, verticalalignment='top',
                bbox=dict(boxstyle="round,pad=0.5", facecolor='lightyellow', alpha=0.5))
        
        # Overall title
        fig.suptitle(f'{ticker} - EMA Slope Analysis Dashboard', 
                    fontsize=18, fontweight='bold', y=0.98)
        
        if save_path:
            fig.savefig(save_path, format=self.output_format, 
                       dpi=self.dpi, bbox_inches='tight')
        
        return fig
    
    def create_multi_ticker_summary(self, results: Dict[str, Dict],
                                   save_path: Optional[str] = None) -> plt.Figure:
        """
        Create summary chart for multiple tickers.
        
        Args:
            results: Dictionary of analysis results for multiple tickers
            save_path: Path to save chart (optional)
            
        Returns:
            Matplotlib Figure object
        """
        fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(16, 10), dpi=self.dpi)
        
        tickers = list(results.keys())
        risk_levels = [results[t]['risk_analysis']['risk_level'].value for t in tickers]
        risk_scores = [results[t]['risk_analysis']['risk_score'] for t in tickers]
        current_slopes = [results[t]['analysis']['current_slope'] for t in tickers]
        inflection_days = [results[t]['analysis']['inflection_days'] for t in tickers]
        
        # 1. Risk Level Distribution
        risk_counts = pd.Series(risk_levels).value_counts()
        colors = [self.risk_colors[level] for level in risk_counts.index]
        ax1.pie(risk_counts.values, labels=risk_counts.index, colors=colors, 
               autopct='%1.1f%%', startangle=90)
        ax1.set_title('Risk Level Distribution', fontweight='bold')
        
        # 2. Risk Scores
        colors_bar = [self.risk_colors[level] for level in risk_levels]
        bars = ax2.bar(tickers, risk_scores, color=colors_bar, alpha=0.7)
        ax2.set_title('Risk Scores by Ticker', fontweight='bold')
        ax2.set_ylabel('Risk Score (0-100)')
        ax2.set_ylim(0, 100)
        plt.setp(ax2.xaxis.get_majorticklabels(), rotation=45)
        
        # Add score labels on bars
        for bar, score in zip(bars, risk_scores):
            ax2.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 1,
                    f'{score:.1f}', ha='center', va='bottom')
        
        # 3. Current Slopes
        colors_slope = ['green' if slope > 0 else 'red' for slope in current_slopes]
        ax3.bar(tickers, current_slopes, color=colors_slope, alpha=0.7)
        ax3.axhline(y=0, color='black', linestyle='--', alpha=0.5)
        ax3.set_title('Current EMA Slopes', fontweight='bold')
        ax3.set_ylabel('Slope Value')
        plt.setp(ax3.xaxis.get_majorticklabels(), rotation=45)
        
        # 4. Inflection Days
        # Cap infinite values for visualization
        inflection_capped = [min(days, 30) if days != float('inf') else 30 
                           for days in inflection_days]
        
        bars = ax4.bar(tickers, inflection_capped, alpha=0.7)
        ax4.set_title('Days to Inflection (capped at 30)', fontweight='bold')
        ax4.set_ylabel('Days')
        plt.setp(ax4.xaxis.get_majorticklabels(), rotation=45)
        
        # Color bars by urgency
        for bar, days in zip(bars, inflection_days):
            if days == float('inf'):
                bar.set_color('green')
            elif days <= 5:
                bar.set_color('red')
            elif days <= 15:
                bar.set_color('orange')
            else:
                bar.set_color('yellow')
        
        plt.tight_layout()
        
        if save_path:
            fig.savefig(save_path, format=self.output_format, 
                       dpi=self.dpi, bbox_inches='tight')
        
        return fig
    
    def save_chart(self, fig: plt.Figure, filename: str, 
                   output_dir: str = "output") -> str:
        """
        Save chart to file.
        
        Args:
            fig: Matplotlib Figure object
            filename: Filename (without extension)
            output_dir: Output directory
            
        Returns:
            Path to saved file
        """
        output_path = Path(output_dir)
        output_path.mkdir(exist_ok=True)
        
        filepath = output_path / f"{filename}.{self.output_format}"
        fig.savefig(filepath, format=self.output_format, 
                   dpi=self.dpi, bbox_inches='tight')
        
        return str(filepath)