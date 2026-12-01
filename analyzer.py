"""Analyse et notation de chaque offre par Claude (sortie JSON structurée)."""
from __future__ import annotations

import logging
from typing import Literal

import anthropic
from pydantic import BaseModel

import config
from models import JobOffer

log = logging.getLogger("analyzer")

SYSTEM_PROMPT = """Tu es un assistant de veille emploi pour un candidat basé en Afrique de l'Ouest \
(Sénégal, Guinée). Profil : étudiant en Master 2, diplômé cette année, SANS expérience professionnelle \
hors stages. Il cherche un stage de fin d'études, un stage de pré-embauche ou un premier emploi \
(junior / débutant) dans ces domaines :
- Cybersécurité / Sécurité des systèmes d'information (SOC, pentest, GRC, RSSI, audit sécurité...)
- Réseaux & Télécoms (administration réseau, ingénierie télécom, NOC, fibre...)
- DevSecOps / DevOps / Cloud
- Administration systèmes & gouvernance IT (sysadmin, infrastructure, DSI, ITIL, audit SI...)

Tu reçois une offre d'emploi. Analyse-la et remplis le JSON demandé, en français.

relevance_score se calcule en DEUX temps.

1) Note de domaine :
5 = cœur de cible (ex. analyste SOC, ingénieur sécurité, ingénieur réseaux & sécurité)
4 = très pertinent (ex. administrateur systèmes/réseaux, ingénieur DevOps, technicien télécom)
3 = pertinent mais partiel (ex. support IT / helpdesk, chef de projet IT, poste IT avec une part sécurité/réseau)
2 = lien faible (ex. poste IT sans rapport : développeur web pur, data, contrôle de gestion IT)
1 = hors sujet (le mot-clé est trompeur : « réseau commercial », « infrastructure » routière/financière...)

2) Plafond selon l'accessibilité pour un jeune diplômé (relevance_score = min(note de domaine, plafond)) :
- stage, stage de pré-embauche, alternance, junior, débutant, jeune diplômé, 0 à 2 ans : pas de plafond (5)
- niveau d'expérience non précisé : plafond 4
- environ 3 à 4 ans demandés, ou intitulé « confirmé » : plafond 3
- 5 ans et plus, senior, expert, manager, chef de service, responsable d'équipe, directeur, DSI, RSSI : plafond 2
Une offre accessible dans le cœur de cible (ex. stage analyste SOC) vaut donc 5, \
alors qu'un directeur télécom avec 10 ans d'expérience vaut 2.

Télétravail (champ remote) :
- "Full remote" : 100 % télétravail ET ouvert à un candidat résidant au Sénégal ou en Guinée \
(monde entier, Afrique, EMEA, ou aucune restriction de pays mentionnée).
- "Remote restreint" : télétravail réservé aux résidents d'autres pays ou fuseaux (ex. « USA only », \
« UE uniquement », « must be based in Kenya ») -> le candidat ne peut pas postuler : relevance_score = 1.
- "Non" : présentiel ou hybride. Attention : « remote areas / zones reculées » n'est PAS du télétravail.
Le plafond d'accessibilité (expérience) s'applique aussi aux offres remote.

Offres à plusieurs postes (« X recrute 11 postes ») : note le poste le PLUS FAVORABLE au candidat \
(domaine et accessibilité) et cite-le dans le summary.

Règles :
- domain : "Cybersécurité", "Réseaux & Télécoms", "DevSecOps / Cloud", "Systèmes & Gouvernance IT" ou "Autre".
- job_type : "Stage" si c'est un stage/stagiaire/alternance, "Poste" sinon, "Non précisé" si impossible à dire.
- company : nom de l'entreprise qui recrute (ou le cabinet), chaîne vide si inconnu.
- summary : 2 à 3 phrases factuelles (missions principales + profil). Pas de formules creuses.
- key_skills : 3 à 8 compétences/technos demandées, courtes.
- experience_level : ex. "Stage", "Débutant", "2-3 ans", "5 ans et +", chaîne vide si non précisé.
- deadline : date limite de candidature si mentionnée dans le texte, sinon chaîne vide.
N'invente rien : si une information est absente, laisse la chaîne vide."""


class JobAnalysis(BaseModel):
    relevance_score: Literal[1, 2, 3, 4, 5]
    domain: Literal["Cybersécurité", "Réseaux & Télécoms", "DevSecOps / Cloud",
                    "Systèmes & Gouvernance IT", "Autre"]
    job_type: Literal["Poste", "Stage", "Non précisé"]
    company: str
    summary: str
    key_skills: list[str]
    experience_level: str
    remote: Literal["Non", "Full remote", "Remote restreint"]
    deadline: str


def _offer_text(offer: JobOffer) -> str:
    parts = [
        f"Titre : {offer.title}",
        f"Entreprise (si connue) : {offer.company or '?'}",
        f"Lieu : {offer.location or '?'} ({offer.country or '?'})",
        f"Type de contrat (site) : {offer.contract_type or '?'}",
        f"Date limite (site) : {offer.deadline or '?'}",
        "",
        "Description :",
        offer.description or "(non disponible : se baser sur le titre)",
    ]
    return "\n".join(parts)


class Analyzer:
    def __init__(self, client: anthropic.Anthropic | None = None) -> None:
        self.client = client or anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY)
        self.input_tokens = 0
        self.output_tokens = 0

    def analyze(self, offer: JobOffer) -> bool:
        """Remplit les champs d'analyse de l'offre. Renvoie False si l'analyse a échoué."""
        try:
            response = self.client.messages.parse(
                model=config.CLAUDE_MODEL,
                max_tokens=config.CLAUDE_MAX_TOKENS,
                output_config={"effort": config.CLAUDE_EFFORT},
                system=SYSTEM_PROMPT,
                messages=[{"role": "user", "content": _offer_text(offer)}],
                output_format=JobAnalysis,
            )
        except anthropic.AuthenticationError:
            raise  # clé invalide : inutile de continuer offre par offre
        except anthropic.APIError as exc:
            log.warning("Analyse impossible pour %s : %s", offer.url, exc)
            return False

        self.input_tokens += response.usage.input_tokens
        self.output_tokens += response.usage.output_tokens

        result = response.parsed_output
        if response.stop_reason != "end_turn" or result is None:
            log.warning("Réponse inexploitable (%s) pour %s", response.stop_reason, offer.url)
            return False

        offer.relevance_score = result.relevance_score
        offer.domain = result.domain
        offer.job_type = result.job_type
        offer.summary = result.summary.strip()
        offer.key_skills = [s.strip() for s in result.key_skills if s.strip()]
        offer.experience_level = result.experience_level.strip()
        offer.remote = result.remote
        offer.company = offer.company or result.company.strip()
        offer.deadline = offer.deadline or result.deadline.strip()
        return True

    def cost_usd(self) -> float:
        # Tarifs Haiku 5.5 : 0,10 $ / 0,50 $ par million de tokens (entrée / sortie)
        return self.input_tokens * 0.10 / 1e6 + self.output_tokens * 0.50 / 1e6
