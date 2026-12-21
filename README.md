# PoliSense - Policy Impact Analyzer
Group F26SE021 | University of Central Punjab | Advisor: Mr. Muhammad Khizer Hayat

Estimates how petrol price changes may affect a household's monthly transport and food costs.

## Structure
- `data/` raw and processed data (raw files are not committed)
- `nlp/` headline detection and extraction
- `model/` regression training and saved models
- `backend/` Flask API
- `frontend/` React app
- `tests/` unit and integration tests
- `docs/` design documents and diagrams

## Team
| Member | Area |
|---|---|
| Ahsin Younas | Data, ML, Scrum Master |
| Muhammad Ahmad | Backend, NLP, deployment |
| Mahnoor Cheema | Frontend, UI/UX, admin screens |

## Workflow
Jira project POLI. One branch per story: `feature/POLI-<n>-<short-name>`.
Commits start with the Jira key, for example `POLI-9 feat: add monthly_average`.
All changes reach `main` through a reviewed pull request.
