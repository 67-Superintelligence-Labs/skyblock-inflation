#!/usr/bin/env python3
"""Cookie coins-per-gem vs basket indices, all rebased to 2021-01 = 100 (monthly medians). Usage: python3 -I compare.py DIR"""
import csv, sys, os, statistics as st, datetime as dt
d = sys.argv[1]
cookie = {}
for r in csv.DictReader(open(os.path.join(d, "cookie_coins_per_usd.csv"))):
    cookie.setdefault(r["date"][:7], []).append(int(r["coins_per_gem"]))
cookie = {m: st.median(v) for m, v in cookie.items() if len(v) >= 5}
idx = {r["month"]: r for r in csv.DictReader(open(os.path.join(d, "index_monthly.csv")))}
b = cookie["2021-01"]; cookie = {m: v / b * 100 for m, v in cookie.items()}
print("cookie coins/gem, Jan 2021 = 100 ->", {m: round(cookie[m]) for m in ("2021-01", "2022-01", "2023-01", "2024-01", "2025-01", "2026-11") if m in cookie})
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
fig, ax = plt.subplots(figsize=(10, 5.5))
def pl(s, lab, **kw):
    ms = sorted(s); ax.plot([dt.date.fromisoformat(m + "-01") for m in ms], [s[m] for m in ms], label=lab, **kw)
pl({m: v for m, v in cookie.items() if m >= "2021-01"}, "Booster Cookie coins per gem (cost fixed at 325 gems)", lw=2)
for col, lab, st_ in (("all_tornqvist_base2021-01=100", "item basket, value-weighted (Tornqvist)", "-"), ("all_jevons_base2021-01=100", "item basket, equal-weighted (Jevons)", "--")):
    pl({m: float(r[col]) for m, r in idx.items() if r[col] and m >= "2021-01"}, lab, ls=st_, lw=1.5)
ax.set_yscale("log"); ax.grid(alpha=.3); ax.set_ylabel("Jan 2021 = 100 (log)"); ax.legend(fontsize=8)
ax.set_title("Coins per gem vs coin prices of long-lived items (monthly medians)", fontsize=11)
fig.text(.01, .005, "Source: Coflnet price history, sky.coflnet.com (attribution required if published). Fetched 2026-12-18. 22 auction + 46 bazaar items. Dec 2026 is a partial month.", fontsize=7)
fig.savefig(os.path.join(d, "cookie_vs_basket.png"), dpi=140, bbox_inches="tight")
