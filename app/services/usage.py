"""Cost tracking for outbound API calls (cross-cutting: cost-monitoring dashboard).

Every LLM call in the app should route its response.usage through record_usage()
so spend is visible in the Costi dashboard and never silently accumulates.
"""

from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from app.models import UsageEvent

# USD per 1M tokens: (input, output). Cache reads/writes are priced off the input rate.
MODEL_PRICING: dict[str, tuple[float, float]] = {
    "claude-opus-4-8": (5.00, 25.00),
    "claude-sonnet-5": (3.00, 15.00),
    "claude-haiku-4-5": (1.00, 5.00),
}
CACHE_WRITE_MULTIPLIER = 1.25  # 5-minute TTL premium over the input rate
CACHE_READ_MULTIPLIER = 0.1


def compute_cost(
    model: str | None,
    *,
    input_tokens: int = 0,
    output_tokens: int = 0,
    cache_creation_tokens: int = 0,
    cache_read_tokens: int = 0,
) -> float:
    if not model or model not in MODEL_PRICING:
        return 0.0
    input_price, output_price = MODEL_PRICING[model]
    cost = (input_tokens / 1_000_000) * input_price
    cost += (output_tokens / 1_000_000) * output_price
    cost += (cache_creation_tokens / 1_000_000) * input_price * CACHE_WRITE_MULTIPLIER
    cost += (cache_read_tokens / 1_000_000) * input_price * CACHE_READ_MULTIPLIER
    return cost


def record_usage(
    db: Session,
    *,
    service: str,
    operation: str,
    model: str | None = None,
    usage: Any = None,
    request_id: str | None = None,
    ref: str | None = None,
) -> UsageEvent:
    """Record one API call. `usage` is an Anthropic response.usage object (duck-typed)."""
    input_tokens = getattr(usage, "input_tokens", 0) or 0
    output_tokens = getattr(usage, "output_tokens", 0) or 0
    cache_creation = getattr(usage, "cache_creation_input_tokens", 0) or 0
    cache_read = getattr(usage, "cache_read_input_tokens", 0) or 0

    event = UsageEvent(
        service=service,
        operation=operation,
        model=model,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        cache_creation_tokens=cache_creation,
        cache_read_tokens=cache_read,
        cost_usd=compute_cost(
            model,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            cache_creation_tokens=cache_creation,
            cache_read_tokens=cache_read,
        ),
        request_id=request_id,
        ref=ref,
    )
    db.add(event)
    db.commit()
    return event
