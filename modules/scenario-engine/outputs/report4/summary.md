# Report No. 4 — validation and calibration summary (generated)

Method: **historical replay**. Each service event restores every slot to the stock the
operator actually left (`end_stock` in the workbook); simulated demand then depletes it
until the next event. Sales per interval and sold-out flags are compared with the
workbook. 200 replications per run; demand model from Report No. 3
(censored NB, weekend factor 0.444), fitted on all 29 products
that were on the shelf in the calibration window, plus a common weekend demand level
(section 2). Calibrated values: `calibrated_parameters.json`.

## 1. Walk-away probability p

The data has no direct measure of p. Two simulated moments respond to it:

- **Total units sold** in Jan–Aug 2008: observed 14,895. Lower p means
  more substitute purchases, so more simulated sales.
  → p = **0.79** (95% range 0.55–1.00).
- **Excess sales of in-stock products** in intervals where another product sold out,
  relative to intervals without a stock-out: observed 8.2%.
  → p = **0.37** (95% range 0.00–0.80).

The two estimates are biased in opposite directions. The demand estimates already
contain past substitute purchases, which pushes the first estimate up. Busy days raise
the sales of all products together and also cause stock-outs, which pushes the second
estimate down. The data therefore supports **p in [0.37, 0.79]**.
The combined estimate (both moments, weighted by their simulation variance) is
**p = 0.70**; it replaces the assumed 0.5 in the validation below. It is computed
with the weekend level of section 2 (first pass with independent weekend days:
p = 0.70). Weekly MAPE
alone cannot pick p: it stays between 10.8% and 12.1% over the whole grid.

|   p |   Units sold (sim) | Excess (sim)   | Weekly MAPE   | Bias   | Lost share of demand   |
|----:|-------------------:|:---------------|:--------------|:-------|:-----------------------|
| 0   |             16,097 | 13.4%          | 12.1%         | 8.1%   | 0.0%                   |
| 0.1 |             15,940 | 12.0%          | 11.6%         | 7.0%   | 1.0%                   |
| 0.2 |             15,783 | 10.5%          | 11.3%         | 5.9%   | 2.0%                   |
| 0.3 |             15,628 | 9.2%           | 11.1%         | 4.9%   | 2.9%                   |
| 0.4 |             15,475 | 7.7%           | 11.0%         | 3.8%   | 3.9%                   |
| 0.5 |             15,323 | 6.3%           | 10.9%         | 2.8%   | 4.8%                   |
| 0.6 |             15,172 | 4.9%           | 10.8%         | 1.8%   | 5.7%                   |
| 0.7 |             15,024 | 3.5%           | 10.8%         | 0.7%   | 6.7%                   |
| 0.8 |             14,875 | 2.1%           | 11.0%         | -0.3%  | 7.6%                   |
| 0.9 |             14,728 | 0.7%           | 11.0%         | -1.3%  | 8.5%                   |
| 1   |             14,584 | -0.6%          | 11.1%         | -2.3%  | 9.4%                   |

## 2. Weekend variability

Report No. 3 drew every product and day independently. In the replay, intervals that
contain a weekend then vary much less than the real ones (spread ratio 1.78;
1 = match). Weekend demand in an office plausibly moves together: when fewer people come in,
every product sells less. The model now draws one demand level per weekend (Gamma,
mean 1, standard deviation `weekend_sd`) that multiplies the demand of all products
on Saturday and Sunday. Its mean is 1, so expected demand and the fitted parameters
are unchanged.

`weekend_sd` is set so that the simulated spread of weekend intervals equals the
observed one: **weekend_sd = 0.41** (95% range 0.28 to above 0.60,
from the chi-square interval of the observed variance). Intervals with a federal
holiday are left out. Relative spread = root mean square of (sales − simulated mean) /
simulated mean.

| Model                                    | Interval   |   Intervals |   Mean (obs) |   Mean (sim) | Rel. spread (obs)   | Rel. spread (sim)   |   Ratio | Obs inside 90% range   |
|:-----------------------------------------|:-----------|------------:|-------------:|-------------:|:--------------------|:--------------------|--------:|:-----------------------|
| independent days (weekend_sd = 0)        | weekday    |         130 |         76.4 |         76.8 | 19.8%               | 15.0%               |    1.32 | 79.2%                  |
| independent days (weekend_sd = 0)        | weekend    |          32 |        140.4 |        137.1 | 18.5%               | 10.4%               |    1.78 | 65.6%                  |
| common weekend level (weekend_sd = 0.41) | weekday    |         130 |         76.4 |         76.8 | 19.7%               | 15.1%               |    1.31 | 80.8%                  |
| common weekend level (weekend_sd = 0.41) | weekend    |          32 |        140.4 |        136.2 | 18.6%               | 18.8%               |    0.99 | 87.5%                  |

After the change the weekend ratio is 0.99. One-weekday intervals still vary
more than simulated (ratio 1.31); a common weekday level would be the same
mechanism, but it is not part of this step.

## 3. Weekly sales validation (p = 0.70, weekend_sd = 0.41)

"MAPE if model exact" is the error one simulated path makes against the simulated mean,
i.e. the floor set by demand randomness. Holiday weeks contain a US federal holiday,
which the model treats as an ordinary weekday.

| Period                                           | Weeks used   |   Weeks | MAPE   | MAPE if model exact   | Bias (sim/obs − 1)   | Observed inside 90% range   |
|:-------------------------------------------------|:-------------|--------:|:-------|:----------------------|:---------------------|:----------------------------|
| In-sample (Jan–Aug 2008)                         | all          |      32 | 10.8%  | 6.2%                  | 0.7%                 | 65.6%                       |
| In-sample, independent weekend days (before)     | all          |      32 | 11.0%  | 4.9%                  | 1.0%                 | 43.8%                       |
| Out-of-sample (fit Jan–Jun, test Jul–Aug 2008)   | all          |       7 | 17.3%  | 5.4%                  | 14.8%                | 28.6%                       |
| Hold-out Sep 2008 – Feb 2009, calibration demand | all          |      23 | 139.9% | 6.1%                  | 97.0%                | 0.0%                        |
| Hold-out, retrospective level adjustment × 0.51 | all          |      23 | 43.4%  | 7.6%                  | 5.9%                 | 43.5%                       |
| In-sample (Jan–Aug 2008)                         | no holiday   |      28 | 9.4%   | 6.2%                  | 0.3%                 | 71.4%                       |
| In-sample, independent weekend days (before)     | no holiday   |      28 | 9.5%   | 4.9%                  | 0.5%                 | 46.4%                       |
| Out-of-sample (fit Jan–Jun, test Jul–Aug 2008)   | no holiday   |       6 | 11.7%  | 5.5%                  | 9.8%                 | 33.3%                       |
| Hold-out Sep 2008 – Feb 2009, calibration demand | no holiday   |      17 | 99.7%  | 6.3%                  | 81.7%                | 0.0%                        |
| Hold-out, retrospective level adjustment × 0.51 | no holiday   |      17 | 24.5%  | 7.7%                  | -2.9%                | 47.1%                       |

- **Level:** in-sample bias is 0.7%; the machine total is reproduced.
- **Variability:** observed weekly sales still vary more than simulated (coefficient of
  variation 0.12 observed vs 0.08 simulated; 0.06 before
  the weekend level). 65.6% of weeks fall inside the simulated 90% range
  (43.8% before; 71.4% without holiday weeks). The rest is weekday
  co-movement and holidays. MAPE 10.8% vs 6.2% if the model were exact.
- **Out-of-sample:** the demand model, walk-away probability (`p = 0.80`) and
  weekend spread (`weekend_sd = 0.35`) were all fitted on Jan–Jun and frozen
  for Jul–Aug 2008. Weekly MAPE was 17.3% and signed bias was +14.8%.
  See `temporal_validation_parameters.json` for the split and fitted parameters.
  The Jan–Aug fit serves the in-sample, later hold-out and scenario results.
- **Hold-out:** the visit calendar is real, so the fewer visits are already in the
  simulation; the remaining gap is the drop in demand itself, and it deepens month by month:

| month   |   Observed |   Simulated |   Obs / sim |   Service events |
|:--------|-----------:|------------:|------------:|-----------------:|
| 2008-09 |       1203 |        1818 |        0.66 |               20 |
| 2008-10 |       1054 |        1784 |        0.59 |               23 |
| 2008-11 |        782 |        1733 |        0.45 |               13 |
| 2008-12 |        693 |        1981 |        0.35 |               13 |
| 2009-01 |        947 |        1792 |        0.53 |               12 |
| 2009-02 |        387 |         872 |        0.44 |                9 |

  One overall demand multiplier (× 0.51) removes the level bias but not the error
  (MAPE 43.4%), because the decline is gradual and
  the holiday weeks of Nov–Dec are almost empty. Scenarios for this period need a
  time-varying demand level, not one multiplier.

## 4. Stock-out frequency

Across all product intervals the simulation sells out in 8.1% of cases versus
5.8% observed. Unit sales per product match closely, but the busiest products
sell out too often in the simulation:

| Product                    |   Observed units |   Simulated units | Error   | Sold out (obs)   | Sold out (sim)   |
|:---------------------------|-----------------:|------------------:|:--------|:-----------------|:-----------------|
| Baked (Con)                |             3174 |              3260 | 2.7%    | 0.0%             | 2.8%             |
| Hostess Pastry             |             1559 |              1535 | -1.5%   | 15.6%            | 33.4%            |
| FritoLay (Con)             |             1453 |              1409 | -3.1%   | 39.5%            | 50.7%            |
| Frito LSS                  |             1327 |              1382 | 4.2%    | 29.3%            | 35.3%            |
| Salty Other (Con)          |             1020 |              1037 | 1.7%    | 15.0%            | 16.7%            |
| Choc Chip Famous Amos      |              854 |               884 | 3.5%    | 7.8%             | 12.1%            |
| Smartfood LSS              |              800 |               794 | -0.7%   | 17.4%            | 23.5%            |
| Farleys Mixed Fruit Snacks |              681 |               695 | 2.0%    | 12.0%            | 11.4%            |
| Sun Chip LSS               |              537 |               516 | -3.9%   | 5.6%             | 8.4%             |
| Rold Gold (Con)            |              466 |               461 | -1.1%   | 2.6%             | 2.5%             |

The gap depends on the stock left at the start of the interval (five busiest products):

| start_stock_bin   |   Intervals |   Units sold (obs) |   Units sold (sim) | Sold out (obs)   | Sold out (sim)   |
|:------------------|------------:|-------------------:|-------------------:|:-----------------|:-----------------|
| 1-6               |          70 |               3.87 |               4.02 | 80.0%            | 87.6%            |
| 7-10              |         150 |               6.84 |               7.16 | 44.0%            | 53.4%            |
| 11-14             |         223 |               7.92 |               8.24 | 15.7%            | 27.2%            |
| 15-18             |         114 |               8.24 |               9.32 | 1.8%             | 16.5%            |
| 19-24             |          79 |              11.61 |              10.11 | 8.9%             | 8.0%             |
| 25+               |         199 |              18.16 |              17.94 | 0.0%             | 2.4%             |

With a mid-sized starting stock the simulation sells out much more often than the
machine did, while with a large stock real sales are higher than simulated. Two
explanations fit: stock-dependent demand (a fuller column sells more) or recording
noise in the stock counts (sales are derived as previous end stock minus arrival
stock). The demand model assumes neither, so it overstates stock-outs and therefore
lost demand. This also widens the p bracket above.

## 5. Sensitivity of the baseline plan to p (30 days, 1000 replications)

|    p | Fill rate   |   Units sold |   Substitute sales |   Lost sales |   Revenue |   Gross profit |
|-----:|:------------|-------------:|-------------------:|-------------:|----------:|---------------:|
| 0    | 100.0%      |        2,042 |               66.5 |          0   |    1819.1 |         1051.6 |
| 0.35 | 98.9%       |        2,019 |               42.4 |         22.7 |    1798.5 |         1039.7 |
| 0.7  | 97.8%       |        1,997 |               19.3 |         44.6 |    1778.8 |         1028.3 |
| 0.8  | 97.5%       |        1,991 |               12.6 |         50.8 |    1773.2 |         1025.1 |
| 1    | 97.0%       |        1,979 |                0   |         62.7 |    1762.4 |         1018.9 |

Across the supported range (p 0.35–0.80) the fill rate changes by
1.4 percentage points and gross profit by 1.4%. Lost sales change by a factor
of 2.2, so lost-sales results must be reported with the p range.

## Figures
- `fig1_p_calibration.png` — both moments vs p with the observed values
- `fig2_weekly_validation.png` — weekly observed vs simulated, Jan 2008 – Feb 2009
- `fig3_stockout_check.png` — sold-out share per product, observed vs simulated
- `fig4_p_sensitivity.png` — baseline KPIs vs p
