#!/bin/bash

MARZBAN_API_URL="https://<domain>"

if [ -n "$MARZBAN_API_URL" ]; then
    echo "Ожидание доступности Marzban..."
    for i in {1..30}; do
        if curl -s -k "${MARZBAN_API_URL}" > /dev/null 2>&1; then
            echo "Marzban доступен"
            break
        fi
        if [ $i -eq 30 ]; then
            echo "Marzban недоступен, продолжаем..."
        fi
        sleep 2
    done
    uvicorn webhook_handler:app --host 127.0.0.1 --port 9000 &
    exec python3 -m main
fi

