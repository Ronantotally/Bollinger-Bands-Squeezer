import pandas as pd
import yfinance as yf
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st
from datetime import datetime, timedelta

st.set_page_config(page_title="Bollinger Band Squeeze Analyzer", layout="wide")

st.title("Bollinger Band Squeeze Analyzer")
st.markdown("**Analysis**: Bollinger Band squeeze signals - what happens when BB width drops below threshold?")

# Parameters
TICKER = "ETH-USD"
START_DATE = "2024-01-01"
BB_PERIOD = 20
BB_WIDTH_THRESHOLD = 0.21
FORWARD_DAYS = 30

# Sidebar
st.sidebar.header("Settings")
ticker = st.sidebar.text_input("Ticker Symbol", value=TICKER)
start_date = st.sidebar.date_input("Start Date", value=datetime(2024, 1, 1))
timeframe = st.sidebar.selectbox("Timeframe", options=["1D", "3D", "1W", "1M"], index=1)
bb_threshold = st.sidebar.number_input("BB Width Threshold", value=BB_WIDTH_THRESHOLD, min_value=0.01, max_value=1.0, step=0.01, format="%.2f")
forward_days = st.sidebar.number_input("Periods to Analyze Forward", value=FORWARD_DAYS, min_value=1, max_value=90)

@st.cache_data
def load_data(ticker, start, timeframe):
    """Download daily price data and resample to specified timeframe"""
    # Download daily data
    data = yf.download(ticker, start=start, end=datetime.now())

    # Flatten column names if multi-level
    if isinstance(data.columns, pd.MultiIndex):
        data.columns = data.columns.get_level_values(0)

    # Resample based on timeframe
    if timeframe == "1D":
        # No resampling needed
        return data
    else:
        # Map timeframe to pandas resample frequency
        freq_map = {
            "3D": "3D",
            "1W": "W",
            "1M": "ME"  # Month end frequency
        }
        freq = freq_map.get(timeframe, "3D")

        # Resample to desired timeframe
        data_resampled = data.resample(freq).agg({
            'Open': 'first',
            'High': 'max',
            'Low': 'min',
            'Close': 'last',
            'Volume': 'sum'
        }).dropna()

        return data_resampled

@st.cache_data
def calculate_bollinger_bands(data, period=3):
    """Calculate Bollinger Bands and width"""
    df = data.copy()

    # Calculate rolling mean and standard deviation
    df['BB_Middle'] = df['Close'].rolling(window=period).mean()
    df['BB_Std'] = df['Close'].rolling(window=period).std()

    # Calculate upper and lower bands (typically 2 standard deviations)
    df['BB_Upper'] = df['BB_Middle'] + (2 * df['BB_Std'])
    df['BB_Lower'] = df['BB_Middle'] - (2 * df['BB_Std'])

    # Calculate Bollinger Band Width (TradingView style)
    df['BB_Width'] = (df['BB_Upper'] - df['BB_Lower']) / df['BB_Middle']

    return df

def find_squeeze_signals(df, threshold):
    """Find dates where BB width drops below threshold"""
    signals = df[df['BB_Width'] < threshold].copy()
    return signals

def analyze_forward_moves(df, signal_dates, forward_days):
    """Analyze price movement in the X days following each signal"""
    results = []

    for signal_date in signal_dates:
        signal_idx = df.index.get_loc(signal_date)

        # Get the next forward_days of data
        end_idx = min(signal_idx + forward_days, len(df))
        forward_data = df.iloc[signal_idx:end_idx].copy()

        if len(forward_data) > 1:
            signal_price = float(forward_data['Close'].iloc[0])

            # Calculate metrics
            max_price = float(forward_data['Close'].max())
            min_price = float(forward_data['Close'].min())
            end_price = float(forward_data['Close'].iloc[-1])

            max_gain = ((max_price - signal_price) / signal_price) * 100
            max_loss = ((min_price - signal_price) / signal_price) * 100
            total_return = ((end_price - signal_price) / signal_price) * 100

            # Calculate volatility (standard deviation of returns)
            returns = forward_data['Close'].pct_change().dropna()
            volatility = float(returns.std()) * 100

            results.append({
                'signal_date': signal_date,
                'signal_price': signal_price,
                'max_gain_%': max_gain,
                'max_loss_%': max_loss,
                'total_return_%': total_return,
                'volatility_%': volatility,
                'forward_data': forward_data
            })

    return results

# Main execution
with st.spinner(f"Loading {ticker} data..."):
    try:
        data = load_data(ticker, start_date, timeframe)

        if data.empty:
            st.error(f"No data found for {ticker}")
            st.stop()

        # Calculate Bollinger Bands
        df = calculate_bollinger_bands(data, period=BB_PERIOD)

        # Find squeeze signals
        signals = find_squeeze_signals(df, bb_threshold)

        st.success(f"Loaded {len(df)} {timeframe} candles | Found {len(signals)} squeeze signals")

        # Display overview metrics
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            current_price = float(df['Close'].iloc[-1])
            st.metric("Current Price", f"${current_price:.2f}")
        with col2:
            current_bb_width = float(df['BB_Width'].iloc[-1])
            st.metric("Current BB Width", f"{current_bb_width:.4f}")
        with col3:
            st.metric("Total Signals", len(signals))
        with col4:
            if len(signals) > 0:
                st.metric("Last Signal", signals.index[-1].strftime("%Y-%m-%d"))

        # Analyze forward moves
        if len(signals) > 0:
            results = analyze_forward_moves(df, signals.index, forward_days)

            # Create summary statistics
            st.header("Summary Statistics")

            avg_max_gain = sum([r['max_gain_%'] for r in results]) / len(results)
            avg_max_loss = sum([r['max_loss_%'] for r in results]) / len(results)
            avg_total_return = sum([r['total_return_%'] for r in results]) / len(results)
            avg_volatility = sum([r['volatility_%'] for r in results]) / len(results)

            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("Avg Max Gain", f"{avg_max_gain:.2f}%", delta=None)
            with col2:
                st.metric("Avg Max Loss", f"{avg_max_loss:.2f}%", delta=None)
            with col3:
                st.metric("Avg Total Return", f"{avg_total_return:.2f}%", delta=None)
            with col4:
                st.metric("Avg Volatility", f"{avg_volatility:.2f}%", delta=None)

            # Plot 1: BB Width over time with signals
            st.header("Bollinger Band Width & Signals")
            fig1 = go.Figure()

            fig1.add_trace(go.Scatter(
                x=df.index,
                y=df['BB_Width'].values,
                mode='lines',
                name='BB Width',
                line=dict(color='blue', width=1)
            ))

            # Add threshold line
            fig1.add_hline(y=bb_threshold, line_dash="dash", line_color="red",
                          annotation_text=f"Threshold: {bb_threshold}")

            # Mark signals
            fig1.add_trace(go.Scatter(
                x=signals.index,
                y=signals['BB_Width'].values,
                mode='markers',
                name='Squeeze Signals',
                marker=dict(color='red', size=10, symbol='circle')
            ))

            fig1.update_layout(
                height=400,
                xaxis_title="Date",
                yaxis_title="BB Width",
                hovermode='x unified'
            )

            st.plotly_chart(fig1, use_container_width=True)

            # Plot 2: Overlaid forward price movements
            period_text = {
                "1D": f"{forward_days} days",
                "3D": f"{forward_days} periods (~{forward_days * 3} days)",
                "1W": f"{forward_days} weeks",
                "1M": f"{forward_days} months"
            }.get(timeframe, f"{forward_days} periods")

            st.header(f"Price Movement {period_text} After Each Signal")

            fig2 = go.Figure()

            for i, result in enumerate(results):
                forward_data = result['forward_data']
                signal_price = result['signal_price']

                # Normalize to percentage change from signal
                pct_change = ((forward_data['Close'] - signal_price) / signal_price) * 100
                days_since_signal = list(range(len(pct_change)))

                hover_label = {
                    "1D": "Day",
                    "3D": "Period",
                    "1W": "Week",
                    "1M": "Month"
                }.get(timeframe, "Period")

                fig2.add_trace(go.Scatter(
                    x=days_since_signal,
                    y=pct_change.values,
                    mode='lines',
                    name=result['signal_date'].strftime("%Y-%m-%d"),
                    opacity=0.6,
                    hovertemplate=f'<b>%{{fullData.name}}</b><br>{hover_label} %{{x}}<br>Change: %{{y:.2f}}%<extra></extra>'
                ))

            # Add average line
            if len(results) > 0:
                max_len = max([len(r['forward_data']) for r in results])
                avg_moves = []

                for day in range(max_len):
                    day_values = []
                    for result in results:
                        if day < len(result['forward_data']):
                            signal_price = result['signal_price']
                            price = float(result['forward_data']['Close'].iloc[day])
                            pct = ((price - signal_price) / signal_price) * 100
                            day_values.append(pct)

                    if day_values:
                        avg_moves.append(sum(day_values) / len(day_values))

                fig2.add_trace(go.Scatter(
                    x=list(range(len(avg_moves))),
                    y=avg_moves,
                    mode='lines',
                    name='Average',
                    line=dict(color='black', width=3, dash='dash')
                ))

            fig2.add_hline(y=0, line_dash="dot", line_color="gray")

            xaxis_label = {
                "1D": "Days After Signal",
                "3D": "3-Day Periods After Signal",
                "1W": "Weeks After Signal",
                "1M": "Months After Signal"
            }.get(timeframe, "Periods After Signal")

            fig2.update_layout(
                height=500,
                xaxis_title=xaxis_label,
                yaxis_title="% Change from Signal Price",
                hovermode='closest'
            )

            st.plotly_chart(fig2, use_container_width=True)

            # Detailed results table
            st.header("Detailed Signal Results")

            results_data = []
            for r in results:
                results_data.append({
                    'Signal Date': r['signal_date'].strftime("%Y-%m-%d"),
                    'Price at Signal': f"${r['signal_price']:.2f}",
                    'Max Gain %': f"{r['max_gain_%']:.2f}%",
                    'Max Loss %': f"{r['max_loss_%']:.2f}%",
                    'Total Return %': f"{r['total_return_%']:.2f}%",
                    'Volatility %': f"{r['volatility_%']:.2f}%"
                })

            results_df = pd.DataFrame(results_data)
            st.dataframe(results_df, use_container_width=True)

        else:
            st.warning(f"No signals found where BB Width < {bb_threshold}")

            # Still show the BB Width chart
            st.header("Bollinger Band Width")
            fig = go.Figure()

            fig.add_trace(go.Scatter(
                x=df.index,
                y=df['BB_Width'].values,
                mode='lines',
                name='BB Width',
                line=dict(color='blue', width=1)
            ))

            fig.add_hline(y=bb_threshold, line_dash="dash", line_color="red",
                         annotation_text=f"Threshold: {bb_threshold}")

            fig.update_layout(
                height=400,
                xaxis_title="Date",
                yaxis_title="BB Width",
                hovermode='x unified'
            )

            st.plotly_chart(fig, use_container_width=True)

    except Exception as e:
        st.error(f"Error: {str(e)}")
        st.stop()
