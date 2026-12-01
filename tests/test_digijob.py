from bs4 import BeautifulSoup

from models import JobOffer
from scrapers.digijob import DigiJobScraper, parse_detail, parse_listing


def card(slug, title, domain, status, date="26/10/2026", contract="CDI"):
    return f"""<div class="group"><a href="/organismes/ist"><div aria-label="IST"><span>I</span></div></a><div>
<div><span><svg></svg>À la une</span></div><a href="/emplois/{slug}"><h3>{title}</h3></a><a href="/organismes/ist">IST de Mamou</a>
<a href="/emplois/{slug}">Voir</a>
<div><a href="/domaines/x">{domain}</a><span><svg></svg>Mamou</span>
<span>{contract}</span><span><svg></svg>{status}</span><span><svg></svg>{date}</span></div></div></div>"""


PAGE = "<main>" + "".join([
    card("admin-sys-1793007474860", "Administrateur Système", "Technologies &amp; Numérique", "16j restants"),
    card("chauffeur-1792605985071", "Chauffeur", "Transport", "Offre expirée", contract="CDD"),
    card("assistant-it-1792605985999", "Assistant polyvalent", "Technologies &amp; Numérique", "3j restants"),
]) + "</main>"


def test_parse_listing():
    res = parse_listing(BeautifulSoup(PAGE, "lxml"))
    assert len(res) == 3
    o, domain, expired = res[0]
    assert o.url == "https://www.digijobguinee.com/emplois/admin-sys-1793007474860"
    assert (o.title, o.company, o.location, o.contract_type, o.date_posted) == (
        "Administrateur Système", "IST de Mamou", "Mamou", "CDI", "2026-10-26")
    assert domain == "Technologies & Numérique" and not expired
    assert res[1][2] is True                 # expirée
    assert res[1][0].contract_type == "CDD"


def test_prefilter_ict_domain():
    s = DigiJobScraper.__new__(DigiJobScraper)
    s._ict_urls = {"https://www.digijobguinee.com/emplois/assistant-it-1792605985999"}
    res = [o for o, _, _ in parse_listing(BeautifulSoup(PAGE, "lxml"))]
    assert s.is_relevant(res[0])             # titre
    assert not s.is_relevant(res[1])         # chauffeur
    assert s.is_relevant(res[2])             # titre neutre mais domaine IT


def test_parse_detail():
    html = """<script type="application/ld+json">{"@type":"JobPosting","description":"<p>Gérer le réseau</p><p>Linux</p>",
    "validThrough":"2026-11-25T23:59:59","hiringOrganization":{"name":"IST de Mamou"}}</script>"""
    o = JobOffer("t", "u", "DigiJob Guinée")
    parse_detail(BeautifulSoup(html, "lxml"), o)
    assert (o.description, o.deadline, o.company) == ("Gérer le réseau\nLinux", "2026-11-25", "IST de Mamou")
