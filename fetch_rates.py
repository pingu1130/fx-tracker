# ============================================================
# fetch_rates.py
# 目的：抓國泰世華「今天的牌告匯率」和「過去一年的即期匯率歷史」，
#       存成 CSV 檔，給之後產生網頁、判斷適不適合換匯用。
# ============================================================

import csv                          # 讀寫 CSV 檔（像 Excel 的純文字表格）
import re                           # 正規表示式：從文字裡找出日期時間
import sys                          # 出錯時用來結束程式並回報失敗
from datetime import date, timedelta
from pathlib import Path            # 處理檔案路徑

import requests                     # 發送網路請求（像瀏覽器去開網頁）
from bs4 import BeautifulSoup       # 拆解 HTML，找出我們要的資料

# ---------- 設定區：要改幣別或網址，只要改這裡 ----------
BOARD_URL = "https://www.cathaybk.com.tw/cathaybk/personal/product/deposit/currency-billboard/"
HISTORY_URL = "https://www.cathaybk.com.tw/CathayBK/Web/service/ForiegnHisRateService.ashx"
CURRENCIES = ["USD", "AUD", "JPY"]  # 想加幣別，就在這裡加，例如 "EUR"
HEADERS = {"User-Agent": "Mozilla/5.0"}  # 假裝是一般瀏覽器

DATA_DIR = Path("data")             # 資料都放在 data 資料夾
DAILY_CSV = DATA_DIR / "daily.csv"      # 每天早上抓的牌告（含數位優惠匯率）
HISTORY_CSV = DATA_DIR / "history.csv"  # 國泰官方的即期匯率歷史

# 牌告表格裡的中文名稱 → 我們存檔用的英文代號
RATE_TYPES = {"即期匯率": "spot", "數位通路優惠匯率": "digital", "現鈔匯率": "cash"}


def to_number(text):
    """把 '32.9400' 轉成數字；遇到 '--'（沒有報價）就回傳空值。"""
    try:
        return float(text)
    except ValueError:
        return None


def fetch_board(session):
    """抓牌告頁，回傳：(資料時間, 匯率清單, 驗證用的 Token)。"""
    resp = session.get(BOARD_URL, headers=HEADERS, timeout=30)
    resp.raise_for_status()                          # 網頁打不開就直接報錯
    soup = BeautifulSoup(resp.text, "html.parser")

    # 1) 找「資料時間 Board time：2026年12月04日 13:10:07」
    page_text = soup.get_text(" ")
    m = re.search(r"(\d{4})年(\d{2})月(\d{2})日\s+(\d{2}:\d{2}:\d{2})", page_text)
    if not m:
        sys.exit("❌ 找不到牌告的資料時間，國泰網頁可能改版了")
    board_date = f"{m.group(1)}-{m.group(2)}-{m.group(3)}"
    board_time = m.group(4)

    # 2) 每個幣別是一張 rateCard，裡面有一個表格
    rows = []
    for card in soup.select("div.cubre-o-rateCard"):
        name = card.select_one(".cubre-m-currency__name").get_text(strip=True)  # 例如「美元USD」
        code = name[-3:]                                                        # 取最後 3 個字 → USD
        if code not in CURRENCIES:
            continue
        for tr in card.select("table tr")[1:]:      # [1:] 跳過第一列的表頭
            cells = [td.get_text(strip=True) for td in tr.select("td")]
            if len(cells) == 3 and cells[0] in RATE_TYPES:
                rows.append({
                    "date": board_date,
                    "time": board_time,
                    "currency": code,
                    "rate_type": RATE_TYPES[cells[0]],
                    "buy": to_number(cells[1]),     # 銀行買進＝你賣外幣給銀行的價格
                    "sell": to_number(cells[2]),    # 銀行賣出＝你跟銀行買外幣的價格
                })

    # 3) 查詢歷史資料時要附上的「通行證」（防止別的網站冒用）
    token_input = soup.select_one('input[name="__RequestVerificationToken"]')
    token = token_input["value"] if token_input else ""
    return board_date, board_time, rows, token


def fetch_history(session, token, code, days=365):
    """向國泰的歷史走勢服務查詢某幣別過去 days 天的即期匯率。"""
    end = date.today() - timedelta(days=1)          # 跟國泰網頁一樣，查到昨天為止
    start = end - timedelta(days=days)
    payload = {
        "currency": code,
        "curr_type": "3",                           # 3 = 即期匯率（2 = 現鈔）
        "from_date": start.strftime("%Y/%m/%d"),
        "to_date": end.strftime("%Y/%m/%d"),
        "Token": token,
    }
    resp = session.post(HISTORY_URL, data=payload,
                        headers={**HEADERS, "Referer": BOARD_URL}, timeout=30)
    resp.raise_for_status()
    try:
        items = resp.json()                         # 正常會回傳 JSON 清單
    except ValueError:
        print(f"⚠️ {code} 歷史資料不是 JSON，前 300 字：{resp.text[:300]}")
        return []
    return [{
        "date": item["CurDate"].replace("/", "-"),  # 2026/12/03 → 2026-12-03
        "currency": code,
        "buy": float(item["BuyRate"]),
        "sell": float(item["SellRate"]),
    } for item in items]


def append_daily(rows):
    """把今天的牌告加進 daily.csv；同一天已經有了就先刪掉舊的再寫（避免重複）。"""
    fields = ["date", "time", "currency", "rate_type", "buy", "sell"]
    old = []
    if DAILY_CSV.exists():
        with DAILY_CSV.open(encoding="utf-8") as f:
            old = [r for r in csv.DictReader(f) if r["date"] != rows[0]["date"]]
    with DAILY_CSV.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(old + rows)


def save_history(rows):
    """歷史資料每次都整份重抓、整份覆蓋，最簡單也最不會出錯。"""
    rows.sort(key=lambda r: (r["currency"], r["date"]))
    with HISTORY_CSV.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["date", "currency", "buy", "sell"])
        writer.writeheader()
        writer.writerows(rows)


def main():
    DATA_DIR.mkdir(exist_ok=True)
    session = requests.Session()        # 用同一個 Session，Cookie 會自動帶著走（查歷史需要）

    board_date, board_time, rows, token = fetch_board(session)
    if not rows:
        sys.exit("❌ 牌告頁沒有抓到任何匯率，網頁結構可能改了")
    print(f"✅ 牌告時間 {board_date} {board_time}，抓到 {len(rows)} 筆")
    for r in rows:
        print(f"   {r['currency']} {r['rate_type']:<8} 買進 {r['buy']}  賣出 {r['sell']}")
    append_daily(rows)

    history = []
    for code in CURRENCIES:
        h = fetch_history(session, token, code)
        print(f"✅ {code} 歷史 {len(h)} 筆" + (f"（{h[0]['date']} ~ {h[-1]['date']}）" if h else ""))
        history += h
    if history:
        save_history(history)
    else:
        print("⚠️ 歷史資料一筆都沒抓到，這次先保留舊的 history.csv")


if __name__ == "__main__":             # 直接執行這個檔案時，才跑 main()
    main()
