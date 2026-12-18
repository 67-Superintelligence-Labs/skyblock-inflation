#!/usr/bin/env python3
"""Step 2 + extras: farmable vs rare indices, with post-2021 items added.   Usage: python3 -I build_index_ext.py RAW_DIR RAW_EXT_DIR OUT_DIR

GROUP RULE (mechanical, applied to every item):
  farmable/craftable = the item is a Bazaar product (its Coflnet file is bz_*)  -> enchanted materials and other bulk goods
  rare/drop-limited  = the item is traded on the Auction House only (file ah_*)  -> gear, armor, weapons
  Known misfits of the rule are listed in README (e.g. bazaar-listed mob drops that are not really farmable at scale).
BASKETS:  'orig' = the 22 AH + 46 bazaar items of build_index.py;  'ext' = orig + sampled post-2021 and extra items (fetch_ext.py).
ENTRY RULE: for every item the first LAUNCH=3 priced months are dropped (applies to old items too: they lose 2019/2020 launch months).
Items need >= MIN_SERIES_DAYS priced days (AH ext items: 365) to be used.  Prices/volumes/aggregation exactly as build_index.py
(daily = median of that day's rows; month = median of daily prices, >= 5 days; Tornqvist weights = price x volume shares).
ACTIVITY PROXY: monthly traded value = sum over the ORIGINAL bazaar items of (monthly median price x monthly median daily volume field x 30),
 from 2021-06 only (earlier months use a different volume field)."""
import json, glob, os, sys, math, random, statistics, csv, collections, datetime as dt
raw, rawx, out = sys.argv[1:4]
MIN_DAYS, LAUNCH = 5, 3
def load(d, minser):
    res = {}
    for f in sorted(glob.glob(os.path.join(d, "*.json"))):
        n = os.path.basename(f)[:-5]
        if n[:3] not in ("ah_", "bz_"): continue
        kind, tag = n.split("_", 1)
        if tag in ("BOOSTER_COOKIE", "GOD_POTION") or tag[:4].isdigit(): continue
        rows = collections.defaultdict(list)
        for r in json.load(open(f)):
            if kind == "ah":
                if r.get("avg") and r["avg"] > 0: rows[r["time"][:10]].append((r["avg"], r.get("volume") or 0))
            elif r.get("buy") and r.get("sell"):
                v = (r.get("sellMovingWeek") or 0) / 7 or ((r.get("buyVolume") or 0) + (r.get("sellVolume") or 0)) / 2
                rows[r["timestamp"][:10]].append(((r["buy"] + r["sell"]) / 2, v))
        dd = {k: (statistics.median(p for p, _ in x), statistics.median(v for _, v in x)) for k, x in rows.items()}
        if len(dd) >= (minser if kind == "bz" else minser): res[(kind, tag)] = dd
    return res
orig = load(raw, 1500); ext = {k: v for k, v in load(rawx, 365).items() if k not in orig}
print("orig items", len(orig), "ext items", len(ext), "(ah %d, bz %d)" % (sum(k[0] == "ah" for k in ext), sum(k[0] == "bz" for k in ext)))

def monthly_of(daily):
    m = {}
    for it, d in daily.items():
        by = collections.defaultdict(list)
        for day, (p, v) in d.items(): by[day[:7]].append((p, v))
        mm = {k: (statistics.median(p for p, _ in x), sum(v for _, v in x)) for k, x in by.items() if len(x) >= MIN_DAYS}
        for k in sorted(mm)[:LAUNCH]: del mm[k]                         # drop launch months
        m[it] = mm
    return m
mo, mx = monthly_of(orig), monthly_of(ext)
allm = {**mo, **mx}; months = sorted({m for d in allm.values() for m in d})
firsts = {it: min(d) for it, d in allm.items() if d}
post = [it for it in ext if firsts.get(it, "0") > "2021-01"]
print("items whose (post-launch) series starts after 2021-01:", len(post), "of", len(ext), "ext;", sum(firsts[i] > "2021-01" for i in orig if i in firsts), "of orig")
dropped = [0]
def chain(items, weighted=True):
    idx, level, first, ns = {}, 100.0, None, {}
    for a, b in zip(months, months[1:]):
        rel = []
        for it in items:
            m = allm[it]
            if a in m and b in m and m[a][0] > 0 and m[b][0] > 0:
                r = m[b][0] / m[a][0]
                if not (1 / 20 < r < 20): dropped[0] += 1; continue
                rel.append((r, m[a][0] * m[a][1], m[b][0] * m[b][1]))
        if len(rel) < 3: continue
        if first is None: first = a; idx[a] = level
        if weighted:
            sa = sum(x[1] for x in rel) or 1; sb = sum(x[2] for x in rel) or 1
            w = [((x[1] / sa) + (x[2] / sb)) / 2 for x in rel]
            if sum(w) == 0: w = [1] * len(rel)
        else: w = [1] * len(rel)
        level *= math.exp(sum(wi * math.log(x[0]) for wi, x in zip(w, rel)) / sum(w)); idx[b] = level; ns[b] = len(rel)
    return idx, ns
BASE = "2021-01"
def rebase(idx):
    return {m: v * 100 / idx[BASE] for m, v in idx.items()} if BASE in idx else {}
G = {"farmable": lambda it: it[0] == "bz", "rare": lambda it: it[0] == "ah"}
res = {}; counts = {}
for g, f in G.items():
    for bk, pool in (("orig", [i for i in mo if f(i)]), ("ext", [i for i in allm if f(i)])):
        counts[(g, bk)] = len(pool)
        for meth, wt in (("tornqvist", True), ("jevons", False)):
            res[(g, bk, meth)] = chain(pool, wt)
print("items per group/basket:", {"%s/%s" % k: v for k, v in counts.items()}, "| glitch relatives dropped:", dropped[0])
rb = {k: rebase(v[0]) for k, v in res.items()}
END = months[-1]
# half-basket sensitivity (300 random 50% subsets), ratio END/2021-01
random.seed(1); sens = {}
for g, f in G.items():
    for bk in ("orig", "ext"):
        pool = [i for i in (mo if bk == "orig" else allm) if f(i)]
        for meth, wt in (("tornqvist", True), ("jevons", False)):
            vals = []
            for _ in range(300):
                idx = rebase(chain(random.sample(pool, max(3, len(pool) // 2)), wt)[0])
                if END in idx: vals.append(idx[END] / 100)
            vals.sort(); sens["%s/%s/%s" % (g, bk, meth)] = {"p5": round(vals[len(vals) // 20], 3), "median": round(statistics.median(vals), 3), "p95": round(vals[-len(vals) // 20 - 1], 3),
                                                              "full_basket": round(rb[(g, bk, meth)].get(END, float("nan")) / 100, 3), "n_items": len(pool)}
json.dump({"base": BASE, "end": END, "launch_months_dropped": LAUNCH, "ratio_end_over_2021-01": sens}, open(os.path.join(out, "sensitivity_ext.json"), "w"), indent=1)
for k, v in sens.items(): print(k, v)
with open(os.path.join(out, "index_ext_monthly.csv"), "w", newline="") as f:
    w = csv.writer(f); keys = sorted(res); w.writerow(["month"] + ["%s_%s_%s" % k for k in keys] + ["nitems_%s_%s_tornqvist" % (g, b) for g in G for b in ("orig", "ext")])
    for m in months:
        w.writerow([m] + [round(rb[k][m], 1) if m in rb[k] else "" for k in keys] + [res[(g, b, "tornqvist")][1].get(m, "") for g in G for b in ("orig", "ext")])
# trade-value activity proxy (original bazaar items, fixed set, from 2021-06)
act = collections.defaultdict(float)
for it, d in orig.items():
    if it[0] != "bz": continue
    by = collections.defaultdict(list)
    for day, (p, v) in d.items():
        if day >= "2021-06-01": by[day[:7]].append((p, v))
    for m, x in by.items():
        if len(x) >= MIN_DAYS: act[m] += statistics.median(p for p, _ in x) * statistics.median(v for _, v in x) * 30   # robust: median price x median daily volume x 30
for m in sorted(act): pass
with open(os.path.join(out, "bazaar_traded_value_monthly.csv"), "w", newline="") as f:
    w = csv.writer(f); w.writerow(["month", "sum_medianprice_x_mediandailyvolume_x30_coins_original_46_bazaar_items"]); [w.writerow([m, round(act[m])]) for m in sorted(act)]
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
def pl(ax, s, lab, **kw):
    ms = sorted(s); ax.plot([dt.date.fromisoformat(m + "-01") for m in ms if m >= "2020-06"], [s[m] for m in ms if m >= "2020-06"], label=lab, **kw)
fig, axs = plt.subplots(1, 2, figsize=(13, 5.2), sharey=True)
for ax, meth in zip(axs, ("tornqvist", "jevons")):
    for g, c in (("farmable", "tab:green"), ("rare", "tab:red")):
        pl(ax, rb[(g, "orig", meth)], "%s, original basket (%d)" % (g, counts[(g, "orig")]), color=c, ls="--", lw=1.2)
        pl(ax, rb[(g, "ext", meth)], "%s, extended basket (%d)" % (g, counts[(g, "ext")]), color=c, lw=1.8)
    ax.set_yscale("log"); ax.grid(alpha=.3); ax.set_title("chained " + ("Tornqvist (value-weighted)" if meth == "tornqvist" else "Jevons (equal-weighted)"), fontsize=10); ax.legend(fontsize=7)
axs[0].set_ylabel("Jan 2021 = 100 (log)")
fig.text(.01, .005, "Source: Coflnet price history (sky.coflnet.com; attribution required if published); items' first 3 months dropped; Dec 2026 partial. Fetched 2026-12-18.", fontsize=7)
fig.savefig(os.path.join(out, "index_farmable_vs_rare.png"), dpi=140, bbox_inches="tight")
fig, ax = plt.subplots(figsize=(10, 4.5)); ms = sorted(act)
ax.plot([dt.date.fromisoformat(m + "-01") for m in ms], [act[m] / 1e12 for m in ms]); ax.set_ylabel("trillion coins per month (proxy)"); ax.grid(alpha=.3)
ax.set_title("Bazaar activity proxy: median price x median daily volume x 30, original 46 bazaar items", fontsize=10)
fig.text(.01, .005, "Source: Coflnet bazaar history. Volume field = sellMovingWeek/7. Fixed item set, not total market. Dec 2026 partial.", fontsize=7)
fig.savefig(os.path.join(out, "bazaar_activity_proxy.png"), dpi=140, bbox_inches="tight")
