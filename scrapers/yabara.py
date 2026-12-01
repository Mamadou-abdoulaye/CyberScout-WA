"""Scraper Yabara (yabara.net) — offres Guinée / Sénégal via l'API WordPress publique."""
from __future__ import annotations

import re

from bs4 import BeautifulSoup

import config
import filters
from models import JobOffer
from scrapers.base import BaseScraper

API_URL = "https://yabara.net/wp-json/wp/v2/posts"
MAX_DESCRIPTION = 4000

# Catégories WordPress = pays. On ne garde que les offres publiées UNIQUEMENT
# pour la Guinée et/ou le Sénégal (décision utilisateur, 2026-11-09) :
# une offre « Guinée + Mali + Niger » est écartée.
COUNTRIES = {7: "Guinée", 10: "Sénégal"}

# Titre générique : le détail des postes n'est que dans le texte.
GENERIC_TITLE_RE = re.compile(
    r"\b\d+\s+postes?\b|plusieurs (postes|profils|stagiaires)|appel a (candidatures?|manifestation)"
    r"|recrutement de plusieurs|avis de recrutement"
)
COMPANY_RE = re.compile(r"^(.*?)\s+recrute\b", re.IGNORECASE)


def _text(html: str) -> str:
    return " ".join(BeautifulSoup(html or "", "lxml").get_text(" ").split())


def parse_posts(posts: list[dict]) -> list[JobOffer]:
    """Convertit la réponse de l'API WordPress en JobOffer (Guinée/Sénégal seulement)."""
    offers = []
    for post in posts:
        cats = set(post.get("categories") or [])
        if not cats or not cats <= COUNTRIES.keys():
            continue
        title = _text(post["title"]["rendered"])
        company = COMPANY_RE.match(title)
        country = " / ".join(COUNTRIES[c] for c in sorted(cats))
        offers.append(JobOffer(
            title=title,
            url=post["link"],
            source="Yabara",
            company=company.group(1).strip().title() if company else "",
            location=country,
            country=country,
            date_posted=(post.get("date") or "")[:10],
            description=_text(post["content"]["rendered"])[:MAX_DESCRIPTION],
        ))
    return offers


def is_generic_title(title: str) -> bool:
    return GENERIC_TITLE_RE.search(filters.normalize(title)) is not None


class YabaraScraper(BaseScraper):
    name = "yabara"

    def fetch_offers(self) -> list[JobOffer]:
        posts = self.get_json(
            API_URL,
            per_page=config.YABARA_MAX_POSTS,
            categories=",".join(map(str, COUNTRIES)),
            _fields="link,title,date,categories,content",
        )
        offers = parse_posts(posts)
        self.log.info("%d publications lues, %d Guinée/Sénégal", len(posts), len(offers))
        return offers

    def is_relevant(self, offer: JobOffer) -> bool:
        """Titre ; si le titre est générique (« X RECRUTE 11 POSTES »), texte avec mots-clés forts."""
        if filters.is_relevant(offer.title):
            return True
        return is_generic_title(offer.title) and filters.is_strongly_relevant(offer.description)

    # enrich() : rien à faire, l'API donne déjà le texte complet.
