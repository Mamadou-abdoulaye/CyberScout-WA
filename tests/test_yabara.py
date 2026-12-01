from filters import is_relevant, is_strongly_relevant
from scrapers.yabara import YabaraScraper, is_generic_title, parse_posts


def post(title, cats, content="<p>Détails</p>"):
    return {"link": "https://yabara.net/x/", "date": "2026-11-08T16:33:35",
            "categories": cats, "title": {"rendered": title}, "content": {"rendered": content}}


def test_countries_guinee_senegal_only():
    offers = parse_posts([
        post("A RECRUTE TECHNICIEN H/F", [7]),           # Guinée -> gardé
        post("B RECRUTE TECHNICIEN H/F", [10]),          # Sénégal -> gardé
        post("C RECRUTE TECHNICIEN H/F", [6]),           # Mali -> écarté
        post("D RECRUTE TECHNICIEN H/F", [7, 6, 8]),     # multi-pays -> écarté
    ])
    assert [o.country for o in offers] == ["Guinée", "Sénégal"]
    assert offers[0].company == "A"
    assert offers[0].date_posted == "2026-11-08"
    assert offers[0].source == "Yabara"


def test_html_entities_and_text():
    [o] = parse_posts([post("ORANGE GUIN&Eacute;E RECRUTE&nbsp;03 POSTES", [7],
                            "<p>Profil :</p><ul><li>Linux</li></ul>")])
    assert o.title == "ORANGE GUINÉE RECRUTE 03 POSTES"
    assert o.description == "Profil : Linux"


def test_generic_title():
    assert is_generic_title("HIGH NETWORK SOLUTIONS RECRUTE 11 POSTES H/F")
    assert is_generic_title("RECRUTEMENT DE PLUSIEURS POSTES H/F")
    assert is_generic_title("APPEL À CANDIDATURES – UNION EUROPÉENNE")
    assert not is_generic_title("ORABANK GUINEE RECRUTE AGENT BACK OFFICE H/F")


def test_prefilter():
    s = YabaraScraper.__new__(YabaraScraper)  # pas besoin de client HTTP
    [titre, multi_ok, multi_bruit, simple_bruit] = parse_posts([
        post("CABINET ICR RECRUTE DIRECTEUR TELECOM ET RESEAUX H/F", [7]),
        post("NIAKO RECRUTE 10 POSTES H/F", [7], "<p>Expert en cybersécurité, Linux</p>"),
        post("BMCG RECRUTE 06 POSTES H/F", [7], "<p>Animer nos réseaux sociaux si besoin</p>"),
        post("ORABANK RECRUTE AGENT BACK OFFICE H/F", [7], "<p>Maîtrise de Linux</p>"),
    ])
    assert s.is_relevant(titre)
    assert s.is_relevant(multi_ok)
    assert not s.is_relevant(multi_bruit)     # « réseaux sociaux », « si »
    assert not s.is_relevant(simple_bruit)    # titre précis non IT : on ne lit pas le texte


def test_si_conjonction_not_keyword():
    assert not is_relevant("Assistant si nécessaire")
    assert is_relevant("Responsable Sécurité des SI")
    assert not is_strongly_relevant("Gérer les réseaux sociaux de l'entreprise")
