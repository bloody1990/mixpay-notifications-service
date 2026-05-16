from fastapi import FastAPI
from app.routes import webhooks

app = FastAPI(title="MixPay Notifications", version="0.4.0")
app.include_router(webhooks.router, prefix="/internal/v1")


@app.get("/health")
def health():
    return {"service": "mixpay-notifications-service"}
