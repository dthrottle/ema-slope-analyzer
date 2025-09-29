#!/usr/bin/env python3
"""
Demo script showcasing EMA Slope Analyzer capabilities
"""

import os
import subprocess
import sys
import json
import time
from pathlib import Path

def run_command(cmd, description):
    """Run a command and display results"""
    print(f"\n{'='*60}")
    print(f"DEMO: {description}")
    print(f"Command: {cmd}")
    print(f"{'='*60}")
    
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    
    if result.returncode == 0:
        print("✅ SUCCESS")
        if result.stdout:
            print(result.stdout[:1000] + ("..." if len(result.stdout) > 1000 else ""))
    else:
        print("❌ ERROR")
        print(result.stderr)
    
    return result.returncode == 0

def create_custom_config():
    """Create a custom configuration for demo"""
    config = {
        "tickers": ["AAPL", "MSFT"],
        "ema_length": 20,
        "slope_window": 5,
        "forecast_days": 10,
        "risk_thresholds": {
            "low": 0.1,
            "medium": 0.3
        },
        "chart_settings": {
            "width": 12,
            "height": 8,
            "dpi": 300,
            "style": "seaborn-v0_8"
        },
        "output_settings": {
            "save_charts": True,
            "save_reports": True,
            "timestamp_files": True
        }
    }
    
    with open("config/demo_config.json", "w") as f:
        json.dump(config, f, indent=2)
    
    print("Created custom demo configuration")

def main():
    """Run the demo"""
    print("🚀 EMA SLOPE ANALYZER DEMO")
    print("=" * 50)
    
    # Ensure we're in the right directory
    if not os.path.exists("main.py"):
        print("❌ Please run this from the project root directory")
        sys.exit(1)
    
    # Create custom config
    create_custom_config()
    
    # Demo 1: Single ticker analysis with verbose output
    success = run_command(
        "/usr/local/bin/python3 main.py --ticker AAPL --verbose",
        "Single Ticker Analysis (AAPL) with Verbose Output"
    )
    
    time.sleep(2)
    
    # Demo 2: Multi-ticker analysis using custom config
    success = run_command(
        "/usr/local/bin/python3 main.py --config config/demo_config.json",
        "Multi-Ticker Analysis with Custom Configuration"
    )
    
    time.sleep(2)
    
    # Demo 3: Reports only (no charts)
    success = run_command(
        "/usr/local/bin/python3 main.py --ticker MSFT --no-charts",
        "Reports Only Analysis (No Charts)"
    )
    
    time.sleep(2)
    
    # Demo 4: Show generated outputs
    success = run_command(
        "ls -la output/ | head -20",
        "Generated Output Files"
    )
    
    # Demo 5: Show summary statistics
    success = run_command(
        "wc -l output/*.csv | tail -5",
        "Data Volume in Generated Reports"
    )
    
    print(f"\n{'='*60}")
    print("✅ DEMO COMPLETED")
    print("📊 Check the 'output/' directory for generated charts and reports")
    print("📋 All analysis data is available in CSV format")
    print("📈 Charts are saved as high-resolution PNG files")
    print(f"{'='*60}")

if __name__ == "__main__":
    main()