# Phase 4.1 technical quality audit

Audit date 2026-11-29. The baseline was clean on `main` at `ba5e965`, with
37 backend tests and 18 frontend tests passing, plus type checking and a
production build. The configured Supabase schema was at revision
`0003_assortment_optimization`.

## Findings and dispositions

| ID | Severity | Component | Evidence and impact | Correction and status |
| --- | --- | --- | --- | --- |
| QA-01 | P1 | Demand Forecast | Product 340 had eight recorded weeks, no holdout predictions, and no future values. The generic chart message obscured why forecasts were absent. | Separate insufficient-history, missing-output, and no-history cases using saved metadata. |
| QA-02 | P2 | Shared chart frame | Hover near the right edge at 1280 px, then resize to 390 px. A hidden tooltip retained a desktop transform and increased document width to 572 px in this reproduction. | Reset chart interaction state on dimension change, disable tooltip movement animation, and contain overflow at the chart boundary. |
| QA-03 | P2 | REST OpenAPI | Unknown-product GET returned 404 while the schema listed 200 and 422. The same documentation gap affected other reads. | Document the existing 404 payload on detail and series routes, and 503 on PostgreSQL-backed routes. FastAPI describes validation 422 responses for parameterized routes. |
| QA-04 | P2 | Product stock view | Product 340 showed arrival stock greater than capacity without context. The same condition occurs in six other latest product observations. | Label the calculated field and show a contextual warning when reported values exceed capacity. Preserve the original values and flags. |
| QA-05 | P2 | Catalog CSV | Export scope spanned all filtered rows, but the control did not say so. Formula-like strings after spaces or a leading line feed did not receive the spreadsheet safety prefix. | Document all-page scope and retain stable English headers. Add null, quoting, Unicode, and formula-prefix checks. |
| QA-06 | P1 | Shared Supabase access | `postgres` owned all 13 project tables. Its `public` table defaults granted `anon` and `authenticated` direct access, and row-level security (RLS) was disabled. Both roles could read the catalog. | Resolved by `0004_project_table_access`. Live privileges were verified for both clients and the backend owner after applying the migration. |

### QA-06 remediation and verification

- The migration revoked table and corresponding column privileges for `anon`,
  `authenticated`, and `PUBLIC` on the 13 named project tables, including
  `alembic_version`. The audit found no inherited role memberships for those
  two clients, no public views, and no public security-definer routine
  executable by either client. The migration aborts if another grant leaves a
  client with effective table or column access.
- The migration removed client table defaults for the executing owner,
  `postgres` on Supabase, in `public`. It preserved `service_role` grants
  and defaults for other schemas, roles, and object types. PostgreSQL scopes
  these defaults by creator and schema. Future project tables should be
  created by the documented migration owner in `public` and enable RLS in
  their own migrations.
- RLS is enabled on all 13 tables without policies or `FORCE`. The owner
  retains access for FastAPI, ingestion, and schema migration. Each privilege
  checked, including `MAINTAIN`, fell from 13 tables to zero for each client.
  Each client received SQLSTATE `42501` on all 13 read-only SELECT probes.
  Write denial was verified through effective privileges. Eight live FastAPI
  HTTP reads returned the expected retail, forecast, and optimization data.
- All 12 canonical and analytical tables matched their pre-change row counts
  and SHA-256 content digests. Alembic advanced its single metadata row to
  `0004_project_table_access` and reported no pending upgrade operations.
  Isolated PostgreSQL verified upgrades with and without the client roles,
  rollback on an inherited grant, future table defaults, and repeat synthetic
  ingestion as a non-superuser owner.

The Data API toggle could not be confirmed with the configured PostgreSQL
credentials. Check **Supabase Dashboard → Integrations → Data API → Overview
→ Enable Data API**. This project uses FastAPI for data access, and the
toggle was left untouched. [Supabase Data API security](https://supabase.com/docs/guides/api/securing-your-api)

## Architecture and data

FastAPI routers handle HTTP, services run queries and orchestration, schemas
define responses, and numerical methods are independent of presentation.
React loads data through the workspace adapter and its typed HTTP client.
Request aborts and selection keys keep stale responses from replacing current
choices. Archived mock fixtures remain available to their tests. The audit
removed three unmounted frontend health and placeholder modules. SQLAlchemy
read sessions use repeatable-read, read-only transactions. Query inputs use
SQLAlchemy expressions and parameters.

ETL validates keys and relationships, reconciles regenerated product-week and
machine-week controls, and preserves source flags. Ingestion replaces a
snapshot in one transaction, with a PostgreSQL lock to coordinate run writers.
Deferred product foreign keys preserve saved results across same-catalog reloads
and prevent silent loss when referenced products disappear. Forecast children
cascade from their run by design. An optimization source-run foreign key and
its candidate and selection keys protect existing comparisons. The isolated
suite exercises duplicate, invalid workbook, rollback, and reload cases.

Reprocessed workbook and live canonical counts agree: 49 products, 25 at the
final machine visit, 781 visits, 26,333 slot observations, 4,429 product-week
rows and 164 reporting weeks. The canonical sales sum is 78,047 units. Original
operator visit totals sum to 94,732 units, a difference of 16,685 units. The file
labels the two series differently and provides no complete reconciliation of the
difference. Revenue and gross profit use curated slot records and retain
decimal precision. The source currency and timestamp zone are unspecified.
[Data dictionary](../data/data-dictionary.md)

## Product 340 source trace

Workbook `Slot_Ziyaret` row **12343**, machine **9561**, visit **931854** on
**2008-04-04 05:37**, slot **T4-C2**, product **340**. The workbook defines
`current_inv_calc` as calculated arrival stock, `current_inv_enter` as the
count entered at arrival, and `capacity` as the number of units the slot can
hold. The row has **19 calculated**, **19 counted**, **15 capacity**, **0
ending stock**, **0 additions**, and a blank `Kalite işareti`. These values
refer to the same visit, product and slot. The available evidence does not
establish why the recorded values disagree.

ETL copied the values and mapped the blank flag to SQL null. PostgreSQL has
the same single slot at Product 340's latest visit. The API selects that
product's newest visit and sums its slots for that visit, which is an identity
aggregation for this row. The schema returns integer counts and the recorded
timestamp. The UI shows the values and the capacity warning. The machine's own
last visit was February 20, 2009. There were 3,831 slot observations where
calculated arrival stock exceeded capacity over the source history, spanning
48 products. Of these rows, 117 carried at least one existing flag. Only
products 340, 396, 404, 8763, 8770, 99913, and 99921 had this inequality in their
latest product-level aggregate. Any operational source correction belongs to
IE review. No workbook or stored data was edited.

## Forecast and optimization checks

Forecast rows are ordered by product and Monday week. The latest contiguous
window keeps genuine zeros and stops at calendar gaps. The last eight weeks
are held out from training. Lag and rolling features exclude their target,
multi-step boosting uses earlier estimates, and the MASE denominator uses
only training observations. The new orchestration test changes all holdout
targets and confirms evaluation inputs and scale stay fixed. Only the later
refit sees those observations. Holt-Winters uses additive damped trend and
52-week seasonality with two full cycles, with the nonseasonal form for
shorter eligible series. Both model paths record invalid predictions,
failed fits, and convergence failures. Boosting uses a fixed random seed.

Canonical input fingerprints and independent metric calculations matched
saved results for 155, 340, 6472, and 99909 where applicable. Product 155
Holt-Winters used 54 training weeks and yielded **35.3912218424% MAPE** and
**0.5886447787 MASE**. Gradient Boosting yielded **37.0670901817%** and
**0.6938828361**. Product 6472 retains its Holt-Winters evaluation and reports
a failed future refit. Product 99909 has a failed Holt-Winters evaluation and
no preferred model, while its successful Gradient Boosting evaluation
remains available. Live totals were 49 catalog results, 44 eligible, 42
comparable, 26 Holt-Winters and 16 Gradient Boosting preferences. IE-1 still
owns prototype parameter approval, stockout censoring and intermittency
interpretation. A preference from this fixed holdout is sample-specific.

Greedy uses exact ratios with product-ID tie breaks. Dynamic Programming
iterates capacity downward and reconstructs decisions from per-item rows.
Exhaustive tiny-instance checks verify feasibility, exact objective, and the
objective associated with each returned selection. The solvers preserve signed
contributions, integer capacity, eligibility, and bounded grid size. The
live demonstration retained its original source run, and independent joins
verified all 22 contributions and capacity requirements, all per-algorithm
selections, **551.051347** objective, **20/20** positions, and zero gaps.
Products 6472, 99909, and 99920 were excluded with the saved failure reasons.
The comparison is provisional. IE-2 still owns the contribution and capacity
definitions, exact discretization, and replenishment policy.

## Localization and verification

The dashboard uses typed English/Turkish message pairs and a React locale
provider. The shell selector stores the preference locally. Date-only
observations are formatted without a timezone shift. API decimal strings
retain precision through formatting. Source names, IDs, and authored
provenance stay in their source form. The displayed text for documented
status codes and built-in demo provenance is localized.
[Frontend guide](../../frontend/README.md)

The live API was exercised at `0003_assortment_optimization` during the
application audit and again at `0004_project_table_access` after the access
correction. OpenAPI describes 404, 422, and 503 where applicable. The 40
backend tests, 22 frontend tests, dependency consistency, type checking,
production build, and `alembic check` passed.

Isolated Chrome verified both languages, saved preference after refresh,
all primary views and Planning tabs, and 1280, 820, and 390 px layouts. The
desktop tooltip → mobile resizing sequence, clean mobile load, return to desktop,
both plot edges, navigation, and network error/retry passed. The actual
`products.csv` download on page 2 in Turkish contained each of the 25
final-visit matches with the original catalog values and a UTF-8 BOM.

## Final acceptance follow-up (2026-12-01)

The independent Chrome audit rated the dashboard 8.4/10 and returned **READY
AFTER MINOR FIXES** with 21 PASS, 1 FAIL, and 5 NOT TESTED. It reported no new
P0 or P1 findings. The isolated Chrome follow-up below covers the one failure
and the five verification gaps.

| ID | Independent audit | Follow-up | Evidence |
| --- | --- | --- | --- |
| RES-02 | FAIL | PASS | All five forecast legend labels for product 155 fit in both languages at 1280, 820, and 390 px. |
| PR-04 | NOT TESTED | PASS | The final-visit filter displayed 25 matches. The actual `products.csv` download from page 2 of 4 contained 25 unique records, compared with five API catalog pages. All exported IDs, names, categories, manufacturers, and final-visit flags matched. The bytes decoded as strict UTF-8 and began with a BOM. |
| SYS-03 | NOT TESTED | PASS | Chrome recorded 15 API requests to `127.0.0.1:5174` across the forecast and catalog checks. Both Vite proxy routes resolved to `127.0.0.1:8001`. Five direct and proxied JSON responses matched, including health, retail overview, catalog, forecasts, and optimization. Chrome recorded no requests to ports 8000 or 5173. |
| SYS-04 | NOT TESTED | PASS | Browser-only HTTP 503 responses for Overview and weekly sales showed localized errors without KPI, chart, or table fallback. Both retry controls recovered the live data in English and Turkish when the interception was removed. |
| LOC-03 | NOT TESTED | PASS | Overview and product 155 forecast holdout and future tooltips matched live API dates, series labels, and values in both languages. |
| OBS-02 | NOT TESTED | PASS | Held Overview and weekly sales requests displayed localized loading states. An empty saved-forecast response displayed the localized empty state. Live data returned after releasing the held requests, restoring the forecast list, and retrying the controlled outage. |

The forecast heading kept its title and a nonshrinking legend on the same
flex row. The legend's 48% width cap was narrower than the longest unbroken
Turkish labels. At 700 px and below, the forecast card now stacks the legend
below the heading, lets it use the full width, and allows text to wrap while
keeping each color marker intact. The desktop layout and chart series retain
their original configuration.

Measurements are `documentElement.clientWidth / scrollWidth`, in pixels.

| 390 px viewport | Independent baseline | Follow-up before | Follow-up after |
| --- | --- | --- | --- |
| English | No overflow reported | 375 / 375 | 375 / 375 |
| Turkish | 375 / 388 | 375 / 377 | 375 / 375 |

At 1280 and 820 px, both languages measured 1265 / 1265 and 805 / 805 after
the correction. Hovering over the Overview chart at 1280 px and resizing to
390 px cleared the tooltip and retained 375 / 375 in both languages. The
tooltip worked again after returning to desktop width.

The Overview tooltip showed 901 units for `2006-03-13`, rendered as
`Mar 13, 2006` and `13 Mar 2006`. The forecast holdout tooltip for
`2009-01-26` showed 6 actual units and a Holt-Winters estimate of `3.389 units`
in English and `3,389 adet` in Turkish. The future tooltip for `2009-03-09`
showed Gradient Boosting at `5.781 units` and `5,781 adet`, respectively.
The Overview retry restored the live sales total of 78,047 units in English
and 78.047 in Turkish.

All 40 backend tests and 22 frontend tests passed, along with frontend type
checking, the production build, and `git diff --check`. Root `.env` and
`frontend/.env.local` are ignored and untracked. The environment examples
contain placeholders or local defaults. The browser follow-up used read-only
application requests and isolated interception. The Supabase **Enable Data
API** setting remains a separate manual check in the Data API integration
overview. [Supabase Data API security](https://supabase.com/docs/guides/api/securing-your-api)
