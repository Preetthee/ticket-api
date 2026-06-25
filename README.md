# Ticket Classification API

A lightweight FastAPI service that triages incoming support tickets using a
simple rule-based classifier. It accepts a raw ticket message and returns
the predicted case type, severity, owning department, a short agent summary,
a confidence score, and a flag indicating whether a human should review it.

**Live API base URL:** https://ticket-api-ejc0.onrender.com

> **Note:** The `/sort-ticket` endpoint only supports the `POST` HTTP method.
> Any other method (`GET`, `PUT`, `DELETE`, …) will return `405 Method Not Allowed`.

---

## Endpoints

### `GET /health`

Lightweight liveness probe. Returns `200 OK` when the service is up.

**Example**

```bash
curl https://ticket-api-ejc0.onrender.com/health
```

**Response**

```json
{
  "status": "ok"
}
```

This endpoint is also used by Render's health-check system to monitor the
deployed container.

---

### `POST /sort-ticket` *(POST only)*

Classifies a single support ticket.

**Request body**

| Field       | Type   | Required | Description                                       |
|-------------|--------|----------|---------------------------------------------------|
| `ticket_id` | string | ✅       | Unique identifier for the ticket                  |
| `channel`   | string | ✅       | Source channel (`email`, `chat`, `phone`, …)      |
| `locale`    | string | ✅       | Locale tag (`en-IN`, `hi-IN`, …)                  |
| `message`   | string | ✅       | Raw ticket message text                           |

**Example request**

```bash
curl -X POST https://ticket-api-ejc0.onrender.com/sort-ticket \
  -H "Content-Type: application/json" \
  -d '{
    "ticket_id": "TCK-1024",
    "channel": "email",
    "locale": "en-IN",
    "message": "My payment failed but the amount was deducted from my account."
  }'
```

> Reminder: `/sort-ticket` only accepts `POST`. The command above must use
> `-X POST` (or the equivalent in your HTTP client).

**Example response**

```json
{
  "case_type": "payment_failed",
  "severity": "high",
  "department": "payments_and_billing",
  "agent_summary": "Ticket TCK-1024 from email reports a failed/deducted payment. Message: \"My payment failed but the amount was deducted from my account.\"",
  "human_review_required": false,
  "confidence": 0.85
}
```

**Response fields**

| Field                    | Description                                                                  |
|--------------------------|------------------------------------------------------------------------------|
| `case_type`              | Predicted category (`wrong_transfer`, `payment_failed`, `refund_request`, `phishing`, `other`) |
| `severity`               | Triage severity (`low`, `medium`, `high`, `critical`)                         |
| `department`             | Suggested owning team                                                        |
| `agent_summary`          | One-line summary suitable for an agent's queue                                |
| `human_review_required`  | `true` when a human should double-check the result                           |
| `confidence`             | Classifier confidence in the range `0.0` – `1.0`                             |

---

## Classification rules

| Case type        | Trigger keywords                                                | Severity | Department              |
|------------------|-----------------------------------------------------------------|----------|-------------------------|
| `wrong_transfer` | wrong number, wrong transfer, transferred to, wrong department   | medium   | customer_service        |
| `payment_failed` | payment failed, failed but, deducted, amount deducted           | high     | payments_and_billing    |
| `refund_request` | refund, money back, return my money, reimburse                  | high     | billing_and_refunds     |
| `phishing`       | otp, pin, password, cvv, share otp/pin/password                 | critical | fraud_and_security      |
| `other`          | (fallback)                                                       | low      | general_support         |

`phishing` tickets and any ticket that falls into `other` always have
`human_review_required: true`. High/critical predictions with low
confidence are also flagged for review.

---

## Deployment

This service is deployed on **Render** using **Docker**.

- Runtime: `python:3.10-slim` (see `Dockerfile`)
- Entry point: `uvicorn app:app --host 0.0.0.0 --port ${PORT:-10000}`
- Health check: `GET /health`
- Configuration: `render.yaml` (Render Blueprint)
- Auto-deploy: enabled on every push to `main`

To deploy your own copy, push this repository to GitHub and connect it to
Render via **New → Blueprint → select the repo**. Render will read
`render.yaml` and provision the service end-to-end.

---

## Run locally

```bash
pip install -r requirements.txt
uvicorn app:app --reload
```

The interactive Swagger UI is then available at
http://127.0.0.1:8000/docs.

To run the same image that Render uses:

```bash
docker build -t ticket-api .
docker run -p 10000:10000 --name ticket-api ticket-api
curl http://127.0.0.1:10000/health
```