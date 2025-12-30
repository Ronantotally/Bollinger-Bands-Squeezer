# Bollinger Bands Squeezer

An interactive dashboard for analyzing Bollinger Band squeeze signals in cryptocurrency and stock markets.

## Features

- **Multiple Timeframes**: Analyze 1D, 3D, 1W, and 1M candles
- **20-Period Bollinger Bands**: Uses TradingView-style calculations
- **Squeeze Detection**: Identifies when BB width drops below customizable threshold
- **Forward Analysis**: Shows price movement in periods following each squeeze signal
- **Interactive Charts**: Visualize BB width over time and overlaid forward price movements
- **Detailed Statistics**: Average gains, losses, returns, and volatility metrics

## Installation

```bash
pip install -r requirements.txt
```

## Usage

```bash
streamlit run bollinger_squeeze_analyzer.py
```

## Configuration

Use the sidebar to customize:
- Ticker symbol (default: ETH-USD)
- Start date
- Timeframe (1D, 3D, 1W, 1M)
- BB Width threshold
- Periods to analyze forward

## How It Works

The analyzer:
1. Downloads price data for the selected asset
2. Resamples to the chosen timeframe
3. Calculates 20-period Bollinger Bands
4. Identifies squeeze signals (when BB width < threshold)
5. Analyzes price movement in the periods following each signal
6. Displays interactive charts and statistics

## Requirements

- Python 3.8+
- pandas
- yfinance
- plotly
- streamlit
