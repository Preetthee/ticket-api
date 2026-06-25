"""FastAPI ticket classification service."""

from __future__ import annotations

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from classifier import classify


app = FastAPI(
    title="Ticket Classification API",
    version="1.0.0",
    description="Rule-based ticket triage. POST /sort-ticket to classify a ticket.",
)


class TicketIn(BaseModel):
    ticket_id: str = Field(..., min_length=1, description="Unique ticket identifier.")
    channel: str = Field(..., min_length=1, description="Source channel, e.g. email, chat, phone.")
    locale: str = Field(..., min_length=2, description="Locale tag, e.g. en-IN, hi-IN.")
    message: str = Field(..., min_length=1, description="Raw ticket message text.")


class TicketOut(BaseModel):
    case_type: str
    severity: str
    department: str
    agent_summary: str
    human_review_required: bool
    confidence: float


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/sort-ticket", response_model=TicketOut)
def sort_ticket(ticket: TicketIn) -> TicketOut:
    try:
        result = classify(
            ticket_id=ticket.ticket_id,
            channel=ticket.channel,
            locale=ticket.locale,
            message=ticket.message,
        )
    except Exception as exc:  # safety net so callers always get a structured error
        raise HTTPException(status_code=500, detail=f"classification failed: {exc}") from exc

    return TicketOut(
        case_type=result.case_type,
        severity=result.severity,
        department=result.department,
        agent_summary=result.agent_summary,
        human_review_required=result.human_review_required,
        confidence=result.confidence,
    )


if __name__ == "__main__":  # pragma: no cover
    import uvicorn

    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=True)