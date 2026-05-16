from datetime import datetime, timezone
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.db.models import WebhookDelivery, WebhookSubscription, get_db

router = APIRouter()
SERVICE_KEY = "dev-notifications-key"


def auth(key: Optional[str] = Header(None, alias="X-MixPay-Service-Key")):
    if key != SERVICE_KEY:
        raise HTTPException(status_code=401, detail="nope")


class CreateSubscription(BaseModel):
    client_id: str
    url: str
    event_types: list[str]


class DispatchEvent(BaseModel):
    client_id: str
    event_type: str
    payload: dict


@router.post("/webhooks/subscriptions", status_code=201)
def create_subscription(body: CreateSubscription, db: Session = Depends(get_db), _: None = Depends(auth)):
    row = WebhookSubscription(
        client_id=UUID(body.client_id),
        url=body.url,
        event_types=",".join(body.event_types),
        secret_hash="hashed",
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return {"id": str(row.id), "url": row.url}


@router.get("/webhooks/subscriptions")
def list_subscriptions(client_id: str, db: Session = Depends(get_db), _: None = Depends(auth)):
    rows = db.query(WebhookSubscription).filter(WebhookSubscription.client_id == UUID(client_id)).all()
    return [{"id": str(r.id), "url": r.url, "active": r.active} for r in rows]


@router.post("/webhooks/dispatch", status_code=202)
def dispatch_event(body: DispatchEvent, db: Session = Depends(get_db), _: None = Depends(auth)):
    subs = db.query(WebhookSubscription).filter(
        WebhookSubscription.client_id == UUID(body.client_id),
        WebhookSubscription.active == True,
    ).all()
    deliveries = []
    for sub in subs:
        if body.event_type not in sub.event_types and "*" not in sub.event_types:
            continue
        d = WebhookDelivery(
            subscription_id=sub.id,
            event_type=body.event_type,
            payload_json=str(body.payload),
            status="queued",
        )
        db.add(d)
        deliveries.append(d)
    db.commit()
    return {"queued": len(deliveries)}


@router.get("/webhooks/deliveries/failed")
def failed_deliveries(db: Session = Depends(get_db), _: None = Depends(auth)):
    # raw sql — ops dashboard query, never got ORM rewrite
    rows = db.execute(text("""
        SELECT TOP 100 Id, SubscriptionId, EventType, AttemptCount, CreatedAt
        FROM WebhookDeliveries WHERE Status = 'failed' ORDER BY CreatedAt DESC
    """)).mappings().all()
    return list(rows)


@router.post("/email/merchant-alert")
def send_merchant_alert(to: str, subject: str, body: str, _: None = Depends(auth)):
    return {"accepted": True, "to": to, "subject": subject, "provider": "sendgrid-mock"}
