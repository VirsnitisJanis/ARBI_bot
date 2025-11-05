
source venv/bin/activate
export PYTHONPATH=src
export TRI_EXCHANGE=binance
export DRY_RUN=1
export TRI_MIN_EDGE=0.0015
export TRI_FEE_TAKER=0.0006
export DEBUG=Price

while read A B C; do
  BINANCE_A=$A BINANCE_B=$B BINANCE_C=$C python src/safe_live.py &
  sleep 3
done < tri_routes.txt
wait

