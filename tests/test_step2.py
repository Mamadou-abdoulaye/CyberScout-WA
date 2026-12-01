from types import SimpleNamespace

from analyzer import Analyzer, JobAnalysis
from models import JobOffer
from notifier import build_html


def fake_client(result, stop_reason="end_turn"):
    def parse(**kwargs):
        assert kwargs["output_format"] is JobAnalysis
        assert "Ingénieur Réseaux" in kwargs["messages"][0]["content"]
        return SimpleNamespace(parsed_output=result, stop_reason=stop_reason,
                               usage=SimpleNamespace(input_tokens=1000, output_tokens=200))
    return SimpleNamespace(messages=SimpleNamespace(parse=parse))


RESULT = JobAnalysis(relevance_score=5, domain="Réseaux & Télécoms", job_type="Stage",
                     company="ACME", summary="Résumé.", key_skills=["Cisco", " ", "Fortinet"],
                     experience_level="Débutant", remote="Non", deadline="2026-11-30")


def test_analyze_fills_offer():
    o = JobOffer("Ingénieur Réseaux", "u", "Senjob", deadline="16 Novembre 2026")
    a = Analyzer(client=fake_client(RESULT))
    assert a.analyze(o)
    assert (o.relevance_score, o.job_type, o.company) == (5, "Stage", "ACME")
    assert o.key_skills == ["Cisco", "Fortinet"]
    assert o.deadline == "16 Novembre 2026"  # la date du site prime sur celle de Claude
    assert round(a.cost_usd(), 6) == 0.0002


def test_analyze_refusal_is_failure():
    o = JobOffer("Ingénieur Réseaux", "u", "Senjob")
    assert not Analyzer(client=fake_client(None, "refusal")).analyze(o)
    assert o.relevance_score is None


def test_email_shows_analysis():
    o = JobOffer("Ingénieur Réseaux", "u", "Senjob", country="Sénégal", relevance_score=4,
                 job_type="Stage", domain="Réseaux & Télécoms", summary="Résumé court.",
                 key_skills=["Cisco"])
    html = build_html([o])
    assert "★★★★☆" in html and "STAGE" in html and "Résumé court." in html and "Cisco" in html
