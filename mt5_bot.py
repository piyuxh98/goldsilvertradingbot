import MetaTrader5 as mt5
import time
import sys
from datetime import datetime
from gold_silver_strategy import gold_silver_ratio
from risk_manager import position_size, calculate_stop_loss_price

class LiveTradingBot:
    def __init__(self):
        self.is_running = False
        self.symbol_gold = "XAUUSD"
        self.symbol_silver = "XAGUSD"
        self.magic_number = 123456
        self.max_positions = 1
        self.check_interval = 60  # Check every 60 seconds

        # Risk parameters
        self.account_balance = 0
        self.risk_per_trade = 0.02  # 2% risk per trade
        self.stop_loss_pips = 50  # 50 pips stop loss

    def initialize_mt5(self):
        """Initialize MT5 connection"""
        if not mt5.initialize():
            print("❌ MT5 initialization failed")
            return False

        print("✅ MT5 initialized successfully")
        print(f"📊 Account: {mt5.account_info().login}")
        print(f"💰 Balance: ${mt5.account_info().balance:.2f}")
        return True

    def get_current_prices(self):
        """Get current gold and silver prices"""
        gold_tick = mt5.symbol_info_tick(self.symbol_gold)
        silver_tick = mt5.symbol_info_tick(self.symbol_silver)

        if gold_tick is None or silver_tick is None:
            print("❌ Failed to get price data")
            return None, None

        return gold_tick, silver_tick

    def get_open_positions(self):
        """Get current open positions"""
        positions = mt5.positions_get()
        return positions if positions else []

    def close_position(self, position):
        """Close an open position"""
        if position.type == mt5.ORDER_TYPE_BUY:
            order_type = mt5.ORDER_TYPE_SELL
            price = mt5.symbol_info_tick(position.symbol).bid
        else:
            order_type = mt5.ORDER_TYPE_BUY
            price = mt5.symbol_info_tick(position.symbol).ask

        close_request = {
            "action": mt5.TRADE_ACTION_DEAL,
            "symbol": position.symbol,
            "volume": position.volume,
            "type": order_type,
            "position": position.ticket,
            "price": price,
            "deviation": 20,
            "magic": self.magic_number,
            "comment": "Auto close",
        }

        result = mt5.order_send(close_request)
        if result.retcode == mt5.TRADE_RETCODE_DONE:
            print(f"✅ Closed position: {position.symbol} - P&L: ${result.price:.2f}")
        else:
            print(f"❌ Failed to close position: {result.comment}")

    def execute_trade(self, symbol, direction, lot_size):
        """Execute a trade"""
        if direction == "BUY":
            order_type = mt5.ORDER_TYPE_BUY
            price = mt5.symbol_info_tick(symbol).ask
        elif direction == "SELL":
            order_type = mt5.ORDER_TYPE_SELL
            price = mt5.symbol_info_tick(symbol).bid
        else:
            return

        # Calculate stop loss using the risk manager
        sl_price = calculate_stop_loss_price(price, self.stop_loss_pips, direction, symbol)

        if sl_price is None:
            print(f"❌ Failed to calculate stop loss for {symbol}")
            return

        order = {
            "action": mt5.TRADE_ACTION_DEAL,
            "symbol": symbol,
            "volume": lot_size,
            "type": order_type,
            "price": price,
            "sl": sl_price,
            "deviation": 20,
            "magic": self.magic_number,
            "comment": f"Gold/Silver Strategy - {direction}",
        }

        result = mt5.order_send(order)
        if result.retcode == mt5.TRADE_RETCODE_DONE:
            print(f"✅ {direction} {symbol} - Lot: {lot_size} - Entry: ${price:.2f} - SL: ${sl_price:.2f}")
        else:
            print(f"❌ Trade failed: {result.comment}")

    def check_trading_conditions(self):
        """Check if trading conditions are met"""
        gold_tick, silver_tick = self.get_current_prices()
        if not gold_tick or not silver_tick:
            return

        # Get trading signal
        signal = gold_silver_ratio(gold_tick.bid, silver_tick.bid)

        # Get account info for position sizing
        account_info = mt5.account_info()
        self.account_balance = account_info.balance

        # Check open positions
        open_positions = self.get_open_positions()
        position_count = len(open_positions)

        print(f"📈 Gold: ${gold_tick.bid:.2f} | Silver: ${silver_tick.bid:.2f} | Ratio: {gold_tick.bid/silver_tick.bid:.2f} | Signal: {signal}")

        # Trading logic
        if signal == "BUY_GOLD" and position_count < self.max_positions:
            # Check if we already have a gold position
            gold_positions = [p for p in open_positions if p.symbol == self.symbol_gold]
            if not gold_positions:
                # Calculate position size
                lot_size = position_size(self.account_balance, self.risk_per_trade, self.stop_loss_pips, self.symbol_gold)
                self.execute_trade(self.symbol_gold, "BUY", lot_size)

        elif signal == "BUY_SILVER" and position_count < self.max_positions:
            # Check if we already have a silver position
            silver_positions = [p for p in open_positions if p.symbol == self.symbol_silver]
            if not silver_positions:
                # Calculate position size
                lot_size = position_size(self.account_balance, self.risk_per_trade, self.stop_loss_pips, self.symbol_silver)
                self.execute_trade(self.symbol_silver, "BUY", lot_size)

        elif signal == "HOLD":
            # Close any open positions if signal is HOLD
            for position in open_positions:
                if position.magic == self.magic_number:
                    self.close_position(position)

    def start_live_trading(self):
        """Start the live trading loop"""
        print("🚀 Starting Live Trading Bot...")
        print("⚠️  WARNING: This will execute real trades!")
        print("📊 Monitoring every", self.check_interval, "seconds")
        print("Press Ctrl+C to stop\n")

        self.is_running = True

        try:
            while self.is_running:
                self.check_trading_conditions()
                time.sleep(self.check_interval)

        except KeyboardInterrupt:
            print("\n🛑 Stopping Live Trading Bot...")
            self.stop_trading()

    def stop_trading(self):
        """Stop trading and close all positions"""
        print("🔄 Closing all open positions...")
        open_positions = self.get_open_positions()

        for position in open_positions:
            if position.magic == self.magic_number:
                self.close_position(position)

        self.is_running = False
        mt5.shutdown()
        print("✅ Trading stopped and MT5 connection closed")

def main():
    bot = LiveTradingBot()

    if not bot.initialize_mt5():
        sys.exit(1)

    try:
        bot.start_live_trading()
    except Exception as e:
        print(f"❌ Error: {e}")
        bot.stop_trading()

if __name__ == "__main__":
    main()
