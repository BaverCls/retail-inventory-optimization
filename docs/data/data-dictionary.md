# Canonical data dictionary

Source is the immutable [9561 workbook](../../data/reference/Otomat_9561_Veri_Seti.xlsx).
`Veri_Sözlüğü` supplies source-field meanings and `Kaynak` records upstream
preparation and cleaning. [The generated profile](dataset-profile.md) shows
actual coverage, nulls, keys, and ranges.

**Observed** means imported source metadata, measurements, or operator reports
as represented in the curated workbook. **Upstream-derived** means calculated
or curated before this import. **Derived** means calculated by this pipeline.
The current model adds no assumed operational inputs. All persisted fields are
required except `slot_visits.quality_flags`. IDs are source integer keys.
Monetary fields use `NUMERIC(18,4)` in unspecified source currency.

## Products

| Canonical field | Workbook sheet / column | Type | Provenance and meaning |
| --- | --- | --- | --- |
| `product_id` | Ürünler / Ürün ID | Integer | Observed catalog key. Matches the slot's `new_pro_id`. |
| `name` | Ürünler / Ürün adı | Text | Observed catalog name, `productname`. |
| `category` | Ürünler / Kategori | Text | Observed catalog category, `cat`. |
| `manufacturer` | Ürünler / Üretici | Text | Observed display manufacturer from the upstream `manuf_id` mapping. |

The other `Ürünler` columns are upstream reporting fields for appearance dates,
visit coverage, total units and median prices/costs. The application can derive
them from observations as needed.

## Visits

| Canonical field | Workbook sheet / column | Type | Provenance and meaning |
| --- | --- | --- | --- |
| `visit_id` | Ziyaretler / Ziyaret ID | Integer | Observed `vvs_id`. |
| `pos_id` | Kaynak / Seçilen makine | Integer | Observed dataset context, parsed from the declared machine and attached to visits. |
| `visited_at` | Ziyaretler / Ziyaret zamanı | Timestamp without time zone | Observed `visit_DateTime`. The workbook specifies no timezone. |
| `elapsed_days` | Ziyaretler / Önceki ziyaretten gün | Integer | Upstream-derived `Elapsed`. Recorded interval in days, including the first included visit's supplied value. |
| `reported_sellouts` | Ziyaretler / Raporlanan tükenen ürün | Integer | Observed operator tally, `product_sellouts`. |
| `reported_units_sold` | Ziyaretler / Toplam satış (adet) | Integer | Observed original `product_vends` visit total. |
| `reported_revenue` | Ziyaretler / Toplam ciro | Decimal | Observed original `product_sales` visit total. Signed amounts are retained. |

The source column `Yıl` is redundant with the visit timestamp. Operator totals
are preserved separately from curated slot-based sales totals.

## Slot visits

| Canonical field | Workbook sheet / column | Type | Provenance and meaning |
| --- | --- | --- | --- |
| `visit_id` | Slot_Ziyaret / Ziyaret ID | Integer | Observed visit foreign key. The sheet's Ziyaret zamanı is checked against `visits.visited_at`. |
| `slot_id` | Slot_Ziyaret / Slot ID | Text | Upstream-derived physical slot label, `T<tray>-C<column>`, unique within a visit. |
| `tray_number` | Slot_Ziyaret / Raf sırası | Integer | Observed `tray_num`. |
| `column_number` | Slot_Ziyaret / Kolon | Integer | Observed `column_num`. |
| `product_id` | Slot_Ziyaret / Ürün ID | Integer | Observed `new_pro_id` at that visit. References the catalog. |
| `capacity` | Slot_Ziyaret / Slot kapasitesi | Integer | Observed slot capacity in units. |
| `par_level` | Slot_Ziyaret / Dolum hedefi (par) | Integer | Observed historical operator fill target in units. The approved IE-2 policy uses its own targets. |
| `arrival_stock` | Slot_Ziyaret / Varış stoku | Integer | Upstream-derived calculated arrival inventory, `current_inv_calc`. |
| `counted_arrival_stock` | Slot_Ziyaret / Varışta sayılan stok | Integer | Observed recorded count, `current_inv_enter`. |
| `units_added` | Slot_Ziyaret / Eklenen | Integer | Observed quantity added during service, `added`. |
| `units_removed` | Slot_Ziyaret / Çıkarılan | Integer | Observed quantity removed during service, `removed`. |
| `units_spoiled` | Slot_Ziyaret / Bozulan | Integer | Observed reported spoilage, `spoiled`. |
| `ending_stock` | Slot_Ziyaret / Ziyaret sonu stok | Integer | Upstream-derived post-visit `ending_inv_calc`. |
| `units_sold` | Slot_Ziyaret / Satılan (adet) | Integer | Curated `vended` for the interval ending at the visit. The workbook reset flagged negative values to zero. |
| `unit_price` | Slot_Ziyaret / Birim fiyat | Decimal | Observed slot-period unit price. |
| `unit_cost` | Slot_Ziyaret / Birim maliyet | Decimal | Curated `prod_cost`. Upstream substituted product median costs on flagged rows. |
| `empty_on_arrival` | Slot_Ziyaret / Varışta boş (1/0) | Boolean | Upstream-derived flag based on calculated arrival stock equal to zero. |
| `product_changed` | Slot_Ziyaret / Slotta ürün değişti (1/0) | Boolean | Upstream-derived change relative to the prior assignment. |
| `quality_flags` | Slot_Ziyaret / Kalite işareti | Nullable text | Upstream-derived flags preserved as supplied. Multiple flags use a semicolon separator. A blank cell becomes SQL null. |

Quantities are kept in units. The workbook preserves stock/capacity and inventory
balance outliers. Stored values retain those differences.

## Weekly product sales

All fields below are derived from the curated slots and visits. `Haftalık_Satış`
provides the comparison column for every field. `Haftalık_Toplam` independently
checks machine-week units, revenue, gross profit, and empty-on-arrival counts.

| Canonical field | Workbook control column in Haftalık_Satış | Type | Meaning |
| --- | --- | --- | --- |
| `product_id` | Ürün ID | Integer | Source product grouped from slot observations. |
| `week_start` | Hafta başı (Pzt) | Date | Monday of the visit date. The entire observed sale interval is assigned to its ending visit. |
| `units_sold` | Satılan (adet) | Integer | Sum of curated slot sales. |
| `revenue` | Ciro | Decimal | Sum of slot units sold × unit price, checked against Slot_Ziyaret / Ciro. |
| `gross_profit` | Brüt kâr | Decimal | Sum of slot units sold × (unit price − curated unit cost), checked against Slot_Ziyaret / Brüt kâr. |
| `units_spoiled` | Bozulan | Integer | Sum of reported spoilage. |
| `slot_observations` | Slot-ziyaret sayısı | Integer | Count of slot-visit records. |
| `empty_on_arrival_count` | Varışta boş sayısı | Integer | Count of true empty-on-arrival flags. |
| `distinct_slots` | Kullanılan slot | Integer | Number of distinct slot labels in the product-week. |
| `average_slot_capacity` | Ort. slot kapasitesi | Decimal | Arithmetic mean of observed slot capacities, rounded to four decimal places. |
| `average_unit_price` | Ort. fiyat | Decimal | Arithmetic mean of slot prices, rounded to four decimal places. Each slot observation has equal weight. |

A product-week exists when at least one slot observation exists. A reported zero
in that week and a missing week carry different information. The pipeline
preserves sparse coverage. Stock cannot be reconstructed between visits from
this workbook alone. Lost sales, lead time, ordering and holding costs, shelf
dimensions, and future reorder thresholds need separately agreed definitions.

The curated slot and weekly sales sum is 78,047 units. Original visit-level
operator totals sum to 94,732 units and are stored separately. The workbook
does not establish a complete reconciliation of their difference.

Product 340's latest observation is an example of a source inconsistency.
Workbook `Slot_Ziyaret` row 12343, visit 931854 and slot T4-C2 record 19
calculated and counted units on arrival against capacity 15, while the quality
flag is blank. The loader preserves the counts and null flag. The stock view
explains the inconsistency. [Phase 4.1 audit](../planning/phase-4.1-quality-audit.md)
