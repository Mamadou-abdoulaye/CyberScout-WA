"""Classe BaseScraper commune à toutes les sources."""
from __future__ import annotations

import logging
import time
from abc import ABC, abstractmethod

import httpx
from bs4 import BeautifulSoup

import config
import filters
from models import JobOffer


class BaseScraper(ABC):
    """Une source = une sous-classe.

    - fetch_offers() : offres « légères » depuis les pages de liste (titre, URL...).
    - enrich(offer)  : complète une offre (description, entreprise...) depuis sa page.
      Appelé seulement pour les offres qui passent le pré-filtre.
    """

    name: str = "base"

    def __init__(self) -> None:
        self.log = logging.getLogger(f"scraper.{self.name}")
        self.client = httpx.Client(
            headers={"User-Agent": config.USER_AGENT, "Accept-Language": "fr-FR,fr;q=0.9"},
            timeout=config.HTTP_TIMEOUT,
            follow_redirects=True,
        )
        self._last_request = 0.0

    def _get(self, url: str, allow_status: tuple[int, ...] = (), **params) -> httpx.Response:
        """GET poli (délai entre requêtes). allow_status : codes d'erreur à accepter quand même."""
        wait = config.REQUEST_DELAY - (time.monotonic() - self._last_request)
        if wait > 0:
            time.sleep(wait)
        resp = self.client.get(url, params=params or None)
        self._last_request = time.monotonic()
        if resp.status_code not in allow_status:
            resp.raise_for_status()
        return resp

    def get_soup(self, url: str) -> BeautifulSoup:
        return BeautifulSoup(self._get(url).text, "lxml")

    def get_json(self, url: str, **params):
        return self._get(url, **params).json()

    def is_relevant(self, offer: JobOffer) -> bool:
        """Pré-filtre. Par défaut sur le titre ; une source peut le redéfinir."""
        return filters.is_relevant(offer.title)

    @abstractmethod
    def fetch_offers(self) -> list[JobOffer]: ...

    def enrich(self, offer: JobOffer) -> None:
        """Par défaut : rien à compléter."""

    def close(self) -> None:
        self.client.close()
