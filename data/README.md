# Shared data area

The selected CENG-1 input is
[`reference/Otomat_9561_Veri_Seti.xlsx`](reference/Otomat_9561_Veri_Seti.xlsx),
the curated single-machine workbook for `pos_id == 9561`. Keep it at that path
and treat it as immutable. The workbook's `Kaynak` sheet documents its
Conlon & Mortimer replication-source files and upstream preparation.
`Veri_Sözlüğü` records the original source-field mappings.

- `reference/` holds the curated input.
- `raw/` is reserved for original source files.
- `processed/` is available for local generated output. The current pipeline
  prepares the canonical rows in memory and loads them directly to PostgreSQL.

Raw and processed files are ignored by default. The import preserves observed
and reported fields, retains upstream-calculated values and QA flags, and
reproduces weekly product data. It introduces no operational assumptions.
The [generated profile](../docs/data/dataset-profile.md) and [data dictionary](../docs/data/data-dictionary.md)
document coverage, outliers, and canonical field semantics.

From the repository root after installing the backend dependencies:

```powershell
.\.venv\Scripts\python.exe -m app.services.profile_dataset --output docs/data/dataset-profile.md
.\.venv\Scripts\python.exe -m app.services.ingestion --validate-only
```

The validation summary includes sheet and canonical counts, visit coverage, QA
flags, and weekly reconciliation. See [backend setup](../backend/README.md)
for PostgreSQL migration and import commands.
