"""Format commun à toutes les sources : JobOffer."""
from __future__ import annotations

import hashlib
from dataclasses import dataclass, field


@dataclass
class JobOffer:
    title: str
    url: str
    source: str
    company: str = ""
    location: str = ""
    country: str = ""
    date_posted: str = ""   # AAAA-MM-JJ si connu
    deadline: str = ""      # date limite de candidature
    contract_type: str = ""
    description: str = ""   # texte brut (peut être tronqué)

    # --- Rempli par analyzer.py (étape 2) ; None = pas analysée ---
    relevance_score: int | None = None   # 1 à 5
    domain: str = ""
    job_type: str = ""                   # Poste / Stage / Non précisé
    summary: str = ""
    key_skills: list[str] = field(default_factory=list)
    experience_level: str = ""
    remote: str = ""                     # "Non" / "Full remote" / "Remote restreint" ; "" = non analysée

    @property
    def uid(self) -> str:
        """Identifiant stable = hash de l'URL (sert au dédoublonnage)."""
        return hashlib.sha256(self.url.strip().encode()).hexdigest()[:16]
