# Otomat 9561 dataset profile

Source workbook `Otomat_9561_Veri_Seti.xlsx`. Row counts exclude headers and blank formatting rows.

## Workbook structure

| Sheet | Body rows | Columns | Full-row duplicates | Role |
| --- | ---: | ---: | ---: | --- |
| Kaynak | 23 | 2 | 0 | Source, cleaning history, and machine declaration |
| Özet | 22 | 3 | 0 | Upstream dashboard and annual summary |
| Veri_Sözlüğü | 21 | 4 | 0 | Upstream field dictionary |
| ABC_Analizi | 58 | 12 | 0 | Upstream revenue ranking and editable ABC thresholds |
| Haftalık_Toplam | 164 | 5 | 0 | Control for generated machine-week totals |
| Ürünler | 49 | 11 | 0 | Catalog metadata plus upstream product summaries |
| Ziyaretler | 781 | 7 | 0 | Service visits and original operator totals |
| Haftalık_Satış | 4,429 | 11 | 0 | Control for generated product-week totals |
| Slot_Ziyaret | 26,333 | 22 | 0 | Curated slot observations and cached sales formulas |

`Kaynak` and `Özet` use mixed documentation/report sections. `ABC_Analizi` also includes thresholds and a class summary. Its column profile covers ranked products only.

## Relationships and quality

- Machine **9561** spans **2006-01-03 00:16:00** through **2009-02-20 06:41:00**. Workbook times have no timezone.
- Visits cover **24–30** products and **32–35** slots each. The last visit (1031576) has **25** products.
- Slot observations reference catalog product IDs and visit IDs. Every repeated slot timestamp matches its visit and every slot label matches its recorded tray and column.
- Monday-based aggregation reproduces **4,429** product-weeks across **164** weeks. All weekly product values and the weekly machine controls match. Mean capacity and price use four decimal places.
- Curated slot totals yield **78,047 units**, **64,747.65 revenue**, **40,083.6811 gross profit**, and **1,946 empty-on-arrival observations**. The currency is unspecified in `Kaynak`.
- The original visit totals sum to **94,732 units** and **87,236.65 revenue**. The annual section in `Özet` follows these reported units. API sales use curated slot totals.
- **409** slot rows carry an upstream flag. `cost_imputed` (114), `inventory_mismatch` (154), `negative_vended_set_0` (7), `vended_gt_capacity` (138). A row can carry multiple flags.
- Calculated stock exceeds recorded capacity for **3,831** arrival observations and **6,825** ending observations. Stock values and upstream flags are retained as supplied. Observed sales can be censored during empty-slot intervals.

See the [canonical data dictionary](data-dictionary.md) for source mappings and transformations.

## Column profiles

### Kaynak

| Column | Inferred cell types | Nulls | Range or category counts |
| --- | --- | ---: | --- |
| A | str | 0 | — |
| B | str | 1 | — |

### Özet

| Column | Inferred cell types | Nulls | Range or category counts |
| --- | --- | ---: | --- |
| A | str | 0 | — |
| B | datetime, float, int, str | 2 | — |
| C | int, str | 17 | — |

### Veri_Sözlüğü

Candidate key `Sayfa + Sütun` has 21 distinct keys in 21 records.

| Column | Inferred cell types | Nulls | Range or category counts |
| --- | --- | ---: | --- |
| Sayfa | str | 0 | — |
| Sütun | str | 0 | — |
| Açıklama | str | 0 | — |
| Ham veri alanı | str | 0 | — |

### ABC_Analizi

Candidate key `Ürün ID` has 49 distinct keys in 49 records.

| Column | Inferred cell types | Nulls | Range or category counts |
| --- | --- | ---: | --- |
| Sıra | int | 0 | 1 to 49 |
| Ürün ID | int | 0 | 154 to 99926 |
| Ürün adı | str | 0 | — |
| Kategori | str | 0 | `SaltySnack` (19), `Cookies` (11), `Other` (7), `Chocolate` (6), `Pastry` (3), `NonChocolate` (3) |
| Satılan (adet) | int | 0 | 1 to 8717 |
| Ciro | float, int | 0 | 0.85 to 10315.25 |
| Brüt kâr | float | 0 | 0.4946 to 6335.28 |
| Ciro payı | float | 0 | 1.31278895836374e-05 to 0.15931466238543 |
| Kümülatif pay | float, int | 0 | 0.15931466238543 to 1 |
| ABC sınıfı | str | 0 | `A` (19), `C` (17), `B` (13) |
| Rafta olduğu ziyaret | int | 0 | 4 to 781 |
| Ziyaret başına ciro | float | 0 | 0.15632183908046 to 13.6713503649635 |

### Haftalık_Toplam

Candidate key `Hafta başı` has 164 distinct keys in 164 records.

| Column | Inferred cell types | Nulls | Range or category counts |
| --- | --- | ---: | --- |
| Hafta başı | datetime | 0 | 2006-01-02 00:00:00 to 2009-02-16 00:00:00 |
| Satılan (adet) | int | 0 | 56 to 901 |
| Ciro | float, int | 0 | 50.4 to 747.4 |
| Brüt kâr | float | 0 | 29.2719 to 481.21 |
| Varışta boş slot sayısı | int | 0 | 0 to 52 |

### Ürünler

Candidate key `Ürün ID` has 49 distinct keys in 49 records.

| Column | Inferred cell types | Nulls | Range or category counts |
| --- | --- | ---: | --- |
| Ürün ID | int | 0 | 154 to 99926 |
| Ürün adı | str | 0 | — |
| Kategori | str | 0 | `SaltySnack` (19), `Cookies` (11), `Other` (7), `Chocolate` (6), `Pastry` (3), `NonChocolate` (3) |
| Üretici | str | 0 | — |
| İlk görüldüğü | str | 0 | 2006-01-03 to 2008-04-07 (ISO date strings) |
| Son görüldüğü | str | 0 | 2006-02-08 to 2009-02-20 (ISO date strings) |
| Rafta olduğu ziyaret | int | 0 | 4 to 781 |
| Ziyaretlerdeki payı | float, int | 0 | 0.005 to 1 |
| Toplam satış (adet) | int | 0 | 1 to 8717 |
| Medyan fiyat | float, int | 0 | 0.5 to 1.25 |
| Medyan birim maliyet | float | 0 | 0.1101 to 0.5875 |

### Ziyaretler

Candidate key `Ziyaret ID` has 781 distinct keys in 781 records.

| Column | Inferred cell types | Nulls | Range or category counts |
| --- | --- | ---: | --- |
| Ziyaret ID | int | 0 | 633500 to 1031576 |
| Ziyaret zamanı | datetime | 0 | 2006-01-03 00:16:00 to 2009-02-20 06:41:00 |
| Yıl | int | 0 | 2006 to 2009 |
| Önceki ziyaretten gün | int | 0 | 0 to 7 |
| Raporlanan tükenen ürün | int | 0 | 0 to 27 |
| Toplam satış (adet) | int | 0 | 1 to 512 |
| Toplam ciro | float, int | 0 | -160.95 to 547.3 |

### Haftalık_Satış

Candidate key `Hafta başı (Pzt) + Ürün ID` has 4,429 distinct keys in 4,429 records.

| Column | Inferred cell types | Nulls | Range or category counts |
| --- | --- | ---: | --- |
| Hafta başı (Pzt) | datetime | 0 | 2006-01-02 00:00:00 to 2009-02-16 00:00:00 |
| Ürün ID | int | 0 | 154 to 99926 |
| Satılan (adet) | int | 0 | 0 to 197 |
| Ciro | float, int | 0 | 0 to 126.25 |
| Brüt kâr | float, int | 0 | 0 to 80.8 |
| Bozulan | int | 0 | 0 to 12 |
| Slot-ziyaret sayısı | int | 0 | 1 to 25 |
| Varışta boş sayısı | int | 0 | 0 to 12 |
| Kullanılan slot | int | 0 | 1 to 5 |
| Ort. slot kapasitesi | float, int | 0 | 6 to 18 |
| Ort. fiyat | float, int | 0 | 0.5 to 1.25 |

### Slot_Ziyaret

Candidate key `Ziyaret ID + Slot ID` has 26,333 distinct keys in 26,333 records.

Alternative visit/tray/column key has 26,333 distinct values.

| Column | Inferred cell types | Nulls | Range or category counts |
| --- | --- | ---: | --- |
| Ziyaret ID | int | 0 | 633500 to 1031576 |
| Ziyaret zamanı | datetime | 0 | 2006-01-03 00:16:00 to 2009-02-20 06:41:00 |
| Slot ID | str | 0 | — |
| Raf sırası | int | 0 | 1 to 6 |
| Kolon | int | 0 | 1 to 10 |
| Ürün ID | int | 0 | 154 to 99926 |
| Slot kapasitesi | int | 0 | 6 to 18 |
| Dolum hedefi (par) | int | 0 | 6 to 18 |
| Varış stoku | int | 0 | 0 to 53 |
| Varışta sayılan stok | int | 0 | 0 to 53 |
| Eklenen | int | 0 | 0 to 24 |
| Çıkarılan | int | 0 | 0 to 21 |
| Bozulan | int | 0 | 0 to 12 |
| Ziyaret sonu stok | int | 0 | 0 to 54 |
| Satılan (adet) | int | 0 | 0 to 39 |
| Birim fiyat | float, int | 0 | 0.5 to 1.25 |
| Birim maliyet | float | 0 | 0.02 to 0.6671 |
| Varışta boş (1/0) | int | 0 | `0` (24,387), `1` (1,946) |
| Slotta ürün değişti (1/0) | int | 0 | `0` (26,248), `1` (85) |
| Kalite işareti | str | 25,924 | `inventory_mismatch` (153), `vended_gt_capacity` (135), `cost_imputed` (110), `negative_vended_set_0` (7), `cost_imputed;vended_gt_capacity` (3), `cost_imputed;inventory_mismatch` (1) |
| Ciro | float, int | 0 | 0 to 33.75 |
| Brüt kâr | float, int | 0 | 0 to 24.2973 |
