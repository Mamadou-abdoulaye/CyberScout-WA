from bs4 import BeautifulSoup

from filters import is_relevant
from models import JobOffer
from notifier import region_of
from scrapers.senjob import parse_detail, parse_listing


def test_keywords():
    assert is_relevant("Ingénieur Réseaux et Télécoms")
    assert is_relevant("Stage - Analyste SOC")
    assert is_relevant("Responsable Sécurité des SI (RSSI)")
    assert is_relevant("Administrateur Systèmes Linux")
    assert not is_relevant("Assistant(e) Comptable")
    assert not is_relevant("Chargé de la société civile")  # "soc" ne doit pas matcher "société"


LISTING = """<table><tr class="leadsCycleBg rollover">
<td><span class="green_text_normal">2026-11-03</span></td>
<td><div><a href="https://senjob.com/sn/jobseekers/ingenieur-reseaux_e_1.html"> Ingénieur  Réseaux</a></div></td>
<td><span class="glyphicon glyphicon-map-marker"></span>  dakar  </td>
</tr></table>"""

DETAIL = """<script type="application/ld+json">
{ "@type" : "JobPosting", "title" : "Ingénieur Réseaux",
  "description" : "<p>Ligne 1 <br />
Ligne 2</p>",
  "datePosted" : "2026-10-27", "validThrough" : "2026-11-15T00:00",
  "employmentType" : "FULL_TIME",
  "hiringOrganization" : {"name" : "ACME Télécom"},
  "jobLocation": {"address": {"addressLocality": "dakar", "addressCountry": "Sénégal"}} }
</script>"""


def test_senjob_parsing():
    offers = parse_listing(BeautifulSoup(LISTING, "lxml"))
    assert len(offers) == 1
    o = offers[0]
    assert o.title == "Ingénieur Réseaux" and o.location == "Dakar" and o.date_posted == "2026-11-03"
    parse_detail(BeautifulSoup(DETAIL, "lxml"), o)
    assert o.company == "ACME Télécom"
    assert o.deadline == "2026-11-15"
    assert o.description == "Ligne 1\nLigne 2"


def test_region():
    assert region_of(JobOffer("t", "u", "s", country="Sénégal")) == "Sénégal"
    assert region_of(JobOffer("t", "u", "s", location="Conakry")) == "Guinée"
    assert region_of(JobOffer("t", "u", "s", location="Abidjan")) == "Régional"


DETAIL_HTML = """<table><tr>
<td><span>Localisation</span></td><td>Dakar /
Sénégal </td></tr><tr>
<td><span>Type contrat</span></td><td><strong> CDD </strong></td></tr><tr>
<td><span>Expiration</span></td><td>16&nbsp;Novembre&nbsp;2026</td></tr>
<tr><td><span>Description de l'offre</span> <br /><p>ACME recrute<br />Missions</p></td></tr></table>"""


def test_senjob_detail_html_fallback():
    o = JobOffer("t", "u", "Senjob")
    parse_detail(BeautifulSoup(DETAIL_HTML, "lxml"), o)
    assert (o.location, o.contract_type, o.deadline) == ("Dakar", "CDD", "16 Novembre 2026")
    assert o.description == "ACME recrute\nMissions"
