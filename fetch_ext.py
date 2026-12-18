#!/usr/bin/env python3
"""Extended basket (adds post-2021 items), mechanical selection. Usage: python3 -I fetch_ext.py WORK_DIR RAW_DIR OUT_DIR
 - WORK_DIR must contain items.json (Hypixel /v2/resources/skyblock/items) and baz.json (/v2/skyblock/bazaar), fetched the same day.
 - AUCTION candidates: category in SWORD/BOW/HELMET/CHESTPLATE/LEGGINGS/BOOTS, tier EPIC/LEGENDARY/MYTHIC, not soulbound,
   not already in the basket; random sample of 120 with seed 7. Kept later only if >= 365 priced days.
 - BAZAAR: the 60 products with the highest (sellPrice x sellMovingWeek) today, not already in the basket (survivor-biased by construction).
Coflnet crawl-delay respected (1 s)."""
import json, sys, os, time, random, urllib.request, urllib.error
work, raw, out = sys.argv[1:4]; os.makedirs(out, exist_ok=True)
UA = {"User-Agent": "research-feasibility/0.1"}; BASE = "https://sky.coflnet.com/api"
have = {f[:-5].split("_", 1)[1] for f in os.listdir(raw) if f[:3] in ("ah_", "bz_")} | {"BOOSTER_COOKIE", "GOD_POTION"}
def get(path):
    time.sleep(1.0)
    try:
        with urllib.request.urlopen(urllib.request.Request(BASE + path, headers=UA), timeout=60) as r: return json.load(r)
    except urllib.error.HTTPError as e:
        if e.code == 429: sys.exit("rate limited")
        return None
    except Exception: return None
items = json.load(open(os.path.join(work, "items.json")))["items"]
CATS = {"SWORD", "BOW", "HELMET", "CHESTPLATE", "LEGGINGS", "BOOTS"}; TIERS = {"EPIC", "LEGENDARY", "MYTHIC"}
cand = sorted(i["id"] for i in items if i.get("category") in CATS and i.get("tier") in TIERS and not i.get("soulbound") and i["id"] not in have)
random.seed(7); pick = random.sample(cand, min(120, len(cand)))
print("AH candidates", len(cand), "sampled", len(pick))
for t in pick:
    d = get(f"/item/price/{t}/history/full")
    if d and len(d) >= 200: json.dump(d, open(os.path.join(out, "ah_" + t + ".json"), "w"))
baz = json.load(open(os.path.join(work, "baz.json")))["products"]
rank = sorted(((p["quick_status"]["sellPrice"] * p["quick_status"]["sellMovingWeek"], k) for k, p in baz.items() if k not in have), reverse=True)[:60]
json.dump([k for _, k in rank], open(os.path.join(out, "_bz_selected.json"), "w"))
for _, t in rank:
    d = get(f"/bazaar/{t}/history")
    if d: json.dump(d, open(os.path.join(out, "bz_" + t + ".json"), "w"))
print("done", len(os.listdir(out)))
