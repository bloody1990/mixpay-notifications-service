"""Azure Service Bus subscription: mixpay.transfers / notifications-webhooks."""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../../../mixpay-messaging/python"))

from mixpay_messaging.bus import MixPayEvent, TOPIC_TRANSFERS, start_subscription_worker


def handle_transfer_event(envelope: dict) -> None:
    event_type = envelope.get("eventType", "")
    if event_type not in ("transfer.completed", "transfer.failed", "transfer.routed"):
        return
    client_id = envelope.get("clientId")
    if not client_id:
        return
    # Would enqueue WebhookDelivery rows — same as POST /internal/v1/webhooks/dispatch
    _ = MixPayEvent(event_type, client_id, envelope.get("payload") or {})


def run_worker() -> None:
    start_subscription_worker(TOPIC_TRANSFERS, "notifications-webhooks", handle_transfer_event)
