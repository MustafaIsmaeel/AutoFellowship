---
name: fellowship-finder
description: Search and filter academic fellowships, scholarships, summer research programs, and conference travel grants by degree level, citizenship/international status, field, and upcoming deadlines, then run a strict eligibility audit.
---

# Fellowship Finder Skill

Use this skill when a student wants to discover which fellowships, scholarships, summer programs, or conference travel grants they actually qualify for.

## Workflow

1. Ask for degree level (`undergrad`/`masters`/`phd`/`postdoc`), citizenship(s) or international student status, academic field, and whether they want full fellowships, summer research, or conference travel grants.
2. Run either quick search:
   ```bash
   autofellowship search --degree <deg> --citizenship <cit> --field <field> --json
   ```
   or full eligibility audit & ranking against `workspace/applicant_profile.json`:
   ```bash
   autofellowship match --profile workspace/applicant_profile.json --include-ineligible --json
   ```
3. Present results in two clear groups:
   - **Eligible & High-Fit** (with funding value, next deadline, and campus-nomination flags)
   - **Check Borderline Criteria** (clearly calling out what the student must verify on the official portal)
4. Offer to export `workspace/fellowship_deadlines.ics` and draft application packets for their top 2–3 choices.
