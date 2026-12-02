---
name: essay-coach
description: Draft, revise, and audit fellowship personal statements, research proposals, travel grant statements, and recommender brag sheets strictly grounded in an applicant's Master Story Bank and verified against official word limits and rubrics.
---

# Fellowship Essay Coach Skill

Use this skill when a student already picked a target fellowship and wants to draft or polish their essays and recommender packet.

## Workflow

1. Read `workspace/applicant_profile.json` and `../autofellowship/references/essay-rubrics.md`.
2. Inspect the fellowship's official prompts and rubric criteria via `autofellowship search <id> --json`.
3. Map each rubric criterion to a real block from `story_bank` (never fabricate credentials or stories).
4. Draft or edit `workspace/drafts/<id>/essay_*.md` and `recommender_packet.md`.
5. Run `autofellowship verify --essay <path> --fellowship-id <id> --prompt-index <n>` and iterate until word count, rubric coverage, zero clichés, and zero `[TODO]` items all pass.
