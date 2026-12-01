from bs4 import BeautifulSoup

from models import JobOffer
from scrapers.emploidakar import parse_detail, parse_listing

LISTING = """<li class="post-1 job_listing type-job_listing job-type-cdi">
<a href="https://www.emploidakar.com/offre-demploi/sicpa-admin-sys/">
<div class="position"><h3>Administrateur  Systèmes</h3><div class="company"><strong>SICPA</strong></div></div>
<div class="location">Dakar, Sénégal</div>
<ul class="meta"><li class="job-type cdi">CDI</li>
<li class="date"><time datetime="2026-11-08">Publié le 8 novembre 2026</time></li></ul>
</a></li>
<li class="no_job_listings_found">Aucune offre</li>"""

DETAIL = """<div class="job_description"><p>Rôle :</p><ul><li>Administrer Linux</li></ul></div>
<script type="application/ld+json">{"@type":"JobPosting","validThrough":"2026-11-15T23:59:59+00:00",
"hiringOrganization":{"name":"SICPA"},"jobLocation":{"address":"Dakar, Sénégal"}}</script>"""


def test_parse_listing():
    [o] = parse_listing(LISTING)
    assert o.title == "Administrateur Systèmes"
    assert o.url == "https://www.emploidakar.com/offre-demploi/sicpa-admin-sys/"
    assert (o.company, o.location, o.contract_type, o.date_posted) == ("SICPA", "Dakar, Sénégal", "CDI", "2026-11-08")
    assert o.source == "EmploiDakar" and o.country == "Sénégal"


def test_parse_detail():
    o = JobOffer(title="x", url="u", source="EmploiDakar")
    parse_detail(BeautifulSoup(DETAIL, "lxml"), o)
    assert o.description == "Rôle :\nAdministrer Linux"
    assert o.deadline == "2026-11-15"
    assert o.company == "SICPA"
