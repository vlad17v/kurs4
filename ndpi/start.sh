#!/bin/bash
LOG_DIR="/logs"

while true; do
    TIMESTAMP=$(date +'%Y%m%d')
    LOG_FILE="${LOG_DIR}/ndpi_${TIMESTAMP}.json"

    ndpiReader -i ens3 -k "${LOG_FILE}" -K json -m 60 --cfg=tls,dpi.heuristics,0x07 --cfg=tls,application_blocks_tracking,1 --cfg=dns,subclassification,1 -d

    sleep 0.5
done