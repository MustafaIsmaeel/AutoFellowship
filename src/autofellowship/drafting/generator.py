"""Generate grounded fellowship essay drafts, recommender brag sheets, and unsent .eml requests."""

from __future__ import annotations

import json
import re
from email.message import EmailMessage
from pathlib import Path
from typing import Any

from autofellowship.config import AppConfig
from autofellowship.drafting.llm import LLMClient
from autofellowship.drafting.verifier import verify_essay
from autofellowship.models import ApplicantProfile, EssayPrompt, FellowshipMatch, Recommender

ESSAY_SYSTEM_PROMPT = """You are an experienced academic fellowship advisor helping a student draft a genuine, specific, strictly factual fellowship essay.

STRICT RULES:
1. Use ONLY experiences, projects, publications, skills, and story blocks explicitly present in APPLICANT_PROFILE. Never invent awards, numbers, papers, or personal anecdotes.
2. Stay strictly within the prompt's word_limit (aim for 75%-95% of word_limit).
3. Explicitly address EVERY item in rubric_criteria using clear structure (short subheadings where helpful).
4. NEVER use clichés such as "ever since I was a child", "tapestry", "delve into", "in today's rapidly evolving world", "testament to", "sparked my passion", "cutting-edge", or "groundbreaking".
5. Write in clear, active, human academic prose—first-person, direct, concrete.
6. Return ONLY the essay markdown text (no preamble or code fences).
"""


def _slugify(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-") or "item"


def _build_offline_essay(
    match: FellowshipMatch,
    prompt: EssayPrompt,
    profile: ApplicantProfile,
) -> str:
    """Build a structured, strictly grounded essay blueprint from the applicant's Story Bank."""
    f = match.fellowship
    lines: list[str] = []

    topics = ", ".join(profile.research_topics[:4]) or profile.field
    lines.append(
        f"As a {profile.degree_level} researcher at {profile.affiliation or 'my institution'} focused on {topics}, "
        f"I am applying for the {f.name} to advance independent scholarship and measurable community impact."
    )
    lines.append("")

    for idx, criterion in enumerate(prompt.rubric_criteria or ["Research Plan", "Broader Impact"]):
        lines.append(f"### {criterion.title()}")
        if idx < len(profile.story_bank):
            story = profile.story_bank[idx]
            lines.append(
                f"My work on **{story.title}** directly demonstrates {criterion.lower()}: {story.summary}"
            )
            if story.evidence:
                lines.append(f"Concrete outcomes include: {'; '.join(story.evidence)}.")
        elif profile.broader_impacts and "impact" in criterion.lower():
            lines.append(
                f"To advance {criterion.lower()}, I have contributed through: {'; '.join(profile.broader_impacts[:3])}."
            )
        elif profile.publications:
            lines.append(
                f"This foundation is reflected in my scholarly output ({'; '.join(profile.publications[:2])}) "
                f"and technical work with {', '.join(profile.skills[:5])}."
            )
        else:
            lines.append(
                f"My preparation in {', '.join(profile.skills[:5]) or profile.field} equips me to deliver "
                f"rigorous progress on {criterion.lower()} during the {f.name} fellowship. "
                f"[TODO: Add 2-3 specific sentences about your concrete plan for {criterion}.]"
            )
        lines.append("")

    lines.append("### Looking Ahead")
    lines.append(
        f"Support from the {f.sponsor} through the {f.name} will enable me to pursue my {profile.target_degree.upper()} "
        f"goals in {topics}, publish open reproducible artifacts, and mentor future students entering the field."
    )
    return "\n".join(lines).strip()


def _build_llm_essay(
    match: FellowshipMatch,
    prompt: EssayPrompt,
    profile: ApplicantProfile,
    client: LLMClient,
) -> str:
    user_payload = {
        "fellowship": {
            "name": match.fellowship.name,
            "sponsor": match.fellowship.sponsor,
            "summary": match.fellowship.summary,
        },
        "essay_prompt": prompt.to_dict(),
        "applicant_profile": {
            "name": profile.name,
            "affiliation": profile.affiliation,
            "degree_level": profile.degree_level,
            "target_degree": profile.target_degree,
            "field": profile.field,
            "research_topics": profile.research_topics,
            "skills": profile.skills,
            "broader_impacts": profile.broader_impacts,
            "publications": profile.publications,
            "story_bank": [s.to_dict() for s in profile.story_bank],
        },
    }
    return client.generate(
        ESSAY_SYSTEM_PROMPT,
        f"CONTEXT:\n{json.dumps(user_payload, indent=2)}\n\nWrite the essay now.",
    )


def _render_recommender_packet(match: FellowshipMatch, profile: ApplicantProfile) -> str:
    f = match.fellowship
    criteria = sorted(
        {c for p in f.essay_prompts for c in p.rubric_criteria}
    )
    lines = [
        f"# Recommender Prep Packet: {f.name}",
        "",
        f"- **Applicant:** {profile.name} ({profile.affiliation})",
        f"- **Fellowship:** {f.name} ({f.sponsor})",
        f"- **Estimated Deadline:** {match.next_deadline} ({f.deadline_notes or 'Verify on official portal'})",
        f"- **Letters Required:** {f.letters_required}",
        f"- **Official Portal:** {f.url}",
        "",
        "## What Reviewers Evaluate (Share with Recommenders)",
    ]
    for c in criteria or ["academic excellence", "research potential", "leadership & impact"]:
        lines.append(f"- **{c.title()}**")

    lines.extend(["", "## Applicant Highlights (Brag Sheet)"])
    for block in profile.story_bank[:4]:
        ev = f" — Evidence: {'; '.join(block.evidence)}" if block.evidence else ""
        lines.append(f"- **{block.title}** (`{block.theme}`): {block.summary}{ev}")
    if profile.publications:
        lines.append(f"- **Publications:** {'; '.join(profile.publications)}")
    if profile.broader_impacts:
        lines.append(f"- **Broader Impacts / Service:** {'; '.join(profile.broader_impacts)}")

    if profile.recommenders:
        lines.extend(["", "## Suggested Recommender Angles"])
        for rec in profile.recommenders:
            angle = ", ".join(rec.strengths_to_highlight) or "research independence and technical rigor"
            lines.append(
                f"- **{rec.name}** ({rec.title or 'Faculty'}, {rec.institution or profile.affiliation}) — "
                f"Relationship: {rec.relationship or 'Mentor'} — Suggested focus: *{angle}*"
            )
    lines.append("")
    return "\n".join(lines)


def _write_recommender_eml(
    rec: Recommender,
    match: FellowshipMatch,
    profile: ApplicantProfile,
    out_dir: Path,
) -> Path:
    f = match.fellowship
    last_name = rec.name.strip().split()[-1] if rec.name.strip() else rec.name
    criteria = ", ".join(sorted({c for p in f.essay_prompts for c in p.rubric_criteria})[:3]) or "research potential"
    subject = f"Letter of Recommendation Request: {f.name} (Deadline: {match.next_deadline})"
    focus = ", ".join(rec.strengths_to_highlight[:2]) or "our work together"

    body = (
        f"Dear Prof. {last_name},\n\n"
        f"I am applying for the {f.name} ({f.sponsor}), with an upcoming deadline of {match.next_deadline}. "
        f"Would you feel comfortable writing a strong letter of recommendation on my behalf?\n\n"
        f"Because the review committee emphasizes {criteria}, a letter highlighting {focus} would be especially helpful. "
        f"If you are able to support my application, I have prepared a concise 1-page summary packet, my updated CV, "
        f"and my draft essays so writing is as effortless as possible.\n\n"
        f"I completely understand if your schedule is full this cycle—please feel free to let me know either way.\n\n"
        f"Thank you for your mentorship,\n{profile.name}"
    )

    msg = EmailMessage()
    msg["Subject"] = subject
    if profile.email:
        msg["From"] = profile.email
    msg["To"] = rec.email or ""
    msg["X-Unsent"] = "1"
    msg.set_content(body)

    eml_path = out_dir / f"recommender_{_slugify(rec.name)}.eml"
    eml_path.write_bytes(msg.as_bytes())
    return eml_path


def generate_application_packet(
    match: FellowshipMatch,
    profile: ApplicantProfile,
    output_root: Path,
    *,
    config: AppConfig | None = None,
    llm_client: LLMClient | None = None,
) -> dict[str, Any]:
    """Generate essay drafts, verification audits, recommender packet, and unsent .eml drafts."""
    cfg = config or AppConfig.from_env()
    f = match.fellowship
    packet_dir = output_root / _slugify(f.fellowship_id)
    packet_dir.mkdir(parents=True, exist_ok=True)

    client: LLMClient | None = None
    if llm_client is not None:
        client = llm_client
    elif cfg.llm_provider.lower() != "offline":
        client = LLMClient(cfg)

    prompts = f.essay_prompts or [
        EssayPrompt(
            name="Personal & Research Statement",
            prompt=f"Describe your qualifications, research vision, and fit for {f.name}.",
            word_limit=800,
            rubric_criteria=["research potential", "academic excellence", "impact"],
        )
    ]

    essay_results: list[dict[str, Any]] = []
    for idx, prompt in enumerate(prompts, start=1):
        if client is not None:
            essay_body = _build_llm_essay(match, prompt, profile, client)
            engine = f"{client.provider} ({client.model})"
        else:
            essay_body = _build_offline_essay(match, prompt, profile)
            engine = "offline (deterministic-blueprint)"

        report = verify_essay(essay_body, prompt)
        badge = "PASS" if report.passed else "NEEDS REVIEW"

        md_lines = [
            f"# {f.name} — {prompt.name}",
            "",
            f"- **Word Limit:** {prompt.word_limit} words (Current: {report.word_count})",
            f"- **Rubric Criteria:** {', '.join(prompt.rubric_criteria) or 'General merit'}",
            f"- **Draft Engine:** `{engine}`",
            f"- **Audit Status:** **{badge}**",
            "",
            "## Official Prompt",
            f"> {prompt.prompt}",
            "",
            "## Verification Audit",
            f"- Rubric criteria addressed: {', '.join(report.rubric_hits) or 'None'}",
            f"- Rubric criteria missing: {', '.join(report.rubric_missing) or 'None'}",
            f"- Unresolved `[TODO]` items: {report.todos_remaining}",
        ]
        for cliche in report.cliches_found:
            md_lines.append(f'- [CLICHE] Avoid "{cliche}"')
        for warn in report.warnings:
            md_lines.append(f"- [WARNING] {warn}")
        for sug in report.suggestions:
            md_lines.append(f"- [TIP] {sug}")

        md_lines.extend(["", "---", "", "## Draft Essay", "", essay_body, ""])

        essay_path = packet_dir / f"essay_{idx}_{_slugify(prompt.name)[:32]}.md"
        essay_path.write_text("\n".join(md_lines), encoding="utf-8")
        essay_results.append(
            {
                "prompt_name": prompt.name,
                "path": str(essay_path),
                "word_count": report.word_count,
                "word_limit": report.word_limit,
                "passed": report.passed,
            }
        )

    # Recommender prep packet + draft-only .eml request emails
    rec_packet_path = packet_dir / "recommender_packet.md"
    rec_packet_path.write_text(_render_recommender_packet(match, profile), encoding="utf-8")

    eml_paths: list[str] = []
    if f.letters_required > 0:
        for rec in profile.recommenders[: max(f.letters_required, 1)]:
            eml_path = _write_recommender_eml(rec, match, profile, packet_dir)
            eml_paths.append(str(eml_path))

    return {
        "fellowship_id": f.fellowship_id,
        "fellowship_name": f.name,
        "packet_dir": str(packet_dir),
        "essays": essay_results,
        "recommender_packet": str(rec_packet_path),
        "recommender_emls": eml_paths,
    }
