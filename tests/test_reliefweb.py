from filters import is_relevant
from scrapers.reliefweb import parse_rss


def item(title, countries, cats=("Job",)):
    label = "Countries" if "," in countries else "Country"
    cat_xml = "".join(f"<category>{c}</category>" for c in cats)
    desc = (f'&lt;div class="tag country"&gt;{label}: {countries}&lt;/div&gt;'
            f'&lt;div class="tag source"&gt;Organization: UNICEF&lt;/div&gt;'
            f'&lt;div class="date closing"&gt;Closing date: 22 Nov 2026&lt;/div&gt;'
            f'&lt;p&gt;Missions : gérer le réseau.&lt;/p&gt;')
    return (f"<item><title>{title}</title><link>https://reliefweb.int/job/1/{title[:5]}</link>"
            f"<pubDate>Fri, 06 Nov 2026 10:00:00 +0000</pubDate>{cat_xml}"
            f"<description>{desc}</description></item>")


def rss(*items):
    return "<rss><channel>" + "".join(items) + "</channel></rss>"


def test_parse_and_countries():
    res = parse_rss(rss(
        item("IT Assistant", "Senegal"),
        item("ICT Officer", "Guinea", ("Information and Communications Technology", "Internship")),
        item("Network Engineer", "Mali"),
        item("Director", "India, Kenya, Senegal"),
    ))
    assert [(o.title, ict) for o, ict in res] == [("IT Assistant", False), ("ICT Officer", True)]
    o = res[0][0]
    assert (o.country, o.company, o.deadline, o.date_posted) == ("Sénégal", "UNICEF", "22 Nov 2026", "2026-11-06")
    assert o.description == "Missions : gérer le réseau."
    assert res[1][0].contract_type == "Stage"


def test_english_keywords():
    assert is_relevant("ICT Officer")
    assert is_relevant("Information Security Analyst")
    assert not is_relevant("Security Officer")  # sécurité physique : on laisse de côté
