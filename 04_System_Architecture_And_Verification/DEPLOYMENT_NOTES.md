# Deployment Notes

## The included model

The ZIP contains a locally reconstructed deployment bundle created from the prepared `ml_prediction_snapshots.csv`, using the locked Random Forest configuration and the 25-feature contract.

## Recommended replacement with the exact 04B artifact

When you have the exact Notebook 04B bundle from your Google Drive, copy it to:

`backend/model/final_noncompliance_model_bundle.joblib`

It must contain the same 04B keys:

- `base_pipeline`
- `platt_calibrator`
- `feature_schema`
- `numeric_features`
- `categorical_features`
- `operating_threshold`
- `locked_rf_parameters`

Restart the application. The service recomputes the live establishment ranking from whichever bundle is loaded.

## Why the bundle is loaded instead of notebooks

Notebooks are model-development artifacts. The application uses the serialized model and calibration objects at runtime; therefore a user click never retrains the model.

## Database

SQLite is enabled by default so the package is immediately runnable. The database stores analysis runs, backend stage events, inspector feedback, model versions and audit logs.

## Future MySQL migration

Replace the SQLite persistence adapter in `backend/app/db.py` with SQLAlchemy/MySQL or an existing project database without changing the ML API contract.
