#!/bin/bash
LOG_DIR="/logs"

while true; do
    TIMESTAMP=$(date +'%Y%m%d')
    LOG_FILE="${LOG_DIR}/ndpi_${TIMESTAMP}.json"

    ndpiReader -i ens3 -k log.json -K json -m 5 --cfg=dpi.guess_on_giveup,0 -d 
    jq -c 'select(
  (.ndpi.proto? | test("BitTorrent|YouTube|Netflix|Hulu|Twitch|Spotify|SoundCloud|HLS|MPEGdash|DASH"; "i"))
  or (.ndpi.category? == "Media")
  or (.ndpi.hostname? | test("youtube|googlevideo|netflix|hulu|twitch|spotify|soundcloud"; "i"))
)' log.json >> "$LOG_FILE"
    rm log.json

    sleep 0.5
done

