"""RFC 5545 .ics calendar exporter for fellowship deadlines and recommender milestones."""

from __future__ import annotations

import datetime as dt
from pathlib import Path
from typing import Iterable

from autofellowship.models import ApplicationRecord


def _ics_escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace("\n", "\\n").replace(",", "\\,").replace(";", "\\;")


def _all_day_event(uid: str, day: dt.date, summary: str, description: str, url: str = "") -> str:
    start = day.strftime("%Y%m%d")
    end = (day + dt.timedelta(days=1)).strftime("%Y%m%d")
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    lines = [
        "BEGIN:VEVENT",
        f"UID:{uid}",
        f"DTSTAMP:{stamp}",
        f"DTSTART;VALUE=DATE:{start}",
        f"DTEND;VALUE=DATE:{end}",
        f"SUMMARY:{_ics_escape(summary)}",
        f"DESCRIPTION:{_ics_escape(description)}",
    ]
    if url:
        lines.append(f"URL:{url}")
    lines.append("END:VEVENT")
    return "\r\n".join(lines)


def export_deadlines_ics(
    records: Iterable[ApplicationRecord],
    output_path: Path,
    *,
    recommender_lead_days: int = 28,
) -> tuple[Path, int]:
    """Export deadline, T-28d recommender request, and T-7d final review events to .ics."""
    events: list[str] = []
    for rec in records:
        if rec.status in ("submitted", "awarded", "rejected", "skipped"):
            continue
        if not rec.next_deadline or rec.next_deadline == "Rolling":
            continue
        try:
            deadline_day = dt.date.fromisoformat(rec.next_deadline)
        except ValueError:
            continue

        # 1. Recommender request milestone
        if rec.letters_required > 0:
            rec_day = deadline_day - dt.timedelta(days=recommender_lead_days)
            events.append(
                _all_day_event(
                    uid=f"{rec.fellowship_id}-recs-{deadline_day.year}@autofellowship",
                    day=rec_day,
                    summary=f"[Recommenders] Request {rec.letters_required} letter(s): {rec.fellowship_name}",
                    description=(
                        f"Send polite recommender requests + brag-sheet packet for {rec.fellowship_name}.\n"
                        f"Official deadline: {rec.next_deadline}\nPortal: {rec.url}"
                    ),
                    url=rec.url,
                )
            )

        # 2. T-7d final essay verification & portal check
        polish_day = deadline_day - dt.timedelta(days=7)
        events.append(
            _all_day_event(
                uid=f"{rec.fellowship_id}-polish-{deadline_day.year}@autofellowship",
                day=polish_day,
                summary=f"[Final Review] Polish & verify essays: {rec.fellowship_name}",
                description=(
                    f"Run `autofellowship verify`, confirm recommender uploads, and test portal login.\n"
                    f"Official deadline: {rec.next_deadline}"
                ),
                url=rec.url,
            )
        )

        # 3. Official deadline
        events.append(
            _all_day_event(
                uid=f"{rec.fellowship_id}-deadline-{deadline_day.year}@autofellowship",
                day=deadline_day,
                summary=f"[DEADLINE] {rec.fellowship_name}",
                description=(
                    f"Sponsor: {rec.sponsor}\nFunding: {rec.funding_summary}\n"
                    f"Letters required: {rec.letters_required}\nPortal: {rec.url}"
                ),
                url=rec.url,
            )
        )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    header = "\r\n".join(
        [
            "BEGIN:VCALENDAR",
            "VERSION:2.0",
            "PRODID:-//AutoFellowship//Academic Deadline Calendar//EN",
            "CALSCALE:GREGORIAN",
            "X-WR-CALNAME:AutoFellowship Deadlines",
        ]
    )
    body = "\r\n".join([header, *events, "END:VCALENDAR", ""])
    output_path.write_text(body, encoding="utf-8")
    return output_path, len(events)
