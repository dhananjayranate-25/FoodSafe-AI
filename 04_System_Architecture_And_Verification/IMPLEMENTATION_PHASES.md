# Implementation Phases

## Phase 1 — Deployment package

Freeze the 04B model bundle, 25-feature schema, ranking artifacts and SHAP assets.

## Phase 2 — Feature store

Serve point-in-time 25-feature establishment snapshots without rerunning notebook preprocessing.

## Phase 3 — FastAPI inference service

Load the saved model once at startup and expose health, prediction, ranking, SHAP and evaluation APIs.

## Phase 4 — Real-time progress

Expose actual analysis stages through SSE. No artificial step timers.

## Phase 5 — Operations UI

Dashboard, establishment analysis, priority queue and capacity planning.

## Phase 6 — Explainability

Global SHAP dashboard and local “Why this score?” view.

## Phase 7 — Decision support

Historical focus suggestions, risk interpretation and workload allocation.

## Phase 8 — Inspector feedback

Record observed outcome, notes and corrective-action status.

## Phase 9 — Controlled learning

Candidate retraining, future holdout validation, version registry and explicit promotion.

## Phase 10 — Research completion

FSSAI RBIS research baseline, ML-vs-RBIS comparison, GIS/React/Node/FastAPI production hardening and deployment.
