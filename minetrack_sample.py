#!/usr/bin/env python3
"""Hypixel (whole network) player count proxy from Minetrack's CC0 daily CSVs, WITHOUT downloading whole days.
Usage: python3 -I minetrack_sample.py OUT.csv
For every Monday from 2020-08-03 to 2026-12-14 request the first 1,000,000 bytes (HTTP Range) of dl.minetrack.me/Java/D-M-YYYY.csv
(rows are time-ordered), keep mc.hypixel.net rows with timestamp inside 00:00-02:00 UTC of that day, drop null pings.
=> mean concurrent players in a fixed 00:00-02:00 UTC window. It is a proxy: one window, one weekday, whole network (not SkyBlock only)."""
import sys, time, csv, urllib.request, urllib.error, datetime as dt
out = sys.argv[1]; d = dt.date(2020, 8, 3); rows = []
while d <= dt.date(2026, 12, 14):
    url = "https://dl.minetrack.me/Java/%d-%d-%d.csv" % (d.day, d.month, d.year)
    time.sleep(1.0)
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "research-feasibility/0.1", "Range": "bytes=0-999999"})
        txt = urllib.request.urlopen(req, timeout=60).read().decode("utf8", "ignore")
        t0 = int(dt.datetime(d.year, d.month, d.day, tzinfo=dt.timezone.utc).timestamp() * 1000)
        v = [int(p[2]) for p in (l.split(",") for l in txt.splitlines()[1:]) if len(p) == 3 and p[1] == "mc.hypixel.net" and p[2].isdigit() and int(p[2]) > 0 and 0 <= int(p[0]) - t0 < 7200000]
        rows.append((d.isoformat(), round(sum(v) / len(v)) if v else "", len(v)))
    except urllib.error.HTTPError as e: rows.append((d.isoformat(), "", "HTTP%d" % e.code))
    except Exception as e: rows.append((d.isoformat(), "", "ERR"))
    d += dt.timedelta(days=7)
csv.writer(open(out, "w", newline="")).writerows([("date", "mean_players_00-02UTC", "n_pings")] + rows)
print("done", len(rows))
