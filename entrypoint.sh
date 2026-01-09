#!/bin/bash
cd ~/it/personal/davay-lama/

# Проверить если уже запущен
if screen -list | grep -q "davay_lama_zakaz_bot"; then
    echo "Bot already running. Attaching..."
    screen -r davay_lama_zakaz_bot
else
    echo "Starting bot..."
    screen -dmS davay_lama_zakaz_bot bash -c "source .venv/bin/activate && python -m src.bot"
    echo "Bot started. Attach with: screen -r davay_lama_zakaz_bot"
fi
