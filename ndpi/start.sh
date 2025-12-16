#!/bin/bash
LOG_DIR="/logs"

while true; do
    TIMESTAMP=$(date +'%Y%m%d')
    LOG_FILE="${LOG_DIR}/ndpi_${TIMESTAMP}.json"

    ndpiReader -i ens3 -k "$LOG_FILE" -K json -B all --cfg=bittorrent,enable,1 -m 5 -f "tcp or udp" --cfg=dpi.guess_on_giveup,0 -d

    sleep 0.5
done

