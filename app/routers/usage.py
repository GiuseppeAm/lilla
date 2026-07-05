"""Cost-monitoring dashboard: spend summary and budget."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import BudgetConfig, UsageEvent
from app.schemas import BudgetData, BudgetOut, UsageEventOut, UsageGroup, UsageSummary

router = APIRouter()


def _month_start(now: datetime) -> datetime:
    return now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)


def _day_start(now: datetime) -> datetime:
    return now.replace(hour=0, minute=0, second=0, microsecond=0)


@router.get("/usage/summary", response_model=UsageSummary)
def usage_summary(db: Session = Depends(get_db)) -> UsageSummary:
    now = datetime.now(timezone.utc)
    month_start = _month_start(now)
    day_start = _day_start(now)

    month_usd = db.query(func.coalesce(func.sum(UsageEvent.cost_usd), 0.0)).filter(
        UsageEvent.created_at >= month_start
    ).scalar()
    today_usd = db.query(func.coalesce(func.sum(UsageEvent.cost_usd), 0.0)).filter(
        UsageEvent.created_at >= day_start
    ).scalar()
    calls_this_month = db.query(func.count(UsageEvent.id)).filter(
        UsageEvent.created_at >= month_start
    ).scalar()

    by_model_rows = (
        db.query(UsageEvent.model, func.sum(UsageEvent.cost_usd), func.count(UsageEvent.id))
        .filter(UsageEvent.created_at >= month_start)
        .group_by(UsageEvent.model)
        .order_by(func.sum(UsageEvent.cost_usd).desc())
        .all()
    )
    by_service_rows = (
        db.query(UsageEvent.service, func.sum(UsageEvent.cost_usd), func.count(UsageEvent.id))
        .filter(UsageEvent.created_at >= month_start)
        .group_by(UsageEvent.service)
        .order_by(func.sum(UsageEvent.cost_usd).desc())
        .all()
    )

    budget = db.get(BudgetConfig, 1)
    if budget is None:
        budget = BudgetConfig(id=1)
        db.add(budget)
        db.commit()
        db.refresh(budget)

    recent_rows = (
        db.query(UsageEvent).order_by(UsageEvent.created_at.desc()).limit(25).all()
    )

    return UsageSummary(
        today_usd=round(today_usd, 4),
        month_usd=round(month_usd, 4),
        calls_this_month=calls_this_month,
        by_model=[
            UsageGroup(label=m or "—", cost_usd=round(c, 4), calls=n)
            for m, c, n in by_model_rows
        ],
        by_service=[
            UsageGroup(label=s, cost_usd=round(c, 4), calls=n) for s, c, n in by_service_rows
        ],
        budget_usd=budget.monthly_limit_usd,
        warn_threshold_pct=budget.warn_threshold_pct,
        recent=[
            UsageEventOut(
                created_at=e.created_at,
                service=e.service,
                operation=e.operation,
                model=e.model,
                input_tokens=e.input_tokens,
                output_tokens=e.output_tokens,
                cost_usd=round(e.cost_usd, 4),
            )
            for e in recent_rows
        ],
    )


@router.put("/usage/budget", response_model=BudgetOut)
def update_budget(data: BudgetData, db: Session = Depends(get_db)) -> BudgetOut:
    row = db.get(BudgetConfig, 1) or BudgetConfig(id=1)
    row.monthly_limit_usd = data.monthly_limit_usd
    row.warn_threshold_pct = data.warn_threshold_pct
    db.merge(row)
    db.commit()
    return BudgetOut(id=1, monthly_limit_usd=row.monthly_limit_usd, warn_threshold_pct=row.warn_threshold_pct)
