# FoodSafe AI API Reference

## Health / model

- `GET /api/health`
- `GET /api/model`
- `GET /api/model/versions`
- `GET /api/metrics`
- `POST /api/model/evaluate`

## Establishments

- `GET /api/establishments?q=<id>&limit=50`
- `GET /api/establishments/{establishment_id}`

## Analysis

- `POST /api/analyze` body `{ "establishment_id": "..." }`
- `GET /api/analyze/{run_id}`
- `GET /api/analyze/{run_id}/events`
- `GET /api/analysis/{run_id}`

## Queue / capacity

- `GET /api/priority-queue?capacity=100`
- `POST /api/priority-plan`

Example:

```json
{
  "inspectors": 8,
  "visits_per_day": 5,
  "days": 5
}
```

## Explainability

- `GET /api/shap/global`

Local SHAP is generated as part of `/api/analyze`.

## Feedback / learning

- `POST /api/feedback`
- `GET /api/feedback/summary`
- `POST /api/model/retrain`
- `GET /api/model/retrain/{job_id}`

## Audit

- `GET /api/audit`
