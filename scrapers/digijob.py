"""Scraper DigiJob Guinée (digijobguinee.com) — offres Guinée.

Site Next.js : les pages de liste /emplois?page=N sont rendues côté serveur (10 offres par page).
On reste sur les pages publiques (pas d'appel direct à leur base Supabase).
Détail : JSON-LD JobPosting (description, date limite). La description n'est parfois qu'un lien
vers un PDF -> Claude se base alors sur le titre.
"""
from __future__ import annotations

import json
import re

from bs4 import BeautifulSoup

import config
import filters
from models import JobOffer
from scrapers.base import BaseScraper

BASE_URL = "https://www.digijobguinee.com"
LIST_URL = BASE_URL + "/emplois?page={page}"
MAX_DESCRIPTION = 4000
ICT_DOMAIN = "Technologies & Numérique"
JOB_HREF_RE = re.compile(r"^/emplois/.+-\d{10,}$")   # /emplois/<slug>-<identifiant>
DATE_RE = re.compile(r"(\d{2})/(\d{2})/(\d{4})")


def _text(el) -> str:
    return " ".join(el.get_text(" ").split()) if el else ""


def _card_of(link):
    """Remonte du lien d'offre jusqu'à sa carte (le plus grand bloc ne contenant que cette offre)."""
    card = link
    while card.parent is not None:
        hrefs = {a["href"] for a in card.parent.select('a[href^="/emplois/"]') if JOB_HREF_RE.match(a["href"])}
        if len(hrefs) > 1:
            break
        card = card.parent
    return card


def parse_listing(soup: BeautifulSoup) -> list[tuple[JobOffer, str, bool]]:
    """Renvoie (offre, domaine DigiJob, expirée ?) pour chaque carte."""
    results, seen = [], set()
    for h3 in soup.select('a[href^="/emplois/"] h3'):
        href = h3.find_parent("a")["href"]
        if not JOB_HREF_RE.match(href) or href in seen:
            continue
        seen.add(href)
        card = _card_of(h3.find_parent("a"))
        # Entreprise : le lien texte (l'autre lien /organismes/ est le logo, ou sa lettre de repli).
        company = next((_text(a) for a in card.select('a[href^="/organismes/"]')
                        if not a.find(["img", "div", "span"]) and _text(a)), "")
        domain_link = card.select_one('a[href^="/domaines/"]')
        domain = _text(domain_link)
        # Ville / contrat / statut / date : seulement dans la ligne d'infos (évite le badge « À la une »).
        meta = domain_link.parent if domain_link else card
        location = contract = date = ""
        expired = False
        for span in meta.find_all("span", recursive=False):
            txt = _text(span)
            if not txt:
                continue
            if DATE_RE.fullmatch(txt):
                d, m, y = DATE_RE.fullmatch(txt).groups()
                date = f"{y}-{m}-{d}"
            elif "expir" in txt.lower():
                expired = True
            elif "restant" in txt.lower():
                continue
            elif span.find("svg") and not location:
                location = txt
            elif not span.find("svg") and not contract:
                contract = txt
        offer = JobOffer(
            title=_text(h3),
            url=BASE_URL + href,
            source="DigiJob Guinée",
            company=company,
            location=location,
            country="Guinée",
            date_posted=date,
            contract_type=contract,
        )
        results.append((offer, domain, expired))
    return results


def parse_detail(soup: BeautifulSoup, offer: JobOffer) -> None:
    for script in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(script.string or "", strict=False)
        except json.JSONDecodeError:
            continue
        if not isinstance(data, dict) or data.get("@type") != "JobPosting":
            continue
        desc = BeautifulSoup(data.get("description") or "", "lxml").get_text("\n")
        offer.description = "\n".join(l.strip() for l in desc.splitlines() if l.strip())[:MAX_DESCRIPTION]
        offer.deadline = (data.get("validThrough") or "")[:10]
        offer.company = offer.company or ((data.get("hiringOrganization") or {}).get("name") or "").strip()
        return


class DigiJobScraper(BaseScraper):
    name = "digijob"

    def __init__(self) -> None:
        super().__init__()
        self._ict_urls: set[str] = set()

    def fetch_offers(self) -> list[JobOffer]:
        offers: dict[str, JobOffer] = {}
        expired = 0
        for page in range(1, config.DIGIJOB_MAX_PAGES + 1):
            results = parse_listing(self.get_soup(LIST_URL.format(page=page)))
            self.log.info("page %d : %d offres", page, len(results))
            if not results:
                break
            for offer, domain, is_expired in results:
                if is_expired:
                    expired += 1
                    continue
                offers.setdefault(offer.url, offer)
                if domain == ICT_DOMAIN:
                    self._ict_urls.add(offer.url)
        self.log.info("%d offres expirées ignorées", expired)
        return list(offers.values())

    def is_relevant(self, offer: JobOffer) -> bool:
        """Titre, ou domaine DigiJob « Technologies & Numérique »."""
        return offer.url in self._ict_urls or filters.is_relevant(offer.title)

    def enrich(self, offer: JobOffer) -> None:
        parse_detail(self.get_soup(offer.url), offer)
