"""Scraper EmploiDakar (emploidakar.com) — offres Sénégal.

Site WordPress + plugin WP Job Manager :
- liste : endpoint AJAX du plugin (/jm-ajax/get_listings/), JSON contenant le HTML des offres.
  Il répond avec un code 404 tout en renvoyant les données -> accepté explicitement.
  (L'API REST /wp-json/wp/v2/job-listings est bloquée par Cloudflare.)
- détail : description dans .job_description, date limite dans le JSON-LD (validThrough).
"""
from __future__ import annotations

import json

from bs4 import BeautifulSoup

import config
from models import JobOffer
from scrapers.base import BaseScraper

LIST_URL = "https://www.emploidakar.com/jm-ajax/get_listings/"
MAX_DESCRIPTION = 4000


def _text(el) -> str:
    return " ".join(el.get_text(" ").split()) if el else ""


def parse_listing(html: str) -> list[JobOffer]:
    offers = []
    for li in BeautifulSoup(html or "", "lxml").select("li.job_listing"):
        link = li.select_one("a[href]")
        title = li.select_one(".position h3")
        if not link or not title:
            continue
        date = li.select_one("time[datetime]")
        offers.append(JobOffer(
            title=_text(title),
            url=link["href"].strip(),
            source="EmploiDakar",
            company=_text(li.select_one(".company")),
            location=_text(li.select_one(".location")),
            country="Sénégal",
            date_posted=date["datetime"][:10] if date else "",
            contract_type=_text(li.select_one(".job-type")),
        ))
    return offers


def parse_detail(soup: BeautifulSoup, offer: JobOffer) -> None:
    desc = soup.select_one(".job_description")
    if desc:
        lines = (line.strip() for line in desc.get_text("\n").splitlines())
        offer.description = "\n".join(line for line in lines if line)[:MAX_DESCRIPTION]
    for script in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(script.string or "", strict=False)
        except json.JSONDecodeError:
            continue
        if isinstance(data, dict) and data.get("@type") == "JobPosting":
            offer.deadline = (data.get("validThrough") or "")[:10]
            if not offer.company:
                offer.company = ((data.get("hiringOrganization") or {}).get("name") or "").strip()
            break


class EmploiDakarScraper(BaseScraper):
    name = "emploidakar"

    def fetch_offers(self) -> list[JobOffer]:
        offers: dict[str, JobOffer] = {}
        for page in range(1, config.EMPLOIDAKAR_MAX_PAGES + 1):
            resp = self._get(LIST_URL, allow_status=(404,), per_page=50, page=page,
                             orderby="date", order="DESC")
            data = resp.json()  # lève une erreur si ce n'est pas du JSON (vraie panne)
            page_offers = parse_listing(data.get("html", ""))
            self.log.info("page %d : %d offres", page, len(page_offers))
            for o in page_offers:
                offers.setdefault(o.url, o)
            if not page_offers or page >= data.get("max_num_pages", 1):
                break
        return list(offers.values())

    def enrich(self, offer: JobOffer) -> None:
        parse_detail(self.get_soup(offer.url), offer)
