"""HARNEO Queue Worker — processes async jobs from Redis.

Jobs are JSON-encoded and pushed to the 'harneo:jobs' list.
Format: {"job": "score_lead", "payload": {...}}
"""

from __future__ import annotations

import asyncio
import json
import logging
import sys

import redis.asyncio as aioredis

from config import settings

sys.path.insert(0, "/app")

log = logging.getLogger("harneo.worker")
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

QUEUE_KEY = "harneo:jobs"
DEAD_LETTER_KEY = "harneo:jobs:dead"


async def handle_job(payload: dict) -> None:
    job = payload.get("job")
    data = payload.get("payload", {})

    if job == "score_lead":
        from clawteam.b2b.models import BuyerProfile, PaymentCapability, UrgencyLevel
        from clawteam.b2b.scoring import LeadScorer
        buyer = BuyerProfile(
            company=data.get("company", ""),
            product_description=data.get("product_description", ""),
            urgency=UrgencyLevel(data.get("urgency", "medium")),
            payment_capability=PaymentCapability(data.get("payment_capability", "unknown")),
        )
        score = LeadScorer().score(buyer)
        log.info("scored %s → %.1f (qualified=%s)", buyer.company, score.total, score.qualified)

    elif job == "send_proposal_email":
        # Stub — wire up SendGrid / SMTP here
        log.info("would send proposal email to %s", data.get("email"))

    elif job == "trigger_voice_call":
        # Stub — wire up Retell AI here
        log.info("would trigger voice call to %s via Retell", data.get("phone"))

    else:
        log.warning("unknown job type: %s", job)


async def run() -> None:
    log.info("HARNEO worker starting, connected to %s", settings.redis_url)
    r = aioredis.from_url(settings.redis_url, decode_responses=True)
    try:
        while True:
            try:
                item = await r.blpop(QUEUE_KEY, timeout=5)
                if not item:
                    continue
                _, raw = item
                payload = json.loads(raw)
                log.info("processing job: %s", payload.get("job"))
                await handle_job(payload)
            except Exception as exc:
                log.error("job failed: %s", exc, exc_info=True)
                if "raw" in dir():
                    await r.rpush(DEAD_LETTER_KEY, raw)
    finally:
        await r.aclose()


if __name__ == "__main__":
    asyncio.run(run())
