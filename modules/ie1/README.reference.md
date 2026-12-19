# IE-1 Report 4 reference materials

The files in the local `references/` directory are the academic handoff
supplied by IE-1. Report 4 also includes joint IE-1/IE-2 modeling choices
and the IE-2 allocation experiment. CENG-1 integrated the forecasting
methodology into the existing software and database.

| File | Content |
| --- | --- |
| `forecast.py` | Weekly rolling-origin reference experiment. |
| `metrics.py` | Product-level MASE, pooled metrics and subgroup analysis. |
| `assort.py` | Fixed-origin forecasting handoff followed by IE-2 allocation calculations. Only the forecasting handoff was reproduced for this phase. |
| `Progress_Report_4.docx` | Methodology, modeling decisions, reported results and research follow-up. This local document contains personal details. |
| `Rapor4_Analiz_Sonuclari.xlsx` | The supplied forecast points, accuracy log and IE-2 handoff worksheets. |

Keep the supplied material unchanged. Reproduction reads the curated
`data/reference/Otomat_9561_Veri_Seti.xlsx` workbook and writes to a fresh
temporary directory. From the repository root with the backend dependencies
installed, run:

```powershell
$iePython = (Resolve-Path .\.venv\Scripts\python.exe).Path
$ieForecast = (Resolve-Path modules/ie1/references/forecast.py).Path
$ieMetrics = (Resolve-Path modules/ie1/references/metrics.py).Path
$ieSource = (Resolve-Path data/reference/Otomat_9561_Veri_Seti.xlsx).Path
$ieScratch = Join-Path ([System.IO.Path]::GetTempPath()) ("ie1-reference-" + [guid]::NewGuid())
New-Item -ItemType Directory -Path $ieScratch | Out-Null
Push-Location -LiteralPath $ieScratch
try {
    & $iePython $ieForecast $ieSource 'reference-forecasts.csv'
    if ($LASTEXITCODE -ne 0) { throw "The reference forecast failed" }
    & $iePython $ieMetrics 'reference-forecasts.csv'
    if ($LASTEXITCODE -ne 0) { throw "The reference metrics failed" }
} finally {
    Pop-Location
}
```

The corrected backend reads only canonical PostgreSQL observations. It uses
calendar-aligned origins and prices, records Holt failures, preserves both
ABC cutoffs, and keeps the planning series separate from evaluation. See the
[execution guide](../../docs/forecasting.md#reviewed-execution) and
[technical audit](../../docs/planning/phase-5.1-forecasting-audit.md).
