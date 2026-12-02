# AutoFellowship

> **Open-source academic fellowship, scholarship, summer research, and conference travel grant finder, strict eligibility auditor, Story Bank essay drafter, recommender packet builder, and deadline calendar tracker.**

Companion project to [AutoLabMatch](https://github.com/MustafaIsmaeel/AutoLabMatch).

Students lose billions in academic fellowships, summer research stipends, and conference travel grants every year simply because deadlines, citizenship rules, and essay rubrics are scattered across dozens of portals. **AutoFellowship** audits eligibility first (for both US and international students), ranks fellowships against your reusable **Master Story Bank**, generates rubric-aligned essay drafts + recommender brag sheets + unsent `.eml` letter requests, and exports Excel + `.ics` deadline calendars—**always human-in-the-loop (never auto-submits or auto-sends).**

---

## Key Features

| Feature | What It Does |
|---|---|
| **Curated 25+ Fellowship & Grant Catalog** | Includes flagship US & international graduate fellowships (NSF GRFP, NDSEG, DOE CSGF, Hertz, Knight-Hennessy, Gates Cambridge, Fulbright US & Foreign, Soros, GEM, Quad, AAUW, Clarendon Oxford, ETH ESOP, Erasmus Mundus, DAAD, Vanier, MSCA, Google/NVIDIA/Apple PhD), undergraduate awards & summer research (Goldwater, DAAD RISE, Amgen Scholars, NSF REU), and conference travel grants (NeurIPS, ICML, ACL/EMNLP, ACM SIGCHI)—plus `--extra-catalog` for your university's local awards. |
| **Strict Eligibility Auditor** | Separates **Eligible**, **Check Required** (e.g., campus nomination or GPA verification), and **Ineligible** (with exact citizenship/degree/field blockers) so students never waste weeks writing essays for awards they can't win. |
| **Master Story Bank + Fit Scoring** | Write your factual research vision, broader impacts, leadership, and origin stories once—AutoFellowship maps them directly to each fellowship's official rubric (`0–100` explainable fit score). |
| **Essay Drafter + Rubric & Anti-Cliché Verifier** | Provider-agnostic (**Gemini**, **OpenAI**, **Anthropic Claude**, **local Ollama**, **zero-API-key Offline**, or **AI Agent Skills**). Audits word limits, rubric coverage, unresolved `[TODO]` markers, and AI essay clichés. |
| **Recommender Prep Packets & Unsent `.eml` Drafts** | Generates a 1-page **Recommender Brag Sheet** tailored to each fellowship's exact review criteria plus polite draft-only `.eml` request emails (`X-Unsent: 1`). |
| **Excel Tracker + `.ics` Calendar Export** | Syncs `fellowship_tracker.json`, `.csv`, and formatted `.xlsx` (zero dependencies!), and exports `.ics` calendar events with automatic **T-28 day recommender requests** and **T-7 day final polish** reminders. |

---

## Quickstart (CLI Mode)

### 1. Clone & Install

```bash
git clone https://github.com/MustafaIsmaeel/AutoFellowship.git
cd AutoFellowship

# Zero mandatory external dependencies (Python 3.10+)
pip install -e .

# Optional: PDF CV reading
pip install -e ".[pdf]"
```

*(Or run directly without installing via `PYTHONPATH=src python3 -m autofellowship ...`.)*

### 2. Initialize Your Profile & Master Story Bank

```bash
autofellowship init --dir workspace
```

Edit `workspace/applicant_profile.json` with your degree level, citizenship / international status, GPA, reusable Story Bank entries, and recommenders.

### 3. Search or Run Strict Eligibility Audit + Calendar Export (Zero API Keys)

```bash
# Quick search: international-student-eligible awards
autofellowship search --international-only

# Full eligibility audit, fit ranking, Excel tracker & .ics calendar
autofellowship match \
  --profile workspace/applicant_profile.json \
  --tracker workspace/fellowship_tracker.json \
  --ics workspace/fellowship_deadlines.ics
```

Import `workspace/fellowship_deadlines.ics` into Google Calendar, Apple Calendar, or Outlook to get automatic T-28d recommender and T-7d final review reminders.

### 4. Draft Essays & Recommender Packets

Copy `.env.example` to `.env` to use Gemini, OpenAI, Anthropic, or Ollama—or run in free `--provider offline` / AI Agent mode:

```bash
autofellowship draft \
  --matched workspace/matched_fellowships.json \
  --profile workspace/applicant_profile.json \
  --fellowship-id nsf-grfp \
  --out-dir workspace/drafts \
  --tracker workspace/fellowship_tracker.json
```

Outputs in `workspace/drafts/nsf-grfp/`:
- `essay_1_*.md`, `essay_2_*.md` — grounded drafts with inline rubric & word-count audits
- `recommender_packet.md` — 1-page brag sheet tailored to NSF's *Intellectual Merit* & *Broader Impacts*
- `recommender_*.eml` — editable draft request emails for each professor

### 5. Re-Verify After Editing & Track Letters

```bash
# Re-check word count, rubric criteria, clichés, and remaining [TODO]s
autofellowship verify \
  --essay workspace/drafts/nsf-grfp/essay_1_personal-relevant-background-and.md \
  --fellowship-id nsf-grfp \
  --prompt-index 1

# Track recommendation letters & status
autofellowship tracker --mark nsf-grfp recommenders_requested --letters 2
autofellowship tracker --upcoming --days 60
```

---

## Quickstart (AI Agent Skills Mode — Zero API Keys!)

Drop [`skills/`](skills/) into **Antigravity**, **Claude Code**, **Codex**, or **Cursor**:

- [`skills/autofellowship/SKILL.md`](skills/autofellowship/SKILL.md) — full end-to-end fellowship discovery, eligibility audit, Story Bank drafting, verification, and deadline tracking
- [`skills/fellowship-finder/SKILL.md`](skills/fellowship-finder/SKILL.md) — fast US & international fellowship/travel grant search & eligibility filtering
- [`skills/essay-coach/SKILL.md`](skills/essay-coach/SKILL.md) — agent-native essay drafting & rubric verification
- [`skills/autofellowship/references/essay-rubrics.md`](skills/autofellowship/references/essay-rubrics.md) — winning essay structure & anti-cliché rules
- [`skills/autofellowship/references/recommender-guide.md`](skills/autofellowship/references/recommender-guide.md) — 4-week recommender timeline & brag-sheet checklist

---

## Supported AI Providers (`.env`)

| Provider | `AUTOFELLOWSHIP_LLM_PROVIDER` | Required Env Var | Default Model |
|---|---|---|---|
| **Google Gemini** | `gemini` | `GEMINI_API_KEY` | `gemini-2.5-flash` |
| **OpenAI** | `openai` | `OPENAI_API_KEY` | `gpt-4o-mini` |
| **Anthropic Claude** | `anthropic` | `ANTHROPIC_API_KEY` | `claude-3-5-sonnet-latest` |
| **Local Ollama (Free)** | `ollama` | `OLLAMA_BASE_URL` | `llama3.1` |
| **Offline Blueprints (Free)** | `offline` | *(none)* | `deterministic-blueprint` |

---

## Running Tests

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

## Contributing & License

Pull requests adding new scholarships, regional fellowships, university awards, or conference travel grants to [`src/autofellowship/data/fellowships.json`](src/autofellowship/data/fellowships.json) are warmly welcomed! See [`CONTRIBUTING.md`](CONTRIBUTING.md).

MIT License — see [`LICENSE`](LICENSE).
