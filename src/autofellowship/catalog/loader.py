"""Load and filter built-in and custom fellowship catalogs."""

from __future__ import annotations

import json
from importlib import resources
from pathlib import Path

from autofellowship.models import Fellowship


def load_catalog(extra_paths: list[Path] | None = None) -> list[Fellowship]:
    """Load the bundled fellowship database plus any user-supplied JSON catalogs."""
    by_id: dict[str, Fellowship] = {}

    bundled = resources.files("autofellowship.data").joinpath("fellowships.json")
    raw = json.loads(bundled.read_text(encoding="utf-8"))
    for item in raw:
        f = Fellowship.from_dict(item)
        if f.fellowship_id:
            by_id[f.fellowship_id] = f

    for extra in extra_paths or []:
        if not extra.is_file():
            raise FileNotFoundError(f"Custom catalog file not found: {extra}")
        custom_raw = json.loads(extra.read_text(encoding="utf-8"))
        items = custom_raw.get("fellowships") if isinstance(custom_raw, dict) else custom_raw
        for item in items or []:
            f = Fellowship.from_dict(item)
            if f.fellowship_id:
                by_id[f.fellowship_id] = f

    return list(by_id.values())


def filter_catalog(
    fellowships: list[Fellowship],
    *,
    query: str = "",
    category: str = "",
    degree: str = "",
    citizenship: str = "",
    field: str = "",
    international_friendly: bool = False,
) -> list[Fellowship]:
    """Filter fellowships by keyword, category, degree level, citizenship, or field."""
    q = query.strip().lower()
    cat = category.strip().lower()
    deg = degree.strip().lower()
    cit = citizenship.strip().lower()
    fld = field.strip().lower()

    results: list[Fellowship] = []
    for f in fellowships:
        if cat and f.category.lower() != cat:
            continue
        if deg and deg not in [d.lower() for d in f.degree_levels]:
            continue
        if international_friendly:
            cits_lower = {c.lower() for c in f.citizenship}
            if "any" not in cits_lower and "international" not in cits_lower:
                continue
        if cit:
            cits_lower = {c.lower() for c in f.citizenship}
            if "any" not in cits_lower and cit not in cits_lower:
                if not (cit == "international" and "international" in cits_lower):
                    continue
        if fld:
            fields_lower = {x.lower() for x in f.fields}
            if "any" not in fields_lower and fld not in fields_lower:
                if not (fld == "cs_ai" and "stem" in fields_lower):
                    continue
        if q:
            blob = " ".join(
                [f.name, f.sponsor, f.summary, f.funding_summary, " ".join(f.tags), " ".join(f.host_countries)]
            ).lower()
            if not all(part in blob for part in q.split()):
                continue
        results.append(f)
    return results
