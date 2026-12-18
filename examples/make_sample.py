"""生成完全虚构的示例 CSV(随机种子固定),不含任何真人数据。用法: python3 make_sample.py 输出.csv"""
import csv, math, random, sys, datetime as dt
random.seed(7); t0 = dt.datetime(2030, 1, 1, 0, 0)
with open(sys.argv[1], "w", newline="") as f:
    w = csv.writer(f); w.writerow(["时间", "血糖(mmol/L)"])
    for i in range(7 * 96):
        t = t0 + dt.timedelta(minutes=15 * i); h = t.hour + t.minute / 60
        v = 5.8 + 1.6 * math.sin((h - 6) / 24 * 6.283 * 3) * 0.8 + random.gauss(0, .35)
        if i % 96 == 40: v += 4.5  # 造一个偏高
        if i % 96 == 14 and i // 96 == 2: v = 3.4  # 造一个偏低
        w.writerow([t.strftime("%Y-%m-%d %H:%M"), f"{v:.1f}"])
