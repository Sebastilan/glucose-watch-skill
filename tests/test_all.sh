#!/bin/sh
# 干净环境端到端:造示例→导入→查→周报→阈值;临时目录,不碰真实数据
set -e; D=$(mktemp -d); export GLUCOSE_WATCH_HOME=$D/h; H=$(dirname "$0")/..
python3 $H/examples/make_sample.py $D/s.csv
G="python3 -I $H/skills/glucose-watch/glucose_watch.py"
$G 导入 $D/s.csv | grep -q '"新增": 672'
$G 导入 $D/s.csv | grep -q '"新增": 0'            # 去重
$G 查 --现在 "2030-01-07 23:50" | grep -q '"最新"'
$G 周报 --现在 "2030-01-07 23:55" | grep -q '偏高次数'
$G 阈值 --高 9 | grep -q '"高": 9'
printf '时间,血糖(mg/dL)\n2030-02-01 08:00,63\n' > $D/m.csv; $G 导入 $D/m.csv | grep -q 'mg/dL'
echo PASS; rm -rf $D
sh "$(dirname "$0")/test_receiver.sh"
