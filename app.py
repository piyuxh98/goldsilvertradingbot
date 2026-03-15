import streamlit as st
import MetaTrader5 as mt5
import requests
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime
import time

# Page configuration
st.set_page_config(
    page_title="Gold & Silver Live Dashboard",
    page_icon="💰",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Custom CSS for professional styling
st.markdown("""
<style>
    /* Main theme colors */
    :root {
        --gold: #FFD700;
        --silver: #C0C0C0;
        --dark-bg: #0E1117;
        --card-bg: #1E1E1E;
        --text-primary: #FFFFFF;
        --text-secondary: #B0B0B0;
        --success: #00C853;
        --warning: #FF9800;
        --danger: #F44336;
        --info: #2196F3;
    }

    /* Global styling */
    .main {
        background: linear-gradient(135deg, #0E1117 0%, #1A1A2E 100%);
        color: var(--text-primary);
    }

    /* Header styling */
    .title-container {
        background: linear-gradient(135deg, var(--gold) 0%, #FFA000 100%);
        padding: 2rem;
        border-radius: 15px;
        margin-bottom: 2rem;
        text-align: center;
        box-shadow: 0 8px 32px rgba(255, 215, 0, 0.3);
    }

    .main-title {
        color: #000000 !important;
        font-size: 3rem !important;
        font-weight: 700 !important;
        margin-bottom: 0.5rem !important;
        text-shadow: 2px 2px 4px rgba(0,0,0,0.3);
    }

    .subtitle {
        color: #333333 !important;
        font-size: 1.2rem !important;
        margin-bottom: 0 !important;
    }

    /* Price cards */
    .price-card {
        background: linear-gradient(135deg, var(--card-bg) 0%, #2A2A2A 100%);
        border-radius: 15px;
        padding: 1.5rem;
        margin: 0.5rem 0;
        border: 2px solid;
        box-shadow: 0 4px 20px rgba(0,0,0,0.3);
        transition: all 0.3s ease;
    }

    .price-card:hover {
        transform: translateY(-5px);
        box-shadow: 0 8px 30px rgba(0,0,0,0.4);
    }

    .gold-card {
        border-color: var(--gold);
        background: linear-gradient(135deg, rgba(255,215,0,0.1) 0%, rgba(255,215,0,0.05) 100%);
    }

    .silver-card {
        border-color: var(--silver);
        background: linear-gradient(135deg, rgba(192,192,192,0.1) 0%, rgba(192,192,192,0.05) 100%);
    }

    .price-title {
        font-size: 1.5rem;
        font-weight: 600;
        margin-bottom: 1rem;
        text-align: center;
    }

    /* Signal display */
    .signal-container {
        background: linear-gradient(135deg, var(--card-bg) 0%, #2A2A2A 100%);
        border-radius: 15px;
        padding: 2rem;
        margin: 1rem 0;
        text-align: center;
        border: 2px solid;
        box-shadow: 0 4px 20px rgba(0,0,0,0.3);
    }

    .signal-title {
        font-size: 1.8rem;
        font-weight: 600;
        margin-bottom: 1rem;
    }

    .signal-value {
        font-size: 2.5rem;
        font-weight: 700;
        padding: 1rem 2rem;
        border-radius: 50px;
        display: inline-block;
        min-width: 200px;
        box-shadow: 0 4px 15px rgba(0,0,0,0.3);
    }

    .signal-buy-gold { background: linear-gradient(135deg, var(--gold) 0%, #FFA000 100%); color: #000; }
    .signal-buy-silver { background: linear-gradient(135deg, var(--silver) 0%, #9E9E9E 100%); color: #000; }
    .signal-hold { background: linear-gradient(135deg, var(--warning) 0%, #FF5722 100%); color: #000; }

    /* Control buttons */
    .control-section {
        background: linear-gradient(135deg, var(--card-bg) 0%, #2A2A2A 100%);
        border-radius: 15px;
        padding: 2rem;
        margin: 1rem 0;
        border: 2px solid var(--info);
        box-shadow: 0 4px 20px rgba(0,0,0,0.3);
    }

    /* Stats section */
    .stats-section {
        background: linear-gradient(135deg, var(--card-bg) 0%, #2A2A2A 100%);
        border-radius: 15px;
        padding: 2rem;
        margin: 1rem 0;
        border: 2px solid var(--gold);
        box-shadow: 0 4px 20px rgba(0,0,0,0.3);
    }

    /* Footer */
    .footer {
        text-align: center;
        padding: 2rem;
        color: var(--text-secondary);
        border-top: 1px solid rgba(255,255,255,0.1);
        margin-top: 2rem;
    }

    /* Responsive design */
    @media (max-width: 768px) {
        .main-title { font-size: 2rem !important; }
        .price-card { margin: 0.5rem; padding: 1rem; }
        .control-section { padding: 1rem; }
    }
</style>
""", unsafe_allow_html=True)

# Initialize session state
if 'trading_active' not in st.session_state:
    st.session_state.trading_active = False
if 'last_update' not in st.session_state:
    st.session_state.last_update = time.time()

# Track previous values to show meaningful deltas
if 'last_gold_bid' not in st.session_state:
    st.session_state.last_gold_bid = None
if 'last_silver_bid' not in st.session_state:
    st.session_state.last_silver_bid = None

# Track recent history for charts
if 'price_history' not in st.session_state:
    st.session_state.price_history = []

# Initialize MT5 connection
if not mt5.initialize():
    st.error("❌ Failed to connect to MetaTrader 5")
    st.stop()

st.success("✅ Connected to MetaTrader 5")

# Get USD/INR exchange rate
try:
    response = requests.get('https://api.exchangerate-api.com/v4/latest/USD')
    usd_inr_rate = response.json()['rates']['INR']
except:
    usd_inr_rate = 92.51  # fallback rate

# Get live prices
gold_tick = mt5.symbol_info_tick("XAUUSD")
silver_tick = mt5.symbol_info_tick("XAGUSD")

# Compute deltas for UX
def _delta(current, previous):
    if previous is None:
        return ""
    diff = current - previous
    sign = "+" if diff >= 0 else ""
    return f"{sign}{diff:.2f}"

gold_bid_delta = _delta(gold_tick.bid, st.session_state.last_gold_bid)
silver_bid_delta = _delta(silver_tick.bid, st.session_state.last_silver_bid)

st.session_state.last_gold_bid = gold_tick.bid
st.session_state.last_silver_bid = silver_tick.bid

# Track simple history (for small charts)
st.session_state.price_history.append({
    "time": datetime.now(),
    "gold": gold_tick.bid,
    "silver": silver_tick.bid
})
if len(st.session_state.price_history) > 40:
    st.session_state.price_history.pop(0)

# Header Section
st.markdown("""
<div class="title-container">
    <h1 class="main-title">🏆 GOLD & SILVER TRADING BOT</h1>
    <p class="subtitle">Live Algorithmic Trading Dashboard</p>
</div>
""", unsafe_allow_html=True)

# Exchange Rate Banner
st.markdown(f"""
<div style="background: linear-gradient(135deg, #2196F3 0%, #21CBF3 100%); padding: 1rem; border-radius: 10px; margin-bottom: 2rem; text-align: center; color: white; font-weight: 600;">
    💱 Current USD/INR Rate: {usd_inr_rate:.2f} | Last Updated: {datetime.now().strftime('%H:%M:%S')}
</div>
""", unsafe_allow_html=True)

# Main Price Display
col1, col2 = st.columns(2)

with col1:
    st.markdown("""
    <div class="price-card gold-card">
        <div class="price-title">🥇 GOLD (XAUUSD)</div>
    """, unsafe_allow_html=True)

    col_bid, col_ask = st.columns(2)
    with col_bid:
        st.metric("Bid Price (USD)", f"${gold_tick.bid:.2f}", delta=gold_bid_delta)
    with col_ask:
        st.metric("Ask Price (USD)", f"${gold_tick.ask:.2f}")

    st.markdown(f"""
        <div style="display: flex; gap: 1rem; margin-top: 1rem;">
            <div style="flex: 1; background: rgba(0,200,83,0.1); padding: 0.5rem; border-radius: 8px; border-left: 4px solid #00C853;">
                <small style="color: #00C853; font-weight: 600;">INR BID</small><br>
                <span style="font-size: 1.2rem; font-weight: 700; color: #00C853;">₹{gold_tick.bid * usd_inr_rate:,.0f}</span>
            </div>
            <div style="flex: 1; background: rgba(244,67,54,0.1); padding: 0.5rem; border-radius: 8px; border-left: 4px solid #F44336;">
                <small style="color: #F44336; font-weight: 600;">INR ASK</small><br>
                <span style="font-size: 1.2rem; font-weight: 700; color: #F44336;">₹{gold_tick.ask * usd_inr_rate:,.0f}</span>
            </div>
        </div>
        <div style="background: rgba(255,152,0,0.1); padding: 0.5rem; border-radius: 8px; border-left: 4px solid #FF9800; margin-top: 0.5rem;">
            <small style="color: #FF9800; font-weight: 600;">SPREAD</small><br>
            <span style="font-size: 1.1rem; font-weight: 700; color: #FF9800;">${(gold_tick.ask - gold_tick.bid):.2f}</span>
        </div>
    """, unsafe_allow_html=True)
    st.markdown("</div>", unsafe_allow_html=True)

with col2:
    st.markdown("""
    <div class="price-card silver-card">
        <div class="price-title">🥈 SILVER (XAGUSD)</div>
    """, unsafe_allow_html=True)

    col_bid, col_ask = st.columns(2)
    with col_bid:
        st.metric("Bid Price (USD)", f"${silver_tick.bid:.2f}", delta=silver_bid_delta)
    with col_ask:
        st.metric("Ask Price (USD)", f"${silver_tick.ask:.2f}")

    st.markdown(f"""
        <div style="display: flex; gap: 1rem; margin-top: 1rem;">
            <div style="flex: 1; background: rgba(0,200,83,0.1); padding: 0.5rem; border-radius: 8px; border-left: 4px solid #00C853;">
                <small style="color: #00C853; font-weight: 600;">INR BID</small><br>
                <span style="font-size: 1.2rem; font-weight: 700; color: #00C853;">₹{silver_tick.bid * usd_inr_rate:,.0f}</span>
            </div>
            <div style="flex: 1; background: rgba(244,67,54,0.1); padding: 0.5rem; border-radius: 8px; border-left: 4px solid #F44336;">
                <small style="color: #F44336; font-weight: 600;">INR ASK</small><br>
                <span style="font-size: 1.2rem; font-weight: 700; color: #F44336;">₹{silver_tick.ask * usd_inr_rate:,.0f}</span>
            </div>
        </div>
        <div style="background: rgba(255,152,0,0.1); padding: 0.5rem; border-radius: 8px; border-left: 4px solid #FF9800; margin-top: 0.5rem;">
            <small style="color: #FF9800; font-weight: 600;">SPREAD</small><br>
            <span style="font-size: 1.1rem; font-weight: 700; color: #FF9800;">${(silver_tick.ask - silver_tick.bid):.2f}</span>
        </div>
    """, unsafe_allow_html=True)
    st.markdown("</div>", unsafe_allow_html=True)

# Trading Signal Section
ratio = gold_tick.bid / silver_tick.bid
from gold_silver_strategy import gold_silver_ratio
signal = gold_silver_ratio(gold_tick.bid, silver_tick.bid)

signal_class = {
    "BUY_GOLD": "signal-buy-gold",
    "BUY_SILVER": "signal-buy-silver",
    "HOLD": "signal-hold"
}.get(signal, "signal-hold")

st.markdown(f"""
<div class="signal-container" style="border-color: {'#FFD700' if signal == 'BUY_GOLD' else '#C0C0C0' if signal == 'BUY_SILVER' else '#FF9800'};">
    <div class="signal-title">🎯 TRADING SIGNAL</div>
    <div class="signal-value {signal_class}">{signal.replace('_', ' ')}</div>
    <div style="margin-top: 1rem; font-size: 1.1rem; color: #B0B0B0;">
        Gold/Silver Ratio: <strong style="color: #FFD700;">{ratio:.2f}</strong>
    </div>
</div>
""", unsafe_allow_html=True)

# Charts Section
st.markdown("### 📈 Price Charts")
tab1, tab2 = st.tabs(["📊 Ratio Chart", "📈 Price Comparison"])

with tab1:
    left_col, right_col = st.columns([1, 1])

    with left_col:
        # Create ratio gauge
        fig_ratio = go.Figure()
        fig_ratio.add_trace(go.Indicator(
            mode="number+gauge",
            value=ratio,
            title={'text': "Gold/Silver Ratio"},
            gauge={
                'axis': {'range': [50, 90]},
                'bar': {'color': "#FFD700"},
                'steps': [
                    {'range': [50, 65], 'color': "#C0C0C0"},
                    {'range': [65, 80], 'color': "#FF9800"},
                    {'range': [80, 90], 'color': "#FFD700"}
                ],
                'threshold': {
                    'line': {'color': "red", 'width': 4},
                    'thickness': 0.75,
                    'value': 80
                }
            }
        ))
        fig_ratio.update_layout(
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
            font_color='white'
        )
        st.plotly_chart(fig_ratio, use_container_width=True)

    with right_col:
        # Ratio history line chart
        hist = st.session_state.price_history
        if len(hist) >= 2:
            times = [item['time'] for item in hist]
            ratios = [item['gold'] / item['silver'] for item in hist]
            fig_hist = go.Figure()
            fig_hist.add_trace(go.Scatter(
                x=times,
                y=ratios,
                mode='lines+markers',
                line=dict(color='#FFD700', width=2),
                marker=dict(size=6, color='#FFD700')
            ))
            fig_hist.update_layout(
                title='Ratio History',
                xaxis_title='Time',
                yaxis_title='Gold/Silver Ratio',
                paper_bgcolor='rgba(0,0,0,0)',
                plot_bgcolor='rgba(0,0,0,0)',
                font_color='white',
                margin=dict(t=40, b=20, l=40, r=20)
            )
            st.plotly_chart(fig_hist, use_container_width=True)
        else:
            st.info("Collecting price history... refresh the page to build history.")

with tab2:
    # Price comparison chart
    fig_compare = go.Figure()
    fig_compare.add_trace(go.Bar(
        x=['Gold', 'Silver'],
        y=[gold_tick.bid, silver_tick.bid],
        marker_color=['#FFD700', '#C0C0C0'],
        name='Current Prices'
    ))
    fig_compare.update_layout(
        title="Current Market Prices (USD)",
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        font_color='white'
    )
    st.plotly_chart(fig_compare, use_container_width=True)

# Live Trading Controls
st.markdown("""
<div class="control-section">
    <h3 style="color: #2196F3; text-align: center; margin-bottom: 1.5rem;">🤖 LIVE TRADING CONTROLS</h3>
""", unsafe_allow_html=True)

col_start, col_stop, col_status = st.columns(3)

with col_start:
    if st.button("🚀 START LIVE TRADING", type="primary", use_container_width=True):
        st.session_state.trading_active = True
        st.success("✅ Live trading started! Check terminal for status.")
        st.rerun()

with col_stop:
    if st.button("🛑 STOP LIVE TRADING", use_container_width=True):
        st.session_state.trading_active = False
        st.warning("⚠️ Live trading stopped.")
        st.rerun()

with col_status:
    status_color = "#00C853" if st.session_state.trading_active else "#F44336"
    status_bg = "rgba(0, 200, 83, 0.18)" if st.session_state.trading_active else "rgba(244, 67, 54, 0.18)"
    status_text = "ACTIVE" if st.session_state.trading_active else "STOPPED"
    st.markdown(f"""
    <div style="text-align: center; padding: 1rem; background: {status_bg}; border-radius: 10px; border: 2px solid {status_color};">
        <div style="font-size: 1.2rem; font-weight: 600; color: {status_color};">{status_text}</div>
        <div style="font-size: 0.9rem; color: #B0B0B0; margin-top: 0.5rem;">Trading Status</div>
    </div>
    """, unsafe_allow_html=True)

st.markdown("</div>", unsafe_allow_html=True)

# Trading Statistics
st.markdown("""
<div class="stats-section">
    <h3 style="color: #FFD700; text-align: center; margin-bottom: 1.5rem;">📊 TRADING STATISTICS</h3>
""", unsafe_allow_html=True)

account_info = mt5.account_info()
profit_loss = account_info.equity - account_info.balance

col_stats1, col_stats2, col_stats3, col_stats4 = st.columns(4)

with col_stats1:
    st.metric("💰 Account Balance", f"${account_info.balance:,.2f}")

with col_stats2:
    st.metric("📈 Account Equity", f"${account_info.equity:,.2f}")

with col_stats3:
    delta_color = "normal" if profit_loss >= 0 else "inverse"
    st.metric("💹 P&L", f"${profit_loss:+,.2f}", delta=f"{profit_loss:+,.2f}", delta_color=delta_color)

with col_stats4:
    margin_level = (account_info.equity / account_info.margin) * 100 if account_info.margin > 0 else 100
    st.metric("📊 Margin Level", f"{margin_level:.1f}%")

st.markdown("</div>", unsafe_allow_html=True)

# Risk Management Dashboard
st.markdown("### ⚠️ Risk Management Dashboard")

col_risk1, col_risk2, col_risk3 = st.columns(3)

with col_risk1:
    st.markdown("""
    <div style="background: rgba(255,152,0,0.1); padding: 1rem; border-radius: 10px; border-left: 4px solid #FF9800;">
        <h4 style="color: #FF9800; margin: 0;">Risk per Trade</h4>
        <div style="font-size: 1.5rem; font-weight: 700; color: #FF9800;">2.0%</div>
        <div style="font-size: 0.9rem; color: #B0B0B0;">Of account balance</div>
    </div>
    """, unsafe_allow_html=True)

with col_risk2:
    st.markdown("""
    <div style="background: rgba(244,67,54,0.1); padding: 1rem; border-radius: 10px; border-left: 4px solid #F44336;">
        <h4 style="color: #F44336; margin: 0;">Stop Loss</h4>
        <div style="font-size: 1.5rem; font-weight: 700; color: #F44336;">50 Pips</div>
        <div style="font-size: 0.9rem; color: #B0B0B0;">Automatic protection</div>
    </div>
    """, unsafe_allow_html=True)

with col_risk3:
    st.markdown("""
    <div style="background: rgba(33,150,243,0.1); padding: 1rem; border-radius: 10px; border-left: 4px solid #2196F3;">
        <h4 style="color: #2196F3; margin: 0;">Max Positions</h4>
        <div style="font-size: 1.5rem; font-weight: 700; color: #2196F3;">1</div>
        <div style="font-size: 0.9rem; color: #B0B0B0;">Concurrent trades</div>
    </div>
    """, unsafe_allow_html=True)

# Quick Actions
st.markdown("### ⚡ Quick Actions")
col_action1, col_action2, col_action3 = st.columns(3)

with col_action1:
    if st.button("🔄 Refresh Data", use_container_width=True):
        st.rerun()

with col_action2:
    if st.button("📊 View Logs", use_container_width=True):
        st.info("Log viewer would open here")

with col_action3:
    if st.button("⚙️ Settings", use_container_width=True):
        st.info("Settings panel would open here")

# Footer
st.markdown("""
<div class="footer">
    <div style="font-size: 1.2rem; margin-bottom: 0.5rem;">🏆 Gold & Silver Trading Bot v2.0</div>
    <div style="color: #666;">Real-time algorithmic trading with advanced risk management</div>
    <div style="margin-top: 1rem; font-size: 0.9rem;">
        ⚠️ <strong>Demo Account:</strong> Currently using MetaTrader 5 demo account for safe testing
    </div>
</div>
""", unsafe_allow_html=True)

# Auto-refresh every 30 seconds
time_since_update = time.time() - st.session_state.last_update
if time_since_update > 30:
    st.session_state.last_update = time.time()
    st.rerun()