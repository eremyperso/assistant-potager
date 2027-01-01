from dotenv import load_dotenv
import os
import re
from typing import Optional

# Charge le bon fichier .env selon APP_ENV (dev | prod) — défaut : dev.
# Cherché d'abord dans le répertoire courant (contrat historique, US-004), puis
# à la RACINE du dépôt (app/config.py -> app -> racine) : un outil lancé depuis
# un autre dossier trouve ainsi le même fichier que `python -m app.bot`.
APP_ENV = os.environ.get("APP_ENV", "dev")
RACINE_PROJET = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_fichier_env = f".env.{APP_ENV}"
if not os.path.exists(_fichier_env):
    _fichier_env = os.path.join(RACINE_PROJET, _fichier_env)
load_dotenv(_fichier_env, override=True)


def _lire_version_app() -> Optional[str]:
    """[US-307 / CA5] Contenu du fichier `VERSION`, lu UNE fois au démarrage ; `None` s'il
    manque ou s'il est vide (la colonne `conso_tokens.version_app` est alors nulle)."""
    try:
        with open(os.path.join(RACINE_PROJET, "VERSION"), encoding="utf-8") as f:
            return f.read().strip()[:40] or None
    except OSError:
        return None


VERSION_APP: Optional[str] = _lire_version_app()

IA_GROQ_API_KEY    = os.environ.get("IA_GROQ_API_KEY")
if IA_GROQ_API_KEY is None:
    raise KeyError("IA_GROQ_API_KEY absente du .env (l'ancien nom GROQ_API_KEY n'est plus lu)")
TELEGRAM_BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
DATABASE_URL       = os.environ["DATABASE_URL"]
# Groq, fournisseur de la plateforme. Adresse : `IA_GROQ_BASE_URL` (absente → celle du SDK Groq).
# Les deux modèles ci-dessous sont des valeurs de repli, remplacées par l'environnement.
IA_GROQ_BASE_URL      = os.environ.get("IA_GROQ_BASE_URL", "").strip().rstrip("/") or None
IA_MODEL         = os.environ.get("IA_MODEL", "").strip() or "openai/gpt-oss-120b"

# [US-044] Authentification web JWT — secret jamais codé en dur ni versionné
JWT_SECRET           = os.environ["JWT_SECRET"]
JWT_ALGORITHM        = "HS256"
JWT_ACCESS_TTL_MIN   = int(os.environ.get("JWT_ACCESS_TTL_MIN", "15"))
JWT_REFRESH_TTL_DAYS = int(os.environ.get("JWT_REFRESH_TTL_DAYS", "30"))

# [US-044] Vérification d'e-mail à l'inscription — envoi via l'API Brevo
# (choisie pour son hébergement UE natif + offre gratuite 300 mails/jour).
# BREVO_API_KEY absente/vide → mode dégradé (app/services/email.py logue le
# lien au lieu d'appeler l'API), utilisé en dev/test tant qu'aucun compte
# Brevo n'est configuré.
BREVO_API_KEY  = os.environ.get("BREVO_API_KEY", "")
EMAIL_FROM     = os.environ.get("EMAIL_FROM", "noreply@assistant-potager.fr")
EMAIL_FROM_NOM = os.environ.get("EMAIL_FROM_NOM", "Les bons gestes")
# URL de base de la PWA pour construire le lien de vérification d'e-mail
# (ex. https://assistant-potager.netlify.app) — distincte de PWA_URL ci-dessous
# qui est un texte d'affichage Telegram, pas forcément une URL cliquable.
FRONTEND_URL = os.environ.get("FRONTEND_URL", "http://localhost:3000")

# [US-090] Fédération d'identité Google (OpenID Connect) — identifiants lus
# exclusivement depuis l'environnement, jamais codés en dur ni versionnés (CA9).
# Absents ou vides → connecteur Google totalement masqué côté PWA (CA4) : le
# développement local et les tests fonctionnent sans compte Google Cloud.
GOOGLE_CLIENT_ID     = os.environ.get("GOOGLE_CLIENT_ID", "")
GOOGLE_CLIENT_SECRET = os.environ.get("GOOGLE_CLIENT_SECRET", "")
# [CA8] Liste blanche des `redirect_uri` acceptées, séparées par des virgules.
# Elles pointent sur l'API (l'échange du code se fait côté serveur, CA5), pas
# sur le frontend — ex. http://localhost:8000/auth/oauth/google/callback en dev.
GOOGLE_REDIRECT_URIS = [
    uri.strip()
    for uri in os.environ.get("GOOGLE_REDIRECT_URIS", "").split(",")
    if uri.strip()
]

# [US-290] Canal MCP — assistants IA externes (Claude, ChatGPT, Le Chat).
# MCP_URL_PUBLIQUE : adresse publique de l'API, sans « / » final ; c'est
# l'émetteur OAuth et la base de l'URL du connecteur (`{MCP_URL_PUBLIQUE}/mcp`).
# Elle doit être exactement celle que voit l'assistant (https en prod).
MCP_URL_PUBLIQUE = os.environ.get("MCP_URL_PUBLIQUE", "http://localhost:8000").rstrip("/")
# [CA6] Plafond d'appels d'outils par connecteur : par minute glissante et par
# 24 h glissantes. Au-delà, rien n'est exécuté et un message clair est rendu.
MCP_QUOTA_MINUTE = int(os.environ.get("MCP_QUOTA_MINUTE", "30"))
MCP_QUOTA_JOUR = int(os.environ.get("MCP_QUOTA_JOUR", "1000"))
# Durées de vie : jeton d'accès (minutes), jeton de rafraîchissement (jours),
# jeton personnel par défaut (jours, CA9).
MCP_ACCES_TTL_MIN = int(os.environ.get("MCP_ACCES_TTL_MIN", "60"))
MCP_RAFRAICHISSEMENT_TTL_JOURS = int(os.environ.get("MCP_RAFRAICHISSEMENT_TTL_JOURS", "30"))
MCP_PERSONNEL_TTL_JOURS = int(os.environ.get("MCP_PERSONNEL_TTL_JOURS", "90"))

# [US-045] URL de la PWA — référencée dans le message d'onboarding Telegram
# (chat non lié). Pas de domaine en dur : reste un placeholder générique tant
# que PWA_URL n'est pas configurée en environnement.
PWA_URL = os.environ.get("PWA_URL", "l'application web Les bons gestes")

# Niveau de raisonnement Groq ("low" | "medium" | "high" | None).
# Uniquement supporté par les modèles reasoning (ex: gpt-oss-120b, qwen3.6-27b).
# Mettre à None pour les modèles non-reasoning (ex: llama-3.3-70b-versatile),
# sinon l'API Groq renvoie une erreur 400 "reasoning_effort is not supported".
# `IA_GROQ_REASONING_EFFORT=aucun` (ou vide) : le paramètre n'est jamais envoyé.
_effort = os.environ.get("IA_GROQ_REASONING_EFFORT", "low").strip().lower()
IA_GROQ_REASONING_EFFORT = None if _effort in ("", "aucun", "none") else _effort

# ─────────────────────────────────────────────────────────────────────────────
# [US-092 / CA3] Passerelle LLM — le modèle de chaque TYPE D'APPEL
# -----------------------------------------------------------------------------
# Quatre réglages seulement, un par nature de traitement (porteur, 31/12) :
#   IA_MODEL               texte courant : tout ce qui n'est pas cité ci-dessous
#   IA_MODEL_FORT          texte exigeant, avec réflexion : lecture d'un message, analyse approfondie
#   IA_MODEL_TRANSCRIPTION vocal vers texte (Telegram et application)
#   IA_MODEL_VOIX          texte vers voix
# Le type d'appel reste celui qui est compté dans `conso_tokens` : seul le choix du modèle est regroupé.
# ─────────────────────────────────────────────────────────────────────────────
def _modele(variable: str, defaut: str) -> str:
    """Une variable absente ou vide vaut le modèle par défaut."""
    return os.environ.get(variable, "").strip() or defaut


IA_MODEL_FORT = _modele("IA_MODEL_FORT", "mistral/mistral-large-4-0")
IA_MODEL_TRANSCRIPTION = _modele("IA_MODEL_TRANSCRIPTION", "mistral/voxtral-mini-transcribe-3-0")
IA_MODEL_VOIX = _modele("IA_MODEL_VOIX", "mistral/voxtral-mini-tts-3-0")
#: Les niveaux que Large 4 accepte. « none » est refusé (400) : « low » est le minimum.
NIVEAUX_REFLEXION = ("low", "medium", "high")


def _reflexion(variable: str, defaut: str) -> str:
    """Un niveau de réflexion, toujours envoyé : sans lui, Large 4 prend « high ». Un niveau inconnu arrête le
    démarrage, sans quoi chaque appel serait refusé."""
    niveau = (os.environ.get(variable, "").strip() or defaut).lower()
    if niveau not in NIVEAUX_REFLEXION:
        raise ValueError(f'{variable} : niveau de réflexion inconnu — valeur lue : "{niveau}" '
                         f'(attendu : {", ".join(NIVEAUX_REFLEXION)})')
    return niveau


#: Lecture d'un message (message, consigne et contexte) : le minimum, retenu sur la comparaison de l'US-394.
IA_REFLEXION_LECTURE = _reflexion("IA_REFLEXION_LECTURE", "low")
#: Analyse approfondie du potager : plus de réflexion.
IA_REFLEXION_ANALYSE = _reflexion("IA_REFLEXION_ANALYSE", "medium")

IA_MODELE_PAR_TYPE = {
    **{t: IA_MODEL for t in ("classification", "parsing", "question", "synthese", "agent",
                               "compagnon_signal", "oral", "compagnon")},
    "analyse": IA_MODEL_FORT,
    "lecture": IA_MODEL_FORT,
    "transcription": IA_MODEL_TRANSCRIPTION,
    "dictee": IA_MODEL_TRANSCRIPTION,
    "voix": IA_MODEL_VOIX,
}

#: Les réglages de modèle lus.
VARIABLES_MODELE = ("IA_MODEL", "IA_MODEL_FORT", "IA_MODEL_TRANSCRIPTION", "IA_MODEL_VOIX")
#: Plus lus, signalés au démarrage s'ils traînent dans le `.env` : les anciens noms et leur remplaçant…
VARIABLES_RENOMMEES = {
    "GROQ_API_KEY": "IA_GROQ_API_KEY", "GROQ_BASE_URL": "IA_GROQ_BASE_URL",
    "GROQ_REASONING_EFFORT": "IA_GROQ_REASONING_EFFORT", "GROQ_TIMEOUT_S": "IA_TIMEOUT_S",
    "GROQ_RETRY_MAX_S": "IA_RETRY_MAX_S", **{f"GROQ_{v[3:]}": v for v in VARIABLES_MODELE},
    "LECTURE_REFLEXION": "IA_REFLEXION_LECTURE",
}
#: … et les réglages supprimés, sans remplaçant.
VARIABLES_MODELE_RETIREES = ("GROQ_WHISPER_MODEL",) + tuple(
    f"GROQ_MODEL_{t}" for t in ("CLASSIFICATION", "PARSING", "QUESTION", "SYNTHESE", "AGENT", "COMPAGNON",
                                "COMPAGNON_SIGNAL", "ANALYSE", "ORAL", "DICTEE", "LECTURE"))


# [US-300 / CA2] Voix du compagnon tant que le jardinier n'en a pas choisi (ou si la sienne
# a été retirée par Mistral) : Marie, voix française de Voxtral 3.
VOIX_PAR_DEFAUT = os.environ.get("VOIX_PAR_DEFAUT", "").strip() or "voice_592"

# [US-299 / CA6] Formats audio de dictée convertis par FFmpeg avant l'envoi à Mistral
# (extensions séparées par des virgules, ex. `mp4,m4a`). Vide par défaut : l'essai US-298 a
# vu `webm` (Chrome, Edge) et `ogg` (Firefox) acceptés tels quels ; `mp4` (Safari) n'y a
# pas été essayé. Un format listé ici part en WAV mono 16 kHz.
VOIX_FORMATS_A_CONVERTIR: frozenset[str] = frozenset(
    f.strip().lower().lstrip(".")
    for f in os.environ.get("VOIX_FORMATS_A_CONVERTIR", "").split(",")
    if f.strip()
)

def _entier_positif(nom: str, defaut: int) -> int:
    """Entier strictement positif lu dans l'environnement ; la valeur par défaut sinon."""
    try:
        valeur = int(os.environ.get(nom, "").strip() or defaut)
    except ValueError:
        return defaut
    return valeur if valeur > 0 else defaut


# [US-302 / CA3, CA5, CA12] Dictée de la PWA : durée maximale d'un enregistrement (la PWA
# s'arrête seule), poids maximal du fichier reçu, et nombre de dictées par jardinier et par jour.
VOIX_DICTEE_DUREE_MAX_S = _entier_positif("VOIX_DICTEE_DUREE_MAX_S", 60)
VOIX_DICTEE_TAILLE_MAX_KO = _entier_positif("VOIX_DICTEE_TAILLE_MAX_KO", 3072)
VOIX_PLAFOND_DICTEES_JOUR = _entier_positif("VOIX_PLAFOND_DICTEES_JOUR", 100)

# [US-303 / CA2] Résumé parlé d'une réponse du compagnon : 300 caractères au plus.
VOIX_ORAL_MAX_CARACTERES = _entier_positif("VOIX_ORAL_MAX_CARACTERES", 300)

# [US-304 / CA9] Lectures à voix haute des réponses de Gaston, par jardinier et par jour.
VOIX_PLAFOND_LECTURES_JOUR = _entier_positif("VOIX_PLAFOND_LECTURES_JOUR", 100)

# ─────────────────────────────────────────────────────────────────────────────
# Fournisseur tiers Mistral — un type d'appel bascule par son seul modèle
# -----------------------------------------------------------------------------
# Un modèle préfixé `mistral/` dans `IA_MODEL_<TYPE>` (ex.
# `IA_MODEL_AGENT=mistral/ministral-3b-latest`) est servi par l'API Mistral,
# compatible OpenAI ; les autres types restent sur Groq. Sans clé OU sans adresse
# (`MISTRAL_BASE_URL`, aucune valeur dans le code), un type basculé sur Mistral rend
# une indisponibilité (repli de l'appelant), jamais un appel muet à Groq.
# ─────────────────────────────────────────────────────────────────────────────
MISTRAL_API_KEY  = os.environ.get("MISTRAL_API_KEY", "")
MISTRAL_BASE_URL = os.environ.get("MISTRAL_BASE_URL", "").strip().rstrip("/")

# ─────────────────────────────────────────────────────────────────────────────
# Fournisseurs compatibles OpenAI, déclarés dans l'environnement
# -----------------------------------------------------------------------------
# Brancher un autre fournisseur (OpenAI, un serveur local de voix, un hébergeur
# compatible…) est un changement de configuration, jamais de code :
#
#   FOURNISSEURS_COMPATIBLES=oai,local
#   FOURNISSEUR_OAI_BASE_URL=https://api.openai.com/v1      (URL AVEC /v1)
#   FOURNISSEUR_OAI_API_KEY=sk-...
#   IA_MODEL_VOIX=oai/gpt-4o-mini-tts
#
# Le préfixe `<nom>/` d'un modèle désigne le fournisseur, comme `mistral/`. Les noms
# qui sont déjà des espaces de modèles Groq (`openai/gpt-oss-120b`…) sont refusés :
# ils détourneraient des modèles Groq existants.
# ─────────────────────────────────────────────────────────────────────────────
NOMS_FOURNISSEURS_RESERVES: frozenset[str] = frozenset({
    "mistral", "groq", "openai", "meta-llama", "qwen", "moonshotai", "deepseek",
    "google", "canopylabs", "playai", "allam", "compound",
})


def lire_fournisseurs_compatibles(environ) -> tuple[dict[str, dict[str, str]], list[str]]:
    """Fournisseurs déclarés `{nom: {"base_url", "api_key"}}`, et les noms écartés (motif)."""
    retenus: dict[str, dict[str, str]] = {}
    ecartes: list[str] = []
    for brut in (environ.get("FOURNISSEURS_COMPATIBLES") or "").split(","):
        nom = brut.strip().lower()
        if not nom:
            continue
        if not re.fullmatch(r"[a-z][a-z0-9_]*", nom):
            ecartes.append(f"{nom} (nom invalide : lettres, chiffres, _)")
            continue
        if nom in NOMS_FOURNISSEURS_RESERVES:
            ecartes.append(f"{nom} (nom réservé)")
            continue
        base = (environ.get(f"FOURNISSEUR_{nom.upper()}_BASE_URL") or "").strip().rstrip("/")
        if not base:
            ecartes.append(f"{nom} (FOURNISSEUR_{nom.upper()}_BASE_URL absente)")
            continue
        retenus[nom] = {"base_url": base,
                        "api_key": (environ.get(f"FOURNISSEUR_{nom.upper()}_API_KEY") or "").strip()}
    return retenus, ecartes


FOURNISSEURS_COMPATIBLES, FOURNISSEURS_ECARTES = lire_fournisseurs_compatibles(os.environ)


# ─────────────────────────────────────────────────────────────────────────────
# [US-308] Un nom de modèle invalide est refusé au démarrage
# -----------------------------------------------------------------------------
# Le 10/11/2026, cinq appels `voix` ont échoué avec le modèle journalisé
# `mistral/voxtral-mini-tts-3-0            (voix : texte → MP3)` : un commentaire en fin de
# ligne du `.env` avait été lu comme partie de la valeur. Rogner la valeur en silence
# cachait la faute ; on la refuse, en nommant la variable et en montrant la valeur lue.
# ─────────────────────────────────────────────────────────────────────────────
class ConfigurationInvalideError(RuntimeError):
    """Une variable de configuration est invalide : le bot et l'API ne démarrent pas."""


#: Longueur maximale d'un nom de modèle (la colonne `conso_tokens.modele` en admet 120).
LONGUEUR_MODELE_MAX = 100
_CARACTERES_MODELE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:@+/-]*$")


def motif_modele_invalide(valeur: str, prefixes_connus) -> Optional[str]:
    """Pourquoi `valeur` n'est pas un nom de modèle acceptable, ou `None` si elle l'est.

    Refusés : un espace, une parenthèse, un `#` (le début d'un commentaire), tout autre
    caractère hors `A-Z a-z 0-9 . _ : @ + - /`, une longueur au-delà de `LONGUEUR_MODELE_MAX`,
    un préfixe `<x>/` qui n'est ni un espace de modèles Groq / Mistral connu ni un fournisseur
    compatible déclaré. Un nom sans `/` n'a pas de préfixe : il est accepté."""
    if not valeur:
        return "valeur vide"
    if len(valeur) > LONGUEUR_MODELE_MAX:
        return f"{len(valeur)} caractères (maximum {LONGUEUR_MODELE_MAX})"
    if re.search(r"\s", valeur):
        return "contient un espace (un commentaire sur la ligne de la valeur ?)"
    if "(" in valeur or ")" in valeur:
        return "contient une parenthèse (un commentaire sur la ligne de la valeur ?)"
    if "#" in valeur:
        return "contient « # » (un commentaire sur la ligne de la valeur ?)"
    if not _CARACTERES_MODELE.match(valeur):
        return "contient un caractère interdit (permis : lettres, chiffres, . _ : @ + - /)"
    prefixe, separateur, _ = valeur.partition("/")
    if separateur and prefixe not in prefixes_connus:
        return (f"préfixe « {prefixe}/ » inconnu (connus : {', '.join(sorted(prefixes_connus))} ; "
                "un autre fournisseur se déclare par FOURNISSEURS_COMPATIBLES)")
    return None


def erreurs_modeles(variables: dict[str, str], prefixes_connus) -> list[str]:
    """Une ligne par variable de modèle invalide : son nom, le motif et la valeur lue."""
    erreurs = []
    for nom, valeur in variables.items():
        motif = motif_modele_invalide(valeur, prefixes_connus)
        if motif:
            erreurs.append(f'{nom} : {motif} — valeur lue : "{valeur}"')
    return erreurs


def variables_de_modele(environ) -> dict[str, str]:
    """Les variables de modèle effectivement renseignées dans `environ`, valeur nettoyée de ses
    blancs de bord : `IA_MODEL` et toute `IA_MODEL_*`. Une variable vide vaut « non renseignée »."""
    noms = list(VARIABLES_MODELE)
    noms += sorted(n for n in environ if n.startswith("IA_MODEL_") and n not in noms)
    lues = {n: (environ.get(n) or "").strip() for n in noms}
    return {n: v for n, v in lues.items() if v}


def controler_modeles(environ=None) -> None:
    """[US-308 / CA1, CA2] Arrête le démarrage si une variable de modèle est invalide."""
    prefixes = NOMS_FOURNISSEURS_RESERVES | frozenset(FOURNISSEURS_COMPATIBLES)
    erreurs = erreurs_modeles(variables_de_modele(os.environ if environ is None else environ), prefixes)
    if erreurs:
        detail = "\n  ".join(erreurs)
        raise ConfigurationInvalideError(
            "Configuration invalide — nom de modèle refusé, le démarrage s'arrête :\n  "
            f"{detail}\n"
            f"(fichier lu : {os.path.basename(_fichier_env)} ; "
            "un commentaire va sur une ligne à part, jamais en fin de ligne de valeur)"
        )


controler_modeles()


def lire_catalogue_voix(brut: str) -> tuple[tuple[str, str, Optional[str]], ...]:
    """`VOIX_CATALOGUE=id:Nom[:genre],…` → ((id, nom, genre), …), entrées incomplètes ignorées."""
    voix = []
    for entree in (brut or "").split(","):
        morceaux = [m.strip() for m in entree.split(":")]
        if len(morceaux) >= 2 and morceaux[0] and morceaux[1]:
            voix.append((morceaux[0], morceaux[1], (morceaux[2] or None) if len(morceaux) > 2 else None))
    return tuple(voix)


# Voix proposées dans « Mon compagnon » quand la synthèse n'est pas servie par Mistral
# (le catalogue Mistral n'a alors plus de sens). Définie, elle remplace aussi le
# catalogue Mistral. `VOIX_PAR_DEFAUT` doit en faire partie.
VOIX_CATALOGUE = lire_catalogue_voix(os.environ.get("VOIX_CATALOGUE", ""))

# ─────────────────────────────────────────────────────────────────────────────
# [US-233 / CA5] Agent interpréteur — réglages lus ici, sans effet tant
# qu'aucun agent ne les utilise (US-235 et suivantes).
# -----------------------------------------------------------------------------
# AGENT_MODE : "off" (défaut — le bot se comporte comme avant), "ombre" (l'agent
# interprète et journalise ce qu'il AURAIT proposé, sans rien montrer) ou
# "actif" (ses propositions sont affichées). Une valeur inconnue retombe sur
# "off" : une faute de frappe ne doit jamais activer l'agent.
# [Agent d'abord, mesure du 01/11/2026] "prioritaire" : toute phrase libre va
# d'abord à l'agent, qui voit tout le catalogue et les outils de savoir ; les
# règles ne servent plus qu'en mode dégradé (agent indisponible). À mesurer
# avec `tools/evaluer_dialogues.py --mode prioritaire` avant tout usage.
# AGENT_MAX_TOURS : borne de la boucle conversationnelle de l'agent (US-257,
# architecture §12.4 : lecture, proposition, correction après le verdict du
# validateur, réponse) ; un entier strictement positif, 6 sinon.
# ─────────────────────────────────────────────────────────────────────────────
AGENT_MODES = ("off", "ombre", "actif", "prioritaire")
AGENT_MODE = os.environ.get("AGENT_MODE", "off").strip().lower()
if AGENT_MODE not in AGENT_MODES:
    AGENT_MODE = "off"

# ─────────────────────────────────────────────────────────────────────────────
# [US-267 / CA11] Les messages spontanés du compagnon. « oui » : le distributeur
# envoie dans Telegram ce que le veilleur a détecté. Tout autre valeur (défaut
# « non ») : le veilleur détecte toujours, rien ne part. Le retour arrière est ce
# seul réglage, sans redéploiement de code.
# ─────────────────────────────────────────────────────────────────────────────
_VALEURS_OUI = ("oui", "1", "true", "on", "actif")
COMPAGNON_PROACTIF = os.environ.get("COMPAGNON_PROACTIF", "non").strip().lower() in _VALEURS_OUI


def _entier_strictement_positif(nom: str, defaut: int) -> int:
    try:
        valeur = int(os.environ.get(nom, defaut))
    except ValueError:
        return defaut
    return valeur if valeur >= 1 else defaut


AGENT_MAX_TOURS = _entier_strictement_positif("AGENT_MAX_TOURS", 6)

# [US-373 / CA2] Les seuils des signaux du bilan de saison. Valeurs de départ, « à mesurer ».
# Écart (jours) entre la dernière récolte et la fin notée au-delà duquel la date est questionnée.
SIGNAL_ECART_FIN_JOURS = _entier_strictement_positif("SIGNAL_ECART_FIN_JOURS", 60)
# Part (%) des godets d'un lot perdus en pépinière à partir de laquelle le signal est donné.
SIGNAL_PART_PERTES_PCT = _entier_strictement_positif("SIGNAL_PART_PERTES_PCT", 30)
# Écart (jours) de la 1re récolte à la fourchette attendue au-delà duquel il est dit.
SIGNAL_ECART_CALENDRIER_JOURS = _entier_strictement_positif("SIGNAL_ECART_CALENDRIER_JOURS", 14)
# Variation (%) du rendement par pied d'une saison à l'autre à partir de laquelle elle est dite.
SIGNAL_ECART_RENDEMENT_PCT = _entier_strictement_positif("SIGNAL_ECART_RENDEMENT_PCT", 20)

# [US-273 / CA3] Les bornes de l'analyse approfondie, réglables sans redéploiement de code.
# ANALYSE_MAX_TOURS : au plus ce nombre de tours de LECTURE (un tour = un appel du modèle).
# ANALYSE_MAX_JETONS : au-delà de ce cumul de jetons (entrée + sortie), plus aucune lecture ;
# la rédaction finale s'y ajoute. Dans les deux cas, l'analyse rend ce qu'elle a, avec une mention.
ANALYSE_MAX_TOURS = _entier_strictement_positif("ANALYSE_MAX_TOURS", 6)
ANALYSE_MAX_JETONS = _entier_strictement_positif("ANALYSE_MAX_JETONS", 20000)

# ─────────────────────────────────────────────────────────────────────────────
# [US-342 / CA1, CA4] Le moteur du compagnon. « capacites » : les phrases libres du panneau compagnon de
# la PWA vont à la boucle à capacités (`app/services/compagnon/boucle.py`) ; toute autre valeur (défaut
# « ancien ») garde l'ancien moteur (agent, cascade, parseur). Telegram n'est pas concerné (US-346).
# COMPAGNON_ETAPES_MAX : au plus ce nombre d'appels au modèle par tour (6 par défaut).
# ─────────────────────────────────────────────────────────────────────────────
COMPAGNON_MOTEUR_ANCIEN = "ancien"
COMPAGNON_MOTEUR_CAPACITES = "capacites"
def moteur_du_compagnon(brut: Optional[str]) -> str:
    """« capacites » seulement s'il est écrit tel quel : une faute de frappe garde l'ancien moteur."""
    valeur = (brut or "").strip().lower()
    return COMPAGNON_MOTEUR_CAPACITES if valeur == COMPAGNON_MOTEUR_CAPACITES else COMPAGNON_MOTEUR_ANCIEN


_COMPAGNON_MOTEUR_BRUT = os.environ.get("COMPAGNON_MOTEUR", COMPAGNON_MOTEUR_ANCIEN).strip().lower()
COMPAGNON_MOTEUR = moteur_du_compagnon(_COMPAGNON_MOTEUR_BRUT)
COMPAGNON_ETAPES_MAX = _entier_strictement_positif("COMPAGNON_ETAPES_MAX", 6)
# [Plan G2, 3.1] « non » coupe, dans la boucle à capacités, les réponses écrites par le code et les gardes lus sur la
# phrase du jardinier : le modèle rédige seul, les gardes sur l'action restent. Défaut « oui » : rien ne change.
# Sert à mesurer ce que ces réponses apportent (moteur `boucle_sans_ecrites` du lanceur) ; ne se règle pas en production.
COMPAGNON_REPONSES_ECRITES = os.environ.get("COMPAGNON_REPONSES_ECRITES", "oui").strip().lower() != "non"
# [US-343 / CA3, CA6, arbitrage A3] Le fil de conversation : les 12 derniers tours en entier, les plus anciens
# compactés en faits établis. Une pause de plus de COMPAGNON_FIL_PAUSE_H heures clôt la séance : la suivante
# repart sur le seul résumé, tant que la séance close a moins de COMPAGNON_FIL_REPRISE_H heures.
COMPAGNON_FIL_TOURS = _entier_strictement_positif("COMPAGNON_FIL_TOURS", 12)
COMPAGNON_FIL_PAUSE_H = _entier_strictement_positif("COMPAGNON_FIL_PAUSE_H", 3)
COMPAGNON_FIL_REPRISE_H = _entier_strictement_positif("COMPAGNON_FIL_REPRISE_H", 36)

# [US-092 / CA12] Délai maximal par appel LLM, en secondes. Un appel qui
# n'aboutit pas dans ce délai emprunte le même chemin de repli qu'un 429.
IA_TIMEOUT_S = float(os.environ.get("IA_TIMEOUT_S", "30"))

# [US-092 / CA12] Plafond de la temporisation avant l'unique nouvelle tentative.
# La passerelle est appelée depuis des handlers Telegram et des endpoints HTTP :
# au-delà de ce plafond on bascule en mode dégradé plutôt que de faire attendre.
IA_RETRY_MAX_S = float(os.environ.get("IA_RETRY_MAX_S", "2"))

# [US-097 / CA7] E-mail du compte administrateur de la plateforme — seul compte
# autorisé à consulter les métriques de routage. Absent/vide → endpoints admin
# totalement inaccessibles (403), pas de repli sur un compte par défaut.
ADMIN_EMAIL = os.environ.get("ADMIN_EMAIL", "")

# ─────────────────────────────────────────────────────────────────────────────
# [US-316, US-317] Alertes, résumé quotidien et bilan hebdomadaire du pilotage LLM.
# Tous éteints par défaut : « oui » les allume. `PILOTAGE_ALERTES=non` désactive tout
# envoi, les alertes restent journalisées en base. Lus à l'appel (`config.X`), jamais
# importés une fois : un test ou un redémarrage à chaud les change sans recharger.
# ─────────────────────────────────────────────────────────────────────────────
_VALEURS_OUI_PILOTAGE = ("oui", "1", "true", "on", "actif")


def _booleen_pilotage(nom: str) -> bool:
    return os.environ.get(nom, "non").strip().lower() in _VALEURS_OUI_PILOTAGE


def _entier_borne(nom: str, defaut: int, minimum: int, maximum: int) -> int:
    """Entier d'environnement borné ; une valeur absente, illisible ou hors bornes rend `defaut`."""
    try:
        valeur = int(os.environ.get(nom, defaut))
    except (TypeError, ValueError):
        return defaut
    return valeur if minimum <= valeur <= maximum else defaut


PILOTAGE_ALERTES = _booleen_pilotage("PILOTAGE_ALERTES")
PILOTAGE_EVALUATION_MINUTES = _entier_borne("PILOTAGE_EVALUATION_MINUTES", 15, 1, 1440)
PILOTAGE_RESUME_QUOTIDIEN = _booleen_pilotage("PILOTAGE_RESUME_QUOTIDIEN")
PILOTAGE_RESUME_HEURE = _entier_borne("PILOTAGE_RESUME_HEURE", 8, 0, 23)
PILOTAGE_BILAN_HEBDO = _booleen_pilotage("PILOTAGE_BILAN_HEBDO")
# Identifiant Telegram de l'administrateur, quand le compte lié à ADMIN_EMAIL n'a pas de Telegram lié.
ADMIN_TELEGRAM_ID = os.environ.get("ADMIN_TELEGRAM_ID", "").strip()
# Adresse de la PWA d'administration, pour les liens des messages (défaut : FRONTEND_URL + /pilotage/).
PILOTAGE_URL = os.environ.get("PILOTAGE_URL", "").strip().rstrip("/") or f"{FRONTEND_URL.rstrip('/')}/pilotage"

# ─────────────────────────────────────────────────────────────────────────────
# [US-098] Étage 2 — socle de connaissance (recherche plein texte)
# -----------------------------------------------------------------------------
# RAG_ACTIF est un INTERRUPTEUR, pas un verrou de livraison : tant que le corpus
# est vide (il l'est jusqu'à US-099/US-140/US-141), l'étage est inerte de
# lui-même et la cascade se comporte exactement comme avant. Il existe pour
# qu'on puisse le couper en production SANS redéploiement le jour où la mesure
# du CA13 (`python tools/mesurer_corpus_savoir.py`) montrerait que le bon
# fragment ne sort pas dans les trois premiers résultats — cette mesure
# conditionne l'activation de l'étage, elle ne se suppose pas.
RAG_ACTIF = os.environ.get("RAG_ACTIF", "1").strip().lower() not in ("0", "false", "non", "")

# Au-dessus de ce score de confiance global, et à condition que le passage soit
# marqué `verifie`, la réponse est servie telle quelle à coût nul (CA7). En
# dessous, le contexte descend à l'étage de raisonnement.
#
# ⚠️ La valeur 0.6 est étalonnée sur le repli SQLite des tests, où le score est
# une couverture de termes. En production, le score est un `ts_rank_cd`
# normalisé PostgreSQL : la MÊME question n'y produit PAS le même nombre. Les
# deux échelles sont bornées dans [0, 1] mais ne se superposent pas, et un seuil
# repris tel quel rendrait l'étage soit muet, soit trop bavard. C'est
# précisément ce que `python tools/mesurer_corpus_savoir.py` doit établir contre
# la production avant l'arrivée du corpus (US-099/US-140) — la valeur se règle
# alors ici, par variable d'environnement, sans redéploiement.
RAG_SEUIL_CONFIANCE = float(os.environ.get("RAG_SEUIL_CONFIANCE", "0.6"))

# Nombre de passages retenus par recherche. 3 par défaut, comme la cible du
# CA13 (« le bon fragment figure dans les trois premiers résultats ») : au-delà,
# on allongerait le contexte envoyé à l'étage 3 sans améliorer la mesure.
RAG_MAX_PASSAGES = int(os.environ.get("RAG_MAX_PASSAGES", "3"))

# ─────────────────────────────────────────────────────────────────────────────
# [US-165] Pré-diagnostic déterministe à partir des symptômes décrits
# -----------------------------------------------------------------------------
# Score minimal en deçà duquel une description N'EST PAS reconnue comme un
# symptôme du référentiel. C'est le réglage du CA8, celui qui décide entre « je
# n'ai pas de piste » et un rapprochement forcé : le corpus de mesure réserve 25
# de ses 44 entrées à ce seul test d'honnêteté, parce qu'une piste inventée sur
# un symptôme mal compris est le risque le plus élevé de tout l'épic.
#
# ⚠️ Même avertissement d'échelle que RAG_SEUIL_CONFIANCE, et il vaut ici aussi :
# le repli SQLite score une COUVERTURE DE TERMES, PostgreSQL un `ts_rank_cd`
# normalisé. Les deux sont dans [0, 1] et ne se superposent pas. La valeur se
# réétalonne contre la production avec `python tools/mesurer_prediagnostic.py`,
# par variable d'environnement, sans redéploiement.
PREDIAGNOSTIC_SEUIL_SYMPTOME = float(os.environ.get("PREDIAGNOSTIC_SEUIL_SYMPTOME", "0.35"))

# [CA5] « Deux à trois hypothèses sont toujours présentées » — une hypothèse
# unique se lit comme une conclusion, quelle que soit la prudence qui l'entoure.
# Le plafond est ici ; le plancher, lui, n'est pas un réglage : quand le
# croisement n'en produit qu'une, l'application le DIT (voir
# `prediagnostic.ISSUE_PISTE_UNIQUE`) au lieu d'en inventer une seconde.
PREDIAGNOSTIC_MAX_PISTES = int(os.environ.get("PREDIAGNOSTIC_MAX_PISTES", "3"))

# ─────────────────────────────────────────────────────────────────────────────
# [US-068 / CA8] Calendrier cultural — zone climatique par défaut
# -----------------------------------------------------------------------------
# Zone dont un potager lit les fenêtres quand il n'a ni zone choisie par le
# jardinier, ni localisation dont on puisse la déduire. `oceanique` par défaut :
# c'est le climat de la plus grande part des jardins de France métropolitaine.
# Réglable sans redéploiement ; une valeur hors vocabulaire retombe sur
# `oceanique` (voir app.services.calendrier_cultural.zone_par_defaut).
CALENDRIER_ZONE_DEFAUT = os.environ.get("CALENDRIER_ZONE_DEFAUT", "oceanique").strip().lower()

# [US-193 / CA4] Altitude (mètres) à partir de laquelle la zone DÉDUITE d'un
# potager localisé est montagnarde, quelles que soient latitude et longitude.
# 700 m par défaut (à confirmer avec le porteur du produit). Réglable sans
# redéploiement ; le choix du jardinier (`/calendrier zone`) prime toujours.
try:
    CALENDRIER_SEUIL_MONTAGNARD_M = float(os.environ.get("CALENDRIER_SEUIL_MONTAGNARD_M", "700"))
except ValueError:
    CALENDRIER_SEUIL_MONTAGNARD_M = 700.0


# ─────────────────────────────────────────────────────────────────────────────
# État de la configuration, affiché au démarrage du bot
# -----------------------------------------------------------------------------
# Pour contrôler ce que le système RETIENT : la valeur effective de chaque
# réglage, et d'où elle vient — « défini » (environnement ou fichier .env) ou
# « défaut ». Une valeur invalide qui retombe sur son défaut est signalée : une
# faute de frappe dans `AGENT_MODE` ne doit pas passer inaperçue.
#
# Aucun secret n'est jamais affiché : clés, jetons et mots de passe sont rendus
# « défini » ou « absent », sans le moindre caractère de leur valeur.
# ─────────────────────────────────────────────────────────────────────────────
def etat_configuration() -> list[str]:
    """Les lignes à afficher au démarrage : un réglage par ligne, valeur retenue."""
    lignes: list[str] = []

    def _origine(nom: str) -> str:
        return "défini" if nom in os.environ else "défaut"

    def _ligne(nom: str, retenu, invalide: bool = False) -> None:
        brut = os.environ.get(nom)
        alerte = f" ⚠️ « {brut} » non retenu → valeur par défaut" if invalide and brut is not None else ""
        lignes.append(f"   {nom:<30}: {retenu}  ({_origine(nom)}){alerte}")

    def _ligne_modele(nom: str, modele: str, prefixes) -> None:
        motif = motif_modele_invalide(modele, prefixes)
        suite = f" ⚠️ INVALIDE : {motif}" if motif else " ✓ format valide"
        lignes.append(f"   {nom:<30}: {modele}  ({_origine(nom)}){suite}")

    def _secret(nom: str, valeur) -> None:
        lignes.append(f"   {nom:<30}: {'défini' if valeur else 'absent'}")

    existe = os.path.exists(_fichier_env)
    lignes.append(f"   Fichier d'environnement     : {os.path.basename(_fichier_env)} "
                  f"({'chargé' if existe else 'introuvable'})")
    _ligne("APP_ENV", APP_ENV)

    # Agent interpréteur — ce que l'on contrôle le plus souvent.
    brut_mode = os.environ.get("AGENT_MODE")
    _ligne("AGENT_MODE", AGENT_MODE,
           invalide=brut_mode is not None and brut_mode.strip().lower() != AGENT_MODE)
    brut_tours = os.environ.get("AGENT_MAX_TOURS")
    _ligne("AGENT_MAX_TOURS", AGENT_MAX_TOURS,
           invalide=brut_tours is not None and brut_tours.strip() != str(AGENT_MAX_TOURS))
    _ligne("ANALYSE_MAX_TOURS", ANALYSE_MAX_TOURS)
    _ligne("ANALYSE_MAX_JETONS", ANALYSE_MAX_JETONS)
    _ligne("COMPAGNON_PROACTIF", "oui" if COMPAGNON_PROACTIF else "non")
    _ligne("COMPAGNON_MOTEUR", COMPAGNON_MOTEUR,  # [US-342]
           invalide=_COMPAGNON_MOTEUR_BRUT not in (COMPAGNON_MOTEUR_ANCIEN, COMPAGNON_MOTEUR_CAPACITES))
    _ligne("COMPAGNON_ETAPES_MAX", COMPAGNON_ETAPES_MAX)
    _ligne("COMPAGNON_REPONSES_ECRITES", "oui" if COMPAGNON_REPONSES_ECRITES else "non")  # [Plan G2, 3.1]
    _ligne("COMPAGNON_FIL_TOURS", COMPAGNON_FIL_TOURS)  # [US-343]
    _ligne("PILOTAGE_ALERTES", "oui" if PILOTAGE_ALERTES else "non")  # [US-316]
    _ligne("PILOTAGE_RESUME_QUOTIDIEN", "oui" if PILOTAGE_RESUME_QUOTIDIEN else "non")  # [US-317]
    _ligne("PILOTAGE_BILAN_HEBDO", "oui" if PILOTAGE_BILAN_HEBDO else "non")  # [US-317]

    # [US-308 / CA4] Les variables de modèle sont contrôlées au chargement ; ici, on le dit.
    prefixes = NOMS_FOURNISSEURS_RESERVES | frozenset(FOURNISSEURS_COMPATIBLES)
    # Le modèle réellement servi à l'appel, pas la variable lue au chargement.
    for variable, type_appel in (("IA_MODEL_FORT", "lecture"), ("IA_MODEL_TRANSCRIPTION", "transcription"),
                                 ("IA_MODEL_VOIX", "voix")):
        _ligne_modele(variable, IA_MODELE_PAR_TYPE[type_appel], prefixes)
    _ligne("IA_REFLEXION_LECTURE", IA_REFLEXION_LECTURE)
    _ligne("IA_REFLEXION_ANALYSE", IA_REFLEXION_ANALYSE)
    for variable, remplacant in VARIABLES_RENOMMEES.items():
        if os.environ.get(variable, "").strip():
            lignes.append(f"   {variable:<30}: ⚠️ renommé {remplacant}, ignoré : à renommer dans le .env")
    for variable in VARIABLES_MODELE_RETIREES:
        if os.environ.get(variable, "").strip():
            lignes.append(f"   {variable:<30}: ⚠️ réglage retiré, ignoré : à enlever du .env")
    if VOIX_CATALOGUE and VOIX_PAR_DEFAUT not in {v[0] for v in VOIX_CATALOGUE}:
        lignes.append(f"   {'VOIX_PAR_DEFAUT':<30}: ⚠️ « {VOIX_PAR_DEFAUT} » absente de VOIX_CATALOGUE")
    _ligne("VOIX_PAR_DEFAUT", VOIX_PAR_DEFAUT)
    _ligne("VOIX_FORMATS_A_CONVERTIR", ",".join(sorted(VOIX_FORMATS_A_CONVERTIR)) or "aucun")
    _ligne("VOIX_DICTEE_DUREE_MAX_S", VOIX_DICTEE_DUREE_MAX_S)
    _ligne("VOIX_DICTEE_TAILLE_MAX_KO", VOIX_DICTEE_TAILLE_MAX_KO)
    _ligne("VOIX_PLAFOND_DICTEES_JOUR", VOIX_PLAFOND_DICTEES_JOUR)
    _ligne("VOIX_ORAL_MAX_CARACTERES", VOIX_ORAL_MAX_CARACTERES)
    _ligne("VOIX_PLAFOND_LECTURES_JOUR", VOIX_PLAFOND_LECTURES_JOUR)
    _ligne("IA_GROQ_BASE_URL", IA_GROQ_BASE_URL or "adresse du SDK Groq")
    _ligne_modele("IA_MODEL", IA_MODEL, prefixes)
    _ligne("IA_GROQ_REASONING_EFFORT", IA_GROQ_REASONING_EFFORT or "aucun")
    _ligne("MISTRAL_BASE_URL", MISTRAL_BASE_URL or "absente")
    if MISTRAL_API_KEY and not MISTRAL_BASE_URL:
        lignes.append(f"   {'MISTRAL_BASE_URL':<30}: ⚠️ clé Mistral définie mais adresse absente : "
                      "Mistral inutilisable")
    _ligne("VOIX_CATALOGUE", ", ".join(v[0] for v in VOIX_CATALOGUE) or "catalogue Mistral")
    _ligne("FOURNISSEURS_COMPATIBLES", ", ".join(
        f"{nom} → {f['base_url']} (clé {'définie' if f['api_key'] else 'absente'})"
        for nom, f in FOURNISSEURS_COMPATIBLES.items()) or "aucun")
    for ecarte in FOURNISSEURS_ECARTES:
        lignes.append(f"   {'FOURNISSEURS_COMPATIBLES':<30}: ⚠️ écarté : {ecarte}")
    _ligne("IA_TIMEOUT_S", IA_TIMEOUT_S)
    _ligne("IA_RETRY_MAX_S", IA_RETRY_MAX_S)
    _ligne("RAG_ACTIF", "oui" if RAG_ACTIF else "non")
    _ligne("RAG_SEUIL_CONFIANCE", RAG_SEUIL_CONFIANCE)
    _ligne("RAG_MAX_PASSAGES", RAG_MAX_PASSAGES)
    _ligne("PREDIAGNOSTIC_SEUIL_SYMPTOME", PREDIAGNOSTIC_SEUIL_SYMPTOME)
    _ligne("PREDIAGNOSTIC_MAX_PISTES", PREDIAGNOSTIC_MAX_PISTES)
    _ligne("CALENDRIER_ZONE_DEFAUT", CALENDRIER_ZONE_DEFAUT)
    _ligne("CALENDRIER_SEUIL_MONTAGNARD_M", CALENDRIER_SEUIL_MONTAGNARD_M)

    for nom, valeur in (
        ("IA_GROQ_API_KEY", IA_GROQ_API_KEY), ("MISTRAL_API_KEY", MISTRAL_API_KEY),
        ("TELEGRAM_BOT_TOKEN", TELEGRAM_BOT_TOKEN),
        ("DATABASE_URL", DATABASE_URL), ("JWT_SECRET", JWT_SECRET),
        ("BREVO_API_KEY", BREVO_API_KEY), ("GOOGLE_CLIENT_ID", GOOGLE_CLIENT_ID),
        ("GOOGLE_CLIENT_SECRET", GOOGLE_CLIENT_SECRET), ("ADMIN_EMAIL", ADMIN_EMAIL),
    ):
        _secret(nom, valeur)
    return lignes
