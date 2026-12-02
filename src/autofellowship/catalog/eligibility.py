"""Strict, transparent fellowship eligibility auditor and deadline estimator."""

from __future__ import annotations

import calendar
import datetime as dt

from autofellowship.models import ApplicantProfile, EligibilityAudit, Fellowship

STEM_SUBFIELDS = {"stem", "cs_ai", "engineering", "biomedical"}


def estimate_next_deadline(
    fellowship: Fellowship,
    *,
    today: dt.date | None = None,
) -> tuple[str, int | None]:
    """Return (YYYY-MM-DD or 'Rolling', days_until_deadline)."""
    if fellowship.typical_deadline_month <= 0:
        return "Rolling", None

    ref = today or dt.date.today()
    month = min(max(fellowship.typical_deadline_month, 1), 12)
    year = ref.year
    max_day = calendar.monthrange(year, month)[1]
    day = min(max(fellowship.typical_deadline_day, 1), max_day)
    candidate = dt.date(year, month, day)

    if candidate < ref:
        year += 1
        max_day = calendar.monthrange(year, month)[1]
        day = min(max(fellowship.typical_deadline_day, 1), max_day)
        candidate = dt.date(year, month, day)

    return candidate.isoformat(), (candidate - ref).days


def audit_eligibility(
    fellowship: Fellowship,
    profile: ApplicantProfile,
) -> EligibilityAudit:
    """Audit whether an applicant is eligible, borderline (check_required), or ineligible."""
    reasons: list[str] = []
    blockers: list[str] = []
    checks: list[str] = []

    # 1. Degree level check
    allowed_degrees = {d.lower() for d in fellowship.degree_levels}
    user_deg = profile.degree_level.lower()
    if allowed_degrees and user_deg not in allowed_degrees:
        blockers.append(
            f"Degree level mismatch: requires {', '.join(fellowship.degree_levels)} (profile is '{profile.degree_level}')."
        )
    else:
        reasons.append(f"Degree level eligible ({profile.degree_level})")

    # 2. Citizenship / international status check
    allowed_cits = {c.lower() for c in fellowship.citizenship}
    user_cits = {c.lower() for c in profile.citizenship}
    if profile.is_international_in_us:
        user_cits.add("international")
    if not ({"us", "us_pr"} & user_cits):
        user_cits.add("international")

    if "any" in allowed_cits:
        reasons.append("Open to all nationalities")
    elif allowed_cits & user_cits:
        matched = sorted(allowed_cits & user_cits)
        reasons.append(f"Citizenship match ({', '.join(matched).upper()})")
    else:
        blockers.append(
            f"Citizenship restriction: requires {', '.join(fellowship.citizenship)} "
            f"(profile: {', '.join(profile.citizenship)})."
        )

    # 3. Academic field check
    allowed_fields = {f.lower() for f in fellowship.fields}
    user_field = profile.field.lower()
    if "any" in allowed_fields:
        reasons.append("Open to all academic disciplines")
    elif user_field in allowed_fields or (user_field in STEM_SUBFIELDS and "stem" in allowed_fields):
        reasons.append(f"Academic field match ({profile.field})")
    else:
        blockers.append(
            f"Field mismatch: targets {', '.join(fellowship.fields)} (profile field: '{profile.field}')."
        )

    # 4. Minimum GPA check
    if fellowship.min_gpa is not None:
        if profile.gpa is None:
            checks.append(f"Verify GPA >= {fellowship.min_gpa:.2f} (not set in profile).")
        elif profile.gpa < fellowship.min_gpa:
            blockers.append(f"GPA {profile.gpa:.2f} is below minimum threshold {fellowship.min_gpa:.2f}.")
        else:
            reasons.append(f"Meets GPA requirement (>= {fellowship.min_gpa:.2f})")

    # 5. Institutional nomination / special criteria reminders
    if fellowship.requires_nomination:
        checks.append("Requires internal university nomination (check campus fellowship office deadline early).")

    if fellowship.fellowship_id == "soros-new-americans":
        checks.append("Confirm New American criteria (immigrant or child of immigrants, age <= 30).")
    elif fellowship.fellowship_id == "aauw-international":
        checks.append("Confirm AAUW International women-scholar eligibility criteria.")
    elif fellowship.fellowship_id == "gates-cambridge" and "uk" in user_cits:
        blockers.append("Gates Cambridge is open only to citizens from countries outside the UK.")

    if blockers:
        status = "ineligible"
    elif checks:
        status = "check_required"
    else:
        status = "eligible"

    return EligibilityAudit(
        status=status,
        reasons=reasons,
        blockers=blockers,
        checks_needed=checks,
    )
