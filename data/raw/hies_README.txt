HIES 2024-25 baselines (PoliSense)

Survey
  Pakistan Bureau of Statistics (PBS), Household Integrated Economic Survey (HIES) 2024-25.

Tables used
  TABLE_15-1.xls  — percentage distribution of monthly consumption expenditure by commodity group and quintile
  TABLE_16-1.xls  — average monthly consumption expenditure (Rs/household) by commodity group and quintile
  TABLE_19-1.xls  — percentage distribution of fuel & lighting expenditure by item and quintile
  TABLE_22.xlsx   — monthly per capita consumption expenditure by major groups / items and quintile
  TABLE_25-1.xls  — budgetary position (receipts, expenditure, surplus/deficit) and household shares by quintile

Area / quintile layout
  Blocks detected by heading text in column A: PAKISTAN, PAKISTAN URBAN, PAKISTAN RURAL,
  then provincial blocks (PUNJAB / SINDH / KHYBER PAKHTUNKHWA / BALOCHISTAN and URBAN/RURAL).
  KP urban/rural headings are abbreviated in the source as "KP URBAN" / "KP RURAL" (kept as written).
  Columns B–G = Total, 1st, 2nd, 3rd, 4th, 5th quintile → quintile codes Total, Q1..Q5.

Outputs
  hies_long.csv                       tidy long extract of tables 15/16/19/22/25
  hies_urban_baselines.csv            PAKISTAN URBAN only — model baseline (Total + Q1..Q5)
  hies_pakistan_urban_rural_summary.csv  Total column for PAKISTAN / URBAN / RURAL
  hies_validation.txt                 PASS/FAIL checks

Notes
  - No petrol-specific item appears in these tables. Transport is a COICOP-style group
    (income-weighted; includes fares, vehicle costs, and fuel).
  - HIES urban food expenditure share (~31.76%) is NOT the CPI Urban food weight (30.42%).
    Keep HIES shares and CPI weights separate.
  - Table 22 values are Rs per capita per month; Tables 15/16/19/25 are per household
    (Table 15/19 percentages; Table 16/25 Rs/household/month; Table 25 also has % of households).

Source copies
  Extracted from HIES.zip into _hies_raw (originals untouched).
