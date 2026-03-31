# MedHelp CNN Integration (Additive Sidecar)

## 1. Overview

MedHelp now runs two analysis paths for **image** uploads:

1. **Primary path (unchanged):** Gemini-based analysis and chat context generation.
2. **Additive path (new):** A standalone CNN sidecar (`files/app.py`) that predicts pneumonia class (`PNEUMONIA` or `NORMAL`) over HTTP.

The CNN result is intentionally lightweight and exposed as a one-line UI output:

- `CNN Conclusion: Pneumonia likely`
- `CNN Conclusion: No pneumonia detected`

PDF behavior is unchanged. CNN is not called for PDFs.

## 2. Scope and Non-Goals

### In scope

- Reuse existing standalone CNN API under `files/` (no in-process model loading in Django).
- Store CNN result fields on `XRayReport`.
- Expose CNN fields in report APIs.
- Render a minimal `CNN Conclusion` line in the active frontend (`frontend/`).
- Keep report processing resilient if CNN fails.

### Out of scope

- Replacing Gemini flow.
- UI redesign.
- PDF CNN inference.
- Chat pipeline changes.

## 3. Implementation Map (Real Files)

### Backend (Django)

- `backend/apps/reports/cnn_client.py`
  - HTTP client for CNN sidecar.
  - Normalizes payload to MedHelp-friendly fields.
- `backend/apps/reports/services.py`
  - Calls CNN during `ReportProcessingService.process_report(...)`.
  - Applies image-only behavior and failure-safe fallback.
- `backend/apps/reports/models.py`
  - Adds CNN storage fields on `XRayReport`.
- `backend/apps/reports/serializers.py`
  - Exposes CNN fields in list/detail responses.
- `backend/config/settings/base.py`
  - Adds CNN env-driven configuration.
- `backend/apps/reports/migrations/0003_xrayreport_cnn_conclusion_xrayreport_cnn_confidence_and_more.py`
  - Migration adding CNN columns.

### Frontend (active UI)

- `frontend/pages/Analysis.tsx`
  - Minimal `CNN Conclusion` box in Findings tab.
  - Rendered only for image reports.
- `frontend/src/types/index.ts`
  - CNN fields added to `XRayReport` type.

### CNN sidecar service

- `files/app.py`
  - Flask API with `/predict` endpoint and pneumonia model.
- `files/test_api.py`
  - Local test script for sidecar endpoints.

## 4. End-to-End Request Flow

### Image upload flow

1. User uploads image at `POST /api/reports/upload/` (`ReportUploadView`).
2. `ReportProcessingService.process_report(...)` starts.
3. `_run_cnn_analysis(report)` runs because `file_type == image`.
4. `CNNClient.predict_file(...)` sends multipart request to `{CNN_API_URL}/predict`.
5. Response is normalized:
   - label (`PNEUMONIA` / `NORMAL`)
   - confidence (`0..1`, clamped)
   - conclusion (`Pneumonia likely` / `No pneumonia detected`)
6. CNN fields are saved to `XRayReport`.
7. Existing extraction/chunking/embedding + Gemini flow continues as before.
8. Report serializers include CNN fields.
9. `frontend/pages/Analysis.tsx` shows minimal `CNN Conclusion` in Findings view.

### PDF upload flow

1. Upload path is unchanged.
2. `_run_cnn_analysis(...)` returns `cnn_status = not_applicable`.
3. No sidecar call is made.
4. Existing PDF extraction + Gemini analysis flow proceeds unchanged.

## 5. Database Fields Added

Model: `backend/apps/reports/models.py` (`XRayReport`)

- `cnn_status` (`CharField`, choices):
  - `not_run`, `success`, `failed`, `disabled`, `not_applicable`
- `cnn_label` (`CharField`, blank allowed):
  - Raw model class (typically `PNEUMONIA` or `NORMAL`)
- `cnn_confidence` (`FloatField`, nullable):
  - Confidence in range `0..1` after normalization
- `cnn_conclusion` (`CharField`, blank allowed):
  - Human-readable one-liner for UI

Migration file:

- `backend/apps/reports/migrations/0003_xrayreport_cnn_conclusion_xrayreport_cnn_confidence_and_more.py`

## 6. CNN Sidecar API Contract (Expected by Django)

Endpoint called by Django:

- `POST {CNN_API_URL}/predict`

Request format:

- `multipart/form-data`
- file field name: `image`

Expected success payload (minimum needed keys):

```json
{
  "class": "PNEUMONIA",
  "confidence": 0.87,
  "raw_prediction": 0.87,
  "is_pneumonia": true,
  "filename": "xray.jpg",
  "timestamp": "2026-03-31T22:00:00"
}
```

Parser behavior in `CNNClient`:

- Prefer `class`.
- If `class` missing and `is_pneumonia` is boolean, derive:
  - `true` -> `PNEUMONIA`
  - `false` -> `NORMAL`
- If class still missing -> `status=failed`.
- Confidence is parsed as float and clamped to `[0, 1]`.

Conclusion mapping:

- `PNEUMONIA` -> `Pneumonia likely`
- `NORMAL` -> `No pneumonia detected`

## 7. MedHelp API Surface (CNN Fields)

`ReportListSerializer` fields:

- `cnn_conclusion`
- `cnn_status`

`ReportDetailSerializer` fields:

- `cnn_conclusion`
- `cnn_label`
- `cnn_confidence`
- `cnn_status`

Example report detail snippet:

```json
{
  "id": 42,
  "file_type": "image",
  "ai_status": "completed",
  "cnn_status": "success",
  "cnn_label": "PNEUMONIA",
  "cnn_confidence": 0.87,
  "cnn_conclusion": "Pneumonia likely"
}
```

## 8. Failure Handling and Resilience

The report pipeline is intentionally tolerant of CNN errors:

- CNN service down/timeout/network error:
  - `cnn_status = failed`
  - other cnn fields blank/null
  - report processing continues
- CNN disabled via env:
  - `cnn_status = disabled`
  - report processing continues
- PDF uploads:
  - `cnn_status = not_applicable`
  - no sidecar call

Gemini analysis path remains primary and operational even if CNN sidecar is unavailable.

## 9. Configuration (Backend Env Vars)

Defined in:

- `backend/config/settings/base.py`
- `backend/.env.example`

Variables:

```env
CNN_API_ENABLED=True
CNN_API_URL=http://localhost:5000
CNN_API_TIMEOUT=8.0
```

## 10. Local Runbook (Sidecar + Backend + Frontend)

### Terminal A: Run CNN sidecar (`files/`)

```bash
cd /home/crazyanonymous/Documents/medhelp/files
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Health check:

```bash
curl http://127.0.0.1:5000/health
```

Optional direct prediction test:

```bash
python test_api.py /absolute/path/to/chest_xray.png
```

### Terminal B: Run Django backend (`backend/`)

```bash
cd /home/crazyanonymous/Documents/medhelp/backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python manage.py migrate
python manage.py runserver
```

Ensure `.env` includes reachable sidecar URL:

```env
CNN_API_ENABLED=True
CNN_API_URL=http://127.0.0.1:5000
CNN_API_TIMEOUT=8.0
```

### Terminal C: Run active frontend (`frontend/`)

```bash
cd /home/crazyanonymous/Documents/medhelp/frontend
npm install
npm run dev
```

## 11. Verification Checklist

1. Upload image through UI (`frontend`).
2. Confirm Gemini analysis still generates summary/findings/chat context.
3. Confirm report detail API returns CNN fields.
4. Confirm Findings tab shows `CNN Conclusion` minimal box.
5. Upload PDF and confirm:
   - No CNN box (image-only UI condition)
   - Existing PDF analysis flow still works.
6. Stop CNN service and upload image:
   - Upload/report flow should still succeed.
   - CNN status should show failure semantics in API payload.
7. Doctor flow:
   - Open report from doctor dashboard (`/analysis?id={id}`) and verify same CNN display data.

Backend integration tests:

```bash
cd /home/crazyanonymous/Documents/medhelp
source .venv/bin/activate
cd backend
python -m pytest tests/test_cnn_client.py tests/test_reports.py -q
```

## 12. Troubleshooting

### `Cannot dlopen some GPU libraries` in Flask logs

This is a GPU runtime warning. CPU inference can still work; it does not block the API by itself.

### `Standard model load failed ... batch_shape` warning

In current `files/app.py`, this warning can be expected with Keras archive/runtime mismatches. If followed by:

- `Model loaded successfully using Keras compatibility loader`
- `✅ Model loaded successfully`

then the sidecar is healthy and predictions should work.

### Sidecar returns 503 `Model not loaded`

- Verify model file exists: `files/models/pneumonia_detection_model.keras`
- Re-check sidecar startup logs for final model load status.

### Django cannot reach sidecar

- Verify `CNN_API_URL` in backend `.env`.
- Check `curl $CNN_API_URL/health` from backend host environment.

## 13. Known Limitations

- Sidecar has no authentication/authorization; suitable for trusted internal/dev networks only.
- CNN path is image-only; PDFs remain Gemini-only by design.
- Main MedHelp stack does not currently include a top-level docker-compose for backend + frontend + sidecar together.
- `files/docker-compose.yml` and `files/app.py` model filename defaults are not fully aligned (`best_pneumonia_model.keras` vs `pneumonia_detection_model.keras`), so verify model path/name during Docker usage.
