#!/bin/bash
cd "$(dirname "$0")"

# Проверить если уже запущен
if screen -list | grep -q "deliverx"; then
    echo "Bot already running. Attaching..."
    screen -r deliverx
else
    echo "Starting bot..."
    screen -dmS deliverx bash -c "source .venv/bin/activate && python -m src.bot"
    echo "Bot started. Attach with: screen -r deliverx"
fi
