#!/usr/bin/env python3
"""Step 2: Booster Cookie coin price -> coins per gem (and coins per USD under stated assumptions).
Usage: python3 -I cookie_rate.py RAW_DIR OUT_DIR   (RAW_DIR has cookie_bz_latest.json + bz_*.json)
Price used: per row mid = (buy + sell) / 2 from Coflnet bazaar history (fields 'buy','sell'); daily value = median of that day's rows (1 row/day from 2021-06 on, up to ~12 rows/day earlier).
Cookie = 325 SkyBlock Gems (wiki, current; historical price changes NOT found)."""
import json, glob, sys, os, csv, datetime as dt
raw, out = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True)
rows = json.load(open(os.path.join(raw, "cookie_bz_latest.json")))
for f in glob.glob(os.path.join(raw, "bz_*.json")): rows += json.load(open(f))
import statistics as _st
_by = {}
for r in rows:
    if r.get("buy") and r.get("sell") and r.get("buyVolume") is not None:
        _by.setdefault(r["timestamp"][:10], []).append((r["buy"] + r["sell"]) / 2)
day = {d: _st.median(v) for d, v in _by.items()}                  # daily value = MEDIAN of that day's rows
days = sorted(day)
# outlier filter: drop days > 3x or < 1/3 of the centered 15-day median (reported below)
import statistics
def _med(i): w = [day[days[j]] for j in range(max(0, i-7), min(len(days), i+8))]; return statistics.median(w)
bad = [d for i, d in enumerate(days) if not (1/3 < day[d] / _med(i) < 3)]
for d in bad: del day[d]
days = sorted(day); print("outlier days dropped:", bad)
GEMS = 325
# gems per USD, from CURRENT store bundles (wiki): 700/$5.99 .. 17000/$119.99
G_LOW, G_HIGH = 700 / 5.99, 17000 / 119.99
with open(os.path.join(out, "cookie_coins_per_usd.csv"), "w", newline="") as f:
    w = csv.writer(f); w.writerow(["date", "cookie_mid_coins", "coins_per_gem", "coins_per_usd_if_116.9_gems_per_usd", "coins_per_usd_if_141.7_gems_per_usd"])
    for d in days:
        p = day[d]; w.writerow([d, round(p), round(p / GEMS), round(p / GEMS * G_LOW), round(p / GEMS * G_HIGH)])
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
x = [dt.date.fromisoformat(d) for d in days]; y = [day[d] / GEMS for d in days]
fig, ax = plt.subplots(figsize=(10, 5)); ax.plot(x, y, lw=1.2)
ax.set_yscale("log"); ax.set_ylabel("coins per gem (log scale)"); ax.grid(alpha=.3)
ax.set_title("Booster Cookie bazaar price / 325 gems (daily mid of buy & sell)")
fig.text(.01, .01, "Source: Coflnet bazaar history, sky.coflnet.com. Gem cost assumed constant at 325. Fetched 2026-12-18.", fontsize=7)
fig.savefig(os.path.join(out, "cookie_coins_per_gem.png"), dpi=140, bbox_inches="tight")
print(days[0], days[-1], len(days))
for d in days[::365] + [days[-1]]: print(d, round(day[d]), round(day[d] / GEMS))
