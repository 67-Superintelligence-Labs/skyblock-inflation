#!/usr/bin/env python3
"""Fetch Coflnet price history for a candidate basket. Raw JSON goes to OUT (not git).
Polite: 1 s between requests (robots.txt Crawl-delay), identifies itself, stops on 429.
Usage: python3 -I fetch_coflnet.py OUT_DIR
Source: https://sky.coflnet.com/api  (attribution required if published)."""
import json, sys, time, urllib.request, urllib.error, os
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
UA = {"User-Agent": "research-feasibility/0.1"}
BASE = "https://sky.coflnet.com/api"
def get(path):
    time.sleep(1.0)
    try:
        with urllib.request.urlopen(urllib.request.Request(BASE + path, headers=UA), timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        if e.code == 429: sys.exit("rate limited, stopping")
        print("HTTP", e.code, path); return None
    except Exception as e:
        print("ERR", e, path); return None
def save(name, data):
    json.dump(data, open(os.path.join(OUT, name + ".json"), "w"))
tags = get("/items/bazaar/tags") or []
save("_bazaar_tags", tags)
AH = ["ASPECT_OF_THE_END","HYPERION","MIDAS_STAFF","TERMINATOR","ASPECT_OF_THE_DRAGONS","LIVID_DAGGER","SHADOW_ASSASSIN_CHESTPLATE","STRONG_DRAGON_CHESTPLATE","SUPERIOR_DRAGON_CHESTPLATE","WISE_DRAGON_CHESTPLATE","YOUNG_DRAGON_CHESTPLATE","ASPECT_OF_THE_JERRY","BONZO_STAFF","ADAPTIVE_BLADE","NECRON_BLADE","JERRY_STAFF","SCORPION_FOIL","MIDAS_SWORD","PIGMAN_SWORD","REAPER_SWORD","DEATH_BOW","MACHINE_GUN_BOW","RUNAANS_BOW","FLOWER_OF_TRUTH","BAT_WAND","SPIRIT_SCEPTRE","BOOSTER_COOKIE","GOD_POTION","WITHER_CLOAK_SWORD","DIAMOND_PICKAXE"]
for t in AH:
    d = get(f"/item/price/{t}/history/full")
    if d: save("ah_" + t, d)
BZ = ["ENCHANTED_DIAMOND","ENCHANTED_COAL_BLOCK","ENCHANTED_IRON_BLOCK","ENCHANTED_GOLD_BLOCK","ENCHANTED_COBBLESTONE","ENCHANTED_LAPIS_LAZULI_BLOCK","ENCHANTED_REDSTONE_BLOCK","ENCHANTED_RAW_BEEF","ENCHANTED_RAW_CHICKEN","ENCHANTED_PORK","ENCHANTED_CARROT","ENCHANTED_POTATO","ENCHANTED_PUMPKIN","ENCHANTED_MELON_BLOCK","ENCHANTED_SUGAR_CANE","ENCHANTED_CACTUS","ENCHANTED_NETHER_STALK","ENCHANTED_ENDSTONE","ENCHANTED_OBSIDIAN","ENCHANTED_ENDER_PEARL","ENCHANTED_BLAZE_ROD","ENCHANTED_GHAST_TEAR","ENCHANTED_SLIME_BALL","ENCHANTED_SPIDER_EYE","ENCHANTED_STRING","ENCHANTED_ROTTEN_FLESH","ENCHANTED_BONE","ENCHANTED_GUNPOWDER","ENCHANTED_LEATHER","ENCHANTED_SAND","ENCHANTED_CLAY_BALL","ENCHANTED_OAK_LOG","ENCHANTED_SPRUCE_LOG","ENCHANTED_RAW_FISH","ENCHANTED_PRISMARINE_CRYSTALS","ENCHANTED_PACKED_ICE","ENCHANTED_COCOA","ENCHANTED_MITHRIL","ENCHANTED_QUARTZ","ENCHANTED_EMERALD_BLOCK","ENCHANTED_SNOW_BLOCK","WHEAT","ENCHANTED_HAY_BLOCK","BOOSTER_COOKIE","GOD_POTION","HAMSTER_WHEEL","TARANTULA_WEB","REVENANT_FLESH","NULL_SPHERE","SUPER_COMPACTOR_3000_PLACEHOLDER"]
months = []
import datetime
d0 = datetime.date(2020, 3, 1); end = datetime.date(2021, 6, 8)
while d0 < end:
    n = (d0.replace(day=28) + datetime.timedelta(days=4)).replace(day=1); months.append((d0, min(n, end))); d0 = n
for t in BZ:
    if t not in tags: print("not a bazaar tag", t); continue
    rows = get(f"/bazaar/{t}/history") or []              # latest 2000 rows, ~2021-06 onward
    for a, b in months:                                    # older, month by month
        rows += get(f"/bazaar/{t}/history?start={a}&end={b}") or []
    save("bz_" + t, rows)
print("done")
