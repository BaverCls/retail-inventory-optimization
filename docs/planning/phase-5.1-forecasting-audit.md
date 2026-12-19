# Phase 5.1 historical forecasting audit

The work started on `ie1-final` at `c6d138c`, tracking
`origin/ie1-final`. The only initial worktree change was the untracked
`modules/ie1/references/` handoff. IE-1 supplied the academic methodology
and forecast experiments. IE-1 and IE-2 jointly supplied modeling decisions
and the handoff framing. CENG-1 implemented and tested software integration.

## Delivered methodology

| Decision | Reference evidence and implementation |
| --- | --- |
| D1 | The final 13 calendar weeks form the common test period, from 2008-11-24 through the week beginning 2009-02-16. The latest pre-test training week begins 2008-11-17. |
| D2 | The reference retrospectively selects products with 26 contiguous pre-test weeks and all test observations. The integration also checks presence at the last pre-test visit. A separate candidate set uses only that visit and pre-test data. Both contain 25 products in this snapshot. |
| D3 | Rolling origins are re-estimated over 13 targets for one and four weeks ahead. The earlier four-week origins get their own eligibility and seasonal-history checks. |
| D4 | At least one slot empty on arrival flags a product-week. Accuracy is available across both groups and together. No latent-demand correction is assumed. |
| D5 | The eight-week pre-test machine rate is 35 visits divided by eight, or 4.375/week. Cycle conversion belongs to IE-2. |
| D6 | Weekly uncertainty is the population standard deviation of at most 52 recent in-sample one-step residuals. Cycle scaling and the proposed Poisson floor belong to IE-2. |
| D7 | The historical price and cost medians use pre-test slot visits from the last eight weeks. Margin is their difference. The report's USD assumption is kept out of computed source data, whose currency is unknown. |
| D8 | The last pre-test visit, 1004868 on 2008-11-21 06:37, recorded 32 slot positions. The report's five-slot cap is an IE-2 model assumption. |

The four methods address which forecast performs best, how performance
varies by group, how rankings change with horizon, and what mean and
uncertainty can be handed to planning (RQ1–RQ4). The retrospective test has
one historical window on one machine. It cannot establish a general ranking
or support a new operational model choice.

## Reference reproduction

The original `forecast.py` and `metrics.py` ran unchanged in a temporary
directory against `Otomat_9561_Veri_Seti.xlsx`. The forecasting-only portion
of `assort.py` was executed up to the handoff calculation, before the IE-2
objective and solvers. The three supplied workbook sheets were inspected.
Statsmodels 0.14.6 was installed for this run. The report lists 0.15.
Actual versions were Python 3.11.0, NumPy 2.4.6, pandas 3.1.1, SciPy
1.17.1, Statsmodels 0.14.6, LightGBM 4.7.0, scikit-learn 1.9.1 and
openpyxl 3.1.5.

The original execution matched the supplied workbook's IDs, weeks, actual
sales, stockout flags and both Naive predictions exactly. The largest
absolute LightGBM difference was below `8e-15` units. Holt differed by up
to 1.6062 units per point despite similar aggregate scores. The planning
workbook totals 3,051.30 units, consistent with the report's rounded 3,051.
The unchanged handoff reproduced 3,058.24 units. Its largest product-level
differences were 0.72745 mean weekly units and 0.14485 residual standard
deviation units. Candidate IDs, capacities and observed slots matched, and
margins agreed to floating-point precision. The reference does not preserve
enough fitting provenance to attribute all Holt differences to one library
or warning. The observed baseline from canonical slot data supports the
report's rounded values.

| Observed machine baseline | Previous 13 weeks | Evaluation period |
| --- | ---: | ---: |
| Visits | 59 | 37 |
| Recorded sales units | 3,711 | 2,330 |
| Gross profit in source units | 2,038.8034 | 1,321.3072 |
| Slot observations empty on arrival | 65 / 1,888 (3.44%) | 51 / 1,184 (4.31%) |

## Accuracy comparison

The supplied workbook, unchanged script reproduction and corrected
integration each contain 325 scheduled product-weeks per horizon.
Each horizon includes 251 positive actuals (77.23% potential MAPE coverage)
and 33 stockout-flagged product-weeks (10.15%). There are 650 scheduled
observations across both horizons and 2,600 model outcomes in the corrected
run. All 25 products met the 26-week minimum at all actual origins in this
snapshot. Twenty-four catalog products were outside the pre-test assortment.
The seasonal Naive fallback occurred 56 times at each horizon.

Report 4 Table 2 publishes MASE, WAPE and Bias in method order. Values are:

| Horizon | Method | Report MASE | Report WAPE | Report Bias |
| --- | --- | ---: | ---: | ---: |
| 1 | Naive | .64 | .56 | +1.9% |
| 1 | Seasonal Naive | 1.48 | 1.18 | +91.1% |
| 1 | Holt / Holt–Winters | .61 | .51 | +7.9% |
| 1 | LightGBM | .60 | .46 | +21.8% |
| 4 | Naive | .68 | .59 | +3.4% |
| 4 | Seasonal Naive | 1.48 | 1.18 | +94.8% |
| 4 | Holt / Holt–Winters | .69 | .58 | +10.6% |
| 4 | LightGBM | .84 | .61 | +45.4% |

Values below show **MAE / macro MASE / MAPE / WAPE / Bias** in that order,
with the last three as fractions. Available pairs vary by model where a
fit failed. The paired count applies to the corrected run.

| Horizon | Method | Supplied workbook | Original scripts | Corrected integration | Paired |
| --- | --- | --- | --- | --- | ---: |
| 1 | Naive | 3.9785 / .6439 / .8613 / .5549 / .0193 | 3.9785 / .6439 / .8613 / .5549 / .0193 | 3.9785 / .6439 / .8613 / .5549 / .0193 | 325 |
| 1 | Seasonal Naive | 8.4338 / 1.4808 / 2.1030 / 1.1764 / .9112 | 8.4338 / 1.4808 / 2.1030 / 1.1764 / .9112 | 8.4338 / 1.4808 / 2.1030 / 1.1764 / .9112 | 325 |
| 1 | Holt / Holt–Winters | 3.6337 / .6050 / .7980 / .5068 / .0791 | 3.6371 / .6048 / .7984 / .5073 / .0781 | 3.3802 / .6113 / .8370 / .5561 / .0997 | 293 |
| 1 | LightGBM | 3.2893 / .5988 / .8337 / .4588 / .2184 | 3.2893 / .5988 / .8337 / .4588 / .2184 | 3.0941 / .5678 / .7897 / .4316 / .1964 | 325 |
| 4 | Naive | 4.1938 / .6825 / .9208 / .5850 / .0339 | 4.1938 / .6825 / .9208 / .5850 / .0339 | 4.1938 / .6825 / .9208 / .5850 / .0339 | 325 |
| 4 | Seasonal Naive | 8.4646 / 1.4762 / 2.1271 / 1.1810 / .9481 | 8.4646 / 1.4762 / 2.1271 / 1.1810 / .9481 | 8.4646 / 1.4762 / 2.1271 / 1.1810 / .9481 | 325 |
| 4 | Holt / Holt–Winters | 4.1291 / .6869 / .9127 / .5760 / .1063 | 4.1279 / .6869 / .9124 / .5758 / .1056 | 3.4682 / .6547 / .8686 / .5541 / .1007 | 289 |
| 4 | LightGBM | 4.3714 / .8375 / 1.2721 / .6097 / .4537 | 4.3714 / .8375 / 1.2721 / .6097 / .4537 | 4.3284 / .8608 / 1.3091 / .6037 / .4552 | 325 |

On common scored observations the corrected MASE values for Naive,
Seasonal Naive, Holt and LightGBM were .6327, 1.4344, .6113 and .5722 at one
week (293 pairs), and .6871, 1.4387, .6547 and .8503 at four weeks (289
pairs). The API exposes per-model coverage, which should accompany any
comparison of its unfiltered scores.

## Corrections and the planning handoff

- Origin-known weekly price replaces target-week price in both LightGBM
  training and scoring. Lags, rolling windows and model eligibility use
  calendar dates. Tests mutate future sales, prices, flags and product
  availability while holding origin-known training inputs and predictions
  fixed. The run keeps the reference hyperparameters. It reevaluates Holt
  seasonality from the actual history length at each origin.
- The report's retrospective ABC categories remain available as descriptive
  attributes. The handoff uses the workbook's 80% and 95% thresholds
  applied to pre-test revenue. Within the 25 products, 565 is A
  retrospectively and B using training data.
- Holt convergence warnings produce 32 failed one-week predictions and 36
  failed four-week predictions. The integration preserves the actuals and
  statuses. It scores only successful pairs, with explicit denominators and
  null reasons. Seasonal Naive retains its documented last-observation
  fallback.
- Twenty-three planning candidates fit successfully, producing 299 dated rows.
  Products 99909 and 99920 failed seasonal convergence. On the 23 successful
  candidates, the corrected forecast totals 2,737.51 units against 2,068
  recorded units (32.37% higher). The report's all-25 comparison is 3,051
  against 2,330, approximately 31% higher. These cohorts differ.
- Product 155 provides a handoff example. Its mean is 5.98352 units per
  week, its residual standard deviation is 2.66269, and the last visit
  records one slot. The pre-test price, cost and margin are 1.2500, .3942
  and .8558 in source monetary units. The handoff has no realized test
  inputs or optimization outputs.

## System integration and verification

The separate historical protocol preserves the previous forecast API,
prototype runs and 0/1 Knapsack input adapter. The numerical fitting and
calendar features are separated from persistence and the read API. Revision
`0005_report4_forecasting` adds five tables with non-forced RLS. The frontend
uses the existing Forecast page, locates a selected saved historical run,
and keeps the rolling-origin chart and planning series separate. A protocol
selector also opens the earlier prototype.

Validation used disposable loopback PostgreSQL 18 and an isolated Chrome
profile. The two isolated CLI runs produced identical product, evaluation,
metric and planning payloads. All 12 existing canonical and analytical
tables matched their row counts and full SHA-256 content digests across the
migration and both runs. Both database client roles had zero effective table
and column grants on the five new tables and received SQLSTATE `42501` on
read-only SELECT probes. The backend retained access. A fresh upgrade and
schema check also passed with a non-superuser owner and no Supabase roles.
The original optimization
demo persisted 22 candidates and had a zero objective difference in the
isolated baseline. Its saved result and prototype source remained readable
after the new run. The adapter rejected a historical protocol UUID.

Chrome exercised both languages, the horizon and subgroup selectors,
planning success and explicit failures, and loading, empty, error and retry
states. At nominal widths 1280, 820 and 390 px, client and scroll widths
matched at 1265, 805 and 375 px across both languages. All 53 backend tests
and 23 frontend tests passed, along with TypeScript checking, the production
build, `alembic check`, `git diff --check` and the secret exposure check.
Statsmodels emitted seven dependency-level
deprecation warnings during the backend suite.

## Changed files

| Area | Paths |
| --- | --- |
| Forecast methods | `backend/app/historical_forecasting.py`, `backend/app/forecast_features.py`, `backend/app/forecast_metrics.py` |
| Persistence and read services | `backend/app/models/historical_forecast.py`, `backend/app/services/historical_forecasting.py`, `backend/app/services/historical_forecast_reads.py`, `backend/migrations/env.py`, `backend/migrations/versions/0005_historical_forecasting.py` |
| REST and dependencies | `backend/app/api/historical_forecast.py`, `backend/app/schemas/historical_forecast.py`, `backend/app/main.py`, `backend/pyproject.toml` |
| Dashboard | `frontend/src/api/historicalForecast.ts`, `frontend/src/data/workspace.ts`, `frontend/src/i18n/messages.ts`, `frontend/src/pages/ForecastPage.tsx`, `frontend/src/pages/HistoricalForecast.tsx` |
| Tests | `backend/tests/test_historical_forecasting.py`, `backend/tests/test_openapi.py`, `frontend/tests/workspace.test.mjs` |
| Documentation | `docs/forecasting.md`, `docs/methodology.md`, `docs/contracts/ie1-contract.md`, `docs/contracts/ie2-contract.md`, `docs/database/schema.md`, `docs/api/api-design.md`, `docs/planning/ceng1-roadmap.md`, `docs/planning/status.md`, `docs/planning/phase-5.1-forecasting-audit.md`, `modules/ie1/README.md`, `modules/ie1/README.reference.md` |

The five supplied reference files remain unchanged and untracked.

## Open work

Review the remaining planning bias with IE-1. Shorter recent levels, visit-frequency features and
Croston-type intermittent benchmarks remain academic follow-up. IE-2 owns
the cycle conversion, expected profit, allocation mathematics and
replenishment policy. IE-2 and CENG-2 still need to confirm their use of the
handoff. Shared Supabase execution was outside the authorized validation
scope. [Execution guide](../forecasting.md#reviewed-execution)

## Targeted finalization (2026-12-06)

The earlier figures above describe the initial Report 4 integration. The
targeted follow-up compared isolated runs `ba05c551-c14d-4020-b7b1-c7a4ddcf8666`
and `8ac968d5-a3a9-4f77-8928-a9d522dced74` with the same canonical input
fingerprint, training windows, model settings and dependency versions.

### Optimizer diagnostics

All 70 originally unavailable fits returned L-BFGS-B status 1 and the
optimizer message `STOP: TOTAL NO. OF F,G EVALUATIONS EXCEEDS LIMIT`.
The installed SciPy default budget was 15,000 function evaluations.
The reported evaluation count was 15,045–15,104 because finite-difference
gradient evaluations can carry an iteration past the cap. All affected
observations used the seasonal 52-week variant and had 115–163 continuous
training weeks. The two planning fits had 118 and 151 weeks. The unsuccessful
fits returned finite candidate values that were discarded. There were no
history exclusions, numerical exceptions, invalid predictions or nonfinite
residuals among these 70 cases. [Statsmodels fit options](https://www.statsmodels.org/stable/generated/statsmodels.tsa.holtwinters.ExponentialSmoothing.fit.html)

| Product | Missing one-week predictions | Missing four-week predictions | Failed planning fit |
| ---: | ---: | ---: | ---: |
| 189 | 0 | 2 | 0 |
| 6472 | 7 | 8 | 0 |
| 99909 | 12 | 13 | 1 |
| 99920 | 13 | 13 | 1 |
| Total | 32 | 36 | 2 |

All configuration comparisons used only the observations available at each
origin. Normalization divided units by the maximum absolute training value
and restored original units for predictions and residuals.

| Configuration | Converged one-week / four-week / planning cases |
| --- | --- |
| Original L-BFGS-B, default budget and grid search | 0/32 · 0/36 · 0/2 |
| Original L-BFGS-B, `maxfun=60000` | 32/32 · 36/36 · 2/2 |
| Normalized L-BFGS-B, default budget | 32/32 · 36/36 · 2/2 |
| Normalized L-BFGS-B, `maxiter=500` | 32/32 · 36/36 · 2/2 |
| SLSQP on original units, `maxiter=500` | 32/32 · 36/36 · 2/2 |
| Normalized SLSQP, with default grid search | 32/32 · 36/36 · 2/2 |
| Normalized SLSQP, without grid search | 32/32 · 36/36 · 2/2 |

The integrated fit changes only the evaluation budget of the original
optimizer. It uses the same estimated initialization, grid search,
model specification, input units, objective and convergence tolerances.
It reaches convergence within 15,104–35,282 evaluations on the recovered
evaluation fits. Products 99909 and 99920 converge in 28,143 and 28,910
evaluations, respectively. No alternative initialization, optimizer,
forecast family or fallback was activated. A convergence warning or an
unsuccessful optimizer result still rejects a fit. Nonfinite loss,
invalid predicted values and invalid residuals have explicit reasons.
The saved run settings record the method and budget.

### Coverage and comparisons

Holt coverage increased from 293 to 325 out of 325 at one week and from
289 to 325 at four weeks. Failed predictions fell from 32 and 36 to zero.
The other three methods already had full coverage. Every previously
successful prediction and every recorded actual matched exactly across runs.

The table gives **MAE / macro MASE / MAPE / WAPE / Bias** in order. The
fixed before/after columns score both runs on the exact intersection
available to the original four methods. The final full column scores all
325 pairs for each model. The last three metrics are fractions.

| Horizon | Method | Same observations before and after | Final full cohort |
| --- | --- | --- | --- |
| 1 · fixed 293 | Naive | 3.5734 / .6327 / .8888 / .5879 / .0769 | 3.9785 / .6439 / .8613 / .5549 / .0193 |
| 1 · fixed 293 | Seasonal Naive | 7.3481 / 1.4344 / 2.0961 / 1.2089 / .9585 | 8.4338 / 1.4808 / 2.1030 / 1.1764 / .9112 |
| 1 · fixed 293 | Holt / Holt–Winters | 3.3802 / .6113 / .8370 / .5561 / .0997 | 3.6669 / .6134 / .8230 / .5115 / .0797 |
| 1 · fixed 293 | LightGBM | 2.7992 / .5722 / .8191 / .4605 / .2335 | 3.0941 / .5678 / .7897 / .4316 / .1964 |
| 4 · fixed 289 | Naive | 3.7059 / .6871 / .9481 / .5920 / .0437 | 4.1938 / .6825 / .9208 / .5850 / .0339 |
| 4 · fixed 289 | Seasonal Naive | 7.2768 / 1.4387 / 2.1386 / 1.1625 / .9480 | 8.4646 / 1.4762 / 2.1271 / 1.1810 / .9481 |
| 4 · fixed 289 | Holt / Holt–Winters | 3.4682 / .6547 / .8686 / .5541 / .1007 | 4.1214 / .6865 / .9130 / .5749 / .1034 |
| 4 · fixed 289 | LightGBM | 3.6478 / .8503 / 1.3142 / .5828 / .4273 | 4.3284 / .8608 / 1.3091 / .6037 / .4552 |

The API retains saved model-specific metrics and adds read-time common
metrics grouped by horizon, product and subgroup. The intersection requires
an actual and a valid prediction for every method at the same product-week.
Valid zero predictions and the documented Seasonal Naive fallback are
included. The dashboard defaults to common observations and offers
available-per-method scores with paired, scheduled, failed, ineligible and
fallback counts. The existing product MAE ranking requires full coverage
for all four methods.

### IE-2 planning readiness

The last completed origin week begins 2008-11-17. The actual planning
decision cutoff is **2008-11-24 00:00** in source time. The eight-week window
was independently checked from **2008-09-29 00:00** up to that exclusive
cutoff. SQL recomputed the capacity, price, cost and margin for every
candidate from pre-cutoff slot visits. The last eligible visit, 1004868
at 2008-11-21 06:37, supplied all 32 slot assignments. The window contained
35 visits, or 4.375 per week. The planning series uses no realized evaluation
sales. All 25 candidates have 13 dated forecast values and residual uncertainty.

`Ready` describes data availability for the historical IE-2 experiment.
Eligibility checks preserve zero forecasts as valid values and treat missing
values as incomplete inputs. Residual uncertainty uses population standard
deviation with `ddof=0`. Mean and residual uncertainty are in units per
week and total is in units for the 13 weeks.

| Product ID | Product | Status | Actual method | Mean | Total | Residual SD | Failure reason | IE-2 inputs |
| ---: | --- | --- | --- | ---: | ---: | ---: | --- | --- |
| 155 | Strwbry Pop-Tarts | OK | Damped Holt | 5.9835 | 77.7857 | 2.6627 | — | Ready |
| 163 | Zoo Animal Cracker Austin | OK | Seasonal Holt–Winters | 6.6237 | 86.1080 | 3.1737 | — | Ready |
| 189 | Choc Chip Famous Amos | OK | Seasonal Holt–Winters | 10.7304 | 139.4958 | 5.3467 | — | Ready |
| 370 | M&M Peanut | OK | Seasonal Holt–Winters | 1.6481 | 21.4258 | 3.9296 | — | Ready |
| 371 | M&M | OK | Seasonal Holt–Winters | 1.4171 | 18.4227 | 1.3506 | — | Ready |
| 393 | Skittles | OK | Seasonal Holt–Winters | 0.0628 | 0.8167 | 3.1417 | — | Ready |
| 404 | Twix | OK | Seasonal Holt–Winters | 2.1681 | 28.1853 | 3.8560 | — | Ready |
| 553 | Frito LSS | OK | Seasonal Holt–Winters | 26.8250 | 348.7256 | 5.3896 | — | Ready |
| 565 | Smartfood LSS | OK | Damped Holt | 14.0298 | 182.3879 | 5.4553 | — | Ready |
| 568 | Sun Chip LSS | OK | Damped Holt | 13.4180 | 174.4334 | 4.5844 | — | Ready |
| 6336 | Starburst Creme | OK | Damped Holt | 2.0882 | 27.1467 | 4.2741 | — | Ready |
| 6472 | Hostess Pastry | OK | Seasonal Holt–Winters | 44.9869 | 584.8302 | 11.2927 | — | Ready |
| 7383 | Farleys Mixed Fruit Snacks | OK | Damped Holt | 2.3608 | 30.6906 | 6.4610 | — | Ready |
| 7578 | 100 Cal Oreo Thin Crisps | OK | Damped Holt | 2.0577 | 26.7505 | 3.5442 | — | Ready |
| 8763 | Max Snickers Clusters 1.06oz | OK | Damped Holt | 0.5136 | 6.6766 | 1.4285 | — | Ready |
| 8765 | Max 3 Musketeers Choc Brownie | OK | Damped Holt | 0.0011 | 0.0141 | 1.3286 | — | Ready |
| 8770 | Max M&M Cookies 1.15oz | OK | Damped Holt | 0.2291 | 2.9787 | 1.5425 | — | Ready |
| 99901 | Baked (Con) | OK | Damped Holt | 48.4907 | 630.3795 | 17.8633 | — | Ready |
| 99909 | FritoLay (Con) | OK | Seasonal Holt–Winters | 6.1205 | 79.5660 | 12.9235 | — | Ready |
| 99914 | KarNuts (Con) | OK | Damped Holt | 5.1350 | 66.7551 | 3.9748 | — | Ready |
| 99916 | Planters (Con) | OK | Damped Holt | 2.9765 | 38.6943 | 3.3217 | — | Ready |
| 99918 | Rold Gold (Con) | OK | Damped Holt | 9.1068 | 118.3884 | 3.5159 | — | Ready |
| 99920 | Salty Other (Con) | OK | Seasonal Holt–Winters | 17.8190 | 231.6475 | 5.5638 | — | Ready |
| 99921 | Salty United (Con) | OK | Damped Holt | 5.1385 | 66.8008 | 4.3912 | — | Ready |
| 99922 | Snyders (Con) | OK | Damped Holt | 4.5858 | 59.6148 | 3.7163 | — | Ready |

| Identical product cohort for prediction and observation | Predicted units | Observed units | Bias |
| --- | ---: | ---: | ---: |
| Original 23 products, before and after | 2,737.51 | 2,068 | +32.37% |
| Final 25 products | 3,048.72 | 2,330 | +30.85% |

The original 23 forecasts are unchanged. The bias remains a limitation of
the historical planning input. IE-1 still owns bias-reduction and model
research decisions, including Croston-type benchmarks. IE-2 owns assortment
interpretation and optimization. No methodological fallback is needed for
this snapshot.

### Finalization verification

The backend suite passed 59 tests and the frontend suite passed 23.
TypeScript checking, the production build, `git diff --check` and
`alembic check` passed. The schema remains at `0005_report4_forecasting`.
Chrome verified both metric bases, the two horizons, recovery of the
previously failed planning product 99920, and both language labels,
including a 375/375 document width at a 390 px viewport. The 12 canonical
and legacy table digests, previous Report 4 analytical payloads, access
restrictions and legacy endpoint reads were checked on isolated PostgreSQL.
The shared database and reference originals were untouched.

Changes in this follow-up cover the forecast fitting and service modules,
common scoring, API read and response modules, the historical dashboard and
its locale and type definitions, targeted backend and frontend tests, this
audit, status, forecasting documentation, the API guide and the IE-2
contract. No schema revision was required.
