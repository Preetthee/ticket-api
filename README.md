# Ticket Classification API

FastAPI service that classifies support tickets with a rule-based engine.

## Endpoints

### `GET /health`
Returns `{"status": "ok"}`.

### `POST /sort-ticket`
Request:
```json
{
  "ticket_id": "TCK-1024",
  "channel": "email",
  "locale": "en-IN",
  "message": "My payment failed but the amount was deducted from my account."
}
```

Response:
```json
{
  "case_type": "payment_failed",
  "severity": "high",
  "department": "payments_and_billing",
  "agent_summary": "Ticket TCK-1024 from email reports a failed/deducted payment. Message: \"...\"",
  "human_review_required": false,
  "confidence": 0.85
}
```

## Classification rules

| Case type        | Trigger keywords                                       | Severity | Department              | Human review |
|------------------|--------------------------------------------------------|----------|-------------------------|--------------|
| `wrong_transfer` | wrong number, wrong transfer, transferred to, wrong dept | medium   | customer_service        | no           |
| `payment_failed` | payment failed, failed but, deducted, amount deducted  | high     | payments_and_billing    | if conf<0.8  |
| `refund_request` | refund, money back, reimburse, return my money         | high     | billing_and_refunds     | if conf<0.8  |
| `phishing`       | otp, pin, password, cvv, share otp/pin/password        | critical | fraud_and_security      | **always**   |
| `other`          | fallback                                                | low      | general_support         | yes          |

## Run locally

```bash
pip install -r requirements.txt
uvicorn app:app --reload
```

Then open http://127.0.0.1:8000/docs for the interactive Swagger UI.

## Run with Docker

```bash
docker build -t ticket-api .
docker run -p 10000:10000 --name ticket-api ticket-api
curl http://127.0.0.1:10000/health
```

## Deploy on Render (Docker)

Two paths — both work:

### Option A — Blueprint (recommended, one-click)

`render.yaml` in the repo declares everything Render needs. Push to GitHub/GitLab, then in Render: **New → Blueprint → select this repo**. Render will create the web service automatically.

What the Blueprint configures:
- **Runtime:** Docker
- **Plan:** Starter (free tier)
- **Region:** Oregon
- **Dockerfile:** `./Dockerfile`
- **Health check:** HTTP `GET /health`
- **Port:** `10000` (set via `PORT` env var, also the `EXPOSE` in the Dockerfile)
- **Auto-deploy:** enabled on push to `main`

### Option B — Manual Docker service

In Render: **New → Web Service → Deploy from Docker → Public Git Repo / Docker Image**:
- **Dockerfile Path:** `./Dockerfile`
- **Health Check Path:** `/health`
- **Port:** `10000`

### Environment variables

| Key | Value | Notes |
|-----|-------|-------|
| `PORT` | `10000` | Render injects this automatically. The Dockerfile defaults to 10000 if absent. |
| `PYTHONDONTWRITEBYTECODE` | `1` | Standard Python runtime hygiene |
| `PYTHONUNBUFFERED` | `1` | Real-time logs in Render's dashboard |
| `WEB_CONCURRENCY` | `2` | Optional; tune for your plan's CPU |

### Verifying after deploy

```bash
curl https://<your-service>.onrender.com/health
curl -X POST https://<your-service>.onrender.com/sort-ticket \
  -H "Content-Type: application/json" \
  -d '{"ticket_id":"TCK-1","channel":"email","locale":"en-IN","message":"My payment failed but the amount was deducted."}'
```

Render exposes the live URL once the container's `HEALTHCHECK` and the platform's `/health` probe both succeed (typically within ~30 s of build complete).