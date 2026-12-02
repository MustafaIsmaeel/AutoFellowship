---
name: autofellowship
description: End-to-end academic fellowship, scholarship, summer research, and conference travel grant discovery, strict eligibility auditing, Story Bank essay drafting, recommender brag-sheet preparation, rubric verification, and deadline calendar tracking. Use when a student wants to find fellowships they actually qualify for (US or international), tailor essays from their Story Bank without clichés or fabricated claims, prepare recommender packets, or build a deadline calendar.
---

# AutoFellowship: End-to-End Fellowship & Grant Workflow

Help students discover fellowships, scholarships, summer research awards, and conference travel grants they are genuinely eligible for—and assemble strictly factual essays, recommender packets, and deadline calendars while keeping the human fully in control.

## Non-Negotiable Rules

1. **Audit Eligibility First:** Never ask a student to draft essays for a fellowship they are ineligible for. Always run `autofellowship match` and clearly surface citizenship, degree, GPA, and campus-nomination constraints.
2. **Zero Fabricated Achievements:** Every metric, project, publication, and personal story in an essay or brag sheet must come strictly from `applicant_profile.json` (Master Story Bank) or the student's CV.
3. **Human Reviews & Submits:** Save essays as `.md` files and recommender outreach as unsent `.eml` drafts only. Never auto-submit portals or auto-send emails.
4. **Verify Every Draft:** Always run `autofellowship verify` to confirm word limits, rubric coverage, zero `[TODO]` placeholders, and zero AI essay clichés.

## Step-by-Step Workflow

### 1. Build the Applicant Profile & Master Story Bank
- Run `autofellowship init --dir workspace` if no profile exists.
- Interview the student briefly to populate `workspace/applicant_profile.json`:
  - Degree level, target degree, citizenship(s) / international status, academic field, optional GPA
  - 3–5 reusable **Story Bank** blocks (`research_vision`, `broader_impacts`, `leadership`, `origin_story`, `technical_milestone`) backed by concrete evidence
  - 2–4 **Recommenders** with what each professor knows best about them

### 2. Run Strict Eligibility Audit & Fit Ranking
```bash
autofellowship match \
  --profile workspace/applicant_profile.json \
  --out workspace/matched_fellowships.json \
  --tracker workspace/fellowship_tracker.json \
  --ics workspace/fellowship_deadlines.ics
```
- Present the top eligible & `check_required` fellowships clearly: Name, Eligibility, Fit Score, Funding, Next Deadline, Letters Required, and whether Campus Nomination is required.
- Highlight urgent deadlines and ask the student which 2–4 awards to target first.

### 3. Draft Grounded Essays & Recommender Packets
- Read `references/essay-rubrics.md` and `references/recommender-guide.md`.
- Generate the structured packet folder (or refine agent-natively with zero API key):
  ```bash
  autofellowship draft \
    --matched workspace/matched_fellowships.json \
    --profile workspace/applicant_profile.json \
    --fellowship-id <FELLOWSHIP_ID> \
    --out-dir workspace/drafts \
    --tracker workspace/fellowship_tracker.json
  ```
- Inspect each generated `essay_*.md` and `recommender_packet.md` with the student; fill any `[TODO]` brackets using real facts from the student.

### 4. Mandatory Rubric & Word-Limit Verification
```bash
autofellowship verify \
  --essay workspace/drafts/<id>/essay_1_*.md \
  --fellowship-id <FELLOWSHIP_ID> \
  --prompt-index 1
```
- Fix any over-limit word count, missing rubric criteria, clichés, or remaining `[TODO]` markers until `autofellowship verify` passes (`exit 0`).

### 5. Track Recommenders & Calendar Deadlines
- Remind the student to import `workspace/fellowship_deadlines.ics` into Google Calendar / Apple Calendar (automatically includes T-28d recommender requests and T-7d final polish reminders).
- Track progress as letters arrive:
  ```bash
  autofellowship tracker --mark <FELLOWSHIP_ID> recommenders_requested --letters 1
  ```
