"""Mémoire des offres déjà vues (data/seen_jobs.json), clé = JobOffer.uid (hash de l'URL)."""
from __future__ import annotations

import json
import logging
from datetime import date, timedelta
from pathlib import Path

import config
from models import JobOffer

log = logging.getLogger("storage")

KEEP_DAYS = 90  # au-delà, une offre est oubliée (le fichier ne grossit pas indéfiniment)


class SeenStore:
    def __init__(self, path: Path | None = None) -> None:
        self.path = path or config.DATA_DIR / "seen_jobs.json"
        self.seen: dict[str, dict] = {}
        if self.path.exists():
            try:
                data = json.loads(self.path.read_text(encoding="utf-8"))
                self.seen = data if isinstance(data, dict) else {}
            except (json.JSONDecodeError, OSError) as exc:  # fichier abîmé : on repart à zéro
                log.warning("seen_jobs.json illisible (%s) : mémoire réinitialisée", exc)

    def is_seen(self, offer: JobOffer) -> bool:
        return offer.uid in self.seen

    def mark(self, offers: list[JobOffer], today: date | None = None) -> None:
        day = (today or date.today()).isoformat()
        for o in offers:
            self.seen.setdefault(o.uid, {"title": o.title, "url": o.url, "date": day})

    def prune(self, today: date | None = None) -> None:
        limit = ((today or date.today()) - timedelta(days=KEEP_DAYS)).isoformat()
        self.seen = {k: v for k, v in self.seen.items() if v.get("date", "") >= limit}

    def save(self) -> None:
        self.prune()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self.seen, ensure_ascii=False, indent=1, sort_keys=True),
                             encoding="utf-8")
