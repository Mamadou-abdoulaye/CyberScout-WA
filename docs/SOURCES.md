# Sources d'offres

Statut : ✅ vérifié (scraper OK) · 🔎 à vérifier (existe ? scrapable ? offres IT ?) · ❌ abandonné

À chaque vérification : noter la méthode (HTML / flux RSS / API), et si une page de recherche par mot-clé existe.

## Sénégal
| Site | URL | Statut | Notes |
|---|---|---|---|
| Senjob | senjob.com | ✅ | HTML, 3 pages de liste + page détail (JSON-LD). Panne passagère le 2026-11-06 |
| EmploiDakar | emploidakar.com | ✅ | WP Job Manager : AJAX `/jm-ajax/get_listings/` (répond 404 MAIS renvoie le JSON ; API REST bloquée par Cloudflare). 2 pages x 50 (~8 jours, ~12 offres/jour). Détail : `.job_description` + JSON-LD (validThrough) |
| Emploi Sénégal | emploisenegal.com | 🔎 | |
| Expat-Dakar (emploi) | expat-dakar.com | ❌ abandonné | 403 depuis GitHub Actions (bloque les datacenters) + beaucoup de bruit ; remplacé par LinkedIn (2026-11-06) |
| Novojob | novojob.com | ❌ abandonné | 2026-11-09 : seulement 3 offres actives au Sénégal (JSON `?layout=search&tmpl=dynamic&start=N` -> total=3), pas de Guinée (pays : BJ, CI, SN, TG). À revoir si le volume Sénégal augmente |

## Guinée
| Site | URL | Statut | Notes |
|---|---|---|---|
| DigiJob Guinée | digijobguinee.com | ✅ | Next.js, pages `/emplois?page=N` rendues serveur (10/page, 3 pages). Pas d'appel direct à leur Supabase. Pré-filtre : titre ou domaine « Technologies & Numérique ». Détail : JSON-LD (description parfois = lien PDF seul). Faible volume (~8 offres actives) |
| GuinéeEmploi / JobInGuinea | à trouver | 🔎 | URL exacte à confirmer |
| Yabara | yabara.net | ✅ | API WordPress `/wp-json/wp/v2/posts` (texte complet, 1 requête). Surtout Mali + Guinée ; on garde Guinée/Sénégal seuls (catégories 7 et 10). Titres génériques « X POSTES » -> pré-filtre sur le texte (mots-clés forts). ~5 % d'offres en image seule (illisibles) |

## Régional / international (couvrent le Sénégal et la Guinée)
| Site | URL | Statut | Notes |
|---|---|---|---|
| ReliefWeb Jobs | reliefweb.int/jobs | ✅ | Flux RSS `/jobs/rss.xml?search=country.exact:"Senegal" OR ...` (l'API exige un appname approuvé -> 403). Mono-pays SN/GN seulement. Pré-filtre : titre (mots-clés anglais ajoutés) ou catégorie « ICT ». Peu d'offres IT (surtout RH/finance) |
| UN Careers | careers.un.org | 🔎 | postes ONU, souvent IT/sécurité |
| Impactpool | impactpool.org | 🔎 | ONU / organisations internationales |
| Emploi.ci / Educarriere | emploi.ci, educarriere.ci | 🔎 | Côte d'Ivoire, utile pour « sous-région » |

## Pages carrières d'entreprises (télécoms / banques = gros recruteurs en cyber & réseaux)
| Entreprise | Statut | Notes |
|---|---|---|
| Sonatel / Orange Sénégal | 🔎 | |
| Orange Guinée, MTN Guinée | 🔎 | |
| Yas (ex-Free Sénégal), Expresso | 🔎 | |
| Wave | 🔎 | fintech, recrute en sécurité |
| Banques (Ecobank, Société Générale, BOA…) | 🔎 | |

## LinkedIn (étape 6)
| Méthode | Statut | Notes |
|---|---|---|
| Apify — posts publics par mot-clé, sans cookies | 🔎 | choisir l'acteur, vérifier le prix par résultat |

## Idées de l'utilisateur
(ajouter ici les sites trouvés)
