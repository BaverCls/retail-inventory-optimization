# CENG-1 weekly forecasting

CENG-1 implements the approved Holt-Winters and Gradient Boosting methods,
persistence, and read API. IE-1 leads methodology, evaluation framing, and
interpretation. The settings below reproduce the implementation prototype
and remain subject to IE-1 review. The shared analytical interface remains
pending in the [IE-1 contract](contracts/ie1-contract.md).

## Input and evaluation window

The CLI reads Monday-dated `weekly_product_sales` rows in chronological order
and determines final-visit presence from the canonical visits and slot records.
The curated snapshot contains 49 historical products, 164 reporting weeks,
4,429 product-week rows, and 268 observed zero-sales rows. Ten products have
gaps. For each product, the usable window is its latest uninterrupted block
ending on its last observed week. Observed zeros stay in the series. Missing
weeks, pre-entry periods, and post-exit periods receive no synthetic values.

Use the last **eight observed weeks** in that block as one fixed-origin
holdout. Require at least **16 consecutive training weeks** before it. Eight
held-out weeks allow a multiweek comparison while keeping the same 44 eligible
products as a four-week holdout on this dataset. A 12-week holdout would reduce
coverage to 43 products. The training minimum leaves at least 12 target rows
after the four-week lag warmup. Five historical products have insufficient
history. They remain in the run with explicit status and reason.

Both estimators fit only the training portion and predict the same eight weeks
without any held-out actuals. The protocol uses one chronological holdout per
product. Products that leave the assortment can still be evaluated at their
last observed date. This means calendar holdout dates vary across products.

## Estimators

| Method | Configuration |
| --- | --- |
| Holt-Winters | Statsmodels exponential smoothing with estimated initialization and additive damped trend. Add a 52-week additive seasonal term when the fit window has at least 104 observations. Shorter windows use the nonseasonal Holt form. |
| Gradient Boosting | Scikit-learn regressor with squared-error loss, 80 depth-2 trees, learning rate 0.05, minimum leaf size 3, and seed 42. Features are the prior 1st, 2nd, and 4th weeks' unit sales and the mean of the prior four weeks. |

Gradient Boosting builds each training row from strict prior observations.
During multiweek prediction its later features use its own earlier predictions.
Both methods retain fractional unit estimates and clip negative estimates to zero
before scoring and storage. Convergence, numerical, and invalid-prediction
failures are recorded per model without dropping the product or the other model.
[Statsmodels implementation](https://www.statsmodels.org/stable/generated/statsmodels.tsa.holtwinters.ExponentialSmoothing.html)
· [Scikit-learn implementation](https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.GradientBoostingRegressor.html)

## Metrics and selection

- **MAPE** averages absolute percentage error over strictly positive holdout
  actuals. Zero actuals are counted separately in `test_zero_weeks`. A holdout
  with no positive actuals has null MAPE.
- **MASE** divides the holdout MAE over all eight weeks by the mean absolute
  one-week naive error on training observations only. The naive prediction for
  a training week is the immediately preceding training value. A zero scale
  yields null MASE.
- A preference requires two successful evaluations on the same holdout. Lower
  comparable MASE wins. Comparable MAPE breaks a MASE tie or serves as the
  comparison when MASE is unavailable for both. Differences within a relative
  and absolute tolerance of `1e-9` count as ties. The result stays unselected
  when the metrics tie, cannot be compared, or a model fails.

After scoring, refit each successfully evaluated model on the full contiguous
window for products observed at the final visit and in the final reporting
week. Generate four future weeks by default. The supported CLI horizon is
1–52 weeks. Inactive products keep their evaluation, with an explicit reason
for skipping future predictions. The forecast calendar begins after the latest
canonical reporting week, which is February 16, 2009 for the curated snapshot.

## Execution and storage

From the repository root with the backend dependencies and `DATABASE_URL`
configured:

```powershell
.\.venv\Scripts\python.exe -m alembic -c backend/alembic.ini upgrade head
.\.venv\Scripts\python.exe -m app.services.forecasting
.\.venv\Scripts\python.exe -m app.services.forecasting --product-id 6472 --horizon 8
```

The numerical implementation lives in `app/forecasting.py`. The CLI and
persistence service live in `app/services/forecasting.py`. Each invocation
appends an atomic run and prints counts. The database stores the source-series
SHA-256, training cutoff, model settings, library versions, metrics, and
distinct evaluation/future points. The digest hashes the compact UTF-8 JSON
array of all observed `[ISO week, units]` pairs for that product in date order.
The data platform retains its own observations and supports reloading the same
catalog with the forecast results present. [Database schema](database/schema.md)

FastAPI reads saved results. The listing selects the latest run per product
and product routes accept an optional `run_id` for historical results. Products
with insufficient history remain visible with empty prediction series.
[Read API](api/api-design.md)

## Interpretation limits

Observed sales may be censored by stockouts and differ from latent demand.
Intermittent sales can make percentage scores unstable or unavailable, and
a single holdout cannot establish universal model superiority. The annual
seasonal term is a prototype configuration based on available history. Its
suitability, evaluation framing and final consumption contract remain for IE-1
and the relevant consumers to review.
