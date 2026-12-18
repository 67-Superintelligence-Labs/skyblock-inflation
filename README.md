# SkyBlock inflation

What is a Hypixel SkyBlock coin worth over time? This measures it two ways: against gems, which are bought with real money, and against a basket of long-lived in-game items. The two measures disagree, and that disagreement is the main result.

Price data comes from the [Coflnet](https://sky.coflnet.com) public API, fetched 2026-12-18. Coflnet asks for attribution when its data is used in a public project. Raw downloads are not in the repository; `fetch_coflnet.py` recreates them.

This is a first pass, and it is not the first tracker of its kind. [SkyKings](https://skykings.net/inflation) publishes a bazaar volume-weighted index, and several hypixel.net threads going back to 2021 have measured inflation with smaller baskets. The numbers here have not been reconciled against the SkyKings index, so there is no claim that the two agree.

## Coins per gem

`cookie_rate.py` → `cookie_coins_per_gem.png`, `cookie_coins_per_usd.csv`

A Booster Cookie costs 325 gems and trades on the bazaar, so its coin price tracks what coins are worth against the real-money side of the game. The daily value is the mid of the day's bazaar buy and sell, divided by 325, from 2020-09-09 to 2026-12-17 (2,270 days). One outlier at 2021-09-16 was dropped by a stated filter: more than three times the centered 15-day median.

Monthly medians, January 2021 = 100:

| | 2022-01 | 2023-01 | 2024-01 | 2025-01 | 2026-11 |
|---|---|---|---|---|---|
| Index | 235 | 296 | 614 | 998 | 1046 |

So about 10× since January 2021, with most of the climb before 2025. Since early 2025 the series has stayed within roughly ±30% of that level.

Three things limit this measure:

- **The coins-per-USD columns are illustrative only.** They apply today's gem bundle rates (116.9 and 141.7 gems per USD, from the community wiki) to every date. Real store price history was not obtainable, and the wiki notes that bundle changes on 2026-04-08 raised the cost per gem by about 15%.
- **The cookie's gem cost is assumed constant at 325.** The wiki lists no change, but no record is not proof.
- **Demand for the cookie changed.** Wisdom was added in 2022, Magic Find was cut from 15 to 10 on 2026-11-17, and free quest cookies arrived in 2026-06. Some of the move is the cookie becoming more or less useful rather than coins losing value.

## Coin price index of long-lived items

`build_index.py` → `index_monthly.csv`, `index_gear_vs_commodity.png`, `index_gear_full_span.png`, `sensitivity.json`, `leave_one_out.json`, `item_prices_monthly_median.csv`

The basket holds 22 auction items (rare gear) and 46 bazaar items (enchanted farming and mining materials), each needing at least 1,500 priced days, which dropped only Necron's Blade. Booster Cookie and God Potion are excluded and handled separately as money anchors. Auction prices use Coflnet's daily average sale price; bazaar prices use the mid of buy and sell. Monthly price is the median of daily values, requiring at least 5 days. The index is a chained Törnqvist, with chained Jevons and 300 random half-baskets as sensitivity checks. Price relatives outside 1/20 to 20 were dropped as glitches, 16 in all. December 2026 is a partial month of 17 days.

Levels at December 2026, January 2021 = 100:

| Basket | Value-weighted | Equal-weighted |
|---|---|---|
| Auction gear | 55.9 | 106.4 |
| Bazaar materials | 53.1 | 89.7 |
| All items | 51.8 | 94.9 |

For this basket there is no sign of broad coin inflation. The value-weighted index fell by about half because a few heavily traded materials fell hard: Enchanted Coal Block went from 139,846 to 25,581 and Enchanted Cobblestone from 1,102 to 399 (monthly medians, 2021-01 to 2026-11). That fits the idea that farmable goods get cheaper as production improves, but the explanation has not been tested.

The answer depends heavily on choices that were made before the run rather than after it:

- **Basket selection is hindsight.** The items were picked because they were known to be long-lived, and nothing introduced after 2021 is in the basket, so it understates inflation for new items that enter at high prices.
- **Weighting moves the result by about 45 index points.** Random half-baskets span 0.34 to 0.78 (5th to 95th percentile) for the all-items value-weighted index, and removing one item moves the final level between 0.42 (without Hyperion) and 0.58 (without Flower of Truth).
- **Auction averages mix variants.** Reforges, stars and enchants are pooled, so a rare item can jump for composition reasons. Diamond Pickaxe runs 40,748 (2021-01) to 32,607,550 (2024-06) to 680,249 (2026-12). It was kept because the inclusion rule was fixed first, but it is a poor item.
- **Early months rest on thin markets.** See the `_nitems` columns for how many items back each month in 2019 and 2020.

## The two measures disagree

`compare.py` → `cookie_vs_basket.png`

Coins per gem rose about 10× while the item basket was flat to down over the same period. These measure different things: the gem price sets coins against a good priced in real money, and the basket sets them against goods priced in coins. They need not move together, and the size of the gap is not explained here.

## Event study

`event_study.py` → `cookie_events.png`, `cookie_event_table.csv`, `cookie_event_response.csv`

Eight jumps in the coins-per-gem series are matched against dated changelog entries, mayor terms and store events. No dated cookie or store event falls within 7 days of any jump, but the dated event list is short and incomplete, and no store sale or bonus-gem history was found for 2020 to 2025 at all. Those eight are therefore "no matching event found", not "no event". Mayor matches are automatic and carry no information: a mayor term runs about 5 real days, so some mayor always overlaps a 15-day window. Nothing in this section shows a cause.

## Not done

- NPC price anchors for bazaar items.
- A real split between farmable and fixed-supply goods; bazaar materials against auction gear is only an approximation.
- Reconciliation with the SkyKings index.
- Real-money gem price history.

## Notes on the API

The `history/full` endpoint for bazaar-type items returns two joined segments, the older ascending and the newer descending, with overlapping days. Sort and de-duplicate before use. Plain auction items come back ordered with no duplicates.
