"""Scraper ReliefWeb (reliefweb.int) — offres ONU / ONG au Sénégal et en Guinée, via le flux RSS.

L'API officielle exige un « appname » approuvé (403 sinon) : le flux RSS public suffit
(20 offres max par flux, largement assez une fois filtré sur nos deux pays).
"""
from __future__ import annotations

import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime

from bs4 import BeautifulSoup

import filters
from models import JobOffer
from scrapers.base import BaseScraper

RSS_URL = "https://reliefweb.int/jobs/rss.xml"
SEARCH = 'country.exact:"Senegal" OR country.exact:"Guinea"'
MAX_DESCRIPTION = 4000

# Décision utilisateur (2026-11-09) : Guinée/Sénégal SEULEMENT, offres multi-pays écartées.
COUNTRIES = {"Senegal": "Sénégal", "Guinea": "Guinée"}
ICT_CATEGORY = "Information and Communications Technology"


def _tag(soup: BeautifulSoup, css: str) -> str:
    """Valeur d'une étiquette « Country: X » / « Closing date: Y » (texte après les deux-points)."""
    el = soup.select_one(css)
    return el.get_text(" ", strip=True).split(":", 1)[-1].strip() if el else ""


def parse_rss(xml_text: str) -> list[tuple[JobOffer, bool]]:
    """Renvoie (offre, est_dans_la_catégorie_ICT) pour chaque offre Sénégal/Guinée."""
    results = []
    for item in ET.fromstring(xml_text).iter("item"):
        soup = BeautifulSoup(item.findtext("description") or "", "lxml")
        countries = [c.strip() for c in _tag(soup, "div.tag.country").split(",") if c.strip()]
        if not countries or not set(countries) <= COUNTRIES.keys():
            continue
        categories = [c.text or "" for c in item.findall("category")]
        company = _tag(soup, "div.tag.source")
        deadline = _tag(soup, "div.date.closing")
        for el in soup.select("div.tag, div.date"):
            el.decompose()  # il ne reste que le texte de l'offre
        try:
            posted = parsedate_to_datetime(item.findtext("pubDate")).date().isoformat()
        except (TypeError, ValueError):
            posted = ""
        country = " / ".join(COUNTRIES[c] for c in countries)
        offer = JobOffer(
            title=" ".join((item.findtext("title") or "").split()),
            url=(item.findtext("link") or "").strip(),
            source="ReliefWeb",
            company=company,
            location=country,
            country=country,
            date_posted=posted,
            deadline=deadline,
            contract_type="Stage" if "Internship" in categories else "",
            description=" ".join(soup.get_text(" ").split())[:MAX_DESCRIPTION],
        )
        results.append((offer, ICT_CATEGORY in categories))
    return results


class ReliefWebScraper(BaseScraper):
    name = "reliefweb"

    def __init__(self) -> None:
        super().__init__()
        self._ict_urls: set[str] = set()

    def fetch_offers(self) -> list[JobOffer]:
        results = parse_rss(self._get(RSS_URL, search=SEARCH).text)
        self._ict_urls = {o.url for o, ict in results if ict}
        return [o for o, _ in results]

    def is_relevant(self, offer: JobOffer) -> bool:
        """Titre (souvent en anglais), ou catégorie ReliefWeb « ICT »."""
        return offer.url in self._ict_urls or filters.is_relevant(offer.title)
