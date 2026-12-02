"""Core data models for AutoFellowship."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field as dc_field
from typing import Any


@dataclass
class EssayPrompt:
    """An official essay or statement prompt for a fellowship."""

    name: str
    prompt: str
    word_limit: int = 1000
    rubric_criteria: list[str] = dc_field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "EssayPrompt":
        return cls(
            name=str(data.get("name", "")),
            prompt=str(data.get("prompt", "")),
            word_limit=int(data.get("word_limit") or 1000),
            rubric_criteria=list(data.get("rubric_criteria") or []),
        )


@dataclass
class Fellowship:
    """A fellowship, scholarship, summer research program, or conference travel grant."""

    fellowship_id: str
    name: str
    sponsor: str
    category: str  # graduate_fellowship | undergraduate_award | travel_grant | international_fellowship | summer_research
    degree_levels: list[str] = dc_field(default_factory=list)  # undergrad | masters | phd | postdoc
    citizenship: list[str] = dc_field(default_factory=list)  # any | US | international | UK | EU | CA | ...
    fields: list[str] = dc_field(default_factory=list)  # any | stem | cs_ai | engineering | biomedical | humanities | social_sciences
    host_countries: list[str] = dc_field(default_factory=list)
    funding_summary: str = ""
    award_value_usd_est: int = 0
    typical_deadline_month: int = 10  # 1-12, 0 if rolling
    typical_deadline_day: int = 15
    deadline_notes: str = ""
    min_gpa: float | None = None
    letters_required: int = 3
    requires_nomination: bool = False
    url: str = ""
    summary: str = ""
    tags: list[str] = dc_field(default_factory=list)
    essay_prompts: list[EssayPrompt] = dc_field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["essay_prompts"] = [p.to_dict() for p in self.essay_prompts]
        return payload

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Fellowship":
        return cls(
            fellowship_id=str(data.get("fellowship_id", "")),
            name=str(data.get("name", "")),
            sponsor=str(data.get("sponsor", "")),
            category=str(data.get("category", "graduate_fellowship")),
            degree_levels=list(data.get("degree_levels") or []),
            citizenship=list(data.get("citizenship") or ["any"]),
            fields=list(data.get("fields") or ["any"]),
            host_countries=list(data.get("host_countries") or []),
            funding_summary=str(data.get("funding_summary", "")),
            award_value_usd_est=int(data.get("award_value_usd_est") or 0),
            typical_deadline_month=int(data.get("typical_deadline_month") or 0),
            typical_deadline_day=int(data.get("typical_deadline_day") or 15),
            deadline_notes=str(data.get("deadline_notes", "")),
            min_gpa=float(data["min_gpa"]) if data.get("min_gpa") is not None else None,
            letters_required=int(data.get("letters_required") or 0),
            requires_nomination=bool(data.get("requires_nomination", False)),
            url=str(data.get("url", "")),
            summary=str(data.get("summary", "")),
            tags=list(data.get("tags") or []),
            essay_prompts=[EssayPrompt.from_dict(p) for p in data.get("essay_prompts") or []],
        )


@dataclass
class Recommender:
    """A faculty mentor or supervisor who can write letters of recommendation."""

    name: str
    email: str = ""
    title: str = ""
    institution: str = ""
    relationship: str = ""
    strengths_to_highlight: list[str] = dc_field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Recommender":
        return cls(
            name=str(data.get("name", "")),
            email=str(data.get("email", "")),
            title=str(data.get("title", "")),
            institution=str(data.get("institution", "")),
            relationship=str(data.get("relationship", "")),
            strengths_to_highlight=list(data.get("strengths_to_highlight") or []),
        )


@dataclass
class StoryBlock:
    """A reusable, factual narrative block in the student's Master Story Bank."""

    theme: str  # research_vision | broader_impacts | leadership | origin_story | technical_milestone | adversity
    title: str
    summary: str
    evidence: list[str] = dc_field(default_factory=list)
    tags: list[str] = dc_field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "StoryBlock":
        return cls(
            theme=str(data.get("theme", "research_vision")),
            title=str(data.get("title", "")),
            summary=str(data.get("summary", "")),
            evidence=list(data.get("evidence") or []),
            tags=list(data.get("tags") or []),
        )


@dataclass
class ApplicantProfile:
    """Structured applicant profile + Master Story Bank + Recommenders."""

    name: str
    email: str = ""
    affiliation: str = ""
    degree_level: str = "undergrad"  # undergrad | masters | phd | postdoc
    target_degree: str = "phd"
    citizenship: list[str] = dc_field(default_factory=lambda: ["US"])
    is_international_in_us: bool = False
    field: str = "cs_ai"
    gpa: float | None = None
    research_topics: list[str] = dc_field(default_factory=list)
    skills: list[str] = dc_field(default_factory=list)
    broader_impacts: list[str] = dc_field(default_factory=list)
    publications: list[str] = dc_field(default_factory=list)
    preferred_host_countries: list[str] = dc_field(default_factory=list)
    story_bank: list[StoryBlock] = dc_field(default_factory=list)
    recommenders: list[Recommender] = dc_field(default_factory=list)
    raw_cv_text: str = ""

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["story_bank"] = [s.to_dict() for s in self.story_bank]
        payload["recommenders"] = [r.to_dict() for r in self.recommenders]
        return payload

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ApplicantProfile":
        return cls(
            name=str(data.get("name", "")),
            email=str(data.get("email", "")),
            affiliation=str(data.get("affiliation", "")),
            degree_level=str(data.get("degree_level", "undergrad")).lower(),
            target_degree=str(data.get("target_degree", "phd")).lower(),
            citizenship=[str(c) for c in (data.get("citizenship") or ["US"])],
            is_international_in_us=bool(data.get("is_international_in_us", False)),
            field=str(data.get("field", "stem")).lower(),
            gpa=float(data["gpa"]) if data.get("gpa") is not None else None,
            research_topics=list(data.get("research_topics") or []),
            skills=list(data.get("skills") or []),
            broader_impacts=list(data.get("broader_impacts") or []),
            publications=list(data.get("publications") or []),
            preferred_host_countries=list(data.get("preferred_host_countries") or []),
            story_bank=[StoryBlock.from_dict(s) for s in data.get("story_bank") or []],
            recommenders=[Recommender.from_dict(r) for r in data.get("recommenders") or []],
            raw_cv_text=str(data.get("raw_cv_text", "")),
        )


@dataclass
class EligibilityAudit:
    """Transparent eligibility verdict for an applicant/fellowship pair."""

    status: str  # eligible | check_required | ineligible
    reasons: list[str] = dc_field(default_factory=list)
    blockers: list[str] = dc_field(default_factory=list)
    checks_needed: list[str] = dc_field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "EligibilityAudit":
        return cls(
            status=str(data.get("status", "check_required")),
            reasons=list(data.get("reasons") or []),
            blockers=list(data.get("blockers") or []),
            checks_needed=list(data.get("checks_needed") or []),
        )


@dataclass
class FellowshipMatch:
    """A ranked fellowship paired with eligibility audit, deadline estimate, and fit breakdown."""

    fellowship: Fellowship
    eligibility: EligibilityAudit
    fit_score: float
    next_deadline: str  # YYYY-MM-DD or "Rolling"
    days_until_deadline: int | None
    matched_stories: list[str] = dc_field(default_factory=list)
    reasons: list[str] = dc_field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "fellowship": self.fellowship.to_dict(),
            "eligibility": self.eligibility.to_dict(),
            "fit_score": self.fit_score,
            "next_deadline": self.next_deadline,
            "days_until_deadline": self.days_until_deadline,
            "matched_stories": list(self.matched_stories),
            "reasons": list(self.reasons),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "FellowshipMatch":
        return cls(
            fellowship=Fellowship.from_dict(data.get("fellowship") or {}),
            eligibility=EligibilityAudit.from_dict(data.get("eligibility") or {}),
            fit_score=float(data.get("fit_score", 0.0)),
            next_deadline=str(data.get("next_deadline", "Rolling")),
            days_until_deadline=data.get("days_until_deadline"),
            matched_stories=list(data.get("matched_stories") or []),
            reasons=list(data.get("reasons") or []),
        )


@dataclass
class EssayVerificationReport:
    """Result of auditing a fellowship essay against word limit, rubric, and clichés."""

    passed: bool
    word_count: int
    word_limit: int
    rubric_hits: list[str] = dc_field(default_factory=list)
    rubric_missing: list[str] = dc_field(default_factory=list)
    cliches_found: list[str] = dc_field(default_factory=list)
    todos_remaining: int = 0
    warnings: list[str] = dc_field(default_factory=list)
    suggestions: list[str] = dc_field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class ApplicationRecord:
    """Single row in the fellowship & recommender tracker."""

    fellowship_id: str
    fellowship_name: str
    sponsor: str
    category: str
    eligibility_status: str = "eligible"
    fit_score: float = 0.0
    funding_summary: str = ""
    next_deadline: str = ""
    recommender_due: str = ""
    letters_required: int = 3
    letters_received: int = 0
    requires_nomination: bool = False
    status: str = "discovered"
    url: str = ""
    draft_dir: str = ""
    notes: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ApplicationRecord":
        return cls(
            fellowship_id=str(data.get("fellowship_id", "")),
            fellowship_name=str(data.get("fellowship_name", "")),
            sponsor=str(data.get("sponsor", "")),
            category=str(data.get("category", "")),
            eligibility_status=str(data.get("eligibility_status", "eligible")),
            fit_score=float(data.get("fit_score", 0.0)),
            funding_summary=str(data.get("funding_summary", "")),
            next_deadline=str(data.get("next_deadline", "")),
            recommender_due=str(data.get("recommender_due", "")),
            letters_required=int(data.get("letters_required") or 0),
            letters_received=int(data.get("letters_received") or 0),
            requires_nomination=bool(data.get("requires_nomination", False)),
            status=str(data.get("status", "discovered")),
            url=str(data.get("url", "")),
            draft_dir=str(data.get("draft_dir", "")),
            notes=str(data.get("notes", "")),
        )
