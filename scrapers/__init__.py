"""Registre des scrapers. Ajouter chaque nouvelle source ici."""
from scrapers.digijob import DigiJobScraper
from scrapers.emploidakar import EmploiDakarScraper
from scrapers.reliefweb import ReliefWebScraper
from scrapers.senjob import SenjobScraper
from scrapers.yabara import YabaraScraper

SCRAPERS = [
    SenjobScraper,
    EmploiDakarScraper,
    YabaraScraper,
    ReliefWebScraper,
    DigiJobScraper,
]
