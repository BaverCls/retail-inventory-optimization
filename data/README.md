# Shared data area

CENG-1 implements data preparation and database management, coordinated with
IE-1 forecasting/evaluation, IE-2 formulation/operational analysis, and CENG-2
read-only analytical access and system integration.

## Leading dataset and validation status

The identified leading public source is the **Conlon & Mortimer replication
package**, targeting **`pos_id == 9561`** for one retail location and approximately
20–30 products. The planning brief identifies:

- `vv_snacks.parquet`
- `vvi_all.parquet`
- `product_data.parquet`

Reported information includes visits, slot-level inventory, capacity, par levels /
refill targets, units added, units sold, spoilage, price, cost, and product/category
information. These are **reported, not locally verified** fields. No dataset files
are currently supplied in `raw/` or `processed/`. Exact archive/version/source
location, access/usage terms, file-to-field mappings, keys, units, semantics,
dictionary, and schema validation require direct inspection.

## Storage and provenance

- `raw/`: preserve original source files; never manually modify originals.
- `processed/`: reproducibly generated cleaned/transformed outputs.
- Raw/processed contents are ignored by default except `.gitkeep`. Do not commit
  large datasets accidentally; keep approved small test fixtures separate.
- Distinguish observed values, derived data, model-generated results, and
  explicit assumed/scenario parameters. Frontend mock values are separate again.

Missing holding/ordering costs, lead times, shelf dimensions, lost-sales penalties,
or other operational values may be supplied transparently as reviewed assumptions;
do not present them as measured data. Whether a reported field supplies a required
model parameter must be established by profiling, not by a similar field name.

## Next profiling and preparation work

Obtain the selected source; inspect all three schemas, verify the target location,
identify the working product subset, and document row counts/keys/relationships.
Check missing values, duplicate records, formats, and outliers. Agree aggregation,
EDA, ABC/Pareto basis and slow-moving-product rules with the relevant IE owners.

Deliver a dataset profile, validated dictionary, and preprocessing plan before
finalizing database tables and dataset-specific transformations. Cleaning and
threshold rules remain pending; do not silently drop, fill, or classify records.

Future flow: raw source -> validation/cleaning -> agreed transformation and time
aggregation -> processed data -> PostgreSQL -> structured model/planning outputs.
The reserved CENG-1 ingestion boundary is `backend/app/services/ingestion.py`;
no pipeline is implemented yet.

See [methodology](../docs/methodology.md),
[database concepts](../docs/database/schema.md), and
[roadmap phase 2](../docs/planning/ceng1-roadmap.md).
