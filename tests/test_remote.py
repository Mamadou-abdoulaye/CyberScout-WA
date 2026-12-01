from models import JobOffer
from notifier import build_html, region_of


def test_full_remote_gets_own_section():
    assert region_of(JobOffer("t", "u", "s", country="Sénégal", remote="Full remote")) == "Remote"


def test_non_remote_unchanged():
    # Comportement d'avant : non analysée (""), « Non » ou « Remote restreint » -> classement par pays
    for remote in ("", "Non", "Remote restreint"):
        assert region_of(JobOffer("t", "u", "s", country="Sénégal", remote=remote)) == "Sénégal"
        assert region_of(JobOffer("t", "u", "s", location="Conakry", remote=remote)) == "Guinée"


def test_email_badge_and_section():
    offers = [
        JobOffer("Analyste SOC", "u1", "s", country="Sénégal", relevance_score=5, remote="Non"),
        JobOffer("Cloud Engineer", "u2", "s", relevance_score=4, remote="Full remote"),
    ]
    html = build_html(offers)
    assert "🌍 REMOTE" in html and html.count("🌍 REMOTE") == 1
    assert html.index("Sénégal") < html.index("Remote")
