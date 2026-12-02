"""Command-line interface for AutoFellowship."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Sequence

from autofellowship import __version__
from autofellowship.catalog.loader import filter_catalog, load_catalog
from autofellowship.config import AppConfig
from autofellowship.drafting.generator import generate_application_packet
from autofellowship.drafting.verifier import verify_essay
from autofellowship.matching.profile import load_applicant_profile
from autofellowship.matching.scorer import match_fellowships
from autofellowship.models import FellowshipMatch
from autofellowship.tracker.store import VALID_STATUSES, FellowshipTracker

SAMPLE_PROFILE = {
    "name": "Maya Lin",
    "email": "maya.lin@example.edu",
    "affiliation": "State University",
    "degree_level": "undergrad",
    "target_degree": "phd",
    "citizenship": ["US"],
    "is_international_in_us": False,
    "field": "cs_ai",
    "gpa": 3.88,
    "research_topics": [
        "robot manipulation",
        "interpretable machine learning",
        "scientific computing",
        "AI for healthcare",
    ],
    "skills": ["Python", "PyTorch", "C++", "MuJoCo", "HPC/Slurm", "LaTeX"],
    "broader_impacts": [
        "Founded a free weekend Python & ML bootcamp reaching 140+ first-generation undergraduates.",
        "Published open-source reproducible benchmarks and dataset cards used by 12 student teams.",
    ],
    "publications": [
        "Lin et al., Calibrated Uncertainty in Low-Resource Clinical Triage (Workshop Paper, 2026)"
    ],
    "preferred_host_countries": ["US", "UK", "CH", "CA", "EU"],
    "story_bank": [
        {
            "theme": "research_vision",
            "title": "Calibrated ML for Low-Resource Clinical Triage",
            "summary": "Designed a lightweight uncertainty-aware neural classifier that flags out-of-distribution clinical scans rather than failing silently.",
            "evidence": [
                "Reduced high-confidence misclassifications by 34% on shifted hospital datasets",
                "Released open-source PyTorch repo with reproducible evaluation scripts",
            ],
            "tags": ["intellectual merit", "methodology", "research question", "innovation", "ai"],
        },
        {
            "theme": "broader_impacts",
            "title": "First-Gen Open Research Bootcamp",
            "summary": "Organized a semester-long peer mentorship and coding series helping community-college transfer students land their first research labs.",
            "evidence": [
                "140+ participating students across 3 semesters",
                "19 mentees secured paid summer research internships or REUs",
            ],
            "tags": ["broader impacts", "leadership", "community impact", "improving lives", "civic mindset"],
        },
        {
            "theme": "origin_story",
            "title": "Bridging Clinical Bottlenecks and Open-Source Science",
            "summary": "Growing up translating medical instructions for family members motivated a career building transparent, verifiable AI tools for resource-constrained clinics.",
            "evidence": [
                "Co-designed evaluation rubric with 2 local clinic nurses",
                "Presented accessible findings at regional student symposium",
            ],
            "tags": ["personal story", "future goals", "independence of thought", "social impact"],
        },
    ],
    "recommenders": [
        {
            "name": "Dr. Elena Vance",
            "email": "evance@example.edu",
            "title": "Associate Professor of Computer Science",
            "institution": "State University",
            "relationship": "Undergraduate Research Advisor (2 years)",
            "strengths_to_highlight": ["independent experimental design", "intellectual merit", "writing clarity"],
        },
        {
            "name": "Dr. Marcus Sterling",
            "email": "msterling@example.edu",
            "title": "Professor of Biomedical Engineering",
            "institution": "State University",
            "relationship": "Co-author & Clinical Triage Collaborator",
            "strengths_to_highlight": ["interdisciplinary collaboration", "broader impacts", "scientific rigor"],
        },
        {
            "name": "Dr. Priya Nair",
            "email": "pnair@example.edu",
            "title": "Director of Undergraduate Research",
            "institution": "State University",
            "relationship": "Faculty Sponsor for First-Gen Bootcamp",
            "strengths_to_highlight": ["purposeful leadership", "mentorship", "community building"],
        },
    ],
}

SAMPLE_CV_MD = """# Maya Lin
B.S. in Computer Science (GPA 3.88) | State University

## Research Experience
- **Undergraduate Researcher, Reliable ML Lab (2024–Present):** Developed uncertainty-calibrated clinical triage models in PyTorch; reduced high-confidence OOD errors by 34%.

## Publications
- Lin, M., Vance, E., Sterling, M. (2026). *Calibrated Uncertainty in Low-Resource Clinical Triage*. ML4H Workshop.

## Leadership & Broader Impacts
- **Founder, First-Gen Open Research Bootcamp:** Mentored 140+ undergraduates; 19 placed in paid summer research programs.
"""


def _format_table(headers: Sequence[str], rows: Sequence[Sequence[object]], max_width: int = 40) -> str:
    clean_rows = []
    for row in rows:
        clean_row = []
        for cell in row:
            text = "" if cell is None else str(cell)
            if len(text) > max_width:
                text = text[: max_width - 3] + "..."
            clean_row.append(text)
        clean_rows.append(clean_row)

    widths = [len(h) for h in headers]
    for row in clean_rows:
        for i, val in enumerate(row):
            widths[i] = max(widths[i], len(val))

    def _line(cells: Sequence[str]) -> str:
        return " | ".join(c.ljust(widths[i]) for i, c in enumerate(cells))

    sep = "-+-".join("-" * w for w in widths)
    return "\n".join([_line(headers), sep, *(_line(r) for r in clean_rows)])


def _save_matches_json(path: Path, matches: list[FellowshipMatch]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {"count": len(matches), "matches": [m.to_dict() for m in matches]}
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def _load_matches_json(path: Path) -> list[FellowshipMatch]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    items = raw.get("matches") if isinstance(raw, dict) else raw
    return [FellowshipMatch.from_dict(m) for m in (items or [])]


def cmd_init(args: argparse.Namespace) -> int:
    target = Path(args.dir)
    target.mkdir(parents=True, exist_ok=True)
    profile_path = target / "applicant_profile.json"
    cv_path = target / "sample_cv.md"

    if not profile_path.exists() or args.force:
        profile_path.write_text(json.dumps(SAMPLE_PROFILE, indent=2), encoding="utf-8")
        print(f"Created {profile_path}")
    else:
        print(f"Exists (skipped): {profile_path}")

    if not cv_path.exists() or args.force:
        cv_path.write_text(SAMPLE_CV_MD, encoding="utf-8")
        print(f"Created {cv_path}")
    else:
        print(f"Exists (skipped): {cv_path}")

    print("\nNext steps:")
    print(f"  1. Edit {profile_path} with your citizenship, degree, Story Bank, and recommenders.")
    print(f"  2. Run: autofellowship match --profile {profile_path}")
    return 0


def cmd_search(args: argparse.Namespace) -> int:
    extra = [Path(p) for p in args.extra_catalog] if args.extra_catalog else None
    catalog = load_catalog(extra)
    results = filter_catalog(
        catalog,
        query=args.query,
        category=args.category,
        degree=args.degree,
        citizenship=args.citizenship,
        field=args.field,
        international_friendly=args.international_only,
    )
    if args.json:
        print(json.dumps({"count": len(results), "fellowships": [f.to_dict() for f in results]}, indent=2))
        return 0

    if not results:
        print("No matching fellowships found. Try broadening your filters.")
        return 0

    rows = [
        [
            f.fellowship_id,
            f.name,
            f.category,
            ",".join(f.citizenship[:3]),
            f.funding_summary,
            f"Month {f.typical_deadline_month}" if f.typical_deadline_month else "Rolling",
        ]
        for f in results
    ]
    print(f"Found {len(results)} fellowships/grants:")
    print(_format_table(["ID", "Name", "Category", "Citizenship", "Funding", "Cycle"], rows))
    return 0


def cmd_match(args: argparse.Namespace) -> int:
    cfg = AppConfig.from_env()
    extra = [Path(p) for p in args.extra_catalog] if args.extra_catalog else None
    catalog = load_catalog(extra)
    profile = load_applicant_profile(Path(args.profile), cv_path=Path(args.cv) if args.cv else None)
    matches = match_fellowships(
        catalog,
        profile,
        include_ineligible=args.include_ineligible,
    )
    if args.category:
        matches = [m for m in matches if m.fellowship.category.lower() == args.category.lower()]
    matches = matches[: args.top]

    out_path = Path(args.out)
    _save_matches_json(out_path, matches)

    if args.tracker:
        tracker = FellowshipTracker(Path(args.tracker))
        added = tracker.upsert_matches(matches, recommender_lead_days=cfg.recommender_lead_days)
        tracker.save()
        if args.ics:
            ics_path, event_count = tracker.export_ics(
                Path(args.ics),
                recommender_lead_days=cfg.recommender_lead_days,
            )
            if not args.json:
                print(f"Exported {event_count} calendar milestones to {ics_path}")
        if not args.json:
            print(f"Synced {len(matches)} fellowships to {args.tracker} (+ .csv / .xlsx; {added} new)")

    if args.json:
        print(json.dumps({"count": len(matches), "matches": [m.to_dict() for m in matches]}, indent=2))
        return 0

    rows = [
        [
            m.fellowship.fellowship_id,
            m.fellowship.name,
            m.eligibility.status,
            f"{m.fit_score:.1f}",
            m.next_deadline,
            m.fellowship.letters_required,
            "Yes" if m.fellowship.requires_nomination else "No",
        ]
        for m in matches
    ]
    print(_format_table(["ID", "Fellowship", "Eligibility", "Fit", "Next Deadline", "LoRs", "Nom?"], rows))
    print(f"\nSaved ranked matches to {out_path}")
    return 0


def cmd_draft(args: argparse.Namespace) -> int:
    cfg = AppConfig.from_env()
    if args.provider:
        cfg.llm_provider = args.provider.lower()
    if args.model:
        cfg.llm_model = args.model

    matches = _load_matches_json(Path(args.matched))
    profile = load_applicant_profile(Path(args.profile), cv_path=Path(args.cv) if args.cv else None)

    if args.fellowship_id:
        selected = [m for m in matches if m.fellowship.fellowship_id == args.fellowship_id]
        if not selected:
            print(f"Fellowship ID not found in {args.matched}: {args.fellowship_id}", file=sys.stderr)
            return 1
    else:
        selected = [m for m in matches if m.eligibility.status != "ineligible"][: args.top]

    tracker = FellowshipTracker(Path(args.tracker)) if args.tracker else None
    if tracker is not None:
        tracker.upsert_matches(selected, recommender_lead_days=cfg.recommender_lead_days)

    packets = []
    out_dir = Path(args.out_dir)
    for match in selected:
        packet = generate_application_packet(match, profile, out_dir, config=cfg)
        packets.append(packet)
        if tracker is not None:
            tracker.update_record(
                match.fellowship.fellowship_id,
                status="drafting",
                draft_dir=packet["packet_dir"],
            )

    if tracker is not None:
        tracker.save()

    if args.json:
        print(json.dumps({"packets": packets}, indent=2))
        return 0

    rows = [
        [
            p["fellowship_id"],
            p["fellowship_name"],
            len(p["essays"]),
            len(p["recommender_emls"]),
            p["packet_dir"],
        ]
        for p in packets
    ]
    print(_format_table(["ID", "Fellowship", "Essays", "Rec EMLs", "Packet Directory"], rows, max_width=48))
    print("\nApplication packets saved for human review (never auto-submitted or auto-sent).")
    return 0


def cmd_verify(args: argparse.Namespace) -> int:
    catalog = load_catalog([Path(p) for p in args.extra_catalog] if args.extra_catalog else None)
    fellowship = next((f for f in catalog if f.fellowship_id == args.fellowship_id), None)
    if fellowship is None:
        print(f"Fellowship ID not found in catalog: {args.fellowship_id}", file=sys.stderr)
        return 1

    prompts = fellowship.essay_prompts
    if not prompts:
        print("Fellowship has no defined essay prompts in catalog.", file=sys.stderr)
        return 1
    idx = max(0, min(args.prompt_index - 1, len(prompts) - 1))
    prompt = prompts[idx]

    essay_text = Path(args.essay).read_text(encoding="utf-8")
    report = verify_essay(essay_text, prompt)

    if args.json:
        print(json.dumps(report.to_dict(), indent=2))
    else:
        print(
            f"Essay Verification ({fellowship.name} — {prompt.name}): "
            f"{'PASS' if report.passed else 'NEEDS REVIEW'} ({report.word_count}/{report.word_limit} words)"
        )
        print(f"Rubric hits: {', '.join(report.rubric_hits) or 'none'}")
        if report.rubric_missing:
            print(f"Rubric missing: {', '.join(report.rubric_missing)}")
        if report.todos_remaining:
            print(f"Unresolved [TODO] placeholders: {report.todos_remaining}")
        for cliche in report.cliches_found:
            print(f'  ! [CLICHE] "{cliche}"')
        for warn in report.warnings:
            print(f"  - [WARNING] {warn}")
        for sug in report.suggestions:
            print(f"  * [TIP] {sug}")
    return 0 if report.passed else 2


def cmd_tracker(args: argparse.Namespace) -> int:
    cfg = AppConfig.from_env()
    tracker = FellowshipTracker(Path(args.file))

    if args.export_ics:
        ics_path, count = tracker.export_ics(
            Path(args.export_ics),
            recommender_lead_days=cfg.recommender_lead_days,
        )
        print(f"Exported {count} calendar events to {ics_path}")
        return 0

    if args.mark:
        fid, new_status = args.mark
        rec = tracker.update_record(
            fid,
            status=new_status,
            letters_received=args.letters,
            notes=args.notes or "",
        )
        tracker.save()
        print(
            f"Updated {rec.fellowship_name} ({rec.fellowship_id}) -> "
            f"status={rec.status}, letters={rec.letters_received}/{rec.letters_required}"
        )
        return 0

    records = (
        tracker.upcoming(within_days=args.days)
        if args.upcoming
        else tracker.list_records(status=args.status or "")
    )
    if args.json:
        print(json.dumps({"count": len(records), "records": [r.to_dict() for r in records]}, indent=2))
        return 0

    if not records:
        print("No matching fellowship records.")
        return 0

    rows = [
        [
            r.fellowship_id,
            r.fellowship_name,
            r.eligibility_status,
            f"{r.fit_score:.1f}",
            r.next_deadline,
            f"{r.letters_received}/{r.letters_required}",
            r.status,
        ]
        for r in records
    ]
    print(_format_table(["ID", "Fellowship", "Eligibility", "Fit", "Deadline", "LoRs", "Status"], rows))
    return 0


def cmd_doctor(args: argparse.Namespace) -> int:
    cfg = AppConfig.from_env()
    catalog = load_catalog()
    print(f"AutoFellowship v{__version__}")
    print(f"Python: {sys.version.split()[0]}")
    print(f"Bundled catalog entries: {len(catalog)} fellowships, scholarships & travel grants")
    print(f"LLM Provider: {cfg.llm_provider} (model: {cfg.resolved_model})")
    print(f"Recommender reminder lead time: {cfg.recommender_lead_days} days")
    try:
        __import__("pypdf")
        print("Optional extra 'pypdf': installed")
    except ImportError:
        print("Optional extra 'pypdf': not installed (optional, for PDF CVs)")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="autofellowship",
        description="Discover academic fellowships & travel grants, audit eligibility, draft rubric-verified essays, and track deadlines.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    # init
    p_init = sub.add_parser("init", help="Create starter applicant_profile.json (with Story Bank) and sample_cv.md")
    p_init.add_argument("--dir", default="workspace", help="Directory to initialize")
    p_init.add_argument("--force", action="store_true", help="Overwrite existing starter files")
    p_init.set_defaults(func=cmd_init)

    # search
    p_search = sub.add_parser("search", help="Search & filter the fellowship, scholarship, and travel grant catalog")
    p_search.add_argument("query", nargs="?", default="", help="Optional keyword filter")
    p_search.add_argument("--category", default="", help="graduate_fellowship | undergraduate_award | international_fellowship | summer_research | travel_grant")
    p_search.add_argument("--degree", default="", help="undergrad | masters | phd | postdoc")
    p_search.add_argument("--citizenship", default="", help="Filter by citizenship (e.g., US, international, CA)")
    p_search.add_argument("--field", default="", help="Filter by field (e.g., cs_ai, stem, biomedical, humanities)")
    p_search.add_argument("--international-only", action="store_true", help="Show only international-student-eligible awards")
    p_search.add_argument("--extra-catalog", action="append", help="Path to an additional custom JSON catalog")
    p_search.add_argument("--json", action="store_true", help="Print JSON output")
    p_search.set_defaults(func=cmd_search)

    # match
    p_match = sub.add_parser("match", help="Run eligibility audit & fit scoring against your applicant profile")
    p_match.add_argument("--profile", default="workspace/applicant_profile.json", help="Applicant profile JSON")
    p_match.add_argument("--cv", default="", help="Optional CV path (.md, .txt, .pdf)")
    p_match.add_argument("--category", default="", help="Optional category filter")
    p_match.add_argument("--top", type=int, default=15, help="Max fellowships to keep")
    p_match.add_argument("--include-ineligible", action="store_true", help="Include ineligible awards with blocker explanations")
    p_match.add_argument("--extra-catalog", action="append", help="Additional custom JSON catalog")
    p_match.add_argument("--out", default="workspace/matched_fellowships.json", help="Matched output JSON path")
    p_match.add_argument("--tracker", default="workspace/fellowship_tracker.json", help="Sync to JSON/CSV/XLSX tracker")
    p_match.add_argument("--ics", default="", help="Optional .ics calendar export path")
    p_match.add_argument("--json", action="store_true", help="Print JSON output")
    p_match.set_defaults(func=cmd_match)

    # draft
    p_draft = sub.add_parser("draft", help="Generate grounded essay drafts, recommender packets, and unsent .eml requests")
    p_draft.add_argument("--matched", default="workspace/matched_fellowships.json", help="Matched fellowships JSON path")
    p_draft.add_argument("--profile", default="workspace/applicant_profile.json", help="Applicant profile JSON path")
    p_draft.add_argument("--cv", default="", help="Optional CV path")
    p_draft.add_argument("--top", type=int, default=3, help="Number of top matched fellowships to draft")
    p_draft.add_argument("--fellowship-id", default="", help="Draft for one specific fellowship ID (e.g., nsf-grfp)")
    p_draft.add_argument("--provider", default="", help="Override LLM provider: gemini|openai|anthropic|ollama|offline")
    p_draft.add_argument("--model", default="", help="Override LLM model")
    p_draft.add_argument("--out-dir", default="workspace/drafts", help="Output directory for application packets")
    p_draft.add_argument("--tracker", default="workspace/fellowship_tracker.json", help="Tracker path")
    p_draft.add_argument("--json", action="store_true", help="Print JSON output")
    p_draft.set_defaults(func=cmd_draft)

    # verify
    p_ver = sub.add_parser("verify", help="Verify an essay against official word limit, rubric criteria, and clichés")
    p_ver.add_argument("--essay", required=True, help="Path to essay .md or .txt file")
    p_ver.add_argument("--fellowship-id", required=True, help="Fellowship ID in catalog (e.g., nsf-grfp)")
    p_ver.add_argument("--prompt-index", type=int, default=1, help="1-based prompt index (default: 1)")
    p_ver.add_argument("--extra-catalog", action="append", help="Additional custom JSON catalog")
    p_ver.add_argument("--json", action="store_true", help="Print JSON output")
    p_ver.set_defaults(func=cmd_verify)

    # tracker
    p_trk = sub.add_parser("tracker", help="View/update fellowship tracker and export .ics deadline calendar")
    p_trk.add_argument("--file", default="workspace/fellowship_tracker.json", help="Tracker JSON path")
    p_trk.add_argument("--status", default="", help=f"Filter by status ({', '.join(VALID_STATUSES)})")
    p_trk.add_argument("--upcoming", action="store_true", help="Show deadlines within --days")
    p_trk.add_argument("--days", type=int, default=90, help="Window for --upcoming (default: 90)")
    p_trk.add_argument("--mark", nargs=2, metavar=("FELLOWSHIP_ID", "STATUS"), help="Update application status")
    p_trk.add_argument("--letters", type=int, default=None, help="Update count of recommendation letters received")
    p_trk.add_argument("--notes", default="", help="Append notes")
    p_trk.add_argument("--export-ics", default="", help="Export deadlines & recommender reminders to .ics file")
    p_trk.add_argument("--json", action="store_true", help="Print JSON output")
    p_trk.set_defaults(func=cmd_tracker)

    # doctor
    p_doc = sub.add_parser("doctor", help="Check Python environment, catalog stats, and LLM provider config")
    p_doc.set_defaults(func=cmd_doctor)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
