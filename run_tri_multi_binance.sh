#!/bin/bash

export PYTHONPATH=src
export DEBUG=Price
export DRY_RUN=1
export TRI_EXCHANGE=binance
export TRI_FEE_TAKER=0.0006
export TRI_MIN_EDGE=0.0005
export TRI_TTL_MS=1200
export COOLDOWN_MS=1500

while read A B C; do
  echo "=== START $A-$B-$C ==="

  TRI_EXCHANGE=binance \
  BINANCE_A=$A \
  BINANCE_B=$B \
  BINANCE_C=$C \
  python src/main_tri_multi.py &

  sleep 5
done < tri_routes.txt

wait
