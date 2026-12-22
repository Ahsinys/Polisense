OGRA / Attock petrol price data — final files
============================================================

FILES
  ogra_petrol_prices_final.csv
    One row per effective_date. Columns:
      effective_date, ms_price, hsd_price, source, confidence, flags, source_file
    source: ogra_actual | estimated_from_attock | none

  ogra_price_periods.csv
    Collapsed constant-price periods:
      period_start, period_end, days, ms_price, hsd_price, source_of_start_row
    Last period_end/days blank (still in force).

  ogra_components_2026.csv
    Format B component sheets (ISO dates). Product by section order
    (1st=MS, 2nd=HSD); 2026-11-24 is MS 319 / HSD 357.

  ogra_notices_actual.csv
    106 real OGRA notice dates (MS/HSD), Nov-24 fix included.

  offsets_used.csv / attock_by_date.csv
    Offset documentation and Attock date-level medians (evidence).

METHOD
  Where an OGRA notice exists on that exact date, use its ex-depot price
  (excluding secondary freight). Otherwise estimate:
    Attock Lahore median minus Rs 2.26 (offset measured from 2026 overlap).
  On dates with both actual and estimate: MAE Rs 0.08, max Rs 0.56.
  OGRA prices are ex-depot excl. secondary freight; Attock pump prices
  include depot-to-pump freight — the ~Rs 2.26 gap is that freight band.

COUNTS
  source=ogra_actual: 106
  source=estimated_from_attock: 168
  source=none: 1
  Rows per year:
    2018: 3
    2019: 13
    2020: 15
    2021: 20
    2022: 23
    2023: 24
    2024: 24
    2025: 22
    2026: 131

KNOWN GAPS
  Calendar months with no price row: 2020-01, 2020-04, 2020-07, 2021-05, 2025-04
  Real 1 Jan 2020 Attock list is missing (file named January 2020
  actually contains 1 Jan 2021 content).
  Estimated rows on dates without an OGRA notice can be off by up to
  ~Rs 11 in rare cases (carried-forward comparison); confidence is lower.

ROWS WITH jump_gt_15pct (MS vs previous priced row):
  2020-05-01: ms=79.79 hsd=78.33
  2020-06-26: ms=98.27 hsd=99.64
  2022-05-27: ms=178.11 hsd=172.39
  2022-06-03: ms=208.14 hsd=202.44
  2023-01-29: ms=248.26 hsd=261.26
  2026-03-07: ms=321.17 hsd=335.86
  2026-04-03: ms=458.41 hsd=520.35
  2026-04-04: ms=378.41 hsd=520.35
  2026-06-20: ms=299.5 hsd=311.47

