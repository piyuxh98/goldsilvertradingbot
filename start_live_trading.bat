@echo off
echo ========================================
echo    GOLD AND SILVER LIVE TRADING BOT
echo ========================================
echo.
echo WARNING: This will execute live trades in MetaTrader 5.
echo.
echo Press any key to start live trading...
pause > nul

echo.
echo Starting Live Trading Bot...
echo Monitoring prices every 60 seconds
echo Press Ctrl+C to stop
echo.

python mt5_bot.py

echo.
echo Trading stopped.
pause
