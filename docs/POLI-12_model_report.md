\# POLI-12: Model report (version 1)



\## Data

\- 88 months, August 2019 to November 2026

\- Training: 70 months (2019-08 to 2025-05)

\- Test: 18 months (2025-06 to 2026-11)



\## Model

change\_t = alpha + beta x petrol change\_(t - lag) + USD/PKR change term



Lag and controls were chosen by expanding-window validation inside the training months only.



| Item | Transport | Food |

|---|---|---|

| Lag (months) | 0 | 2 |

| Control | USD/PKR | USD/PKR |

| Alpha (intercept) | 0.355 | 1.069 |

| Beta (petrol) | 0.460 | 0.015 |

| Standard error of beta | 0.019 | 0.037 |

| Validation MAE, OLS | 0.513 | 2.100 |

| Validation MAE, Huber | 0.533 | 2.165 |



OLS had a slightly lower validation error than Huber for both categories.



\## Test results

| Category | Predictor | R² | MAE | RMSE |

|---|---|---|---|---|

| Transport | Model | 0.888 | 1.157 | 1.997 |

| Transport | B1 (training mean) | 0.000 | 4.299 | 5.973 |

| Transport | B2 (last month) | -0.176 | 4.638 | 6.477 |

| Food | Model | 0.041 | 1.523 | 1.849 |

| Food | B1 (training mean) | 0.000 | 1.551 | 1.888 |

| Food | B2 (last month) | -1.165 | 2.363 | 2.777 |



\- Transport: path A. The 80% band covered 72% of test months, below 80%.

\- Food: path C (no point estimate). The 80% band covered 83%.



\## Stress test: five largest petrol changes

| Category | CPI month | Petrol change % | Actual | Predicted | Set |

|---|---|---|---|---|---|

| Transport | 2022-06 | 42.65 | 23.51 | 20.68 | train |

| Transport | 2020-07 | 27.71 | 9.34 | 13.26 | train |

| Transport | 2026-03 | 21.70 | 12.14 | 10.32 | test |

| Transport | 2026-04 | 20.98 | 17.04 | 9.99 | test |

| Transport | 2023-02 | 19.36 | 12.26 | 11.43 | train |

| Food | 2022-08 | 42.65 | 1.47 | 1.82 | train |

| Food | 2020-09 | 27.71 | 3.50 | 1.31 | train |

| Food | 2026-05 | 21.70 | 0.06 | 1.38 | test |

| Food | 2026-06 | 20.98 | 1.04 | 1.37 | test |

| Food | 2023-04 | 19.36 | 4.03 | 1.63 | train |



\## Outlier months (training residual above 3 standard deviations)

\- Transport: 2020-07

\- Food: 2024-05



\## Why transport lag is 0

Petrol is itself part of the CPI transport index, so a price change appears in the same month. The design's "about one month" horizon should be reworded to say same-month association.



\## Limitations

\- In April 2026 the transport model under-predicted by about 7 points.

\- No row has a PBS release date.

\- These are historical associations, not proof of cause.

