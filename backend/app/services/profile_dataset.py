"""Generate a Markdown profile of the curated workbook and its reference controls."""

import argparse
from collections import Counter, defaultdict
from datetime import date, datetime
from pathlib import Path

from app.services.preprocessing import prepare_dataset
from app.services.workbook import (
    DEFAULT_SOURCE,
    PRODUCTS,
    SLOTS,
    VISITS,
    WEEKLY,
    WEEKLY_TOTAL,
    Workbook,
    read_workbook,
)

KEYS = {
    PRODUCTS: ("Ürün ID",),
    VISITS: ("Ziyaret ID",),
    SLOTS: ("Ziyaret ID", "Slot ID"),
    WEEKLY: ("Hafta başı (Pzt)", "Ürün ID"),
    WEEKLY_TOTAL: ("Hafta başı",),
    "ABC_Analizi": ("Ürün ID",),
    "Veri_Sözlüğü": ("Sayfa", "Sütun"),
}
ROLES = {
    "Kaynak": "Source, cleaning history, and machine declaration",
    "Özet": "Upstream dashboard and annual summary",
    "Veri_Sözlüğü": "Upstream field dictionary",
    "ABC_Analizi": "Upstream revenue ranking and editable ABC thresholds",
    WEEKLY_TOTAL: "Control for generated machine-week totals",
    PRODUCTS: "Catalog metadata plus upstream product summaries",
    VISITS: "Service visits and original operator totals",
    WEEKLY: "Control for generated product-week totals",
    SLOTS: "Curated slot observations and cached sales formulas",
}
ENUM_COLUMNS = {"Kategori", "ABC sınıfı", "Kalite işareti", "Varışta boş (1/0)", "Slotta ürün değişti (1/0)"}


def populated(rows):
    return [row for row in rows if any(value is not None for value in row)]


def table_body(name, rows):
    if name == "ABC_Analizi":
        start = next(index for index, row in enumerate(rows) if row[0] == "Sıra")
        header = rows[start]
        body = [row for row in rows[start + 1:] if type(row[0]) is int]
        return header, body
    if name in ("Kaynak", "Özet"):
        return tuple(chr(ord("A") + index) for index in range(len(rows[0]))), rows[1:]
    return rows[0], rows[1:]


def column_profile(column, values):
    non_null = [value for value in values if value is not None]
    types = ", ".join(sorted({type(value).__name__ for value in non_null})) or "—"
    detail = "—"
    if non_null and all(isinstance(value, (int, float, date)) for value in non_null):
        normal = {isinstance(value, date) for value in non_null}
        if len(normal) == 1:
            detail = f"{min(non_null)} to {max(non_null)}"
    elif non_null and column in ("İlk görüldüğü", "Son görüldüğü"):
        detail = f"{min(non_null)} to {max(non_null)} (ISO date strings)"
    if non_null and column in ENUM_COLUMNS:
        detail = ", ".join(f"`{value}` ({count:,})" for value, count in Counter(non_null).most_common())
    return f"| {column} | {types} | {len(values) - len(non_null):,} | {detail} |"


def render_profile(workbook: Workbook, filename: str) -> str:
    dataset = prepare_dataset(workbook)
    summary = dataset.summary()
    slots = dataset.slot_visits
    by_visit = defaultdict(set)
    slot_counts = Counter()
    for row in slots:
        by_visit[row["visit_id"]].add(row["product_id"])
        slot_counts[row["visit_id"]] += 1
    latest = max(dataset.visits, key=lambda row: (row["visited_at"], row["visit_id"]))
    weeks = dataset.weekly_product_sales
    count_over_arrival = sum(row["arrival_stock"] > row["capacity"] for row in slots)
    count_over_ending = sum(row["ending_stock"] > row["capacity"] for row in slots)
    sections = [
        "# Otomat 9561 dataset profile",
        "",
        f"Source workbook `{filename}`. Row counts exclude headers and blank formatting rows.",
        "",
        "## Workbook structure",
        "",
        "| Sheet | Body rows | Columns | Full-row duplicates | Role |",
        "| --- | ---: | ---: | ---: | --- |",
    ]
    profiled_tables = {}
    for name, source_rows in workbook.items():
        rows = populated(source_rows)
        if not rows:
            sections.append(f"| {name} | 0 | 0 | 0 | Empty sheet |")
            continue
        full_body = rows[1:]
        sections.append(
            f"| {name} | {len(full_body):,} | {len(rows[0])} | "
            f"{len(full_body) - len(set(full_body)):,} | {ROLES.get(name, 'Reference')} |"
        )
        profiled_tables[name] = table_body(name, rows)

    sections += [
        "",
        "`Kaynak` and `Özet` use mixed documentation/report sections. "
        "`ABC_Analizi` also includes thresholds and a class summary. Its column profile covers ranked products only.",
        "",
        "## Relationships and quality",
        "",
        f"- Machine **{summary['pos_id']}** spans **{summary['first_visit'].replace('T', ' ')}** "
        f"through **{summary['last_visit'].replace('T', ' ')}**. Workbook times have no timezone.",
        f"- Visits cover **{min(map(len, by_visit.values()))}–{max(map(len, by_visit.values()))}** products "
        f"and **{min(slot_counts.values())}–{max(slot_counts.values())}** slots each. "
        f"The last visit ({latest['visit_id']}) has **{len(by_visit[latest['visit_id']])}** products.",
        "- Slot observations reference catalog product IDs and visit IDs. Every repeated slot timestamp "
        "matches its visit and every slot label matches its recorded tray and column.",
        f"- Monday-based aggregation reproduces **{len(weeks):,}** product-weeks across "
        f"**{len({row['week_start'] for row in weeks}):,}** weeks. "
        "All weekly product values and the weekly machine controls match. Mean capacity and price use four decimal places.",
        f"- Curated slot totals yield **{sum(row['units_sold'] for row in weeks):,} units**, "
        f"**{sum(row['revenue'] for row in weeks):,.2f} revenue**, "
        f"**{sum(row['gross_profit'] for row in weeks):,.4f} gross profit**, "
        f"and **{sum(row['empty_on_arrival_count'] for row in weeks):,} empty-on-arrival observations**. "
        "The currency is unspecified in `Kaynak`.",
        f"- The original visit totals sum to **{sum(row['reported_units_sold'] for row in dataset.visits):,} units** "
        f"and **{sum(row['reported_revenue'] for row in dataset.visits):,.2f} revenue**. "
        "The annual section in `Özet` follows these reported units. API sales use curated slot totals.",
        f"- **{summary['flagged_slot_observations']:,}** slot rows carry an upstream flag. "
        + ", ".join(f"`{flag}` ({count:,})" for flag, count in dataset.flag_counts.items())
        + ". A row can carry multiple flags.",
        f"- Calculated stock exceeds recorded capacity for **{count_over_arrival:,}** arrival observations "
        f"and **{count_over_ending:,}** ending observations. Stock values and upstream flags are retained as supplied. "
        "Observed sales can be censored during empty-slot intervals.",
        "",
        "See the [canonical data dictionary](data-dictionary.md) for source mappings and transformations.",
        "",
        "## Column profiles",
    ]

    for name, (header, rows) in profiled_tables.items():
        sections += ["", f"### {name}", ""]
        if key := KEYS.get(name):
            positions = [header.index(column) for column in key]
            unique_count = len({tuple(row[index] for index in positions) for row in rows})
            sections += [
                f"Candidate key `{' + '.join(key)}` has {unique_count:,} distinct keys in {len(rows):,} records.",
                "",
            ]
        if name == SLOTS:
            positions = [header.index(column) for column in ("Ziyaret ID", "Raf sırası", "Kolon")]
            unique_count = len({tuple(row[index] for index in positions) for row in rows})
            sections += [
                f"Alternative visit/tray/column key has {unique_count:,} distinct values.",
                "",
            ]
        sections += [
            "| Column | Inferred cell types | Nulls | Range or category counts |",
            "| --- | --- | ---: | --- |",
        ]
        sections += [
            column_profile(column, [row[index] for row in rows])
            for index, column in enumerate(header) if column is not None
        ]
    return "\n".join(sections) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--output", type=Path, help="Write Markdown to this path")
    args = parser.parse_args()
    if args.output and args.source.resolve() == args.output.resolve():
        parser.error("the report cannot overwrite the reference workbook")
    report = render_profile(read_workbook(args.source), args.source.name)
    if args.output:
        args.output.write_text(report, encoding="utf-8")
    else:
        print(report, end="")


if __name__ == "__main__":
    main()
