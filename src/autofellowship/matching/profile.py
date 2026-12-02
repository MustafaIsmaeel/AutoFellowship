"""Load applicant profile (including Master Story Bank & Recommenders) and optional CV."""

from __future__ import annotations

import json
from pathlib import Path

from autofellowship.models import ApplicantProfile


def load_cv_text(cv_path: Path) -> str:
    if not cv_path.is_file():
        raise FileNotFoundError(f"CV file not found: {cv_path}")
    if cv_path.suffix.lower() == ".pdf":
        try:
            from pypdf import PdfReader  # type: ignore[import-not-found]
        except ImportError as exc:
            raise RuntimeError(
                "Reading PDF CVs requires optional dependency 'pypdf'. "
                "Install it with `pip install 'autofellowship[pdf]'` or pass a .md/.txt CV."
            ) from exc
        reader = PdfReader(str(cv_path))
        return "\n".join((page.extract_text() or "") for page in reader.pages).strip()
    return cv_path.read_text(encoding="utf-8", errors="replace").strip()


def load_applicant_profile(
    profile_path: Path,
    *,
    cv_path: Path | None = None,
) -> ApplicantProfile:
    if not profile_path.is_file():
        raise FileNotFoundError(f"Applicant profile not found: {profile_path}")
    raw = json.loads(profile_path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError(f"Profile JSON must be an object: {profile_path}")
    profile = ApplicantProfile.from_dict(raw)
    if cv_path is not None:
        profile.raw_cv_text = load_cv_text(cv_path)
    return profile
