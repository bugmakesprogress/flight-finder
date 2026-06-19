# flight-finder

长三角出发 · 最便宜往返机票自动扫描器。

多出发地（上海/杭州/无锡/南京）× 全球目的地，一次拉整月每天的最低往返价，按"票价 + 通勤折算"综合成本排序，找出性价比最高的出行方案。

## 特点

- **零注册、零 API key** — 通过 [smart-flights](https://github.com/EBOLABOY/smart-flights) 直接获取 Google Flights 真实数据
- **整月价格一次拉** — 不逐日枚举，用 SearchDates 接口一次请求覆盖全月
- **通勤折算** — 把"从上海去杭州机场的额外成本"算进综合排序
- **灵活配置** — 日期范围、停留天数、出发地、目的地全部可调

## 快速开始

```bash
pip install smart-flights
python3 find_flights.py
```

## 配置

编辑 `find_flights.py` 顶部配置区：

```python
# 日期范围
DATE_FROM = "2026-09-25"    # 最早出发日
DATE_TO   = "2026-10-15"    # 最晚出发日

# 停留天数（每个值跑一轮）
DURATIONS = [7, 10, 14]     # 快速版 ~14分钟
# DURATIONS = [5, 6, 7, 8, 9, 10, 11, 12, 13, 14]  # 完整版 ~47分钟

# 出发机场 + 通勤折算（相对上海=0，单位人民币）
ORIGINS = {
    "SHA": {"name": "上海虹桥", "commute": 0},
    "PVG": {"name": "上海浦东", "commute": 0},
    "HGH": {"name": "杭州萧山", "commute": 120},
    "WUX": {"name": "无锡硕放", "commute": 120},
    "NKG": {"name": "南京禄口", "commute": 160},
}

# 目的地：加 IATA 三字码即可扩展
DESTINATIONS = {
    "IST": "伊斯坦布尔",
    "BCN": "巴塞罗那",
    ...
}
```

## 输出

- 终端打印两张榜：**目的地排名**（每个目的地取最便宜出发地）+ **全部结果排序**
- 完整结果写入 `results.csv`

## 路线图

- [x] 闭口往返全量扫描
- [x] SearchDates 整月最低价
- [ ] 开口程（杭州去 → 某地 → 上海回）
- [ ] 降价监控 + 自动提醒
