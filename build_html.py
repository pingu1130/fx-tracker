# ============================================================
# build_html.py
# 目的：讀 data 資料夾裡的匯率 CSV，算出每條換匯路線「今天適不適合換」，
#       再把結果塞進 template.html，產生手機也能看的網頁 docs/index.html。
# ============================================================

import csv
import json
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

# ---------- 設定區：四條換匯路線 ----------
# window = 跟最近幾個營業日比較（一年大約 245 個營業日）
# higher_is_better = 數字越高越划算嗎？
ROUTES = [
    {"id": "audUsd", "name": "澳幣 → 美金", "label": "定期投資美股", "unit": "USD / 1 AUD",
     "digits": 4, "higher_is_better": True,  "window": 245, "window_name": "近 1 年"},
    {"id": "audJpy", "name": "澳幣 → 日圓", "label": "存旅遊基金",   "unit": "JPY / 1 AUD",
     "digits": 2, "higher_is_better": True,  "window": 120, "window_name": "近半年"},
    {"id": "jpy",    "name": "台幣 → 日圓", "label": "出國前換現金", "unit": "TWD / 1 JPY",
     "digits": 4, "higher_is_better": False, "window": 60,  "window_name": "近 60 天"},
    {"id": "aud",    "name": "澳幣 → 台幣", "label": "日常花費",     "unit": "TWD / 1 AUD",
     "digits": 2, "higher_is_better": True,  "window": 60,  "window_name": "近 60 天"},
]
GOOD_PCT = 0.8   # 贏過 80% 的日子 → 適合換

DATA_DIR = Path("data")
OUT_DIR = Path("docs")              # GitHub Pages 會發布這個資料夾


def route_value(route_id, rates):
    """依路線算出要比較的數字。rates 長這樣：{"USD": (買進, 賣出), "AUD": ..., "JPY": ...}"""
    aud_buy = rates["AUD"][0]       # 你把澳幣賣給銀行 → 看銀行「買進」
    usd_sell = rates["USD"][1]      # 你跟銀行買美金 → 看銀行「賣出」
    jpy_sell = rates["JPY"][1]
    if route_id == "audUsd":
        return aud_buy / usd_sell   # 1 澳幣可換多少美金
    if route_id == "audJpy":
        return aud_buy / jpy_sell   # 1 澳幣可換多少日圓
    if route_id == "jpy":
        return jpy_sell             # 1 日圓要多少台幣
    if route_id == "aud":
        return aud_buy              # 1 澳幣可換多少台幣


def load_history():
    """讀 history.csv（即期），整理成 {日期: {幣別: (買進, 賣出)}}，只留三種幣別都有的日子。"""
    by_date = defaultdict(dict)
    with (DATA_DIR / "history.csv").open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            by_date[r["date"]][r["currency"]] = (float(r["buy"]), float(r["sell"]))
    return {d: v for d, v in sorted(by_date.items()) if len(v) == 3}


def load_daily():
    """讀 daily.csv，整理成 {日期: {"time":..., "spot": {...}, "digital": {...}, "cash": {...}}}。"""
    by_date = defaultdict(lambda: defaultdict(dict))
    with (DATA_DIR / "daily.csv").open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            day = by_date[r["date"]]
            day["time"] = r["time"]
            if r["buy"] and r["sell"]:          # 跳過沒有報價的（例如澳幣現鈔）
                day[r["rate_type"]][r["currency"]] = (float(r["buy"]), float(r["sell"]))
    return dict(sorted(by_date.items()))


def evaluate(route, today, history_values):
    """拿今天的數字跟歷史比，回傳評估結果和圖上的兩條參考線。"""
    n = len(history_values)
    better = (lambda v: today >= v) if route["higher_is_better"] else (lambda v: today <= v)
    beat = sum(better(v) for v in history_values) / n      # 今天贏過幾 % 的日子
    lose = 1 - beat
    days = f"{route['window_name']}（{n} 個營業日）"
    if beat >= GOOD_PCT:
        result = ("green", "✅ 適合換", f"比{days}中 {beat:.0%} 的日子都划算")
    elif lose >= GOOD_PCT:
        result = ("red", "⏳ 不適合，再等等", f"比{days}中 {lose:.0%} 的日子都貴")
    else:
        result = ("yellow", "🤔 可以考慮", f"落在中間，贏過{days}中 {beat:.0%} 的日子")

    # 參考線：排序後取第 20% 和第 80% 位置的值
    s = sorted(history_values)
    low, high = s[int(n * 0.2)], s[min(int(n * 0.8), n - 1)]
    good_line, bad_line = (high, low) if route["higher_is_better"] else (low, high)
    return {"color": result[0], "verdict": result[1], "reason": result[2],
            "goodLine": good_line, "badLine": bad_line}


def main():
    history = load_history()
    daily = load_daily()
    today_date = list(daily)[-1]
    today = daily[today_date]

    cards, charts = [], []
    for route in ROUTES:
        # 歷史只取今天以前的日子，最多 window 天
        past_days = [d for d in history if d < today_date][-route["window"]:]
        past_values = [route_value(route["id"], history[d]) for d in past_days]
        today_spot = route_value(route["id"], today["spot"])
        today_digital = route_value(route["id"], today["digital"])
        ev = evaluate(route, today_spot, past_values)

        diff = today_spot - past_values[-1]            # 跟前一個營業日（即期）比
        good = diff > 0 if route["higher_is_better"] else diff < 0
        cards.append({**route, **ev,
                      "digital": today_digital, "spot": today_spot,
                      "diff": diff, "diffGood": good})
        charts.append({"id": route["id"], "name": route["name"], "digits": route["digits"],
                       "higher_is_better": route["higher_is_better"],
                       "windowName": route["window_name"],
                       "points": [[d, v] for d, v in zip(past_days, past_values)] + [[today_date, today_spot]],
                       "goodLine": ev["goodLine"], "badLine": ev["badLine"]})

    # 每日紀錄表格（數位優惠匯率，最新排最上面）
    table = []
    for d, day in reversed(list(daily.items())):
        dg = day.get("digital", {})
        if len(dg) == 3:
            table.append({"date": d, "time": day["time"],
                          "audUsd": route_value("audUsd", dg), "audJpy": route_value("audJpy", dg),
                          "usd": dg["USD"][1], "aud": dg["AUD"][0], "jpy": dg["JPY"][1],
                          "jpyCash": day.get("cash", {}).get("JPY", (None, None))[1]})

    taipei = timezone(timedelta(hours=8))
    data = {"updated": f"{today_date} {today['time'][:5]}",
            "built": datetime.now(taipei).strftime("%Y-%m-%d %H:%M"),
            "historyFrom": list(history)[0],
            "cards": cards, "charts": charts, "table": table}

    # 把資料變成 JSON，塞進網頁模板的 /*__DATA__*/ 位置
    template = Path("template.html").read_text(encoding="utf-8")
    html = template.replace("/*__DATA__*/null", json.dumps(data, ensure_ascii=False))
    OUT_DIR.mkdir(exist_ok=True)
    (OUT_DIR / "index.html").write_text(html, encoding="utf-8")
    print(f"✅ 網頁已產生：docs/index.html（資料時間 {data['updated']}）")
    for c in cards:
        print(f"   {c['name']}：{c['verdict']}｜{c['reason']}")


if __name__ == "__main__":
    main()
