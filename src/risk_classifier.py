"""
Risk Classification Module

This module provides functions for classifying market risk levels based on
EMA slope analysis and inflection point forecasting.
"""

from typing import Literal, Dict, Any
from enum import Enum


class RiskLevel(Enum):
    """Enumeration for risk classification levels."""
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"


def classify_risk(current_slope: float, inflection_days: float, 
                 projection_horizon: int = 15,
                 low_risk_min_horizon: int = 10) -> RiskLevel:
    """
    Classify market risk based on current slope and projected inflection.
    
    Risk Classification Logic:
    - High Risk: slope < 0 OR projected inflection imminent (≤ 0 days)
    - Medium Risk: slope > 0 AND projected inflection ≤ projection_horizon
    - Low Risk: slope > 0 AND projected inflection > projection_horizon
    
    Args:
        current_slope: Most recent slope value
        inflection_days: Forecasted days until slope turns negative
        projection_horizon: Maximum days to consider for medium risk classification
        low_risk_min_horizon: Minimum days for low risk classification
        
    Returns:
        RiskLevel enum indicating the risk classification
    """
    # High Risk: Current slope is negative or inflection is imminent
    if current_slope < 0 or inflection_days <= 0:
        return RiskLevel.HIGH
    
    # If inflection is not predicted (infinite days), it's low risk
    if inflection_days == float('inf'):
        return RiskLevel.LOW
    
    # Medium Risk: Positive slope but inflection within projection horizon
    if inflection_days <= projection_horizon:
        return RiskLevel.MEDIUM
    
    # Low Risk: Positive slope and inflection beyond projection horizon
    return RiskLevel.LOW


def get_risk_color(risk_level: RiskLevel, color_map: Dict[str, str] = None) -> str:
    """
    Get color code for risk level visualization.
    
    Args:
        risk_level: RiskLevel enum
        color_map: Optional custom color mapping
        
    Returns:
        Hex color code string
    """
    default_colors = {
        RiskLevel.LOW.value: "#28a745",    # Green
        RiskLevel.MEDIUM.value: "#ffc107", # Yellow
        RiskLevel.HIGH.value: "#dc3545"    # Red
    }
    
    if color_map:
        return color_map.get(risk_level.value, default_colors[risk_level.value])
    
    return default_colors[risk_level.value]


def get_risk_description(risk_level: RiskLevel, current_slope: float, 
                        inflection_days: float) -> str:
    """
    Generate a descriptive text for the risk classification.
    
    Args:
        risk_level: RiskLevel enum
        current_slope: Current slope value
        inflection_days: Forecasted inflection days
        
    Returns:
        String description of the risk situation
    """
    slope_direction = "positive" if current_slope > 0 else "negative"
    
    if risk_level == RiskLevel.HIGH:
        if current_slope < 0:
            return f"High Risk: EMA slope is currently {slope_direction} ({current_slope:.4f})"
        else:
            return f"High Risk: EMA slope may turn negative imminently ({inflection_days:.1f} days)"
    
    elif risk_level == RiskLevel.MEDIUM:
        return (f"Medium Risk: EMA slope is {slope_direction} ({current_slope:.4f}) "
                f"but may turn negative within {inflection_days:.1f} days")
    
    else:  # Low Risk
        if inflection_days == float('inf'):
            return f"Low Risk: EMA slope is {slope_direction} ({current_slope:.4f}) with no negative turn predicted"
        else:
            return (f"Low Risk: EMA slope is {slope_direction} ({current_slope:.4f}) "
                    f"and won't turn negative for {inflection_days:.1f} days")


def analyze_risk_profile(analysis_results: Dict[str, Any], 
                        projection_horizon: int = 15,
                        low_risk_min_horizon: int = 10) -> Dict[str, Any]:
    """
    Analyze risk profile from EMA analysis results.
    
    Args:
        analysis_results: Dictionary from ema_calculator.calculate_ema_analysis()
        projection_horizon: Days to consider for risk classification
        low_risk_min_horizon: Minimum days for low risk
        
    Returns:
        Dictionary containing risk analysis results
    """
    current_slope = analysis_results['current_slope']
    inflection_days = analysis_results['inflection_days']
    
    # Classify risk
    risk_level = classify_risk(current_slope, inflection_days, 
                              projection_horizon, low_risk_min_horizon)
    
    # Get additional risk metrics
    risk_color = get_risk_color(risk_level)
    risk_description = get_risk_description(risk_level, current_slope, inflection_days)
    
    # Calculate risk score (0-100, higher is riskier)
    risk_score = calculate_risk_score(current_slope, inflection_days, projection_horizon)
    
    return {
        'risk_level': risk_level,
        'risk_color': risk_color,
        'risk_description': risk_description,
        'risk_score': risk_score,
        'current_slope': current_slope,
        'inflection_days': inflection_days,
        'slope_trend': 'declining' if analysis_results['regression_slope'] < 0 else 'improving'
    }


def calculate_risk_score(current_slope: float, inflection_days: float, 
                        projection_horizon: int = 15) -> float:
    """
    Calculate a numerical risk score from 0-100.
    
    Args:
        current_slope: Current slope value
        inflection_days: Days until inflection
        projection_horizon: Maximum horizon for scoring
        
    Returns:
        Risk score (0 = lowest risk, 100 = highest risk)
    """
    # Base score starts from slope
    if current_slope < 0:
        # Negative slope = high risk
        base_score = 80 + min(20, abs(current_slope) * 1000)  # Scale slope impact
    else:
        # Positive slope = lower base risk
        base_score = max(10, 40 - (current_slope * 1000))  # Scale slope benefit
    
    # Adjust based on inflection timing
    if inflection_days == float('inf'):
        # No predicted inflection = lower risk
        time_adjustment = -20
    elif inflection_days <= 0:
        # Immediate inflection = highest risk
        time_adjustment = 30
    elif inflection_days <= projection_horizon / 2:
        # Near-term inflection = high adjustment
        time_adjustment = 20
    elif inflection_days <= projection_horizon:
        # Medium-term inflection = moderate adjustment
        time_adjustment = 10
    else:
        # Long-term inflection = small adjustment
        time_adjustment = -10
    
    # Combine scores and clamp to 0-100
    final_score = base_score + time_adjustment
    return max(0, min(100, final_score))


def get_risk_recommendations(risk_level: RiskLevel, current_slope: float, 
                           inflection_days: float) -> list:
    """
    Generate actionable recommendations based on risk level.
    
    Args:
        risk_level: Current risk classification
        current_slope: Current slope value
        inflection_days: Days until inflection
        
    Returns:
        List of recommendation strings
    """
    recommendations = []
    
    if risk_level == RiskLevel.HIGH:
        recommendations.extend([
            "Consider reducing position size or implementing stop-loss orders",
            "Monitor closely for trend confirmation",
            "Review portfolio diversification"
        ])
        if current_slope < 0:
            recommendations.append("EMA slope is already negative - trend has reversed")
        else:
            recommendations.append(f"Slope may turn negative within {inflection_days:.1f} days")
    
    elif risk_level == RiskLevel.MEDIUM:
        recommendations.extend([
            "Maintain cautious position sizing",
            "Set alerts for slope deterioration",
            f"Prepare for potential trend change in {inflection_days:.1f} days"
        ])
    
    else:  # Low Risk
        recommendations.extend([
            "Trend appears stable for position building",
            "Monitor for any early warning signs",
            "Consider taking advantage of positive momentum"
        ])
        if inflection_days != float('inf'):
            recommendations.append(f"Next potential inflection not expected for {inflection_days:.1f} days")
    
    return recommendations