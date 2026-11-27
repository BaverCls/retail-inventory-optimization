# Report No. 3 — simulation results summary (generated)

## Data preparation
- Calibration window: 2008-01-01 to 2008-09-01 (stable assortment and sales level; sales fall by about half from September 2008).
- Machine configuration at the end of the window: 32 slots, 25 products, 413 units capacity.
- Product-interval observations: 4,089; censored (all slots of the product empty on arrival): 244 (6.0%).

## Demand model
- Weekday demand fitted on intervals without weekend days; weekend factor (shared, ML on weekend intervals): **0.445** (a weekend day has about 44% of weekday demand).
- Negative Binomial preferred over Poisson by AIC for **18 of 25** products; median dispersion index 1.60 (Poisson = 1).
- Total mean demand: 79.8 units per weekday (sales-based estimate 75.7, +5.4%).
- Largest stock-out corrections:

| name                       |   naive_rate |   mean_daily |   uplift_vs_sales |   n_weekday_censored |
|:---------------------------|-------------:|-------------:|------------------:|---------------------:|
| FritoLay (Con)             |        8.075 |        9.713 |             0.203 |                   44 |
| Frito LSS                  |        7.231 |        8.010 |             0.108 |                   34 |
| Hostess Pastry             |        8.567 |        9.290 |             0.084 |                   18 |
| Smartfood LSS              |        4.067 |        4.375 |             0.076 |                   17 |
| Farleys Mixed Fruit Snacks |        3.410 |        3.640 |             0.067 |                   11 |

## Baseline simulation (fill to par, service Mon–Fri, walk-away probability p = 0.5 assumed)
### 30 days, 21 service visits
| KPI | Mean | 95% CI |
| --- | ---: | --- |
| customers | 2,042.2 | 2,038.3 – 2,046.2 |
| units_sold | 2,014.8 | 2,011.0 – 2,018.6 |
| substitute_sales | 27.7 | 27.1 – 28.3 |
| lost_sales | 27.5 | 26.9 – 28.1 |
| fill_rate | 0.987 | 0.986 – 0.987 |
| first_choice_fill_rate | 0.973 | 0.973 – 0.974 |
| revenue | 1,794.5 | 1,791.1 – 1,797.9 |
| gross_profit | 1,037.4 | 1,035.4 – 1,039.3 |
| stockout_product_days | 18.0 | 17.7 – 18.3 |
| weekend_stockout_product_days | 12.9 | 12.7 – 13.1 |
| restock_visits | 21.0 | 21.0 – 21.0 |
| avg_end_of_day_stock | 320.0 | 319.8 – 320.2 |

### 90 days
| KPI | Mean | 95% CI |
| --- | ---: | --- |
| customers | 6,079.7 | 6,072.6 – 6,086.7 |
| units_sold | 5,994.5 | 5,988.0 – 6,001.1 |
| substitute_sales | 85.0 | 83.9 – 86.0 |
| lost_sales | 85.1 | 84.0 – 86.2 |
| fill_rate | 0.986 | 0.986 – 0.986 |
| first_choice_fill_rate | 0.972 | 0.972 – 0.972 |
| revenue | 5,339.2 | 5,333.3 – 5,345.1 |
| gross_profit | 3,087.0 | 3,083.6 – 3,090.4 |
| stockout_product_days | 54.8 | 54.3 – 55.3 |
| weekend_stockout_product_days | 39.6 | 39.2 – 40.0 |
| restock_visits | 64.0 | 64.0 – 64.0 |
| avg_end_of_day_stock | 319.7 | 319.6 – 319.9 |

## First plausibility check (full validation in Report No. 4)
- Observed weekly units of these products in the window: mean 431.5, median 429.0 (IQR 401–460, 33 weeks).
- Simulated weekly units sold (30-day baseline): 470.1.
