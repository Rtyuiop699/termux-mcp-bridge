#!/bin/bash
cd ~/termux-mcp-bridge
pkill -9 -f server.py
pkill -9 -f cloudflared
sleep 1
export MCP_TOKEN=super28
source .venv/bin/activate
LD_PRELOAD="$PREFIX/lib/libpython3.14.so" python server.py > server.log 2>&1 &
cloudflared tunnel --url http://127.0.0.1:8765 > cloudflared.log 2>&1 &
echo انتظار الرابط...
URL=""
for i in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20 21 22 23 24 25 26 27 28 29 30
do
  URL=$(grep -o 'https://[^ ]*trycloudflare.com' cloudflared.log | grep -v api | head -1)
  if [ -n "$URL" ]; then break; fi
  sleep 1
done
echo ==============================
echo رابط MCP:
echo $URL/mcp
echo ==============================
echo اضغط Ctrl+C للايقاف
wait
