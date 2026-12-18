#!/usr/bin/env python3
"""Step 1: event study of Booster Cookie coins-per-gem.  Usage: python3 -I event_study.py WORK_DIR OUT_DIR
WORK_DIR needs: cl.txt (wiki changelog page titles), mod.json (wiki mayor data module), as fetched in this session.
Method (stated so it can be criticised):
  * Jumps = the 8 largest |log month-on-month change| of the MONTHLY MEDIAN of daily coins/gem (months with >= 5 days).
  * Each jump is DATED with the daily series: within [first day of previous month, last day of jump month] find the day t that
    maximises |ln(median(next 14 days from t) / median(prev 14 days before t))|. Size = that ratio. Not a formal statistical break test.
  * Candidate events are matched within +/- 7 days of the dated jump: (a) wiki changelog entries (dated by page title) whose text mentions
    cookie / gem / bazaar; (b) mayor terms in office (a term is ~5 real days, so some mayor ALWAYS overlaps: weak evidence);
    (c) a short hand list of cookie changes and store events (sources below).
  'coincides with' is all this shows. No causal claim is made."""
import csv, json, re, sys, os, time, urllib.request, urllib.parse, statistics as st, datetime as dt, math
work, out = sys.argv[1], sys.argv[2]
D = dt.date.fromisoformat
daily = {r["date"]: int(r["coins_per_gem"]) for r in csv.DictReader(open(os.path.join(out, "cookie_coins_per_usd.csv")))}
days = sorted(daily)
bym = {}
for d in days: bym.setdefault(d[:7], []).append(daily[d])
mon = {m: st.median(v) for m, v in bym.items() if len(v) >= 5}
ms = sorted(mon)
chg = [(abs(math.log(mon[b] / mon[a])), b, math.log(mon[b] / mon[a])) for a, b in zip(ms, ms[1:]) if b == (D(a + "-01").replace(day=28) + dt.timedelta(days=4)).strftime("%Y-%m")]
top = sorted(chg, reverse=True)[:8]
def med(a, b):
    v = [daily[d] for d in days if a <= D(d) < b]; return st.median(v) if len(v) >= 7 else None
def date_jump(m):
    lo = (D(m + "-01") - dt.timedelta(days=31)).replace(day=1); hi = (D(m + "-01").replace(day=28) + dt.timedelta(days=4)).replace(day=1)
    best = None; t = lo + dt.timedelta(days=14)
    while t < hi:
        a, b = med(t - dt.timedelta(days=14), t), med(t, t + dt.timedelta(days=14))
        if a and b:
            s = abs(math.log(b / a))
            if best is None or s > best[0]: best = (s, t, b / a)
        t += dt.timedelta(days=1)
    return best[1], best[2]
jumps = []
for _, m, lg in sorted(top, key=lambda x: x[1]):
    t, r = date_jump(m); jumps.append({"month": m, "mom_ratio": round(math.exp(lg), 3), "date": t, "ratio14": round(r, 3)})

# changelog entries
MON = {n: i for i, n in enumerate(["January","February","March","April","May","June","July","August","September","October","November","December"], 1)}
cl = []
for l in open(os.path.join(work, "cl.txt")):
    m = re.match(r"Changelog/(\d{4})/([A-Za-z]+) (\d+)", l.strip())
    if m and m.group(2) in MON: cl.append((dt.date(int(m.group(1)), MON[m.group(2)], int(m.group(3))), l.strip()))
cl.sort()
WIKI = "https://hypixelskyblock.minecraft.wiki"
cache = os.path.join(work, "cl_text.json"); texts = json.load(open(cache)) if os.path.exists(cache) else {}
def fetch(titles):
    need = [t for t in titles if t not in texts]
    for i in range(0, len(need), 20):
        q = "|".join(need[i:i + 20])
        url = WIKI + "/api.php?action=query&prop=revisions&rvslots=main&rvprop=content&format=json&titles=" + urllib.parse.quote(q)
        time.sleep(1.0)
        d = json.load(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "research-feasibility/0.1"}), timeout=60))
        for p in d["query"]["pages"].values():
            texts[p["title"]] = p.get("revisions", [{}])[0].get("slots", {}).get("main", {}).get("*", "") if "revisions" in p else ""
    json.dump(texts, open(cache, "w"))
want = sorted({t for j in jumps for d, t in cl if abs((d - j["date"]).days) <= 7})
fetch(want)
KW = re.compile(r"[^\n]{0,60}(booster cookie|\bgems?\b|bazaar|auction)[^\n]{0,60}", re.I)

# mayors
mod = json.load(open(os.path.join(work, "mod.json")))
mt = next(iter(mod["query"]["pages"].values()))["revisions"][0]["slots"]["main"]["*"]
mayors = []
for m in re.finditer(r"\[(\d+)\] = \{\s*date = \"([A-Za-z]+ \d+, \d{4})\".*?mayor = \{\s*name = \"([^\"]+)\",\s*perks = \{([^}]*)\}", mt, re.S):
    try: d = dt.datetime.strptime(m.group(2), "%b %d, %Y").date()
    except ValueError: continue
    mayors.append((d, m.group(3), re.findall(r"Perks\.(\w+)", m.group(4))))
mayors.sort()

HAND = [  # (date, label, source). Cookie changes: wiki Booster_Cookie history; verify before citing.
 ("2020-09-08", "Booster Cookie and gems added (0.9)", "https://hypixelskyblock.minecraft.wiki/w/Booster_Cookie"),
 ("2021-04-21", "Cookies added to Bazaar for Ironman profiles (0.11.4)", "https://hypixelskyblock.minecraft.wiki/w/Booster_Cookie"),
 ("2021-06-17", "Maintenance: compensation cookies (untradeable)", "https://hypixelskyblock.minecraft.wiki/w/Booster_Cookie"),
 ("2022-07-25", "Cookie now gives Wisdom, allows /hex", "https://hypixelskyblock.minecraft.wiki/w/Booster_Cookie"),
 ("2022-08-18", "/hex added (0.14); +20% Skill XP -> +20 Wisdom", "https://hypixelskyblock.minecraft.wiki/w/Booster_Cookie"),
 ("2022-08-27", "Wisdom +20 -> +25 per skill", "https://hypixelskyblock.minecraft.wiki/w/Booster_Cookie"),
 ("2023-07-12", "/show added; stash sellable (0.19.1)", "https://hypixelskyblock.minecraft.wiki/w/Booster_Cookie"),
 ("2024-04-24", "Chocolate Factory +0.25x (0.20.1)", "https://hypixelskyblock.minecraft.wiki/w/Booster_Cookie"),
 ("2025-09-02", "/call added (0.23.4)", "https://hypixelskyblock.minecraft.wiki/w/Booster_Cookie"),
 ("2025-11-21", "Gems: Elizabeth gives 75 gems; MVP++ 500 gems/month", "https://hypixelskyblock.minecraft.wiki/w/SkyBlock_Gems"),
 ("2026-04-15", "Gem bundle price increase effective (announced 04-08), ~15% per gem", "https://hypixelskyblock.minecraft.wiki/w/Changelog/2026/April_8"),
 ("2026-06-10", "Free cookie from Security Hall quest (per profile; not sellable)", "https://hypixelskyblock.minecraft.wiki/w/Booster_Cookie"),
 ("2026-11-17", "Cookie Magic Find +15 -> +10 (0.27.3)", "https://hypixelskyblock.minecraft.wiki/w/Booster_Cookie"),
 ("2026-11-24", "Black Friday bundles (to 11-30)", "https://hypixel.net/threads/2026-black-friday-bundles.6172128/"),
]
rows = []
for k, j in enumerate(jumps, 1):
    lo, hi = j["date"] - dt.timedelta(days=7), j["date"] + dt.timedelta(days=7)
    c = []
    for d, t in cl:
        if lo <= d <= hi:
            hits = sorted({m.group(1).lower() for m in KW.finditer(texts.get(t, ""))})
            c.append("%s %s%s <%s/w/%s>" % (d, t.split("/", 1)[1], " [mentions: " + ", ".join(hits) + "]" if hits else "", WIKI, t.replace(" ", "_")))
    hand = ["%s %s <%s>" % (d, l, s) for d, l, s in HAND if lo <= D(d) <= hi]
    may = sorted({"%s (%s)" % (n, ",".join(p) or "no perks") for d, n, p in mayors if lo - dt.timedelta(days=6) <= d <= hi})
    rows.append({"rank_by_date": k, "jump_month": j["month"], "month_over_month_ratio": j["mom_ratio"], "dated_jump_day": j["date"].isoformat(), "ratio_next14_vs_prev14_days": j["ratio14"],
                 "changelog_entries_within_7d": " | ".join(c) or "none", "cookie_or_store_events_within_7d": " | ".join(hand) or "none",
                 "mayors_in_office_overlapping": ", ".join(may) or "none recorded on wiki"})
with open(os.path.join(out, "cookie_event_table.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
for r in rows: print(r["jump_month"], r["month_over_month_ratio"], r["dated_jump_day"], r["ratio_next14_vs_prev14_days"], "| CL:", len(r["changelog_entries_within_7d"].split(" | ")) if r["changelog_entries_within_7d"] != "none" else 0, "| HAND:", r["cookie_or_store_events_within_7d"][:90], "| MAYORS:", r["mayors_in_office_overlapping"][:80])

import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
fig, ax = plt.subplots(figsize=(11, 6)); x = [D(d) for d in days]
ax.plot(x, [daily[d] for d in days], lw=.8, color="#bbb", label="daily"); ax.plot([D(m + "-15") for m in ms], [mon[m] for m in ms], lw=1.8, label="monthly median")
for d, l, s in HAND: ax.axvline(D(d), color="tab:green", lw=.6, alpha=.6)
for k, j in enumerate(jumps, 1):
    ax.axvline(j["date"], color="tab:red", lw=1.2); ax.annotate(str(k), (j["date"], max(daily.values()) * 0.9), color="tab:red", fontsize=9, ha="center")
ax.set_yscale("log"); ax.grid(alpha=.3); ax.set_ylabel("coins per gem (log)"); ax.legend(loc="lower right")
ax.set_title("Booster Cookie coins per gem: dated jumps (red, numbered) and cookie/store events (green lines)", fontsize=10)
fig.text(.01, .005, "Source: Coflnet bazaar history (sky.coflnet.com); events from the community wiki and hypixel.net. Coincidence, not cause. Gem cost fixed at 325.", fontsize=7)
fig.savefig(os.path.join(out, "cookie_events.png"), dpi=140, bbox_inches="tight")

# Reverse check: response around each known event vs the distribution of ALL 14-day-before/after ratios
allr = []
t = D(days[0]) + dt.timedelta(days=14)
while t + dt.timedelta(days=14) <= D(days[-1]):
    a, b = med(t - dt.timedelta(days=14), t), med(t, t + dt.timedelta(days=14))
    if a and b: allr.append(abs(math.log(b / a)))
    t += dt.timedelta(days=1)
allr.sort()
with open(os.path.join(out, "cookie_event_response.csv"), "w", newline="") as f:
    w = csv.writer(f); w.writerow(["date", "event", "ratio_next14_vs_prev14", "percentile_of_abs_move_among_all_days", "source"])
    for d, l, s in HAND:
        t = D(d); a, b = med(t - dt.timedelta(days=14), t), med(t, t + dt.timedelta(days=14))
        if a and b:
            p = sum(x <= abs(math.log(b / a)) for x in allr) / len(allr)
            w.writerow([d, l, round(b / a, 3), round(100 * p), s]); print("EVENT", d, round(b / a, 3), round(100 * p), l[:50])
        else: w.writerow([d, l, "", "", s]); print("EVENT", d, "insufficient data", l[:40])
print("typical |14d move|: median ratio %.3f, p90 %.3f, n=%d" % (math.exp(allr[len(allr) // 2]), math.exp(allr[int(.9 * len(allr))]), len(allr)))
