"""Explainable fellowship fit scorer linking applicant Story Bank blocks to official rubrics."""

from __future__ import annotations

import datetime as dt
import math
import re
from typing import Iterable

from autofellowship.catalog.eligibility import audit_eligibility, estimate_next_deadline
from autofellowship.models import ApplicantProfile, Fellowship, FellowshipMatch

STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "in", "into",
    "is", "it", "of", "on", "or", "that", "the", "their", "this", "to", "with",
    "your", "how", "will", "you", "research", "fellowship", "scholarship", "students",
}


def _tokens(text: str) -> set[str]:
    return {t for t in re.findall(r"[a-z0-9][a-z0-9+-]{2,}", text.lower()) if t not in STOPWORDS}


def score_fellowship(
    fellowship: Fellowship,
    profile: ApplicantProfile,
    *,
    today: dt.date | None = None,
) -> FellowshipMatch:
    """Audit eligibility and compute an explainable 0-100 fit score for a fellowship."""
    eligibility = audit_eligibility(fellowship, profile)
    next_deadline, days_left = estimate_next_deadline(fellowship, today=today)

    # Build fellowship semantic corpus
    prompt_blob = " ".join(
        f"{p.name} {p.prompt} {' '.join(p.rubric_criteria)}" for p in fellowship.essay_prompts
    )
    fellowship_blob = " ".join(
        [fellowship.name, fellowship.summary, " ".join(fellowship.tags), prompt_blob]
    )
    f_tokens = _tokens(fellowship_blob)

    # 1. Eligibility base (0-35 pts)
    if eligibility.status == "eligible":
        elig_score = 35.0
    elif eligibility.status == "check_required":
        elig_score = 24.0
    else:
        elig_score = 0.0

    # 2. Topic, impact & story-bank alignment (0-35 pts)
    profile_blob = " ".join(
        [
            " ".join(profile.research_topics),
            " ".join(profile.skills),
            " ".join(profile.broader_impacts),
            profile.raw_cv_text[:1500],
        ]
    )
    overlap = _tokens(profile_blob) & f_tokens
    keyword_score = min(18.0, len(overlap) * 2.5)

    matched_stories: list[str] = []
    story_hits = 0
    for block in profile.story_bank:
        block_blob = f"{block.theme} {block.title} {block.summary} {' '.join(block.tags)}"
        if _tokens(block_blob) & f_tokens:
            matched_stories.append(f"{block.title} [{block.theme}]")
            story_hits += 1
    story_score = min(17.0, story_hits * 6.0)

    # 3. Host-country & degree-goal preference (0-15 pts)
    pref_score = 0.0
    if profile.preferred_host_countries:
        preferred = {c.lower() for c in profile.preferred_host_countries}
        hosts = {h.lower() for h in fellowship.host_countries}
        if "any" in hosts or "international" in hosts or (preferred & hosts):
            pref_score += 10.0
    else:
        pref_score += 6.0

    if profile.target_degree and profile.target_degree in fellowship.summary.lower():
        pref_score += 5.0
    elif fellowship.category in ("travel_grant", "summer_research"):
        pref_score += 3.0
    pref_score = min(15.0, pref_score)

    # 4. Funding impact & actionability (0-15 pts)
    value_score = min(10.0, math.log10(max(fellowship.award_value_usd_est, 1000)) * 1.8)
    urgency_bonus = 0.0
    if days_left is None:
        urgency_bonus = 3.0  # Rolling
    elif 21 <= days_left <= 120:
        urgency_bonus = 5.0  # Sweet spot to prepare strong essays + letters
    elif days_left < 21:
        urgency_bonus = 2.0  # Tight deadline
    else:
        urgency_bonus = 3.0

    raw_total = elig_score + keyword_score + story_score + pref_score + value_score + urgency_bonus
    total = 0.0 if eligibility.status == "ineligible" else round(min(100.0, raw_total), 1)

    reasons: list[str] = list(eligibility.reasons)
    if matched_stories:
        reasons.append(f"Story Bank matches: {', '.join(matched_stories[:2])}")
    if days_left is not None and days_left <= 45:
        reasons.append(f"Upcoming deadline in {days_left} days ({next_deadline})")
    elif next_deadline == "Rolling":
        reasons.append("Rolling / multi-cycle deadline")
    if fellowship.requires_nomination:
        reasons.append("Note: requires internal campus nomination")

    return FellowshipMatch(
        fellowship=fellowship,
        eligibility=eligibility,
        fit_score=total,
        next_deadline=next_deadline,
        days_until_deadline=days_left,
        matched_stories=matched_stories,
        reasons=reasons,
    )


def match_fellowships(
    fellowships: Iterable[Fellowship],
    profile: ApplicantProfile,
    *,
    include_ineligible: bool = False,
    today: dt.date | None = None,
) -> list[FellowshipMatch]:
    """Audit and rank fellowships for an applicant."""
    matches = [score_fellowship(f, profile, today=today) for f in fellowships]
    if not include_ineligible:
        matches = [m for m in matches if m.eligibility.status != "ineligible"]
    matches.sort(
        key=lambda m: (
            m.eligibility.status == "eligible",
            m.fit_score,
            m.fellowship.award_value_usd_est,
        ),
        reverse=True,
    )
    return matches
