"""Persistent JSON + CSV + Excel tracker for fellowship applications and recommenders."""

from __future__ import annotations

import csv
import datetime as dt
import json
from pathlib import Path

from autofellowship.models import ApplicationRecord, FellowshipMatch
from autofellowship.tracker.ics import export_deadlines_ics
from autofellowship.tracker.xlsx import write_xlsx

VALID_STATUSES = (
    "discovered",
    "shortlisted",
    "drafting",
    "recommenders_requested",
    "submitted",
    "interview",
    "awarded",
    "rejected",
    "skipped",
)

EXPORT_HEADERS = [
    "Fellowship ID",
    "Fellowship",
    "Sponsor",
    "Category",
    "Eligibility",
    "Fit Score",
    "Funding Summary",
    "Next Deadline",
    "Recommender Target Date",
    "Letters Required",
    "Letters Received",
    "Nomination Required",
    "Status",
    "Portal URL",
    "Draft Directory",
    "Notes",
]


class FellowshipTracker:
    """Manages fellowship applications in JSON with synced CSV and Excel workbooks."""

    def __init__(self, json_path: Path) -> None:
        self.json_path = json_path
        self.records: dict[str, ApplicationRecord] = {}
        self.load()

    def load(self) -> None:
        if not self.json_path.is_file():
            self.records = {}
            return
        data = json.loads(self.json_path.read_text(encoding="utf-8"))
        items = data.get("records") if isinstance(data, dict) else data
        self.records = {}
        for item in items or []:
            rec = ApplicationRecord.from_dict(item)
            if rec.fellowship_id:
                self.records[rec.fellowship_id] = rec

    def save(self, *, export_csv: bool = True, export_xlsx: bool = True) -> None:
        self.json_path.parent.mkdir(parents=True, exist_ok=True)
        ordered = self.list_records()
        payload = {
            "updated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
            "count": len(ordered),
            "records": [r.to_dict() for r in ordered],
        }
        self.json_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        if export_csv:
            self.export_csv(self.json_path.with_suffix(".csv"))
        if export_xlsx:
            self.export_xlsx(self.json_path.with_suffix(".xlsx"))

    def list_records(self, *, status: str = "") -> list[ApplicationRecord]:
        items = list(self.records.values())
        if status:
            items = [r for r in items if r.status == status]
        items.sort(key=lambda r: (r.fit_score, r.fellowship_name), reverse=True)
        return items

    def upsert_matches(
        self,
        matches: list[FellowshipMatch],
        *,
        recommender_lead_days: int = 28,
    ) -> int:
        added = 0
        for match in matches:
            f = match.fellowship
            rec_due = ""
            if match.next_deadline and match.next_deadline != "Rolling" and f.letters_required > 0:
                try:
                    rec_due = (
                        dt.date.fromisoformat(match.next_deadline)
                        - dt.timedelta(days=recommender_lead_days)
                    ).isoformat()
                except ValueError:
                    rec_due = ""

            existing = self.records.get(f.fellowship_id)
            if existing is None:
                self.records[f.fellowship_id] = ApplicationRecord(
                    fellowship_id=f.fellowship_id,
                    fellowship_name=f.name,
                    sponsor=f.sponsor,
                    category=f.category,
                    eligibility_status=match.eligibility.status,
                    fit_score=match.fit_score,
                    funding_summary=f.funding_summary,
                    next_deadline=match.next_deadline,
                    recommender_due=rec_due,
                    letters_required=f.letters_required,
                    letters_received=0,
                    requires_nomination=f.requires_nomination,
                    status="discovered",
                    url=f.url,
                )
                added += 1
            else:
                existing.eligibility_status = match.eligibility.status
                existing.fit_score = match.fit_score
                existing.next_deadline = match.next_deadline
                if rec_due:
                    existing.recommender_due = rec_due
        return added

    def update_record(
        self,
        fellowship_id: str,
        *,
        status: str = "",
        letters_received: int | None = None,
        draft_dir: str = "",
        notes: str = "",
    ) -> ApplicationRecord:
        if fellowship_id not in self.records:
            raise KeyError(f"Fellowship ID not found in tracker: {fellowship_id}")
        rec = self.records[fellowship_id]
        if status:
            if status not in VALID_STATUSES:
                raise ValueError(f"Invalid status '{status}'. Allowed: {', '.join(VALID_STATUSES)}")
            rec.status = status
        if letters_received is not None:
            rec.letters_received = max(0, letters_received)
        if draft_dir:
            rec.draft_dir = draft_dir
        if notes:
            rec.notes = f"{rec.notes}\n{notes}".strip() if rec.notes else notes
        return rec

    def upcoming(self, *, within_days: int = 90, today: dt.date | None = None) -> list[ApplicationRecord]:
        ref = today or dt.date.today()
        due: list[tuple[dt.date, ApplicationRecord]] = []
        for rec in self.records.values():
            if rec.status in ("submitted", "awarded", "rejected", "skipped"):
                continue
            if not rec.next_deadline or rec.next_deadline == "Rolling":
                continue
            try:
                day = dt.date.fromisoformat(rec.next_deadline)
            except ValueError:
                continue
            delta = (day - ref).days
            if 0 <= delta <= within_days:
                due.append((day, rec))
        due.sort(key=lambda item: item[0])
        return [item[1] for item in due]

    def export_ics(self, ics_path: Path, *, recommender_lead_days: int = 28) -> tuple[Path, int]:
        return export_deadlines_ics(
            self.list_records(),
            ics_path,
            recommender_lead_days=recommender_lead_days,
        )

    def _to_rows(self) -> list[list[object]]:
        return [
            [
                r.fellowship_id,
                r.fellowship_name,
                r.sponsor,
                r.category,
                r.eligibility_status,
                r.fit_score,
                r.funding_summary,
                r.next_deadline,
                r.recommender_due,
                r.letters_required,
                r.letters_received,
                "Yes" if r.requires_nomination else "No",
                r.status,
                r.url,
                r.draft_dir,
                r.notes,
            ]
            for r in self.list_records()
        ]

    def export_csv(self, csv_path: Path) -> Path:
        csv_path.parent.mkdir(parents=True, exist_ok=True)
        with csv_path.open("w", newline="", encoding="utf-8") as fh:
            writer = csv.writer(fh)
            writer.writerow(EXPORT_HEADERS)
            writer.writerows(self._to_rows())
        return csv_path

    def export_xlsx(self, xlsx_path: Path) -> Path:
        return write_xlsx(xlsx_path, EXPORT_HEADERS, self._to_rows(), sheet_name="Fellowship Tracker")
