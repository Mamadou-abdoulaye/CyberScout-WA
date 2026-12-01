"""Orchestrateur : scrape -> filtre -> dédoublonnage -> analyse Claude -> e-mail."""
from __future__ import annotations

import argparse
import logging
import sys
from datetime import date

import anthropic

import config
from analyzer import Analyzer
from models import JobOffer
from notifier import build_html, send_email
from scrapers import SCRAPERS
from storage import SeenStore

log = logging.getLogger("main")


def collect(store: SeenStore) -> tuple[list[JobOffer], list[str], list[dict]]:
    """Lance chaque scraper isolément : une source qui plante ne bloque pas les autres.

    Les offres déjà vues sont écartées AVANT la page détail et l'analyse (zéro coût).
    """
    kept: list[JobOffer] = []
    errors: list[str] = []
    stats: list[dict] = []  # bilan par source, affiché en bas de l'e-mail
    for cls in SCRAPERS:
        scraper = cls()
        stat = {"name": scraper.name, "ok": False, "scanned": 0, "relevant": 0, "new": 0}
        stats.append(stat)
        try:
            offers = scraper.fetch_offers()
            relevant = [o for o in offers if scraper.is_relevant(o)]
            new = [o for o in relevant if not store.is_seen(o)]
            log.info("%s : %d offres, %d après pré-filtre, %d nouvelles",
                     scraper.name, len(offers), len(relevant), len(new))
            stat.update(ok=True, scanned=len(offers), relevant=len(relevant), new=len(new))
            relevant = new
            for o in relevant:
                try:
                    scraper.enrich(o)
                except Exception as exc:  # une page détail en échec : on garde l'offre légère
                    log.warning("%s : détail impossible pour %s (%s)", scraper.name, o.url, exc)
            kept.extend(relevant)
        except Exception:
            log.exception("Source %s en échec", scraper.name)
            errors.append(scraper.name)
        finally:
            scraper.close()
    return kept, errors, stats


def analyze(offers: list[JobOffer], errors: list[str]) -> tuple[list[JobOffer], float | None]:
    """Note chaque offre avec Claude et ne garde que celles >= MIN_RELEVANCE_SCORE.

    Une offre dont l'analyse échoue est gardée (non notée) plutôt que perdue.
    """
    if not config.ANTHROPIC_API_KEY:
        log.warning("ANTHROPIC_API_KEY absente : offres envoyées sans analyse Claude")
        return offers, None
    analyzer = Analyzer()
    try:
        for o in offers:
            analyzer.analyze(o)
    except anthropic.AuthenticationError:
        log.error("Clé ANTHROPIC_API_KEY refusée : offres envoyées sans analyse")
        errors.append("analyse Claude (clé invalide)")
        return offers, None
    log.info("Claude : %d tokens entrée, %d sortie, coût ≈ %.4f $",
             analyzer.input_tokens, analyzer.output_tokens, analyzer.cost_usd())
    for o in offers:
        if o.relevance_score is not None and o.relevance_score < config.MIN_RELEVANCE_SCORE:
            log.info("Écartée (note %d) : %s", o.relevance_score, o.title)
    kept = [o for o in offers
            if o.relevance_score is None or o.relevance_score >= config.MIN_RELEVANCE_SCORE]
    kept.sort(key=lambda o: o.relevance_score or 0, reverse=True)
    return kept, analyzer.cost_usd()


def main() -> int:
    parser = argparse.ArgumentParser(description="CyberScout-WA — veille emploi")
    parser.add_argument("--dry-run", action="store_true",
                        help="n'envoie pas l'e-mail, écrit data/preview.html")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

    store = SeenStore()
    candidates, errors, stats = collect(store)
    offers, cost = analyze(candidates, errors)
    html = build_html(offers, errors, stats, cost)

    if args.dry_run:
        out = config.DATA_DIR / "preview.html"
        out.write_text(html, encoding="utf-8")
        log.info("Aperçu écrit dans %s (%d offres)", out, len(offers))
        return 0

    if offers:
        subject = f"CyberScout-WA — {len(offers)} offre(s) — {date.today():%d/%m/%Y}"
    else:  # e-mail gardé exprès : il prouve que le bot a tourné
        state = "⚠️ source(s) en erreur" if errors else "✅ bot OK"
        subject = f"CyberScout-WA — 0 nouvelle offre ({state}) — {date.today():%d/%m/%Y}"
    send_email(subject, html)
    # Mémorisé seulement après envoi réussi (toutes les candidates, même notées < seuil,
    # pour ne pas repayer leur analyse demain). En --dry-run, la mémoire n'est pas modifiée.
    store.mark(candidates)
    store.save()
    log.info("Mémoire : %d offres connues", len(store.seen))
    return 0


if __name__ == "__main__":
    sys.exit(main())
