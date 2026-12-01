from datetime import date

from models import JobOffer
from storage import KEEP_DAYS, SeenStore


def _offer(url: str) -> JobOffer:
    return JobOffer(title="Analyste SOC", url=url, source="test")


def test_mark_save_reload(tmp_path):
    path = tmp_path / "seen.json"
    store = SeenStore(path)
    a, b = _offer("https://x/1"), _offer("https://x/2")
    assert not store.is_seen(a)
    store.mark([a])
    store.save()
    reloaded = SeenStore(path)
    assert reloaded.is_seen(a) and not reloaded.is_seen(b)


def test_same_url_same_uid(tmp_path):
    store = SeenStore(tmp_path / "seen.json")
    store.mark([_offer("https://x/1")])
    assert store.is_seen(_offer(" https://x/1 "))


def test_prune_old_entries(tmp_path):
    store = SeenStore(tmp_path / "seen.json")
    store.mark([_offer("https://old")], today=date(2026, 1, 1))
    store.mark([_offer("https://new")], today=date(2026, 11, 1))
    store.prune(today=date(2026, 11, 6))
    assert store.is_seen(_offer("https://new")) and not store.is_seen(_offer("https://old"))
    assert KEEP_DAYS < 309


def test_corrupted_file(tmp_path):
    path = tmp_path / "seen.json"
    path.write_text("{pas du json")
    assert SeenStore(path).seen == {}


def test_list_file_is_accepted(tmp_path):
    path = tmp_path / "seen.json"
    path.write_text("[]")
    store = SeenStore(path)
    store.mark([_offer("https://x/1")])
    store.save()
    assert SeenStore(path).is_seen(_offer("https://x/1"))
