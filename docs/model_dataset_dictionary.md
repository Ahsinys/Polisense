# model_dataset.csv (US-03 / POLI-11)

One row per month. Built with: python -m backend.ml.dataset

| Column | Meaning |
|---|---|
| month | First day of the month (YYYY-MM-DD) |
| petrol_price_avg | Day-weighted average petrol price, Rs per litre |
| petrol_price_changes | Number of price entries dated in that month |
| petrol_pct_lag0 | % change of the average price, same month |
| petrol_pct_lag1 | The same change, 1 month earlier |
| petrol_pct_lag2 | The same change, 2 months earlier |
| month_of_year | 1 to 12 |
| cpi_transport | PBS urban CPI Transport index |
| cpi_food | PBS urban CPI Food index |
| pct_transport | Month-on-month % change of the Transport index |
| pct_food | Month-on-month % change of the Food index |
| pct_general | Month-on-month % change of overall CPI (analysis only) |
| usdpkr_pct_change | Month-on-month % change in rupees per US dollar (SBP) |
| cpi_release_date | PBS release date of the CPI figure (to be filled) |
| split | train = earlier months, test = latest months |

Dropped months and the reasons are in model_dataset_dropped.csv.
Many petrol prices are estimates (source = estimated_from_attock), not OGRA notices.
