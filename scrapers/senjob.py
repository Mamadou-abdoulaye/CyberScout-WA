"""Scraper Senjob (senjob.com) — offres Sénégal."""
from __future__ import annotations

import json
import re

from bs4 import BeautifulSoup

import config
from models import JobOffer
from scrapers.base import BaseScraper

LIST_URL = "https://senjob.com/sn/offres-d-emploi.php?page={page}"
MAX_DESCRIPTION = 4000
DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}")


def parse_listing(soup: BeautifulSoup) -> list[JobOffer]:
    """Extrait les offres d'une page de liste.

    On part de chaque lien d'offre (« ..._e_<id>.html ») et on remonte à sa ligne <tr>,
    ce qui couvre à la fois les offres sponsorisées et la liste normale.
    """
    offers: dict[str, JobOffer] = {}
    for link in soup.select('a[href*="_e_"]'):
        url = link["href"].strip()
        if url in offers or not url.endswith(".html"):
            continue
        row = link.find_parent("tr")
        loc = row.select_one(".glyphicon-map-marker") if row else None
        date = DATE_RE.search(row.get_text(" ")) if row else None
        offers[url] = JobOffer(
            title=" ".join(link.get_text().split()),
            url=url,
            source="Senjob",
            location=loc.parent.get_text(strip=True).title() if loc else "",
            country="Sénégal",
            date_posted=date.group(0) if date else "",
        )
    return list(offers.values())


def parse_detail(soup: BeautifulSoup, offer: JobOffer) -> None:
    """Complète l'offre depuis la page de détail : JSON-LD si présent, sinon HTML."""
    if not _parse_jsonld(soup, offer):
        _parse_html(soup, offer)


def _parse_html(soup: BeautifulSoup, offer: JobOffer) -> None:
    """Repli : tableau « Localisation / Type contrat / Expiration » + bloc description."""
    for label in soup.find_all("span"):
        key = label.get_text(strip=True)
        if key not in ("Localisation", "Type contrat", "Expiration"):
            continue
        cell = label.find_parent("td")
        value_td = cell.find_next_sibling("td") if cell else None
        if not value_td:
            continue
        value = " ".join(value_td.get_text(" ").split())
        if key == "Localisation":
            offer.location = value.split("/")[0].strip().title() or offer.location
        elif key == "Type contrat":
            offer.contract_type = value
        else:
            offer.deadline = value
    title = soup.find("span", string=re.compile(r"Description de l.offre"))
    if title:
        container = title.find_parent("td") or title.parent
        text = container.get_text("\n").split(title.get_text(), 1)[-1]
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        offer.description = "\n".join(lines)[:MAX_DESCRIPTION]


def _parse_jsonld(soup: BeautifulSoup, offer: JobOffer) -> bool:
    for script in soup.find_all("script", type="application/ld+json"):
        try:
            # strict=False : Senjob laisse des retours à la ligne bruts dans les chaînes
            data = json.loads(script.string or "", strict=False)
        except json.JSONDecodeError:
            continue
        if not isinstance(data, dict) or data.get("@type") != "JobPosting":
            continue
        org = data.get("hiringOrganization") or {}
        addr = (data.get("jobLocation") or {}).get("address") or {}
        desc_html = data.get("description") or ""
        desc = BeautifulSoup(desc_html, "lxml").get_text("\n")
        desc = "\n".join(line.strip() for line in desc.splitlines() if line.strip())
        offer.company = (org.get("name") or "").strip()
        offer.description = desc[:MAX_DESCRIPTION]
        offer.date_posted = data.get("datePosted") or offer.date_posted
        offer.deadline = (data.get("validThrough") or "")[:10]
        offer.contract_type = data.get("employmentType") or ""
        offer.country = addr.get("addressCountry") or offer.country
        if addr.get("addressLocality"):
            offer.location = addr["addressLocality"].strip().title()
        return True
    return False


class SenjobScraper(BaseScraper):
    name = "senjob"

    def fetch_offers(self) -> list[JobOffer]:
        offers: dict[str, JobOffer] = {}
        for page in range(1, config.SENJOB_MAX_PAGES + 1):
            page_offers = parse_listing(self.get_soup(LIST_URL.format(page=page)))
            self.log.info("page %d : %d offres", page, len(page_offers))
            if not page_offers:
                break
            for o in page_offers:
                offers.setdefault(o.url, o)
        return list(offers.values())

    def enrich(self, offer: JobOffer) -> None:
        parse_detail(self.get_soup(offer.url), offer)
