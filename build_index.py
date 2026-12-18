#!/usr/bin/env python3
"""Step 3: chained price index of SkyBlock coin prices from Coflnet history.

Usage: python3 -I build_index.py RAW_DIR OUT_DIR

Prices (per item per day)
  * auction items (ah_*.json, Coflnet /item/price/{tag}/history/full): field `avg` (daily average sale price),
    weight volume = `volume` (auctions that day).
  * bazaar items (bz_*.json, Coflnet /bazaar/{tag}/history): mid = (buy + sell) / 2,
    weight volume = `sellMovingWeek`/7 where present, else (buyVolume+sellVolume)/2 as a fallback.
  * A month's price for an item = MEDIAN of its daily prices that month (robust to one-day spikes and gaps).
    A month's volume = SUM of daily volumes. Items need >= 5 priced days in a month, else they drop out of that month.

Index
  * Chained TORNQVIST: ln(I_t / I_{t-1}) = sum_i w_i * ln(p_it / p_i,t-1) over items priced in BOTH months,
    w_i = mean of item i's expenditure share in t-1 and t (share = monthly price * monthly volume, renormalized
    over the common items). Chaining lets items enter and leave; it is a close relative of the Fisher index.
  * Sensitivity: chained JEVONS (equal-weight geometric mean of price relatives), and 300 random 50% subsets of the basket.
  * Price relatives outside [1/20, 20] are discarded (data glitches) and counted.

Groups: `gear` (rare / fixed-supply-ish auction items), `commodity` (bazaar enchanted materials, farmable / craftable),
`cookie` is excluded from the baskets (it is the real-money anchor, analyzed separately).
"""
import json, glob, os, sys, math, random, statistics, csv, collections, datetime as dt
raw, out = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True)
EXCLUDE = {"BOOSTER_COOKIE", "GOD_POTION"}          # real-money / consumable anchors, not basket items
MIN_DAYS = 5
MIN_SERIES_DAYS = 1500       # basket rule fixed in advance: >= ~4 years of priced days; drops short-lived series
daily = {}                                          # (kind, tag) -> {day: (price, volume)}
for f in sorted(glob.glob(os.path.join(raw, "*.json"))):
    n = os.path.basename(f)[:-5]
    if n.startswith("_") or n.startswith("cookie"): continue
    kind, tag = n.split("_", 1)
    if tag in EXCLUDE: continue
    d = {}; rowsd = collections.defaultdict(list)
    for r in json.load(open(f)):
        if kind == "ah":
            if r.get("avg") and r["avg"] > 0: rowsd[r["time"][:10]].append((r["avg"], r.get("volume") or 0))
        else:
            if r.get("buy") and r.get("sell"):
                v = (r.get("sellMovingWeek") or 0) / 7 or ((r.get("buyVolume") or 0) + (r.get("sellVolume") or 0)) / 2
                rowsd[r["timestamp"][:10]].append(((r["buy"] + r["sell"]) / 2, v))
    for day_, x in rowsd.items():                      # several rows per day (older bazaar data): median price, median volume
        d[day_] = (statistics.median(p for p, _ in x), statistics.median(v for _, v in x))
    if len(d) >= MIN_SERIES_DAYS: daily[(kind, tag)] = d
    else: print('excluded (short series):', n, len(d))

monthly = {}                                        # item -> {YYYY-MM: (median price, volume)}
for it, d in daily.items():
    by = collections.defaultdict(list)
    for day, (p, v) in d.items(): by[day[:7]].append((p, v))
    monthly[it] = {m: (statistics.median(p for p, _ in x), sum(v for _, v in x)) for m, x in by.items() if len(x) >= MIN_DAYS}
months = sorted({m for d in monthly.values() for m in d})
print("items:", len(monthly), "(ah %d, bazaar %d)" % (sum(k == "ah" for k, _ in monthly), sum(k == "bz" for k, _ in monthly)), "months", months[0], months[-1])

dropped = [0]
def chain(items, weighted=True):
    idx, level, ns = {}, 100.0, {}
    first = None
    for a, b in zip(months, months[1:]):
        rel = []
        for it in items:
            m = monthly[it]
            if a in m and b in m and m[a][0] > 0 and m[b][0] > 0:
                r = m[b][0] / m[a][0]
                if not (1 / 20 < r < 20): dropped[0] += 1; continue
                rel.append((r, m[a][0] * m[a][1], m[b][0] * m[b][1]))
        if len(rel) < 3: continue                      # need a minimum basket
        if first is None: first = a; idx[a] = level
        if weighted:
            sa = sum(x[1] for x in rel) or 1; sb = sum(x[2] for x in rel) or 1
            w = [((x[1] / sa) + (x[2] / sb)) / 2 for x in rel]
            if sum(w) == 0: w = [1] * len(rel)
        else: w = [1] * len(rel)
        tw = sum(w); level *= math.exp(sum(wi * math.log(x[0]) for wi, x in zip(w, rel)) / tw)
        idx[b] = level; ns[b] = len(rel)
    return idx, ns

GEAR = [k for k in monthly if k[0] == "ah"]; COMM = [k for k in monthly if k[0] == "bz"]
res = {"gear_tornqvist": chain(GEAR), "gear_jevons": chain(GEAR, False),
       "commodity_tornqvist": chain(COMM), "commodity_jevons": chain(COMM, False),
       "all_tornqvist": chain(GEAR + COMM), "all_jevons": chain(GEAR + COMM, False)}
print("price relatives discarded as glitches:", dropped[0])

def rebase(idx, base):
    if base not in idx: return None
    k = 100 / idx[base]; return {m: v * k for m, v in idx.items()}
BASE = "2021-01"
with open(os.path.join(out, "index_monthly.csv"), "w", newline="") as f:
    w = csv.writer(f); names = list(res); w.writerow(["month"] + [n + "_base2021-01=100" for n in names] + [n + "_nitems" for n in names[::2]])
    rb = {n: rebase(res[n][0], BASE) or {} for n in names}
    for m in months:
        w.writerow([m] + [round(rb[n][m], 1) if m in rb[n] else "" for n in names] + [res[n][1].get(m, "") for n in names[::2]])

# basket sensitivity: random 50% subsets, cumulative change 2021-01 -> last month
random.seed(1); END = months[-1]
def cum(items, weighted=True):
    idx = rebase(chain(items, weighted)[0], BASE)
    return idx[END] / 100 if idx and END in idx else None
rs = {}
for name, items in (("gear", GEAR), ("commodity", COMM), ("all", GEAR + COMM)):
    vals = [c for c in (cum(random.sample(items, max(3, len(items) // 2))) for _ in range(300)) if c]
    vals.sort(); rs[name] = (vals[len(vals) // 20], statistics.median(vals), vals[-len(vals) // 20 - 1], len(vals))
json.dump({"base": BASE, "end": END, "random_half_basket_cumulative_ratio_p5_median_p95_n": rs,
           "full_basket_cumulative_ratio": {n: (rb[n].get(END, 0) / 100 or None) for n in res}}, open(os.path.join(out, "sensitivity.json"), "w"), indent=1)
print(json.dumps(rs, indent=1)); print({n: round(rb[n].get(END, 0), 1) for n in res})

loo = {}
for it in GEAR + COMM:
    rest = [x for x in GEAR + COMM if x != it]; c = cum(rest)
    if c: loo[it[1]] = round(c, 3)
full = cum(GEAR + COMM)
json.dump({"full_all_tornqvist_ratio": round(full, 3) if full else None, "leave_one_out_ratio": dict(sorted(loo.items(), key=lambda kv: kv[1]))}, open(os.path.join(out, "leave_one_out.json"), "w"), indent=1)
with open(os.path.join(out, "item_prices_monthly_median.csv"), "w", newline="") as f:
    w = csv.writer(f); w.writerow(["kind", "item", "2021-01", "2022-01", "2023-01", "2024-01", "2025-01", "2026-11"])
    for (k, t), m in sorted(monthly.items()): w.writerow([k, t] + [round(m[x][0]) if x in m else "" for x in ("2021-01", "2022-01", "2023-01", "2024-01", "2025-01", "2026-11")])
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
def pl(ax, idx, label, **kw):
    ms = sorted(idx); ax.plot([dt.date.fromisoformat(m + "-01") for m in ms], [idx[m] for m in ms], label=label, **kw)
fig, ax = plt.subplots(figsize=(10, 5.5))
for n, st in (("gear_tornqvist", "-"), ("commodity_tornqvist", "-"), ("gear_jevons", ":"), ("commodity_jevons", ":")):
    if rb[n]: pl(ax, rb[n], n.replace("_", " "), ls=st, lw=1.5)
ax.set_yscale("log"); ax.grid(alpha=.3); ax.set_ylabel("index, Jan 2021 = 100 (log)"); ax.legend()
ax.set_title("SkyBlock coin price indices (chained, monthly median prices)")
fig.text(.01, .005, "Source: Coflnet price history, sky.coflnet.com (attribution required if published). Fetched 2026-12-18. Basket: %d AH items, %d bazaar items." % (len(GEAR), len(COMM)), fontsize=7)
fig.savefig(os.path.join(out, "index_gear_vs_commodity.png"), dpi=140, bbox_inches="tight")

g = chain(GEAR)[0]; fig, ax = plt.subplots(figsize=(10, 5.5)); pl(ax, rebase(g, min(g)), "gear (auction) basket, Tornqvist", lw=1.5)
ax.set_yscale("log"); ax.grid(alpha=.3); ax.set_ylabel("index, first month = 100 (log)"); ax.legend()
ax.set_title("SkyBlock auction-gear index since %s (chained, monthly median of daily avg sale price)" % min(g), fontsize=10)
fig.text(.01, .005, "Source: Coflnet price history, sky.coflnet.com (attribution required if published). Fetched 2026-12-18. Basket: %d AH items." % len(GEAR), fontsize=7)
fig.savefig(os.path.join(out, "index_gear_full_span.png"), dpi=140, bbox_inches="tight")
