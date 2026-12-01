"""Génération et envoi de l'e-mail HTML récapitulatif."""
from __future__ import annotations

import logging
import smtplib
import ssl
from datetime import date
from email.message import EmailMessage

from jinja2 import Environment, FileSystemLoader, select_autoescape

import config
from filters import normalize
from models import JobOffer

log = logging.getLogger("notifier")

REGIONS = ["Sénégal", "Guinée", "Régional", "Remote"]

_env = Environment(
    loader=FileSystemLoader(config.TEMPLATES_DIR),
    autoescape=select_autoescape(["html"]),
)


def region_of(offer: JobOffer) -> str:
    if offer.remote == "Full remote":
        return "Remote"
    where = normalize(f"{offer.country} {offer.location}")
    if "guinee" in where or "conakry" in where:
        return "Guinée"
    if "senegal" in where or "dakar" in where:
        return "Sénégal"
    return "Régional"


def build_html(offers: list[JobOffer], sources_errors: list[str] | None = None,
               stats: list[dict] | None = None, cost: float | None = None) -> str:
    groups = {r: [o for o in offers if region_of(o) == r] for r in REGIONS}
    return _env.get_template("email.html").render(
        today=date.today().strftime("%d/%m/%Y"),
        total=len(offers),
        groups=groups,
        errors=sources_errors or [],
        stats=stats or [],
        cost=cost,
    )


def send_email(subject: str, html: str) -> None:
    missing = [n for n in ("EMAIL_SENDER", "EMAIL_PASSWORD", "EMAIL_RECEIVER")
               if not getattr(config, n)]
    if missing:
        raise RuntimeError(f"Variables manquantes : {', '.join(missing)}")

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = f"CyberScout-WA <{config.EMAIL_SENDER}>"
    msg["To"] = config.EMAIL_RECEIVER
    msg.set_content("Ce message est au format HTML. Ouvrez-le dans un client compatible.")
    msg.add_alternative(html, subtype="html")

    with smtplib.SMTP_SSL(config.SMTP_HOST, config.SMTP_PORT,
                          context=ssl.create_default_context()) as smtp:
        smtp.login(config.EMAIL_SENDER, config.EMAIL_PASSWORD)
        smtp.send_message(msg)
    log.info("E-mail envoyé à %s", config.EMAIL_RECEIVER)
