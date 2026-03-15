# Gold & Silver Live Trading Bot

This project monitors gold (`XAUUSD`) and silver (`XAGUSD`) in MetaTrader 5 and trades a simple gold/silver ratio strategy.

## Features

- Live MT5 price monitoring for gold and silver
- Automated order placement with broker-aware lot sizing
- Stop-loss placement based on symbol precision
- Streamlit dashboard for account and market monitoring
- Terminal-driven live bot with clear status logging

## Trading Strategy

The bot uses the gold/silver ratio:

- `BUY_SILVER` when the ratio is above `80`
- `BUY_GOLD` when the ratio is below `65`
- `HOLD` when the ratio is between `65` and `80`

By default, the live bot closes any managed position when the signal returns to `HOLD`.

## Risk Management

- Risk per trade: `2%` of account balance
- Stop loss: `50` pips
- Maximum managed positions: `1`
- Check interval: `60` seconds
- Position sizing uses MT5 symbol metadata instead of hardcoded lot assumptions

## Prerequisites

1. MetaTrader 5 installed and logged in
2. `XAUUSD` and `XAGUSD` available with your broker
3. Python `3.12+`

## Installation

```bash
pip install MetaTrader5 streamlit requests
```

## Running The Bot

### Terminal bot

```bash
cd "d:\vs codes\tradin bot"
python mt5_bot.py
```

### Dashboard

```bash
streamlit run app.py
```

Then open `http://localhost:8501`.

## Notes

- The Streamlit app is a monitoring dashboard. It does not directly start or stop live trading.
- The bot only manages positions opened with its own `magic_number`.
- Test on a demo account before using any live funds.
