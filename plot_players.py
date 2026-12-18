#!/usr/bin/env python3
"""Plot hypixel_players_weekly_sample.csv (from minetrack_sample.py). Usage: python3 -I plot_players.py DIR"""
import csv, sys, os, datetime as dt
d = sys.argv[1]; rows = [(dt.date.fromisoformat(r["date"]), int(r["mean_players_00-02UTC"])) for r in csv.DictReader(open(os.path.join(d, "hypixel_players_weekly_sample.csv"))) if r["mean_players_00-02UTC"]]
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
fig, ax = plt.subplots(figsize=(10, 4.5)); ax.plot([x for x, _ in rows], [y / 1000 for _, y in rows], lw=1); ax.grid(alpha=.3); ax.set_ylabel("players (thousands)")
ax.set_title("Hypixel NETWORK concurrent players, Mondays, mean of 00:00-02:00 UTC (not SkyBlock only)", fontsize=10)
fig.text(.01, .005, "Source: Minetrack data archive (CC0), data.minetrack.me; first 1 MB of each Monday file; Apr-Jul 2020 gap in source.", fontsize=7)
fig.savefig(os.path.join(d, "hypixel_players_weekly.png"), dpi=140, bbox_inches="tight")
