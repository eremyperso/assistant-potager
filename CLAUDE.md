# CLAUDE.md

Guide pour Claude Code sur ce dépôt. Ce fichier est chargé à CHAQUE appel : il
ne porte que l'essentiel. Le détail vit dans `docs/domaines/` (lu à la demande)
et dans les `CLAUDE.md` de sous-dossiers (chargés quand on y travaille).

## Langue

Toujours répondre en français, quelle que soit la langue utilisée dans les messages.

## Efficacité de contexte (s'applique à toute session)

- **Chercher avant de lire** : `grep -n` / Glob d'abord, puis lecture des seules
  plages utiles. Ne jamais lire un fichier de plus de 300 lignes en entier sans
  raison explicite.
- **Tests ciblés** pendant le développement ; la suite complète une seule fois en
  fin de QA, en `-q`, sortie filtrée sur `FAILED|ERROR|passed|failed`.
- **Une US = une session** (`/clear` entre deux US) ; `/compact` si la session s'allonge.
- **Fiche de domaine avant le code** : la table de `docs/domaines/README.md` dit
  quelle fiche lire selon le fichier touché. Une seule fiche par US, en général.
- Les sorties volumineuses (diff complet, `git log` long, rapports HTML) restent
  dans le terminal ou un fichier, pas dans le contexte.

## Carnet de travail (NON NÉGOCIABLE, toute session)

Le suivi vit dans **`docs/CARNET_DE_TRAVAIL.md`**, par US : étapes avant la suite de l'implémentation, points et
actions ouverts, vérifications en cours, arbitrages attendus, pense-bêtes.

1. **Le lire** à la reprise d'un chantier, et dès que le porteur demande où l'on en est, quoi faire ensuite ou ce qui
   reste : répondre d'après lui, vérifié contre le dépôt.
2. **Le mettre à jour de sa propre initiative**, sans attendre qu'on le demande, à chaque avancée : étape franchie,
   mesure faite (chiffres, volume), verdict de relecture, défaut ou piste découverts, décision du porteur, commit.
3. Chaque élément nouveau est classé : **à traiter maintenant** (sous son US), **à décider ou vérifier** (`[?]`),
   **plus tard** (proposer une US, sinon un pense-bête 💡). Ne rien laisser seulement dans la conversation.
4. **Terminer toute synthèse d'étape** par ce qu'il reste à faire avant de passer à la suite.
5. Rester court : une ligne par point, le détail dans les documents liés. Marquer ce qui n'est pas vérifié.
6. **Mise en page en deux parties (porteur d'abord)** :
   - En tête, **« L'ESSENTIEL »** : 60 lignes au plus, lisible sans rien ouvrir d'autre. Un tableau « Où on en est »
     (sujet, état, prochain pas), puis 🔴 bloquants, 🟠 à décider par le porteur, 🟡 à vérifier à l'écran ou sur
     Telegram, ⚪ plus tard, et l'état du dépôt (non poussé, non commité).
   - En dessous, **« VUE AGENT IA »** : le détail par US, classé, pour la reprise de contexte.
   - À **chaque mise à jour du carnet**, mettre à jour L'ESSENTIEL dans la même foulée : un point résolu en sort, un
     point nouveau y entre dans sa catégorie. Une ligne par point, en français courant (pas de numéros d'échanges ni de
     chemins de fichiers : ils restent dans la vue agent). Ne jamais écrire dans L'ESSENTIEL ce qui n'est pas vérifié
     comme un fait : le marquer « à vérifier ».
   - L'ESSENTIEL n'est jamais archivé ; seule la vue agent l'est.
7. Archivage automatique du carnet de travail

Le suivi actif est conservé dans **`docs/CARNET_DE_TRAVAIL.md`** et les archives dans **`docs/CARNET_HISTORIQUE.md`**.

**Conditions d'archivage**

Une section du carnet de travail est automatiquement archivée lorsque les deux conditions suivantes sont réunies :

- **Ancienneté :** la date de référence de la section, c'est-à-dire la date la plus récente qui y est mentionnée (sous-sections comprises), remonte à strictement plus de 7 jours.
- **Clôture complète :** toutes les sous-actions, questions, vérifications et décisions associées sont traitées et clôturées. Aucun élément ouvert (`[ ]`, `[~]`, `[?]`) ne doit subsister. Un reste à faire écrit en texte libre, sans case à cocher, compte comme un élément ouvert. Un 💡 encore valable est déplacé dans « Pense-bêtes » avant archivage.

**Traitement automatique**

Dès que ces conditions sont réunies :

    1. Copier l'intégralité de la section dans `docs/CARNET_HISTORIQUE.md`, sans perte ni modification des informations.
    2. Conserver les références de l'US, les dates, décisions, résultats et éventuels liens documentaires.
    3. Ajouter la date d'archivage et un identifiant unique permettant de retrouver la section.
    4. Remplacer la section d'origine dans `docs/CARNET_DE_TRAVAIL.md` par **une seule ligne de synthèse**, indiquant :
      - La référence de l'US.
      - La date de clôture.
      - Un résumé du résultat obtenu.
      - Un lien direct vers la section correspondante du carnet historique.

**Exemple de ligne conservée**

`US-012 | Clôturée le 08/12/2026 | Implémentation et vérifications terminées | [détail](CARNET_HISTORIQUE.md#us-012)`

**Règles de sécurité**

- Ne jamais archiver une section contenant des actions, questions ou arbitrages non résolus.
- Ne supprimer les détails du carnet actif qu'après confirmation de leur recopie complète dans l'historique.
- Ne jamais créer de doublon lors des archivages successifs.
- Conserver les archives de manière permanente, sans suppression automatique.
- Ne jamais lire `docs/CARNET_HISTORIQUE.md` en entier : recherche ciblée uniquement.
- Vérifier les conditions d'archivage à chaque mise à jour du carnet et à chaque reprise de chantier.
- Une section archivée nécessitant de nouveaux travaux doit donner lieu à une nouvelle entrée active, avec un lien vers son historique.
- En cas de date absente ou de statut ambigu, ne pas archiver et signaler le point à vérifier (`[?]`).

**Principe :** le carnet de travail présente l'état actuel et les prochaines actions, tandis que le carnet historique conserve la traçabilité exhaustive des travaux terminés.

## Règles d'exécution des agents (NON NÉGOCIABLES)

Ces règles s'appliquent à chaque invocation d'un agent défini dans `.claude/agents/` (appel : `@agent-<nom>`, ex. `@agent-orchestrateur-us-jira US-066` ; liste via `/agents`).

1. **Lire le fichier agent avant toute action** : avant d'exécuter le rôle d'un
   sous-agent, lire intégralement son fichier `.claude/agents/<nom>.md`.
2. **Patch Notes Writer — checklist obligatoire** : à l'étape Documentation, les
   deux fichiers suivants DOIVENT être modifiés sans exception :
   - `PATCH_NOTES.md` — nouvelle entrée insérée EN HAUT
   - `VERSION` — numéro incrémenté selon SemVer (PATCH / MINOR / MAJOR)
3. **Confirmation d'étape** : après chaque étape de l'Orchestrateur, indiquer
   explicitement « Étape X terminée » avec les fichiers modifiés.

## Corpus de connaissance — définition de terminé (NON NÉGOCIABLE)

Règle US-099 / CA9 : une évolution fonctionnelle qui rend une fiche de
`data/connaissance/` fausse impose la mise à jour de cette fiche **dans la même
livraison**, comme une migration. Avant de livrer un changement de comportement :

1. lire la table « ce qui rend une fiche fausse » de `data/connaissance/doc_app/README.md`
   (elle se lit à l'envers : *je touche à ceci, donc je relis cette fiche*) ;
2. corriger la ou les fiches dans le même commit ;
3. `pytest tests/test_us099_corpus_fonctionnement.py` doit rester vert.

Le corpus agronomique (`data/connaissance/agronomie/`, US-140) a sa propre table
dans son `README.md` ; ce qui le périme est un **retour de terrain**, et
`pytest tests/test_us140_corpus_agronomique.py` doit rester vert.

## Compagnon et mesure de G2 (NON NÉGOCIABLE, depuis le 02/12/2026)

Plan et raisons : `docs/EPIC 20 - COMPAGNON CLIENT DES CAPACITES/RAPPORT_AUDIT.md` et le carnet.

1. Ne jamais corriger un cas du jeu d'évaluation par une règle, une expression régulière ou une réponse écrite
   déclenchée par la formulation d'une phrase. Les expressions régulières restent permises sur une forme fixe
   (commande « /plan », texte exact d'un bouton) et pour des contrôles de structure en sortie.
2. Aucune phrase de `tests/corpus/jeu_evaluation_compagnon.json` dans les tests unitaires du compagnon : des phrases de son cru.
3. Aucun appel payant (compagnon ou juge) sans accord écrit du porteur ; `--dry-run` d'abord, volume et coût annoncés.
   `--dry-run`, `--simule` et les tests unitaires sont toujours permis.
4. Chaque mesure porte son commit (`ETAT_CODE.json`) ; on ne compare que des mesures aux mêmes attendus et au même juge.
5. G2 ne touche ni aux écritures (US-344, US-345) ni aux cas B13 et B15 (G3) ; objectif et périmètre sont au porteur.
6. Si une tâche semble exiger une règle sur une phrase pour réussir : s'arrêter et le signaler au porteur.
7. Les 40 phrases nouvelles écrites par une autre personne ne se lisent ni ne se copient avant la mesure finale.

## Pull requests (NON NÉGOCIABLE)

Toute description de PR qui livre au moins une US DOIT se terminer par :

```markdown
## Jira US
**US-XXX** : PIA-YY
```

une ligne par US livrée. Il n'existe aucun fichier local de correspondance : la
clé se retrouve en interrogeant Jira via le MCP Atlassian
(`searchJiraIssuesUsingJql`, projet `PIA`, `summary` contenant `US-XXX`).
Ne jamais inventer une clé, ne jamais omettre la section.

## Vue d'ensemble

**Assistant Potager** : carnet de potager intelligent pour jardiniers amateurs.
Un bot Telegram (voix / texte) et une API FastAPI servant une PWA React, sur
PostgreSQL, avec Groq (LLM + Whisper) pour l'analyse du langage. Flux central :
le jardinier dicte un geste → JSON structuré → `Evenement` rattaché à une `Parcelle`.

```
app/
  bot/          bot Telegram, un module par domaine   → python -m app.bot
  api/main.py   API FastAPI                            → uvicorn app.api.main:app
  services/     couche métier partagée (seule à toucher la base)
  config.py     configuration lue depuis .env.{APP_ENV} (racine du dépôt)
database/       modèles SQLAlchemy, session, tenant_scope
llm/            passerelle Groq, routeur règles-first, parseur déterministe, RAG
utils/          utilitaires (actions, dates, météo, TTS, stock)
data/           référentiel structuré (JSON) et corpus de connaissance (Markdown)
migrations/     SQL manuel, v2 → v48, rollback_vN.sql depuis v16
tests/          pytest, SQLite en mémoire
tools/          import, ingestion, mesures, purge, suivi Jira
tests_conv/     scénarios Markdown joués sur Telegram (Telethon) → python -m tests_conv
scripts/        update_dev.ps1 (env dev), deploy.sh (repli manuel)
infra/          unités systemd ; .github/workflows/ : déploiement dev et prod
frontend/       dashboard React (Vite)
docs/domaines/  notes de conception par domaine — à lire avant de modifier un module
```

## Commandes de base

```powershell
.\.venv\Scripts\Activate.ps1          # venv du projet (PowerShell est le shell par défaut)
$env:APP_ENV = "dev"

python -m app.bot                                              # bot Telegram (pas de --reload)
uvicorn app.api.main:app --host 0.0.0.0 --port 8000 --reload   # API + frontend buildé
.\.venv\Scripts\python.exe -m uvicorn app.api.main:app --port 8000 --reload   # si Activate.ps1 est bloqué

pytest tests/                                     # suite complète (SQLite, sans PostgreSQL)
pytest tests/test_us006_renommer_parcelle.py      # un fichier
pytest tests/ -k "nom_du_test"                    # un test
python -m tests_conv validate                     # scénarios conversationnels (voir docs/domaines/tests-conversationnels.md)

psql -d potager -f migrations/migration_v48.sql   # dernière migration
.\scripts\update_dev.ps1                          # pull + deps + migrations + corpus ; -SkipPull, -Force
```

`VAR=val cmd` ne fonctionne pas en PowerShell ; `python` et `uvicorn` viennent du
venv, pas du PATH global. Frontend : voir `frontend/CLAUDE.md`.

## Environnement

Copier `.env.example` en `.env.dev` (ou `.env.prod`) à la racine : `APP_ENV`,
`TELEGRAM_BOT_TOKEN`, `GROQ_API_KEY`, `DATABASE_URL`, `JWT_SECRET`. `app/config.py`
charge `.env.{APP_ENV}` depuis le répertoire courant, sinon depuis la racine.
Les réglages sans redéploiement (`RAG_*`, `PREDIAGNOSTIC_*`, `CALENDRIER_ZONE_DEFAUT`,
modèles Groq par type d'appel) y sont documentés en commentaire.

## Déploiement

Prod : push sur `main` → `.github/workflows/deploy.yml` (Scaleway, `/opt/potager-prod`,
services `potager-prod` et `potager-prod-bot`). Dev distant : push sur `dev` →
`deploy-dev.yml` (`/opt/potager-dev`, port 8001). Les unités systemd de `infra/`
sont réinstallées à chaque déploiement : un changement de point d'entrée se fait
là, et se vérifie par `tests/test_us005_deploiement.py`. Runbook :
`docs/RUNBOOK/RUNBOOK_DEPLOIEMENT_PRODUCTION.md`.

## Conventions

- **Français partout** : commentaires, noms, prompts, messages utilisateur.
- Logger centralisé `log = logging.getLogger("potager")` ; docstrings référencent
  l'US `[US-001]` ; type hints Python 3.9+ (`dict[str, X]`).
- Normalisation d'un nom de parcelle : `strip().lower()` + `unidecode()` + retrait
  des espaces et tirets.
- Aucune logique métier dans les handlers (bot ou API) ; aucun `db.query` direct
  hors `app/services/` (test US-041) ; tout appel modèle via `llm.passerelle`.
- Frontend : breakpoints Tailwind pour la page, container queries pour les
  composants (règle non négociable, détail dans `frontend/CLAUDE.md`).

## Dépendances externes

FFmpeg (voix Telegram, dégradé si absent), Open-Meteo (météo, sans clé), Groq
(`GROQ_MODEL`, `GROQ_WHISPER_MODEL` dans `.env`).
