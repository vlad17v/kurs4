#!/bin/bash

echo "Запуск webhook_handler..."
exec uvicorn webhook_handler:app --host 127.0.0.1 --port 9000