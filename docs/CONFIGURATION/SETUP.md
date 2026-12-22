# SETUP.md


## Project Overview

**Assistant Potager** is an intelligent gardening tracker for amateur gardeners. It combines:
- A **Telegram Bot** (`app/bot/`, `python -m app.bot`) for voice/text command input
- A **FastAPI REST API** (`app/api/main.py`, `uvicorn app.api.main:app`) serving a Progressive Web App
- **PostgreSQL** for event storage
- **Groq LLM** (Llama 3.3-70b + Whisper) for natural language parsing and analytics

The core flow: user dictates a gardening event → Groq extracts structured JSON → normalized and stored as an `Evenement` linked to a `Parcelle`.

## Commands

```bash
# Install dependencies
pip install -r requirements.txt

# Run tests (uses SQLite in-memory, no PostgreSQL needed)
pytest tests/
pytest tests/test_us006_renommer_parcelle.py   # single test file
pytest tests/ -k "test_name"                   # single test by name

# Apply latest database migration
psql -d potager -f migrations/migration_v12.sql
```

### Lancer le bot Telegram et l'API en local (PowerShell, Windows)

Le shell par défaut est PowerShell, pas bash — `VAR=val cmd` ne fonctionne pas, et
`uvicorn`/`python` doivent venir du venv du projet (`.venv/`), pas du PATH global.

```powershell
cd "C:\Users\eremy\OneDrive - SQLI\Documents\GitHub\assistant-potager"
.\.venv\Scripts\Activate.ps1          # active le venv pour la session courante
$env:APP_ENV = "dev"                  # reste actif pour tout le terminal, une seule fois

# Bot Telegram — pas de --reload possible, il faut arrêter (Ctrl+C) et relancer
# manuellement à chaque modification de app/bot/ / llm/ / app/config.py
python -m app.bot

# API FastAPI (http://localhost:8000) — sert aussi le frontend buildé (frontend/dist)
# --reload recharge automatiquement à chaque modification de fichier Python
uvicorn app.api.main:app --host 0.0.0.0 --port 8000 --reload
# NB: app/api/main.py n'a pas de bloc __main__ — il faut passer par uvicorn.

# Si Activate.ps1 est bloqué par la politique d'exécution PowerShell, contourner via :
.\.venv\Scripts\python.exe -m uvicorn app.api.main:app --host 0.0.0.0 --port 8000 --reload
```

### Mettre à jour le frontend si l'interface change

Le dashboard React (`frontend/`, Vite) peut tourner de deux façons :

```powershell
# Mode dev — hot reload instantané, pointe sur l'API via frontend/.env.local (VITE_API_URL)
cd frontend
npm install        # une seule fois / après changement de dépendances
npm run dev        # http://localhost:3000

# Mode "comme en prod" — l'API FastAPI sert le build statique
cd frontend
npm run build       # génère frontend/dist
# puis (re)démarrer l'API pour qu'elle serve le nouveau build :
cd ..
uvicorn app.api.main:app --host 0.0.0.0 --port 8000 --reload
```

`app/api/main.py` sert `frontend/dist` (sans build React, aucune page n'est servie ; `static/` est retiré, US-274) —
toute modification de l'UI nécessite un `npm run build` avant de se refléter via l'API,
le mode `npm run dev` (port 3000) suffit pour itérer rapidement sans rebuild.

### Redéployer l'environnement dev local (pull + deps + migrations)

```powershell
.\scripts\update_dev.ps1
.\scripts\update_dev.ps1 -SkipPull   # depuis un hook git
.\scripts\update_dev.ps1 -Force      # tout rejouer
```

## Environment Setup

Copy `.env.example` to `.env.dev` and fill in:
- `APP_ENV` — `dev` or `prod`
- `TELEGRAM_BOT_TOKEN`
- `GROQ_API_KEY`
- `DATABASE_URL` — PostgreSQL connection string

Config is loaded from `.env.{APP_ENV}` (at the repo root) via `app/config.py`.

**Noms de modèle validés au démarrage (US-308).** `GROQ_MODEL`, `GROQ_WHISPER_MODEL` et chaque
`GROQ_MODEL_<TYPE>` (dont `GROQ_MODEL_DICTEE` et `GROQ_MODEL_VOIX`) sont contrôlés au chargement de
`app/config.py` : ni espace, ni parenthèse, ni `#`, 100 caractères au plus, et un préfixe
`<fournisseur>/` connu (`mistral`, `openai`, `groq`, `meta-llama`… ou un fournisseur déclaré par
`FOURNISSEURS_COMPATIBLES`). Une valeur invalide **arrête le démarrage du bot et de l'API** avec un
message qui nomme la variable et montre la valeur lue, par exemple
`GROQ_MODEL_VOIX : contient un espace (…) — valeur lue : "mistral/voxtral-mini-tts-3-0   (voix)"`.
Un commentaire se met donc sur **une ligne à part**, jamais en fin de ligne de valeur
(`.env.example` le dit en tête). Le bloc « État de la configuration » du démarrage marque
chaque modèle `✓ format valide`.

Réglages facultatifs du compagnon (US-267), sans redéploiement de code :
- `COMPAGNON_PROACTIF` — `oui` : le bot envoie dans Telegram les messages spontanés (gel, levée
  non notée, point du matin…) ; toute autre valeur (défaut `non`) : le veilleur détecte, rien ne
  part. C'est le retour arrière. Exige la migration v66.
- `GROQ_MODEL_COMPAGNON_SIGNAL` — modèle qui rédige ces messages (type d'appel `compagnon_signal`
  dans `conso_tokens`) ; par défaut celui de l'agent (`GROQ_MODEL_AGENT`). En panne ou infidèle, le
  gabarit du code part à sa place.

Réglages de l'analyse approfondie (US-273, bouton « Approfondir » et `/approfondir`) :

- `GROQ_MODEL_ANALYSE` — modèle de la boucle de lecture (type d'appel `analyse` dans `conso_tokens`) ;
  par défaut celui de l'agent. C'est l'usage où une montée de modèle se justifie le plus.
- `ANALYSE_MAX_TOURS` (défaut `6`) et `ANALYSE_MAX_JETONS` (défaut `20000`) — au-delà, l'analyse cesse
  de lire et rend ce qu'elle a, avec une mention. Lus au démarrage : redémarrer l'API et le bot.

Réglages de l'agent interpréteur (US-287, décision D14 du 02/11/2026) :
- `AGENT_MODE` — `prioritaire` est la cible : toute phrase libre va d'abord à l'agent, avant les
  règles et avant les raccourcis à mots-clés du bot (annuler, godets, déplacer, note). Les dialogues
  en cours (correction, note, profil, carnet) et les textes exacts des boutons passent toujours
  avant lui. Sur quota ou panne, les règles et les raccourcis d'aujourd'hui reprennent la main.
  En dev d'abord ; la prod suit après une semaine d'usage réel sans couperet relevé au journal.
- `GROQ_MODEL_AGENT` et `GROQ_MODEL_COMPAGNON_SIGNAL` — `mistral/mistral-small-2603` (Mistral
  Small 4) avec `MISTRAL_API_KEY`. Le coût se suit dans `conso_tokens`.

## Architecture

### Entry Points

**app/bot/** — Telegram bot (package, one module per domain; see `app/bot/CLAUDE.md`). Handles voice notes (transcribed via Whisper) and text commands. Runs a daily 5am job to fetch weather via Open-Meteo.

#### Telegram Bot — Commandes slash

| Commande | Paramètres | Description |
|----------|------------|-------------|
| `/start` | — | Menu principal + compteur d'événements |
| `/help` | `[parcelle\|semis\|godet\|recolte\|stock\|stats\|bilan]` | Aide générale ou ciblée par mot-clé |
| `/version` | — | Affiche la version de l'app (`bot.py:458`) |
| `/bilan` | `[culture] [AAAA]` | Bilan de la saison (en cours par défaut) ou d'une culture, avec un bouton vers la PWA (absent si `FRONTEND_URL` est local) |
| `/stats` | — | Stocks, semis et pépinière (végétatif vs reproducteur) |
| `/stats <culture>` | `<culture>` | Détail par variété pour une culture donnée |
| `/stats <culture> <date>` | `[culture] [JJ/MM/AAAA\|AAAA-MM-JJ]` | Stats à une date de référence (`bot.py:3191`) |
| `/historique` | — | 10 derniers événements |
| `/ask` | `[question en langage naturel]` | Question analytique (ou saisie interactive si sans arg) |
| `/approfondir` | `[question]` | Analyse approfondie en lecture seule (récoltes, météo, parcelles, savoir) ; sans argument, rappelle l'usage. Bornée par `ANALYSE_MAX_TOURS` et `ANALYSE_MAX_JETONS` ; modèle réglable par `GROQ_MODEL_ANALYSE` |
| `/corriger` | — | Lancer le flux de correction d'un événement existant |
| `/deplacer [culture]` | `[culture]` | Déplacer une culture vers une autre parcelle (parcours guidé, US-007 / US-287) |
| `/plan` | — | Plan d'occupation global du potager |
| `/plan <parcelle>` | `<nom_parcelle>` | Plan filtré sur une parcelle spécifique |
| `/plan <date>` | `[JJ/MM/AAAA\|AAAA-MM-JJ]` | État du potager à une date de référence (`bot.py:2677`) |
| `/parcelle ajouter <nom> [exposition] [superficie]` | `<nom> [exposition] [superficie_m2]` | Créer une parcelle (détection de doublons) |
| `/parcelle modifier <nom> clé=valeur …` | `<nom> exposition=X superficie=X ordre=X` | Modifier les métadonnées |
| `/parcelle renommer <ancien> <nouveau>` | `<ancien_nom> <nouveau_nom>` | Renommer (propagation sur tout l'historique) |
| `/parcelle lister` | — | Lister toutes les parcelles actives |
| `/parcelles` | — | Alias de `/parcelle lister` (`bot.py:4665`) |
| `/vendre <culture> [variété] <quantité>` | `<culture> [variété] <quantité>` | Enregistrer une vente de plants pépinière (`bot.py:4585`) |
| `/meteo [ville]` | `[ville]` facultatif | Sans ville : déclencher la météo du potager manuellement (job auto à 05h00). Avec une ville : sa météo du jour, en lecture seule |
| `/carnet [retenir <fait>\|objectif <texte>]` | `[retenir <fait>]` `[objectif <texte>]` | Le carnet du compagnon (US-265) : sans argument, liste les faits retenus avec [Modifier] [Oublier un point] [Tout oublier] ; `retenir` écrit un fait (exécuté à la confirmation de la proposition) ; `objectif` ajoute un objectif de saison (3 au plus) |
| `/rappel programmer <objet> <jour>` · `/rappels` | `<objet> <jour>` | Les rappels de suivi (US-268) : `programmer` écrit un rappel (exécuté à la confirmation de la phrase « rappelle-moi de tailler les tomates samedi », jour résolu par le code ; proposé aussi après un semis, date prise à la durée de levée du référentiel, bouton « Oui, rappelle-moi »). `/rappels` liste les rappels à venir et permet d'en annuler un. Le signal « rappels » part à l'échéance par le distributeur (US-267) : sans `COMPAGNON_PROACTIF=oui`, aucun rappel n'est proposé |
| `/profil [prenom <prénom>]` | `[prenom <prénom>]` | Le prénom et le ton du compagnon (US-258) ; bouton « Messages spontanés » (US-267) : mode de chaque thème (tout de suite / point du matin / jamais), plage de silence, heure du point du matin. Les phrases « arrête de me parler de la météo », « silence de 22 h à 7 h », « point du matin à 7 h » sont proposées puis confirmées |
| `/tts` | — | Afficher l'état de la synthèse vocale |
| `/tts_on` | — | Activer les réponses vocales |
| `/tts_off` | — | Désactiver les réponses vocales |

#### Clavier inline (boutons persistants)

Menu principal : `🎤 Nouvelle action vocale` · `🔍 Interroger` · `📋 Historique` · `📊 Stats` · `✏️ Corriger`

Après enregistrement : `➕ Autre action` · `🔍 Interroger mes données` · `📋 Historique` · `🏠 Menu principal`

#### Callbacks inline (patterns, `bot.py:4670`)

| Pattern | Déclencheur |
|---------|-------------|
| `godet_*` | Sélection de variété lors d'une mise en godet |
| `recolte_*` | Sélection de variété lors d'une récolte |
| `vendu_*` | Sélection de variété lors d'une vente |
| `perte_*` | Confirmation de perte |
| `action_*` | Confirmation d'une action enregistrée |
| `parcelle_suppr_*` | Confirmation de suppression de parcelle |

#### Intents vocaux reconnus (classification Groq)

`ACTION` · `INTERROGER` · `STATS` · `HISTORIQUE` · `PLAN` · `CORRIGER` · `SUPPRIMER` · `MENU` · `NOUVELLE`

#### Messages non-slash (handlers, `bot.py:4686`)

| Type | Pipeline |
|------|----------|
| **Message vocal** | Transcription Whisper → classification intent → action correspondante |
| **Message texte libre** | Même pipeline que vocal (classification intent → action) |



### Documentation disponible

Tous les docs sont dans `docs/` :
- `docs/00_INDEX_NAVIGATION.md` — guide de navigation
- `docs/RESUME_EXECUTIF_1PAGE.md` — synthèse 5 min
- `docs/SCHEMAS_ARCHITECTURE_ASCII.md` — diagrammes avant/après + TEST MATRIX
- `docs/PLAN_IMPLEMENTATION_20h.md` — code exact à implémenter (référence quotidienne)
- `docs/AUDIT_ARCHITECTURAL_ASSISTANT_POTAGER_v2.0.md` — contexte complet

### Quick Start

1. Lire `docs/RESUME_EXECUTIF_1PAGE.md` (5 min)
2. Implémenter `docs/PLAN_IMPLEMENTATION_20h.md` → section Jour 1–2
3. Tester via `docs/SCHEMAS_ARCHITECTURE_ASCII.md` → TEST MATRIX


## Base de données — Serveur Scaleway

PostgreSQL hébergé sur un VPS Scaleway. Deux bases en production :

| Base | Owner | Usage |
|------|-------|-------|
| `potager_dev` | `potager_user` | Environnement de développement |
| `potager_prod` | `potager_user` | Environnement de production |

### Accès local via tunnel SSH

```powershell
# Ouvrir le tunnel (laisser tourner)
ssh -L 5433:localhost:5432 root@<IP_SERVEUR> -N
```

Puis dans pgAdmin (ou tout client PostgreSQL) :
- Host : `localhost`
- Port : `5433`
- Username : `potager_user`
- DB dev : `potager_dev` / DB prod : `potager_prod`

### Serveur Hetzner (`162.55.57.49`) — accès direct sans tunnel

PostgreSQL 14 (cluster `main`), mêmes bases/owner que ci-dessus. Accès direct configuré
depuis pgAdmin, restreint à l'IP fixe du poste client (whitelist, pas d'ouverture publique).

Conf côté serveur (déjà appliquée, à reproduire si le serveur est réinstallé) :

1. `/etc/postgresql/14/main/postgresql.conf` :
   ```
   listen_addresses = '*'
   ssl = on
   ```
2. `/etc/postgresql/14/main/pg_hba.conf` (ligne ajoutée en bas) :
   ```
   host    potager_dev,potager_prod    potager_user    <IP_CLIENTE>/32    scram-sha-256
   ```
3. `systemctl restart postgresql`
4. Hetzner Cloud Firewall (`potager-firewall`, console web, pas depuis le serveur) :
   règle inbound TCP port `5432`, source = `<IP_CLIENTE>/32` (jamais `0.0.0.0/0`)

⚠️ Si l'IP publique du poste client change, il faut mettre à jour à la fois la ligne
`pg_hba.conf` et la règle du firewall Hetzner, sinon la connexion est refusée.

pgAdmin (sans tunnel) : Host `162.55.57.49`, Port `5432`, Username `potager_user`,
SSL mode `Require`.



## Vérification d'e-mail (US-044) — Brevo, ImprovMX, Scaleway DNS

Chaîne de services impliquée dans l'inscription web (`POST /auth/register` →
mail de vérification → `GET /auth/verify-email`). Documentée ici pour pouvoir
tout reconfigurer à l'identique en cas de perte totale d'accès à ces comptes
tiers — les secrets eux-mêmes (clé API Brevo) ne sont **jamais** dans ce
fichier, uniquement dans `.env.dev` / `.env.prod` (non versionnés).

### Vue d'ensemble de l'architecture

```
Utilisateur → PWA → API FastAPI (serveur Hetzner)
                        │
                        │ POST https://api.brevo.com/v3/smtp/email
                        ▼
                     Brevo (envoi du mail de vérification)
                        │
                        ▼
              noreply@potager.eremy.fr (adresse expéditrice)
                        │  redirection (pas de vraie boîte mail)
                        ▼
                  ImprovMX → boîte Gmail personnelle
                  (sert uniquement à recevoir le mail de
                   confirmation d'expéditeur envoyé par Brevo)

DNS de eremy.fr → géré chez Scaleway (Domains & Web Hosting > Domains & DNS)
Serveur applicatif (bot + API + PWA) → hébergé chez Hetzner (VPS Cloud)
```

Point clé : **le domaine `eremy.fr` est enregistré et son DNS géré chez
Scaleway**, alors que le serveur applicatif tourne chez **Hetzner** — deux
hébergeurs distincts. L'enregistrement DNS `A` de `potager.eremy.fr` pointe
vers le serveur Hetzner (site + API) ; les enregistrements `MX`/`TXT` ajoutés
pour ImprovMX coexistent avec lui sans conflit.

### Pourquoi Brevo plutôt qu'un SMTP auto-hébergé

Hetzner bloque le port 25 sortant par défaut sur ses VPS Cloud (anti-spam ;
déblocage possible sur ticket après ~1 mois d'ancienneté, au cas par cas) et
ses plages d'IP sont fréquemment blacklistées par les grands webmails — la
délivrabilité y serait mauvaise même débloqué. Brevo (société française,
hébergement UE, 300 mails/jour gratuits à vie) est donc appelé exclusivement
via son API HTTPS (`app/services/email.py`), jamais via SMTP sortant depuis
le VPS.

### Reconfiguration de zéro (perte totale d'accès)

1. **Compte Brevo** (brevo.com, gratuit, sans CB) :
   - Créer le compte, confirmer l'e-mail
   - **SMTP & API → API Keys** : générer une clé API par environnement
     (`assistant-potager-dev`, `assistant-potager-prod`) — le quota gratuit
     de 300 mails/jour est partagé entre toutes les clés d'un même compte
   - **Expéditeurs, domaine, IP → Expéditeurs → Ajouter un expéditeur** :
     `noreply@potager.eremy.fr`, nom affiché `Assistant Potager`
   - Sur la popup "Authentifier votre domaine maintenant ?" → **"Reporter à
     plus tard"** (l'authentification complète du domaine — SPF/DKIM via
     enregistrements DNS individuels, jamais la délégation NS qui casserait
     le site web — est une amélioration de délivrabilité optionnelle, pas un
     prérequis)
   - Cliquer le lien de confirmation reçu sur `noreply@potager.eremy.fr`
     (voir étape ImprovMX ci-dessous pour pouvoir le recevoir)

2. **Compte ImprovMX** (improvmx.com, gratuit) — redirection de mail, sans
   héberger de vraie boîte :
   - **Add domain** → `potager.eremy.fr`
   - Récupérer les enregistrements `MX` (x2, priorités 10/20) et `TXT` (SPF)
     affichés par ImprovMX
   - Les ajouter dans la zone DNS Scaleway (voir étape 3), avec `Name` =
     `potager` (pas le domaine complet — Scaleway complète avec `.eremy.fr`)
   - Configurer l'alias `noreply` (ou `*`) → adresse Gmail personnelle de
     réception

3. **Zone DNS Scaleway** (console.scaleway.com → Domains & Web Hosting →
   Domains & DNS → `eremy.fr` → onglet **DNS Zones**) :
   - Ajouter les enregistrements MX/TXT d'ImprovMX (étape 2) sur le nom
     `potager`, **sans toucher** à l'enregistrement `A` existant qui pointe
     `potager.eremy.fr` vers le serveur Hetzner
   - Le domaine lui-même (registrar + zone DNS) reste chez Scaleway même si
     rien d'autre n'y est hébergé — ne pas chercher ce domaine côté Hetzner

4. **Variables d'environnement** à renseigner dans `.env.dev` / `.env.prod`
   (jamais commitées, cf. `.gitignore`) :
   ```
   BREVO_API_KEY=<clé générée à l'étape 1, une par environnement>
   EMAIL_FROM=noreply@potager.eremy.fr
   EMAIL_FROM_NOM=Assistant Potager
   FRONTEND_URL=<URL de la PWA — http://localhost:3000 en dev>
   ```
   `BREVO_API_KEY` vide → mode dégradé (`app/services/email.py` logue le
   lien de vérification au lieu d'appeler l'API), utilisable sans aucun des
   comptes ci-dessus tant qu'un envoi réel n'est pas nécessaire.

5. **Migration BDD** : `migrations/migration_v24.sql` (colonnes
   `verification_token_*` sur `users`) doit être rejouée si la base est
   reconstruite de zéro — `scripts/update_dev.ps1` s'en charge automatiquement en dev.

## Connexion Google (US-090) — OpenID Connect

Flux **Authorization Code + PKCE**, échange du code côté serveur : le
`client_secret` ne quitte jamais l'API, aucun jeton Google n'est conservé, les
scopes se limitent à `openid email profile`.

### Provisionnement (une fois par environnement)

1. **Console Google Cloud** (https://console.cloud.google.com) → créer ou
   sélectionner un projet dédié.
2. **APIs & Services → Écran de consentement OAuth** : type « Externe »,
   renseigner nom de l'application, e-mail d'assistance et domaine. Tant que
   l'application est en mode « Test », seuls les comptes explicitement ajoutés
   comme testeurs peuvent se connecter — penser à publier avant la prod.
3. **APIs & Services → Identifiants → Créer des identifiants → ID client OAuth**,
   type **Application Web**. Déclarer les **URI de redirection autorisées**,
   une par environnement, **pointant sur l'API** (jamais sur le frontend :
   l'échange du code est serveur à serveur) :
   ```
   http://localhost:8000/auth/oauth/google/callback        (dev local)
   https://<domaine-api-dev>/auth/oauth/google/callback    (dev Hetzner)
   https://<domaine-api-prod>/auth/oauth/google/callback   (prod)
   ```
   Ces mêmes valeurs, à l'octet près, alimentent `GOOGLE_REDIRECT_URIS` : la
   liste blanche côté API (CA8) rejette toute autre valeur.

4. **Variables d'environnement** dans `.env.dev` / `.env.prod` (jamais
   commitées) :
   ```
   GOOGLE_CLIENT_ID=<ID client OAuth de CET environnement>
   GOOGLE_CLIENT_SECRET=<secret client associé>
   GOOGLE_REDIRECT_URIS=<URI de callback, séparées par des virgules>
   ```
   Variables absentes ou vides → **mode masqué** : `GET /auth/oauth/providers`
   répond `{"google": false}`, la PWA n'affiche aucun bouton Google et les
   endpoints `/auth/oauth/google/*` répondent 404. Le développement local et
   la suite de tests fonctionnent ainsi sans aucun compte Google.

### Rotation du `client_secret`

Même principe que `BREVO_API_KEY` et `JWT_SECRET` — un secret par
environnement, jamais partagé entre dev et prod :

1. Console Google Cloud → l'ID client concerné → **Ajouter un secret**. Google
   accepte deux secrets actifs simultanément : le nouveau est utilisable
   immédiatement sans invalider l'ancien.
2. Mettre à jour `GOOGLE_CLIENT_SECRET` dans le `.env.<env>` du serveur, puis
   redémarrer le service API (`systemctl restart potager-prod` / `potager-dev`) :
   `app/config.py` ne relit l'environnement qu'au démarrage.
3. Vérifier une connexion réelle de bout en bout, puis **supprimer l'ancien
   secret** depuis la console. Aucune session utilisateur n'est affectée : les
   jetons applicatifs US-044 sont signés avec `JWT_SECRET`, pas avec le secret
   Google.
4. Une rotation de `JWT_SECRET`, elle, invalide aussi bien les sessions que les
   cookies d'état OAuth en cours (les connexions Google entamées dans les
   10 minutes précédentes échouent avec « la demande a expiré », l'utilisateur
   n'a qu'à recliquer).

### Migration BDD

`migrations/migration_v30.sql` (colonne `users.google_sub` + index unique).
Rollback : `migrations/rollback_v30.sql`.

## Déploiement & Docker

### ⚠️ IMPORTANT — Protocole de déploiement

**JAMAIS** faire `pg_dump > file.sql` + import manuel. Cela crée des problèmes d'encodage (UTF-8 vs WIN1252) et de collation imprévisibles.

### ✅ Solution recommandée : Docker Compose

**TODO** — À mettre en place ASAP avant le prochain déploiement :

1. Créer `Dockerfile` (Python + dépendances)
2. Créer `docker-compose.yml` (API + PostgreSQL)
3. Utiliser **scripts de migration versionnés** (Alembic), pas de dumps manuels
4. Toutes les config via variables d'env (`.env.local`, `.env.prod`)

**Bénéfices** :
- ✅ Encodage UTF-8 natif (Linux)
- ✅ Marche identique Windows/Mac/Linux
- ✅ Zéro soucis de collation
- ✅ Redéploiement = `docker-compose up`
- ✅ Pas de stato "c'était bon sur ma machine"

**Effort estimé** : 4h (une seule fois)

**Retour sur investissement** : éviter 10h+ de galère lors du prochain déploiement

# Diagnostic — emails (reset mot de passe / création de compte) non reçus sur le dev Hetzner (v3.32.0)

## Contexte

Sur l'environnement de dev déployé (Hetzner), les emails de vérification à
l'inscription (`POST /auth/register`) et de réinitialisation de mot de passe
(`POST /auth/mot-de-passe-oublie`) ne sont plus reçus. L'exploration du code
(`app/services/email.py`, `config.py`, `docs/SETUP.md`) montre que :

- L'envoi ne passe **jamais par SMTP** mais par l'API HTTPS de **Brevo**
  (Hetzner bloque le port 25 sortant sur ses VPS).
- Le code a un **mode dégradé silencieux** : si `BREVO_API_KEY` est vide, la
  fonction ne fait aucun appel réseau — elle logue juste le lien en `INFO` et
  retourne `None` **sans erreur** (`app/services/email.py:35-40` et `72-77`).
- Un échec d'appel Brevo (clé invalide, quota dépassé, réseau) est loggé en
  `ERROR` mais **ne fait jamais échouer la requête HTTP** — `/auth/register`
  et `/auth/mot-de-passe-oublie` renvoient toujours un succès générique
  (anti-énumération), donc le frontend ne peut pas révéler le problème.
- `git log` sur `app/services/email.py` et `config.py` ne montre **aucune
  modification récente** (derniers changements bien avant v3.27.0/v3.32.0) —
  la régression est très probablement **externe au code** : config serveur
  (`.env.dev`), clé Brevo expirée/révoquée, quota partagé épuisé, ou service
  non redémarré après une modif de `.env.dev`.

Objectif : un runbook de diagnostic pas-à-pas, du plus probable/rapide au
plus profond, exécuté par l'utilisateur directement sur le serveur Hetzner
(pas d'accès SSH disponible depuis cette session).

## Étape 1 — Lire les logs applicatifs (le plus rapide, source de vérité)

Sur le serveur Hetzner, le service dev est **`potager-dev.service`**
(`infra/potager-dev.service`, `WorkingDirectory=/opt/potager-dev`,
`EnvironmentFile=/opt/potager-dev/.env.dev`). Provoquer un renvoi de mot de
passe ou une inscription de test depuis la PWA de dev, puis immédiatement :

```bash
journalctl -u potager-dev.service -f
# ou pour l'historique récent sans suivre en direct :
journalctl -u potager-dev.service --since "10 min ago" | grep -E "US-044|US-057"
```

Trois cas, à distinguer immédiatement :

- **`[US-057] Mode dégradé (BREVO_API_KEY absente)`** → la clé n'est pas
  chargée par le service (voir Étape 2). C'est le cas le plus probable vu
  qu'aucun email n'est envoyé du tout, ni en dev ni via un autre canal.
- **`[US-057] Échec de l'envoi de l'e-mail de réinitialisation à ... : <erreur httpx>`**
  → l'appel à l'API Brevo a été tenté mais a échoué (voir Étape 3, le
  message d'erreur httpx donne le code HTTP retourné par Brevo).
- **Aucune ligne du tout** → la route n'est même pas atteinte (vérifier que
  la requête part bien du frontend vers `https://<host-dev>/auth/mot-de-passe-oublie`,
  pas une erreur 404/CORS avant d'arriver au service email).

## Étape 2 — Vérifier la configuration chargée par le service

```bash
# Le fichier existe-t-il et contient-il bien les 4 variables ?
cat /opt/potager-dev/.env.dev | grep -E "BREVO_API_KEY|EMAIL_FROM|FRONTEND_URL"

# La variable est-elle bien vue par le PROCESS en cours (pas juste le fichier) ?
systemctl show potager-dev.service -p EnvironmentFiles
cat /proc/$(systemctl show potager-dev.service -p MainPID --value)/environ | tr '\0' '\n' | grep BREVO_API_KEY
```

Points d'attention :
- `BREVO_API_KEY` vide ou absente → mode dégradé confirmé, il faut la
  renseigner (voir Étape 4 pour regénérer si besoin) puis
  **`systemctl restart potager-dev.service`** — une modif de `.env.dev` sans
  redémarrage du service ne prend jamais effet (`EnvironmentFile` n'est lu
  qu'au démarrage du process).
- `FRONTEND_URL` pointant vers `http://localhost:3000` au lieu de l'URL
  réelle du dev → n'empêche pas l'envoi mais génère un lien cliquable cassé
  dans l'email (à vérifier séparément, pas la cause de « email non reçu »).

## Étape 3 — Tester la clé Brevo directement (isoler l'appli du provider)

Si l'étape 1 montre un `Échec de l'envoi`, ou pour valider une clé après
correction de l'étape 2, appeler l'API Brevo directement avec la même clé :

```bash
curl -i -X POST https://api.brevo.com/v3/smtp/email \
  -H "api-key: <BREVO_API_KEY_du_.env.dev>" \
  -H "content-type: application/json" \
  -d '{
    "sender": {"name": "Assistant Potager", "email": "noreply@potager.eremy.fr"},
    "to": [{"email": "<adresse_de_test>"}],
    "subject": "Test diagnostic",
    "htmlContent": "<p>test</p>"
  }'
```

Interprétation du code retourné :
- **`401 Unauthorized`** → clé invalide/révoquée → régénérer une clé
  `assistant-potager-dev` dans Brevo (SMTP & API → API Keys) et mettre à jour
  `.env.dev`.
- **`402`/message de quota** → quota de 300 mails/jour épuisé, **partagé
  entre toutes les clés du compte Brevo** (dev + prod) → vérifier dans le
  dashboard Brevo (Statistiques → Emails transactionnels) si le prod a
  consommé tout le quota du jour.
- **`400` avec message sur l'expéditeur** → l'adresse `noreply@potager.eremy.fr`
  n'est plus un expéditeur validé côté Brevo (Expéditeurs, domaine, IP →
  Expéditeurs) — a pu être supprimée ou la validation a expiré.
- **`200/201`** → Brevo accepte l'envoi ; si l'utilisateur ne reçoit
  toujours rien, le problème est en aval (Étape 4 — ImprovMX/DNS), ou
  l'email atterrit en spam côté destinataire.

## Étape 4 — Vérifier la chaîne de délivrabilité en aval (ImprovMX / DNS)

Uniquement si l'étape 3 confirme que Brevo accepte l'envoi (200/201) mais
que rien n'arrive :

- Dashboard **Brevo** → Statistiques → l'email de test apparaît-il comme
  `delivered` ou `bounced`/`blocked` ?
- Si le destinataire de test est `noreply@potager.eremy.fr` lui-même
  (redirection via ImprovMX vers une boîte Gmail perso) : vérifier sur
  **improvmx.com** que le domaine `potager.eremy.fr` est toujours actif et
  que l'alias de redirection n'a pas été désactivé/expiré.
- Vérifier côté **Scaleway DNS** (console.scaleway.com → Domains & DNS →
  `eremy.fr`) que les enregistrements `MX`/`TXT` ImprovMX sur `potager` sont
  toujours présents (une modif DNS accidentelle ailleurs sur la zone aurait
  pu les supprimer).

Référence complète de cette chaîne : `docs/SETUP.md:221-315`.

## Étape 5 — Si tout est correct : couverture de test manquante

Noter en marge du diagnostic (pas à corriger dans l'immédiat, juste
consigné) : `envoyer_email_reset_mdp` et les routes
`/auth/mot-de-passe-oublie` / `/auth/reinitialiser-mot-de-passe` n'ont
**aucun test automatisé** (`tests/test_us044_authentification_jwt.py` ne
couvre que la vérification d'email à l'inscription). Ce trou de couverture
explique qu'une régression de config sur ce flux ne soit détectée qu'en
production/dev, jamais en CI.

## Vérification

Ce plan est un runbook de diagnostic, pas un changement de code — pas de
tests à lancer. Le critère de succès est l'obtention, à l'Étape 1 ou 3, d'un
message d'erreur explicite qui pointe la cause racine (clé absente,
invalide, quota, ou expéditeur invalide), puis correction de `.env.dev` +
`systemctl restart potager-dev.service`, suivie d'un renvoi de mot de passe
de test pour confirmer la réception réelle de l'email.
