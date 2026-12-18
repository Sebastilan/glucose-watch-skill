#!/bin/sh
# 接收器端到端:起本机服务(临时目录、随机端口)→ 用虚构读数模拟手机 POST → 技能「查」读得到;口令错被拒
set -e; D=$(mktemp -d); export GLUCOSE_WATCH_HOME=$D/h; H=$(cd "$(dirname "$0")/.." && pwd); P=$((20000 + $$ % 20000))
python3 -I $H/receiver/glucose_receiver.py --port $P & PID=$!; trap 'kill $PID 2>/dev/null' EXIT
sleep 1; TOK=$(python3 -I $H/receiver/glucose_receiver.py --显示口令)
NOW=$(python3 -c 'import time;print(int(time.time()*1000))')
post() { curl -s -X POST -H "X-Token: $1" -H 'Content-Type: application/json' -d "$2" http://127.0.0.1:$P/reading; }
post "$TOK" "{\"t\":$NOW,\"raw\":\"当前血糖 6.8 mmol/L 平稳\"}" | grep -q '"存": true'
post "$TOK" "{\"t\":$NOW,\"raw\":\"当前血糖 6.8 mmol/L 平稳\"}" | grep -q '"存": false'
post "$TOK" "{\"t\":$((NOW+1000)),\"raw\":\"126 mg/dL\"}" | grep -q '"存": true'
post "$TOK" "{\"t\":$NOW,\"raw\":\"没有数字的通知\"}" | grep -q '没认出'
post wrong "{\"t\":$NOW,\"raw\":\"5 mmol\"}" | grep -q 口令不对
python3 -I $H/skills/glucose-watch/glucose_watch.py 查 | grep -q '"最新": 7'
echo PASS-receiver
