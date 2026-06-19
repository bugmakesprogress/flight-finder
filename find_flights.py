#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
长三角出发 · 最便宜往返机票 finder v4 — SearchDates 版

每条航线 1 次请求拿整月最低价,140 次查询 ~10 分钟。
零注册、零 API key,数据来自 Google Flights。
"""

import sys
import time
from datetime import date, timedelta

from fli.search.dates import SearchDates, DateSearchFilters
from fli.models import FlightSegment, Airport, PassengerInfo, SeatType, TripType
from fli.models.google_flights.base import LocalizationConfig, Language, Currency

# ============================ 配置区 ============================

ORIGINS = {
    "SHA": {"name": "上海虹桥", "commute": 0},
    "PVG": {"name": "上海浦东", "commute": 0},
    "HGH": {"name": "杭州萧山", "commute": 120},
    "WUX": {"name": "无锡硕放", "commute": 120},
    "NKG": {"name": "南京禄口", "commute": 160},
}

DESTINATIONS = {
    "TBS": "第比利斯",
    "IST": "伊斯坦布尔", "AYT": "安塔利亚",
    "CAI": "开罗", "HRG": "赫尔格达", "SSH": "沙姆沙伊赫",
    "HAN": "河内", "SGN": "胡志明", "DAD": "岘港",
    "KTM": "加德满都",
    "GRU": "圣保罗", "EZE": "布宜诺斯艾利斯",
    "BOG": "波哥大", "MEX": "墨西哥城", "CUN": "坎昆",
    "SVO": "莫斯科", "LED": "圣彼得堡",
    "DEL": "新德里", "BOM": "孟买",
    "HAV": "哈瓦那",
    "BCN": "巴塞罗那", "MAD": "马德里",
    "KEF": "雷克雅未克",
    "ZRH": "苏黎世", "GVA": "日内瓦",
    "FCO": "罗马", "VRN": "维罗纳", "MXP": "米兰",
}

# ========== 日期和停留配置(按需求改这里) ==========
# 方式1: 相对今天(默认)
# WINDOW_START_OFFSET = 3
# WINDOW_DAYS = 30

# 方式2: 指定绝对日期范围(取消注释即生效,优先于方式1)
DATE_FROM = "2026-09-25"    # 最早出发日
DATE_TO   = "2026-10-15"    # 最晚出发日

# 停留天数:每个值跑一轮,想精细就多加,想快就少放
# 推荐: 差2-3天一档足够,相邻天数价格几乎相同
DURATIONS = [7, 10, 14]     # 快速版 ~14分钟
# DURATIONS = [5, 6, 7, 8, 9, 10, 11, 12, 13, 14]  # 完整版 ~47分钟

TOP_N = 30
OUTPUT_CSV = "results.csv"
THROTTLE_SEC = 2

# ============================ 核心逻辑 ============================

def search_dates_cheapest(sd, origin_code, dest_code, from_date, to_date, duration):
    """一次请求拿整月最低价,返回 (price, dep_date, ret_date) 或 None。"""
    try:
        origin_ap = Airport[origin_code]
        dest_ap = Airport[dest_code]
    except KeyError:
        return None

    filters = DateSearchFilters(
        trip_type=TripType.ROUND_TRIP,
        passenger_info=PassengerInfo(adults=1),
        flight_segments=[
            FlightSegment(departure_airport=[[origin_ap, 0]], arrival_airport=[[dest_ap, 0]], travel_date=from_date),
            FlightSegment(departure_airport=[[dest_ap, 0]], arrival_airport=[[origin_ap, 0]],
                          travel_date=(date.fromisoformat(from_date) + timedelta(days=duration)).isoformat()),
        ],
        seat_type=SeatType.ECONOMY,
        from_date=from_date,
        to_date=to_date,
        duration=duration,
    )

    try:
        results = sd.search(filters)
        if not results:
            return None
        best = min(results, key=lambda r: r.price)
        dep = best.date[0].strftime("%Y-%m-%d")
        ret = best.date[1].strftime("%Y-%m-%d")
        return (float(best.price), dep, ret)
    except Exception as e:
        print(f"    [跳过] {origin_code}→{dest_code} dur={duration}: {e}")
        return None


def main():
    lc = LocalizationConfig(language=Language.CHINESE, currency=Currency.CNY)
    sd = SearchDates(localization_config=lc)

    if 'DATE_FROM' in globals() and DATE_FROM:
        from_date = DATE_FROM
        to_date = DATE_TO
    else:
        today = date.today()
        from_date = (today + timedelta(days=WINDOW_START_OFFSET)).isoformat()
        to_date = (today + timedelta(days=WINDOW_START_OFFSET + WINDOW_DAYS)).isoformat()

    total = len(ORIGINS) * len(DESTINATIONS) * len(DURATIONS)

    print(f"出发地: {len(ORIGINS)} 个  目的地: {len(DESTINATIONS)} 个  停留档: {DURATIONS}")
    print(f"日期范围: {from_date} ~ {to_date}")
    print(f"总查询: {total} 次  预估耗时: ~{total * THROTTLE_SEC / 60:.0f} 分钟")
    print(f"数据源: Google Flights (via smart-flights)\n")

    results = []
    done = 0

    for origin, ometa in ORIGINS.items():
        for dest, dname in DESTINATIONS.items():
            best = None
            for dur in DURATIONS:
                done += 1
                r = search_dates_cheapest(sd, origin, dest, from_date, to_date, dur)
                if r and (best is None or r[0] < best[0]):
                    best = (r[0], r[1], r[2], dur)
                time.sleep(THROTTLE_SEC)
                pct = done * 100 // total
                print(f"  [{done}/{total} {pct}%] {ometa['name']}→{dname}", end="\r", flush=True)

            if best:
                price, dep, ret, dur = best
                commute = ometa["commute"]
                combined = price + commute
                results.append({
                    "combined": combined,
                    "price": price,
                    "commute": commute,
                    "origin": origin,
                    "origin_name": ometa["name"],
                    "dest": dest,
                    "dest_name": dname,
                    "depart": dep,
                    "return": ret,
                    "duration": dur,
                })

    print()
    if not results:
        print("没查到任何价格。可能是网络问题或限流,稍后再试。")
        return

    # 去重:同一目的地只保留综合成本最低的出发地
    best_per_dest = {}
    for r in results:
        d = r["dest"]
        if d not in best_per_dest or r["combined"] < best_per_dest[d]["combined"]:
            best_per_dest[d] = r

    # 全部结果按综合成本排序
    results.sort(key=lambda x: x["combined"])
    dest_ranking = sorted(best_per_dest.values(), key=lambda x: x["combined"])

    # === 输出1: 目的地排名(每个目的地只取最便宜的出发地) ===
    print("\n" + "=" * 95)
    print(f"目的地排名 · 每个目的地取最便宜的出发地 (Top {min(TOP_N, len(dest_ranking))})")
    print("=" * 95)
    print(f"{'#':<3} {'最佳出发':<12} {'目的地':<14} {'去程':<12} {'回程':<12} {'停留':>4} {'票价':>8} {'通勤':>6} {'综合':>9}")
    print("-" * 95)
    for i, r in enumerate(dest_ranking[:TOP_N], 1):
        print(f"{i:<3} {r['origin_name']+'('+r['origin']+')':<12} {r['dest_name']+'('+r['dest']+')':<14} "
              f"{r['depart']:<12} {r['return']:<12} {r['duration']:>4}天 {r['price']:>8.0f} {r['commute']:>6} {r['combined']:>9.0f}")

    # === 输出2: 全部结果(看各出发地差异) ===
    print(f"\n{'=' * 95}")
    print(f"全部结果 · 按综合成本排序 (Top {TOP_N})")
    print("=" * 95)
    print(f"{'#':<3} {'出发':<12} {'目的地':<14} {'去程':<12} {'回程':<12} {'停留':>4} {'票价':>8} {'通勤':>6} {'综合':>9}")
    print("-" * 95)
    for i, r in enumerate(results[:TOP_N], 1):
        print(f"{i:<3} {r['origin_name']+'('+r['origin']+')':<12} {r['dest_name']+'('+r['dest']+')':<14} "
              f"{r['depart']:<12} {r['return']:<12} {r['duration']:>4}天 {r['price']:>8.0f} {r['commute']:>6} {r['combined']:>9.0f}")

    # CSV
    with open(OUTPUT_CSV, "w", encoding="utf-8") as f:
        f.write("排名,出发机场,出发城市,目的机场,目的城市,出发日,返回日,停留天数,票价,通勤折算,综合成本\n")
        for i, r in enumerate(results, 1):
            f.write(f"{i},{r['origin']},{r['origin_name']},{r['dest']},{r['dest_name']},"
                    f"{r['depart']},{r['return']},{r['duration']},{r['price']:.0f},{r['commute']},{r['combined']:.0f}\n")
    print(f"\n完整结果已写入 {OUTPUT_CSV}（共 {len(results)} 条）")


if __name__ == "__main__":
    main()
