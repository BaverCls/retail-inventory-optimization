# Report No. 4 — validation and calibration summary (generated)

Method: **historical replay**. Each service event restores every slot to the stock the
operator actually left (`end_stock` in the workbook); simulated demand then depletes it
until the next event. Sales per interval and sold-out flags are compared with the
workbook. 200 replications per run; demand model from Report No. 3
(censored NB, weekend factor 0.444), fitted on all 29 products
that were on the shelf in the calibration window.

## 1. Walk-away probability p

The data has no direct measure of p. Two simulated moments respond to it:

- **Total units sold** in Jan–Aug 2008: observed 14,895. Lower p means
  more substitute purchases, so more simulated sales.
  → p = **0.82** (95% range 0.60–1.00).
- **Excess sales of in-stock products** in intervals where another product sold out,
  relative to intervals without a stock-out: observed 8.2%.
  → p = **0.38** (95% range 0.00–0.80).

The two estimates are biased in opposite directions. The demand estimates already
contain past substitute purchases, which pushes the first estimate up. Busy days raise
the sales of all products together and also cause stock-outs, which pushes the second
estimate down. The data therefore supports **p in [0.38, 0.82]**.
The combined estimate (both moments, weighted by their simulation variance) is
**p = 0.75**; it replaces the assumed 0.5 in the validation below. Weekly MAPE
alone cannot pick p: it stays between 11.0% and 12.3% over the whole grid.

|   p |   Units sold (sim) | Excess (sim)   | Weekly MAPE   | Bias   | Lost share of demand   |
|----:|-------------------:|:---------------|:--------------|:-------|:-----------------------|
| 0   |             16,106 | 13.5%          | 12.3%         | 8.1%   | 0.0%                   |
| 0.1 |             15,953 | 12.1%          | 11.8%         | 7.1%   | 1.0%                   |
| 0.2 |             15,802 | 10.7%          | 11.5%         | 6.0%   | 1.9%                   |
| 0.3 |             15,652 | 9.3%           | 11.4%         | 5.0%   | 2.8%                   |
| 0.4 |             15,502 | 7.9%           | 11.3%         | 4.0%   | 3.7%                   |
| 0.5 |             15,354 | 6.5%           | 11.2%         | 3.0%   | 4.7%                   |
| 0.6 |             15,209 | 5.1%           | 11.1%         | 2.0%   | 5.6%                   |
| 0.7 |             15,064 | 3.8%           | 11.0%         | 1.0%   | 6.5%                   |
| 0.8 |             14,919 | 2.4%           | 11.1%         | 0.0%   | 7.4%                   |
| 0.9 |             14,776 | 1.0%           | 11.2%         | -1.0%  | 8.3%                   |
| 1   |             14,635 | -0.4%          | 11.3%         | -1.9%  | 9.1%                   |

## 2. Weekly sales validation (p = 0.75)

"MAPE if model exact" is the error one simulated path makes against the simulated mean,
i.e. the floor set by demand randomness. Holiday weeks contain a US federal holiday,
which the model treats as an ordinary weekday.

| Period                                           | Weeks used   |   Weeks | MAPE   | MAPE if model exact   | Bias (sim/obs − 1)   | Observed inside 90% range   |
|:-------------------------------------------------|:-------------|--------:|:-------|:----------------------|:---------------------|:----------------------------|
| In-sample (Jan–Aug 2008)                         | all          |      32 | 11.1%  | 4.9%                  | 0.5%                 | 46.9%                       |
| Out-of-sample (fit Jan–Jun, test Jul–Aug 2008)   | all          |       7 | 17.9%  | 4.6%                  | 15.4%                | 28.6%                       |
| Hold-out Sep 2008 – Feb 2009, calibration demand | all          |      23 | 139.2% | 4.7%                  | 96.4%                | 0.0%                        |
| Hold-out, demand level × 0.51                    | all          |      23 | 43.7%  | 6.0%                  | 6.3%                 | 34.8%                       |
| In-sample (Jan–Aug 2008)                         | no holiday   |      28 | 9.5%   | 4.8%                  | 0.0%                 | 50.0%                       |
| Out-of-sample (fit Jan–Jun, test Jul–Aug 2008)   | no holiday   |       6 | 12.2%  | 4.6%                  | 10.4%                | 33.3%                       |
| Hold-out Sep 2008 – Feb 2009, calibration demand | no holiday   |      17 | 99.4%  | 4.8%                  | 81.3%                | 0.0%                        |
| Hold-out, demand level × 0.51                    | no holiday   |      17 | 24.8%  | 6.1%                  | -2.5%                | 35.3%                       |

- **Level:** in-sample bias is 0.5%; the machine total is reproduced.
- **Variability:** observed weekly sales vary more than the model allows (coefficient of
  variation 0.12 observed vs 0.06 simulated), so only
  46.9% of weeks fall inside the simulated 90% range (50.0% without
  holiday weeks). Days are independent in the model; real weeks share common shocks
  (holidays, absences, events). MAPE 11.1% vs 4.9% if the model were exact.
- **Out-of-sample:** fitted on Jan–Jun and tested on Jul–Aug 2008 the model is 15.4%
  too high: summer demand was lower than in the first half-year. The model has no seasonality.
- **Hold-out:** the visit calendar is real, so the fewer visits are already in the
  simulation; the remaining gap is the drop in demand itself, and it deepens month by month:

| month   |   Observed |   Simulated |   Obs / sim |   Service events |
|:--------|-----------:|------------:|------------:|-----------------:|
| 2008-09 |       1203 |        1812 |        0.66 |               20 |
| 2008-10 |       1054 |        1780 |        0.59 |               23 |
| 2008-11 |        782 |        1719 |        0.45 |               13 |
| 2008-12 |        693 |        1976 |        0.35 |               13 |
| 2009-01 |        947 |        1789 |        0.53 |               12 |
| 2009-02 |        387 |         873 |        0.44 |                9 |

  One overall demand multiplier (× 0.51) removes the level bias but not the error
  (MAPE 43.7%), because the decline is gradual and
  the holiday weeks of Nov–Dec are almost empty. Scenarios for this period need a
  time-varying demand level, not one multiplier.

## 3. Stock-out frequency

Across all product intervals the simulation sells out in 8.0% of cases versus
5.8% observed. Unit sales per product match closely, but the busiest products
sell out too often in the simulation:

| Product                    |   Observed units |   Simulated units | Error   | Sold out (obs)   | Sold out (sim)   |
|:---------------------------|-----------------:|------------------:|:--------|:-----------------|:-----------------|
| Baked (Con)                |             3174 |              3248 | 2.3%    | 0.0%             | 2.2%             |
| Hostess Pastry             |             1559 |              1540 | -1.2%   | 15.6%            | 33.3%            |
| FritoLay (Con)             |             1453 |              1411 | -2.9%   | 39.5%            | 50.9%            |
| Frito LSS                  |             1327 |              1389 | 4.7%    | 29.3%            | 35.4%            |
| Salty Other (Con)          |             1020 |              1035 | 1.5%    | 15.0%            | 16.3%            |
| Choc Chip Famous Amos      |              854 |               883 | 3.3%    | 7.8%             | 11.4%            |
| Smartfood LSS              |              800 |               793 | -0.8%   | 17.4%            | 23.3%            |
| Farleys Mixed Fruit Snacks |              681 |               697 | 2.3%    | 12.0%            | 11.1%            |
| Sun Chip LSS               |              537 |               514 | -4.3%   | 5.6%             | 8.0%             |
| Rold Gold (Con)            |              466 |               457 | -2.0%   | 2.6%             | 2.4%             |

The gap depends on the stock left at the start of the interval (five busiest products):

| start_stock_bin   |   Intervals |   Units sold (obs) |   Units sold (sim) | Sold out (obs)   | Sold out (sim)   |
|:------------------|------------:|-------------------:|-------------------:|:-----------------|:-----------------|
| 1-6               |          70 |               3.87 |               4.02 | 80.0%            | 87.7%            |
| 7-10              |         150 |               6.84 |               7.13 | 44.0%            | 53.0%            |
| 11-14             |         223 |               7.92 |               8.28 | 15.7%            | 27.4%            |
| 15-18             |         114 |               8.24 |               9.41 | 1.8%             | 16.7%            |
| 19-24             |          79 |              11.61 |              10.07 | 8.9%             | 7.6%             |
| 25+               |         199 |              18.16 |              17.88 | 0.0%             | 1.8%             |

With a mid-sized starting stock the simulation sells out much more often than the
machine did, while with a large stock real sales are higher than simulated. Two
explanations fit: stock-dependent demand (a fuller column sells more) or recording
noise in the stock counts (sales are derived as previous end stock minus arrival
stock). The demand model assumes neither, so it overstates stock-outs and therefore
lost demand. This also widens the p bracket above.

## 4. Sensitivity of the baseline plan to p (30 days, 1000 replications)

|    p | Fill rate   |   Units sold |   Substitute sales |   Lost sales |   Revenue |   Gross profit |
|-----:|:------------|-------------:|-------------------:|-------------:|----------:|---------------:|
| 0    | 100.0%      |        2,042 |               56.3 |          0   |    1819.1 |         1051.6 |
| 0.4  | 98.9%       |        2,020 |               33.2 |         22.2 |    1799.2 |         1040.1 |
| 0.75 | 98.0%       |        2,001 |               13.8 |         40.9 |    1782.5 |         1030.5 |
| 0.8  | 97.9%       |        1,999 |               10.9 |         43.6 |    1780.1 |         1029.1 |
| 1    | 97.4%       |        1,988 |                0   |         54.1 |    1770.7 |         1023.6 |

Across the supported range (p 0.40–0.80) the fill rate changes by
1.0 percentage points and gross profit by 1.1%. Lost sales change by a factor
of 2.0, so lost-sales results must be reported with the p range.

## Figures
- `fig1_p_calibration.png` — both moments vs p with the observed values
- `fig2_weekly_validation.png` — weekly observed vs simulated, Jan 2008 – Feb 2009
- `fig3_stockout_check.png` — sold-out share per product, observed vs simulated
- `fig4_p_sensitivity.png` — baseline KPIs vs p
