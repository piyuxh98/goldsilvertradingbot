import math

import MetaTrader5 as mt5


def _get_symbol_info(symbol):
    symbol_info = mt5.symbol_info(symbol)
    if symbol_info is None:
        raise ValueError(f"Symbol '{symbol}' is not available in MetaTrader 5")
    return symbol_info


def get_pip_size(symbol="XAUUSD"):
    """Return a pip-sized price increment based on the symbol precision."""
    symbol_info = _get_symbol_info(symbol)
    return symbol_info.point * 10 if symbol_info.digits in (3, 5) else symbol_info.point


def normalize_volume(volume, symbol="XAUUSD"):
    """Clamp and round a volume to the broker-supported lot step."""
    symbol_info = _get_symbol_info(symbol)
    min_volume = symbol_info.volume_min or 0.0
    max_volume = symbol_info.volume_max or volume
    volume_step = symbol_info.volume_step or 0.01

    if volume <= 0:
        return 0.0

    clamped = min(max(volume, min_volume), max_volume)
    steps = math.floor((clamped - min_volume) / volume_step + 1e-9)
    normalized = min_volume + (steps * volume_step)

    decimals = max(0, len(f"{volume_step:.8f}".rstrip("0").split(".")[-1]))
    return round(normalized, decimals)


def calculate_stop_loss_price(entry_price, stop_loss_pips, direction, symbol="XAUUSD"):
    """
    Calculate a stop-loss price using the symbol's quoted precision.
    """
    if stop_loss_pips <= 0:
        raise ValueError("stop_loss_pips must be greater than 0")

    symbol_info = _get_symbol_info(symbol)
    stop_distance = stop_loss_pips * get_pip_size(symbol)

    if direction == "BUY":
        stop_price = entry_price - stop_distance
    elif direction == "SELL":
        stop_price = entry_price + stop_distance
    else:
        raise ValueError("direction must be 'BUY' or 'SELL'")

    return round(stop_price, symbol_info.digits)


def position_size(
    balance,
    risk_percent,
    stop_loss_pips,
    symbol="XAUUSD",
    entry_price=None,
    direction="BUY",
):
    """
    Calculate broker-aware lot sizing from the MT5 contract specification.
    """
    if balance <= 0:
        raise ValueError("balance must be greater than 0")
    if not 0 < risk_percent <= 1:
        raise ValueError("risk_percent must be between 0 and 1")
    if stop_loss_pips <= 0:
        raise ValueError("stop_loss_pips must be greater than 0")
    if entry_price is None:
        raise ValueError("entry_price is required for broker-aware position sizing")

    symbol_info = _get_symbol_info(symbol)
    stop_loss_price = calculate_stop_loss_price(entry_price, stop_loss_pips, direction, symbol)
    order_type = mt5.ORDER_TYPE_BUY if direction == "BUY" else mt5.ORDER_TYPE_SELL
    risk_amount = balance * risk_percent

    loss_per_lot = mt5.order_calc_profit(order_type, symbol, 1.0, entry_price, stop_loss_price)
    if loss_per_lot is None:
        raise RuntimeError(f"Unable to calculate profit/loss for '{symbol}'")

    loss_per_lot = abs(loss_per_lot)
    if loss_per_lot == 0:
        raise RuntimeError(f"Calculated zero stop-loss risk for '{symbol}'")

    raw_volume = risk_amount / loss_per_lot
    volume = normalize_volume(raw_volume, symbol)

    if volume < (symbol_info.volume_min or 0.0):
        raise RuntimeError(
            f"Calculated volume {raw_volume:.4f} is below broker minimum {symbol_info.volume_min}"
        )

    return volume
