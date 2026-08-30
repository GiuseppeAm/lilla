"""Phase 4 — Notifications: Gmail digest for opportunities crossing the fit threshold.

Fires at the end of a scan+score run (see scan.ts's runAll()), not on its own schedule —
Phase 7's always-on runtime doesn't exist yet, so there's no daily cron to hang this off
of. Never re-notifies the same opportunity twice (Opportunity.notified_at), and sends
nothing — not even an empty email — when no opportunity crosses the threshold.
"""

import base64
from dataclasses import dataclass, field
from datetime import datetime, timezone
from email.mime.text import MIMEText
from html import escape

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.models import Opportunity, Score
from app.services.usage import record_usage

SCOPES = ["https://www.googleapis.com/auth/gmail.send"]


@dataclass
class NotifyResult:
    sent: bool = False
    count: int = 0
    errors: list[str] = field(default_factory=list)


def _headline(count: int) -> str:
    return "1 nuova opportunità sopra soglia" if count == 1 else f"{count} nuove opportunità sopra soglia"


def _build_email(rows: list[tuple[Opportunity, Score]]) -> str:
    items = []
    for opp, score in rows:
        # All of title/company/location/url/rationale originate from external, unsanitized job
        # listings — escape everything before it goes into an email LillA actually sends.
        title = escape(opp.title)
        meta = " · ".join(escape(p) for p in [opp.company, opp.location] if p)
        rationale = escape(score.rationale or "")
        title_html = f'<a href="{escape(opp.url)}" style="color:inherit;text-decoration:none">{title}</a>' if opp.url else title
        items.append(f"""
        <tr><td style="padding:16px 0;border-top:1px solid #e3dae9">
          <div style="font-size:13px;color:#6f5c88;font-weight:700">{score.predicted_fit}/5</div>
          <div style="font-size:16px;font-weight:600;color:#241f2b;margin:2px 0 4px">{title_html}</div>
          <div style="font-size:13px;color:#665d73;margin-bottom:8px">{meta}</div>
          <div style="font-size:14px;color:#241f2b;line-height:1.5">{rationale}</div>
        </td></tr>""")
    return f"""<html><body style="font-family:-apple-system,'Segoe UI',sans-serif;max-width:640px;margin:0 auto;padding:28px;background:#f7f4f9">
      <div style="font-size:12px;font-weight:700;letter-spacing:0.08em;text-transform:uppercase;color:#6f5c88">LillA</div>
      <h1 style="font-size:21px;color:#241f2b;margin:8px 0 4px">{_headline(len(rows))}</h1>
      <table style="width:100%;border-collapse:collapse">{"".join(items)}</table>
    </body></html>"""


def _send_gmail(subject: str, html_body: str) -> None:
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build

    creds = Credentials(
        token=None,
        refresh_token=settings.gmail_refresh_token,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=settings.gmail_client_id,
        client_secret=settings.gmail_client_secret,
        scopes=SCOPES,
    )
    creds.refresh(Request())

    message = MIMEText(html_body, "html")
    message["To"] = settings.notify_email_to
    message["Subject"] = subject
    raw = base64.urlsafe_b64encode(message.as_bytes()).decode()

    service = build("gmail", "v1", credentials=creds)
    service.users().messages().send(userId="me", body={"raw": raw}).execute()


def send_digest(db: Session) -> NotifyResult:
    result = NotifyResult()

    if not (
        settings.gmail_client_id
        and settings.gmail_client_secret
        and settings.gmail_refresh_token
        and settings.notify_email_to
    ):
        result.errors.append("Gmail is not configured (missing credentials in .env).")
        return result

    rows = db.execute(
        select(Opportunity, Score)
        .join(Score, Score.opportunity_id == Opportunity.id)
        .where(
            Score.predicted_fit >= settings.fit_notify_threshold,
            Opportunity.notified_at.is_(None),
        )
        .order_by(Score.predicted_fit.desc())
    ).all()

    if not rows:
        return result

    subject = f"LillA — {_headline(len(rows))}"
    try:
        _send_gmail(subject, _build_email(rows))
    except Exception as e:
        result.errors.append(str(e))
        return result

    now = datetime.now(timezone.utc)
    for opp, _score in rows:
        opp.notified_at = now
    db.commit()

    record_usage(db, service="gmail", operation="digest_email", ref=f"opportunities:{len(rows)}")

    result.sent = True
    result.count = len(rows)
    return result
