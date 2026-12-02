"""Fellowship essay auditor: word limit, rubric coverage, placeholders, and anti-cliché checks."""

from __future__ import annotations

import re

from autofellowship.models import EssayPrompt, EssayVerificationReport

BANNED_ESSAY_CLICHES = [
    "ever since i was a child",
    "from a young age",
    "in today's rapidly evolving world",
    "tapestry of",
    "delve into",
    "delving into",
    "testament to",
    "unwavering commitment",
    "sparked my passion",
    "ignited my passion",
    "beacon of",
    "cutting-edge",
    "groundbreaking",
    "synergy",
    "multifaceted",
    "dream come true",
]


def _normalize(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()


def verify_essay(
    essay_text: str,
    prompt: EssayPrompt,
    *,
    min_ratio: float = 0.25,
) -> EssayVerificationReport:
    """Audit an essay against official word limits, rubric criteria, clichés, and TODOs."""
    # Strip markdown metadata header if verifying a saved review sheet
    body = essay_text
    if "## Draft Essay" in essay_text:
        body = essay_text.split("## Draft Essay", 1)[1].strip()

    words = re.findall(r"\b[\w'-]+\b", body)
    word_count = len(words)
    lower_body = body.lower()
    norm_body = _normalize(body)

    rubric_hits: list[str] = []
    rubric_missing: list[str] = []
    for criterion in prompt.rubric_criteria:
        norm_crit = _normalize(criterion)
        crit_words = [w for w in norm_crit.split() if len(w) > 3]
        if norm_crit in norm_body or (crit_words and all(w in norm_body for w in crit_words)):
            rubric_hits.append(criterion)
        else:
            rubric_missing.append(criterion)

    cliches_found = [c for c in BANNED_ESSAY_CLICHES if c in lower_body]
    todos_remaining = len(re.findall(r"\[TODO[^\]]*\]", body, flags=re.IGNORECASE))

    warnings: list[str] = []
    suggestions: list[str] = []

    if word_count > prompt.word_limit:
        warnings.append(f"Over word limit: {word_count} words (limit: {prompt.word_limit}).")
        suggestions.append(f"Cut at least {word_count - prompt.word_limit} words before submission.")
    elif word_count < int(prompt.word_limit * min_ratio):
        warnings.append(f"Draft is short: {word_count} words vs. {prompt.word_limit}-word budget.")
        suggestions.append("Expand with specific methods, outcomes, and evidence from your Story Bank.")

    if rubric_missing:
        warnings.append(f"Rubric criteria not clearly addressed: {', '.join(rubric_missing)}.")
        suggestions.append("Add explicit subheadings or concrete examples addressing each missing rubric criterion.")

    if todos_remaining > 0:
        warnings.append(f"{todos_remaining} unresolved [TODO] placeholder(s) remain in the draft.")
        suggestions.append("Replace all [TODO] brackets with verified personal specifics before submitting.")

    if cliches_found:
        suggestions.append("Replace generic AI essay phrasing with concrete projects, metrics, and personal voice.")

    passed = (
        word_count <= prompt.word_limit
        and word_count >= max(60, int(prompt.word_limit * min_ratio))
        and not cliches_found
        and todos_remaining == 0
        and len(rubric_missing) <= max(0, len(prompt.rubric_criteria) // 3)
    )

    return EssayVerificationReport(
        passed=passed,
        word_count=word_count,
        word_limit=prompt.word_limit,
        rubric_hits=rubric_hits,
        rubric_missing=rubric_missing,
        cliches_found=cliches_found,
        todos_remaining=todos_remaining,
        warnings=warnings,
        suggestions=suggestions,
    )
