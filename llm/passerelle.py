"""
llm/passerelle.py — Passerelle unique vers le fournisseur de modèles [US-092]
=============================================================================
*Le LLM est la ressource de dernier recours, pas le moteur central.* Ce module
est l'endroit qui rend ce principe mesurable : **tout** appel à un modèle de
langage (chat comme transcription) transite par ici, y déclare son type et son
tenant, y est mesuré, et y échoue proprement.

Ce que la passerelle garantit
-----------------------------
* **CA1** — point de passage unique : aucun appel direct au client Groq ne
  subsiste ailleurs dans le code applicatif. L'audit est exécutable
  (`python tools/audit_appels_llm.py`) et rejoué par le test
  `test_us092_ca1_aucun_appel_direct_hors_passerelle`.
* **CA2** — aucun appel anonyme : `appel_type` doit appartenir à `TYPES_APPEL`
  et le `TenantContext` doit être fourni avec un `potager_id`, sinon
  `ContexteAppelManquantError` est levée *avant* tout appel réseau.
* **CA3** — le modèle est choisi **par type d'appel** (`config.IA_MODELE_PAR_TYPE`),
  à partir de quatre variables d'environnement : `IA_MODEL`, `IA_MODEL_FORT`,
  `IA_MODEL_TRANSCRIPTION`, `IA_MODEL_VOIX`.
* **CA4** — la transcription vocale passe par la passerelle (type
  `transcription`), tout en conservant son propre modèle et son propre quota.
* **CA5** — chaque appel alimente la table `conso_tokens` (migration_v31).
  Cette US **mesure**, elle ne plafonne pas : aucun budget, aucun blocage ici.
* **CA6** — les prompts sont assemblés partie fixe en tête, variables en fin,
  pour rester éligibles au cache de prompt du fournisseur. Les jetons servis
  depuis ce cache sont enregistrés séparément (`tokens_cache`) dès que le
  fournisseur les expose.
* **CA8/CA9/CA12** — un 429 est intercepté et converti en
  `QuotaLLMDepasseError` ; un délai dépassé en `DelaiLLMDepasseError` ; une
  panne fournisseur en `FournisseurLLMIndisponibleError`. Les trois héritent de
  `LLMIndisponibleError`, que chaque appelant rattrape pour déclarer son repli
  (à défaut de repli utile : `MESSAGE_REPLI_IA`). Une seule nouvelle tentative
  au maximum, temporisée par l'en-tête `Retry-After`.
* **CA11** — les en-têtes `x-ratelimit-*` renvoyés par le fournisseur sont lus
  au niveau transport (hook httpx) et journalisés. On collecte la matière ; le
  freinage préventif relève de l'US de quotas.
* **CA13** — les journaux de la passerelle ne portent que des métadonnées de
  consommation : jamais de clé, jamais de secret, jamais le contenu d'un prompt
  ou d'un `texte_original`.
* **US-233** — `appeler_chat_outils()` : même passerelle, même type d'appel
  imputé (`agent`), même journal, même consommation, même repli 429, mais avec
  des outils typés (*function calling*) et le retour des appels d'outils. Un
  modèle qui ne gère pas les outils est détecté au premier appel et mémorisé : il
  rend un statut, jamais une exception brute du SDK.
* **Mistral** — un modèle préfixé `mistral/` dans une variable de modèle est servi
  par l'API Mistral (compatible OpenAI, clé `MISTRAL_API_KEY`) avec le même SDK :
  mêmes exceptions, même mesure, même repli. Basculer un type d'appel reste une
  opération de configuration.
* **US-299** — `dicter()` (type `dictee`) et `synthetiser()` (type `voix`) servent
  le compagnon vocal de la PWA (Voxtral). La synthèse Mistral n'est pas au format
  OpenAI : appel dédié à `/v1/audio/speech`, mais même client, même mesure, même
  journal, même indisponibilité typée. Une voix inconnue rend `VoixInconnueError`,
  qui n'est PAS une indisponibilité. Le type `transcription` (Telegram) est intact.

Ce que la passerelle ne fait PAS
--------------------------------
* Aucun plafond, aucun budget, aucun blocage au dépassement — périmètre de l'US
  de quotas, qui consommera la table alimentée ici.
* Aucun repli silencieux d'un modèle vers un autre (arbitrage tranché de l'US) :
  un 429 dégrade fonctionnellement, il ne se rejoue jamais en douce ailleurs,
  sans quoi la saturation que cette US existe pour rendre visible resterait
  invisible.
* Aucun BYOK : `_resoudre_client()` est le point d'extension prévu pour
  « quel client pour ce potager ? » (US-143) ; il retourne aujourd'hui le client
  plateforme du fournisseur qui sert le modèle (Groq ou Mistral).

Ordre de grandeur de consommation avant / après (CA7)
------------------------------------------------------
Consigné dans `docs/AUDIT_PASSERELLE_LLM_US092.md` : la passerelle est une
réorganisation à comportement constant — mêmes prompts, mêmes modèles, mêmes
budgets `max_tokens` qu'avant. Le delta attendu est nul en nominal ; le gain
mesurable vient du cache de prompt (CA6), désormais visible appel par appel.
"""
from __future__ import annotations

import base64
import binascii
import contextvars
import json
import logging
import math
import sys
import time
from dataclasses import dataclass, field
from datetime import date
from typing import Callable, Optional

import groq
from groq import Groq

from app.services.context import TenantContext, current_context
from llm import contexte_appel
from app.services.pilotage import tarifs  # [US-309] grille lue au chargement : invalide, le démarrage s'arrête
from app.config import (
    VERSION_APP,
    IA_GROQ_API_KEY,
    IA_GROQ_BASE_URL,
    IA_MODELE_PAR_TYPE,
    IA_GROQ_REASONING_EFFORT,
    IA_RETRY_MAX_S,
    IA_TIMEOUT_S,
    FOURNISSEURS_COMPATIBLES,
    MISTRAL_API_KEY,
    MISTRAL_BASE_URL,
)
from database.db import SessionLocal
from database.models import ConsoTokens

log = logging.getLogger("potager")


# ─────────────────────────────────────────────────────────────────────────────
# Types d'appel [CA2] — un appel qui n'en déclare aucun est refusé
# ─────────────────────────────────────────────────────────────────────────────
TYPE_CLASSIFICATION = "classification"
TYPE_PARSING        = "parsing"
TYPE_QUESTION       = "question"
TYPE_SYNTHESE       = "synthese"
TYPE_TRANSCRIPTION  = "transcription"
TYPE_AGENT          = "agent"            # [US-233 / CA2] interprétation par appel d'outils
TYPE_COMPAGNON_SIGNAL = "compagnon_signal"  # [US-267 / CA6] rédaction d'un message spontané
TYPE_ANALYSE        = "analyse"          # [US-273 / CA3] analyse approfondie, en lecture seule
TYPE_DICTEE         = "dictee"           # [US-299 / CA1] dictée de la PWA (Voxtral), audio → texte
TYPE_VOIX           = "voix"             # [US-299 / CA2] voix du compagnon (Voxtral), texte → MP3
TYPE_ORAL           = "oral"             # [US-303 / CA9] résumé parlé d'une réponse du compagnon
TYPE_COMPAGNON      = "compagnon"        # [US-342 / CA7] boucle du compagnon à capacités (moteur « capacites »)
TYPE_LECTURE        = "lecture"          # [US-395 / CA1] le modèle lit un message et remplit la fiche des opérations

TYPES_APPEL: frozenset[str] = frozenset({
    TYPE_CLASSIFICATION, TYPE_PARSING, TYPE_QUESTION, TYPE_SYNTHESE, TYPE_TRANSCRIPTION,
    TYPE_AGENT, TYPE_COMPAGNON_SIGNAL, TYPE_ANALYSE, TYPE_DICTEE, TYPE_VOIX, TYPE_ORAL,
    TYPE_COMPAGNON, TYPE_LECTURE,
})

# ─────────────────────────────────────────────────────────────────────────────
# Unité de `tokens_in` / `tokens_out` [US-307 / CA6] — UN seul endroit
# -----------------------------------------------------------------------------
# Le type d'appel dit ce que la ligne compte : des jetons, des secondes d'audio
# (dictée), des caractères (voix). Un type ajouté sans unité déclarée fait échouer
# `tests/test_us307_echange_canal_unite.py`.
# ─────────────────────────────────────────────────────────────────────────────
UNITE_JETON     = "jeton"
UNITE_SECONDE   = "seconde"
UNITE_CARACTERE = "caractere"

UNITES_PAR_TYPE: dict[str, str] = {
    TYPE_CLASSIFICATION:   UNITE_JETON,
    TYPE_PARSING:          UNITE_JETON,
    TYPE_QUESTION:         UNITE_JETON,
    TYPE_SYNTHESE:         UNITE_JETON,
    TYPE_TRANSCRIPTION:    UNITE_JETON,
    TYPE_AGENT:            UNITE_JETON,
    TYPE_COMPAGNON_SIGNAL: UNITE_JETON,
    TYPE_ANALYSE:          UNITE_JETON,
    TYPE_DICTEE:           UNITE_SECONDE,
    TYPE_VOIX:             UNITE_CARACTERE,
    TYPE_ORAL:             UNITE_JETON,
    TYPE_COMPAGNON:        UNITE_JETON,
    TYPE_LECTURE:          UNITE_JETON,
}


def unite_pour(appel_type: str) -> str:
    """[US-307 / CA6] Unité des compteurs d'une ligne de ce type d'appel."""
    try:
        return UNITES_PAR_TYPE[appel_type]
    except KeyError:
        raise ContexteAppelManquantError(
            f"type d'appel LLM sans unité déclarée : {appel_type!r} (voir UNITES_PAR_TYPE)"
        ) from None


# Valeurs de la colonne `conso_tokens.issue` [CA5]
ISSUE_OK      = "ok"
ISSUE_QUOTA   = "quota"
ISSUE_DELAI   = "delai"
ISSUE_ERREUR  = "erreur"
ISSUE_VOIX_INCONNUE = "voix_inconnue"   # [US-299 / CA2] voix refusée par le fournisseur


# ─────────────────────────────────────────────────────────────────────────────
# Exceptions typées [CA8, CA12]
# ─────────────────────────────────────────────────────────────────────────────
class AppelLLMError(Exception):
    """Racine des erreurs de la passerelle."""


class ContexteAppelManquantError(AppelLLMError):
    """[CA2] Appel sans type valide ou sans contexte de tenant — refusé avant
    tout appel réseau. Ce n'est PAS une indisponibilité : c'est un défaut de
    programmation, il ne doit jamais être converti en repli utilisateur."""


class LLMIndisponibleError(AppelLLMError):
    """[CA9] Racine des indisponibilités : c'est l'exception que chaque appelant
    rattrape pour déclarer son comportement de repli. Les trois causes possibles
    mènent au même repli utilisateur mais restent distinguables dans les
    journaux — sans quoi le diagnostic de saturation devient impossible."""

    issue = ISSUE_ERREUR


class QuotaLLMDepasseError(LLMIndisponibleError):
    """[CA8] Le fournisseur a répondu 429 (quota dépassé), nouvelle tentative
    comprise."""

    issue = ISSUE_QUOTA


class DelaiLLMDepasseError(LLMIndisponibleError):
    """[CA12] L'appel n'a pas abouti dans le délai maximal configuré."""

    issue = ISSUE_DELAI


class FournisseurLLMIndisponibleError(LLMIndisponibleError):
    """[CA12] Panne réseau ou 5xx du fournisseur, nouvelle tentative comprise."""

    issue = ISSUE_ERREUR


class VoixInconnueError(AppelLLMError):
    """[US-299 / CA2] Le fournisseur ne connaît pas la voix demandée (Mistral :
    404 `invalid_voice`). Ce n'est PAS une indisponibilité : réessayer plus tard
    n'y change rien, il faut une autre voix (préférence périmée, catalogue changé).
    L'appelant la distingue de `LLMIndisponibleError` pour revenir à la voix par défaut."""

    issue = ISSUE_VOIX_INCONNUE


# [CA9] Message invariable servi au jardinier à défaut de repli utile. Jamais un
# silence, jamais un plantage, jamais une réponse inventée.
MESSAGE_REPLI_IA = (
    "L'analyse avancée par IA est temporairement indisponible, "
    "réessaie dans quelques minutes"
)


# ─────────────────────────────────────────────────────────────────────────────
# Réponse normalisée
# ─────────────────────────────────────────────────────────────────────────────
@dataclass(frozen=True)
class ReponseLLM:
    """Réponse d'un appel passé par la passerelle, accompagnée de sa mesure."""

    texte: str
    modele: str
    appel_type: str
    tokens_in: int = 0
    tokens_out: int = 0
    tokens_cache: int = 0
    latence_ms: int = 0

    @property
    def tokens_total(self) -> int:
        return self.tokens_in + self.tokens_out


# [US-233 / CA1, CA4] Issue d'un appel avec outils. Seul `ok` porte des appels.
STATUT_OK            = "ok"
STATUT_SANS_OUTILS   = "outils_non_supportes"   # le modèle (ou son tool_choice) refuse les outils
STATUT_APPEL_INVALIDE = "appel_invalide"        # le modèle a produit un appel d'outil malformé


@dataclass(frozen=True)
class AppelOutil:
    """Un appel d'outil demandé par le modèle — une PROPOSITION, rien n'est exécuté."""

    nom: str
    arguments: dict
    #: False si les arguments renvoyés ne sont pas un objet JSON lisible ; `arguments`
    #: vaut alors `{}`. L'appelant ne doit jamais traiter ce cas comme « aucun argument ».
    arguments_valides: bool = True
    id: str = ""
    #: [US-395 / CA21] Les arguments tels que reçus, gardés pour expliquer un échec.
    brut: str = field(default="", compare=False)


@dataclass(frozen=True)
class ReponseOutils(ReponseLLM):
    """[US-233 / CA1] Réponse d'un appel avec outils : le texte, plus les appels."""

    appels: tuple[AppelOutil, ...] = ()
    statut: str = STATUT_OK

    @property
    def ok(self) -> bool:
        return self.statut == STATUT_OK


# ─────────────────────────────────────────────────────────────────────────────
# [CA11] En-têtes de limitation de débit — lus au niveau transport
# -----------------------------------------------------------------------------
# Le hook httpx observe TOUTES les réponses du fournisseur, y compris celles qui
# lèvent ensuite une exception SDK (429, 5xx). On mémorise le dernier jeu
# d'en-têtes vu pour le journaliser avec la mesure de l'appel : c'est la matière
# qui permettra, dans l'US de quotas, de freiner *avant* le 429 plutôt que de le
# subir. Aucune décision n'est prise ici.
# ─────────────────────────────────────────────────────────────────────────────
_ENTETES_DEBIT_SUIVIS = (
    "x-ratelimit-limit-requests",
    "x-ratelimit-remaining-requests",
    "x-ratelimit-limit-tokens",
    "x-ratelimit-remaining-tokens",
    "x-ratelimit-reset-requests",
    "x-ratelimit-reset-tokens",
    "retry-after",
)

_derniers_entetes_debit: dict[str, str] = {}


def entetes_debit() -> dict[str, str]:
    """[CA11] Dernier jeu d'en-têtes de limitation de débit observé."""
    return dict(_derniers_entetes_debit)


def _capturer_entetes_debit(reponse) -> None:
    """Hook httpx — mémorise les en-têtes `x-ratelimit-*` de la réponse."""
    try:
        entetes = {
            nom: reponse.headers[nom]
            for nom in _ENTETES_DEBIT_SUIVIS
            if nom in reponse.headers
        }
    except Exception:  # pragma: no cover — un hook ne doit jamais casser l'appel
        return
    if entetes:
        _derniers_entetes_debit.clear()
        _derniers_entetes_debit.update(entetes)


def _creer_client_plateforme() -> Groq:
    """Client Groq de la plateforme.

    `max_retries=0` : la politique de nouvelle tentative est celle de la
    passerelle (CA12 — une seule, temporisée par `Retry-After`), pas celle du
    SDK, qui en tenterait deux de son côté sans que rien n'en soit mesuré.
    """
    try:
        import httpx

        http_client = httpx.Client(
            timeout=IA_TIMEOUT_S,
            event_hooks={"response": [_capturer_entetes_debit]},
        )
        return Groq(
            api_key=IA_GROQ_API_KEY,
            base_url=IA_GROQ_BASE_URL,
            max_retries=0,
            timeout=IA_TIMEOUT_S,
            http_client=http_client,
        )
    except Exception as e:  # pragma: no cover — filet si httpx change de contrat
        log.warning("⚠️  LLM │ hook d'en-têtes de débit indisponible (%s)", type(e).__name__)
        return Groq(api_key=IA_GROQ_API_KEY, base_url=IA_GROQ_BASE_URL, max_retries=0,
                    timeout=IA_TIMEOUT_S)


_client = _creer_client_plateforme()


# ─────────────────────────────────────────────────────────────────────────────
# Fournisseur Mistral — même SDK, même mesure, même repli
# -----------------------------------------------------------------------------
# L'API Mistral est compatible OpenAI : le client Groq lui parle tel quel, à un
# détail près — le SDK préfixe ses routes de `/openai` (`/openai/v1/chat/...`),
# Mistral les sert sous `/v1`. Un hook httpx réécrit le chemin. Les erreurs
# restent donc des `groq.*Error` (429, 5xx, délai) : quota, nouvelle tentative et
# mesure sont ceux de tous les types d'appel, sans second jeu d'exceptions.
# Le modèle est mesuré et journalisé AVEC son préfixe : `conso_tokens` dit qui l'a servi.
# ─────────────────────────────────────────────────────────────────────────────
PREFIXE_MISTRAL = "mistral/"

_client_mistral: Optional[Groq] = None


def _est_mistral(modele: str) -> bool:
    return modele.startswith(PREFIXE_MISTRAL)


def _fournisseur_compatible(modele: str) -> Optional[str]:
    """Nom du fournisseur compatible OpenAI déclaré dans l'env (`<nom>/modèle`), ou None."""
    nom, separateur, _ = modele.partition("/")
    return nom if separateur and nom in FOURNISSEURS_COMPATIBLES else None


def _modele_envoye(modele: str) -> str:
    """Identifiant attendu par le fournisseur : sans le préfixe de routage."""
    if _est_mistral(modele):
        return modele[len(PREFIXE_MISTRAL):]
    if _fournisseur_compatible(modele):
        return modele.partition("/")[2]
    return modele


def _reecrire_chemin_mistral(requete) -> None:
    """Hook httpx — `/openai/v1/...` (route du SDK Groq) → `/v1/...` (route Mistral)."""
    chemin = requete.url.path
    if chemin.startswith("/openai/v1/"):
        requete.url = requete.url.copy_with(path=chemin[len("/openai"):])


def _client_pour_mistral() -> Groq:
    """Client Mistral, créé au premier appel. Sans clé : indisponibilité typée,
    que l'appelant rattrape comme un 429 — jamais un repli muet sur Groq."""
    global _client_mistral
    if not MISTRAL_API_KEY:
        raise FournisseurLLMIndisponibleError("MISTRAL_API_KEY absente : modèle mistral/ inutilisable")
    if not MISTRAL_BASE_URL:
        raise FournisseurLLMIndisponibleError("MISTRAL_BASE_URL absente : modèle mistral/ inutilisable")
    if _client_mistral is None:
        import httpx

        _client_mistral = Groq(
            api_key=MISTRAL_API_KEY,
            base_url=MISTRAL_BASE_URL,
            max_retries=0,
            timeout=IA_TIMEOUT_S,
            http_client=httpx.Client(
                timeout=IA_TIMEOUT_S,
                event_hooks={
                    "request": [_reecrire_chemin_mistral],
                    "response": [_capturer_entetes_debit],
                },
            ),
        )
    return _client_mistral


# ─────────────────────────────────────────────────────────────────────────────
# Fournisseurs compatibles OpenAI déclarés dans l'env (`FOURNISSEURS_COMPATIBLES`)
# -----------------------------------------------------------------------------
# Même SDK, même mesure, même repli que Mistral. L'URL déclarée suit la convention
# OpenAI (elle porte déjà `/v1`) : le hook retire le `/openai/v1` ajouté par le SDK.
# ─────────────────────────────────────────────────────────────────────────────
_clients_compatibles: dict[str, Groq] = {}


def _reecrire_chemin_compatible(requete) -> None:
    """Hook httpx — `<base>/openai/v1/audio/speech` → `<base>/audio/speech`."""
    chemin = requete.url.path
    if "/openai/v1/" in chemin:
        requete.url = requete.url.copy_with(path=chemin.replace("/openai/v1/", "/", 1))


def _client_pour_compatible(nom: str) -> Groq:
    """Client du fournisseur `nom`, créé au premier appel. Clé absente : envoyée vide
    (serveur local sans clé) ; un fournisseur qui l'exige répond 401, rendu en indisponibilité."""
    if nom not in _clients_compatibles:
        import httpx

        declare = FOURNISSEURS_COMPATIBLES[nom]
        _clients_compatibles[nom] = Groq(
            api_key=declare["api_key"] or "sans-cle",
            base_url=declare["base_url"],
            max_retries=0,
            timeout=IA_TIMEOUT_S,
            http_client=httpx.Client(
                timeout=IA_TIMEOUT_S,
                event_hooks={
                    "request": [_reecrire_chemin_compatible],
                    "response": [_capturer_entetes_debit],
                },
            ),
        )
    return _clients_compatibles[nom]


def _adapter_pour_mistral(kwargs: dict) -> dict:
    """Écarts de l'API Mistral avec Groq, corrigés à la sortie :
    * `tool_choice="required"` s'y écrit `"any"` ;
    * une conversation ne peut pas finir sur un message `system` (prompt seul) ;
    * un message assistant porteur d'appels d'outils veut un contenu texte, pas `None` ;
    * [US-350] les modèles Large refusent le glouton (`temperature=0`) sans `top_p=1`."""
    adapte = dict(kwargs)
    if adapte.get("temperature") == 0 and "mistral-large" in str(adapte.get("model", "")):
        adapte["top_p"] = 1
    # Mistral 5 règle la température avec `reasoning_effort` : toute autre valeur que 1.0 est refusée (400).
    if "mistral-5-" in str(adapte.get("model", "")) and "temperature" in adapte:
        adapte["temperature"] = 1.0
    if adapte.get("tool_choice") == "required":
        adapte["tool_choice"] = "any"
    messages = [dict(m) for m in adapte.get("messages", [])]
    if messages and messages[-1].get("role") == "system":
        messages[-1]["role"] = "user"
    for message in messages:
        if message.get("role") == "assistant" and message.get("content") is None:
            message["content"] = ""
    adapte["messages"] = messages
    return adapte


def _texte_du_contenu(contenu) -> str:
    """[US-350] Texte d'une réponse, rendue en chaîne ou en liste de morceaux
    (Mistral Large 4). Seuls les morceaux `text` sont gardés : le raisonnement
    du modèle ne s'adresse pas au jardinier."""
    if isinstance(contenu, list):
        morceaux = [m if isinstance(m, dict) else getattr(m, "__dict__", {}) for m in contenu]
        contenu = "".join(str(m.get("text") or "") for m in morceaux if m.get("type") == "text")
    return (contenu or "").strip()


def _preparer_requete(kwargs: dict, modele: str) -> dict:
    """Paramètres envoyés au fournisseur qui sert `modele`."""
    kwargs = dict(kwargs, model=_modele_envoye(modele))
    return _adapter_pour_mistral(kwargs) if _est_mistral(modele) else kwargs


def _resoudre_client(ctx: TenantContext, modele: str = "") -> Groq:
    """Point d'extension « quel client pour ce potager ? » (US-143 — BYOK).

    Le fournisseur se lit sur le modèle : `mistral/…` → client Mistral, `<nom>/…`
    → fournisseur compatible déclaré dans l'env, sinon le client plateforme Groq.
    La clé propre à un potager n'existe pas encore.
    """
    if _est_mistral(modele):
        return _client_pour_mistral()
    nom = _fournisseur_compatible(modele)
    if nom:
        return _client_pour_compatible(nom)
    return _client


# ─────────────────────────────────────────────────────────────────────────────
# Garde de contexte [CA2]
# ─────────────────────────────────────────────────────────────────────────────
def _valider_appel(appel_type: str, ctx: Optional[TenantContext]) -> TenantContext:
    """Refuse tout appel anonyme ou non typé, avant le moindre octet réseau."""
    if appel_type not in TYPES_APPEL:
        raise ContexteAppelManquantError(
            f"type d'appel LLM invalide : {appel_type!r} "
            f"(attendu parmi {sorted(TYPES_APPEL)})"
        )
    if ctx is None or getattr(ctx, "potager_id", None) is None:
        raise ContexteAppelManquantError(
            f"appel LLM '{appel_type}' sans contexte de tenant : "
            "un appel non imputable ne serait compté nulle part"
        )
    return ctx


def modele_pour(appel_type: str) -> str:
    """[CA3] Modèle configuré pour ce type d'appel (variable d'environnement)."""
    if appel_type not in TYPES_APPEL:
        raise ContexteAppelManquantError(f"type d'appel LLM invalide : {appel_type!r}")
    return IA_MODELE_PAR_TYPE[appel_type]


# ─────────────────────────────────────────────────────────────────────────────
# Mesure [CA5]
# ─────────────────────────────────────────────────────────────────────────────
#: [US-306 / CA6] Vrai quand le dernier appel du traitement a rendu un objet factice
#: (`unittest.mock`) : le modèle est simulé, rien n'a été consommé.
_dernier_appel_simule: "contextvars.ContextVar[bool]" = contextvars.ContextVar(
    "dernier_appel_simule", default=False
)


def _est_factice(objet) -> bool:
    """Objet issu de `unittest.mock` ? Sans importer le module : s'il n'est pas chargé,
    rien dans le processus ne peut être un factice."""
    mock = sys.modules.get("unittest.mock")
    return mock is not None and isinstance(objet, mock.NonCallableMock)


def _base_de_session_de_test(db) -> bool:
    """[US-306 / CA6] La base de la session est SQLite ou porte « test » dans son nom
    (même définition que `app.services.mode_test.base_de_test`)."""
    try:
        from app.services.mode_test import base_de_test
        return base_de_test(str(db.get_bind().url))
    except Exception:  # noqa: BLE001 — dans le doute, on ne persiste pas un appel simulé
        return False


def _chiffrer(modele: str, unite: str, tokens_in: int, tokens_out: int, tokens_cache: int,
              issue: str) -> "tarifs.Cout":
    """[US-309 / CA4, CA5] Coût de l'appel d'après la grille en vigueur. Ne lève jamais : un calcul
    impossible donne un coût nul (NULL), le fournisseur déduit du modèle et la version de la grille."""
    grille = tarifs.GRILLE
    try:
        return tarifs.chiffrer(grille, modele, unite, tokens_in, tokens_out, tokens_cache, issue,
                               compatibles=FOURNISSEURS_COMPATIBLES)
    except Exception:  # noqa: BLE001 — la mesure ne casse jamais un appel réussi
        log.warning("⚠️  CONSO LLM │ coût non chiffrable (%s)", modele, exc_info=True)
        fournisseur, _ = tarifs.fournisseur_et_modele(modele, FOURNISSEURS_COMPATIBLES)
        return tarifs.Cout(fournisseur, None, grille.version)


def _enregistrer_conso(
    ctx: TenantContext,
    appel_type: str,
    modele: str,
    tokens_in: int,
    tokens_out: int,
    tokens_cache: int,
    latence_ms: int,
    issue: str,
) -> None:
    """Écrit une ligne dans `conso_tokens`. Ne lève jamais : la mesure est de
    l'observabilité, une panne d'écriture ne doit pas casser un appel réussi.

    [US-306 / CA2] La provenance n'est pas un paramètre : elle est lue dans le
    contexte d'appel (`llm/contexte_appel.py`) posé par le point d'entrée.
    [US-306 / CA6] Un appel simulé n'écrit rien hors d'une base de session de test."""
    db = None
    try:
        db = SessionLocal()
        simule = _dernier_appel_simule.get() or contexte_appel.simulation_declaree()
        if simule and not _base_de_session_de_test(db):
            log.info("🔌 LLM %-14s │ appel simulé : aucune ligne écrite hors base de test", appel_type)
            return
        provenance = contexte_appel.resoudre_provenance(appel_type, ctx.user_id)
        unite = unite_pour(appel_type)
        cout = _chiffrer(modele, unite, tokens_in, tokens_out, tokens_cache, issue)
        db.add(ConsoTokens(
            potager_id   = ctx.potager_id,
            user_id      = ctx.user_id,
            date         = date.today(),
            appel_type   = appel_type,
            modele       = modele,
            tokens_in    = tokens_in,
            tokens_out   = tokens_out,
            tokens_cache = tokens_cache,
            latence_ms   = latence_ms,
            issue        = issue,
            provenance   = provenance,
            # [US-307] Tout vient du contexte posé à l'entrée de l'interaction, rien d'un appelant.
            echange_ref  = contexte_appel.echange_a_ecrire(),
            canal        = contexte_appel.resoudre_canal(provenance),
            version_app  = VERSION_APP,
            unite        = unite,
            # [US-309] Le coût est CALCULÉ ICI, à l'écriture, et figé : changer la grille plus tard
            # ne modifie aucune ligne déjà écrite.
            fournisseur    = cout.fournisseur,
            cout_micro_eur = cout.cout_micro_eur,
            tarif_version  = cout.tarif_version,
        ))
        db.commit()
    except Exception as e:
        log.warning("⚠️  CONSO LLM │ enregistrement impossible : %s", type(e).__name__)
        if db is not None:
            try:
                db.rollback()
            except Exception:
                pass
    finally:
        if db is not None:
            try:
                db.close()
            except Exception:
                pass


def _journaliser(
    ctx: TenantContext, appel_type: str, modele: str,
    tokens_in: int, tokens_out: int, tokens_cache: int,
    latence_ms: int, issue: str, detail: str = "",
) -> None:
    """[CA7, CA11, CA13] Journal de consommation — métadonnées uniquement.
    Aucun prompt, aucun contenu utilisateur, aucune clé n'y transite.

    `detail` : précision d'une issue en échec (US-233 — statut d'un appel d'outils),
    jamais un contenu."""
    log.info(
        "🔌 LLM %-14s │ modele=%s │ potager=%s │ in=%d out=%d cache=%d │ %d ms │ issue=%s%s",
        appel_type, modele, ctx.potager_id, tokens_in, tokens_out,
        tokens_cache, latence_ms, issue, f" ({detail})" if detail else "",
    )
    if _derniers_entetes_debit:
        log.info("📉 LLM DEBIT       │ %s", _derniers_entetes_debit)


def _mesurer(usage) -> tuple[int, int, int]:
    """Extrait (tokens_in, tokens_out, tokens_cache) de l'objet `usage` du SDK.

    [CA6] `tokens_cache` reste à 0 tant que le fournisseur n'expose pas les
    jetons servis depuis son cache de prompt ; dès qu'il le fait, ils sont
    distingués ici sans changement d'appelant.
    """
    def _entier(valeur) -> int:
        return valeur if isinstance(valeur, int) else 0

    if usage is None:
        return 0, 0, 0
    tokens_in  = _entier(getattr(usage, "prompt_tokens", None))
    tokens_out = _entier(getattr(usage, "completion_tokens", None))

    details = getattr(usage, "prompt_tokens_details", None)
    tokens_cache = _entier(getattr(details, "cached_tokens", None)) if details is not None else 0
    return tokens_in, tokens_out, tokens_cache


# ─────────────────────────────────────────────────────────────────────────────
# Politique de nouvelle tentative [CA12]
# ─────────────────────────────────────────────────────────────────────────────
def _delai_retry_after(erreur: Exception) -> float:
    """Temporisation à respecter, lue dans l'en-tête `Retry-After` de l'erreur.

    Plafonnée par `IA_RETRY_MAX_S` : la passerelle est appelée depuis des
    handlers Telegram et des endpoints HTTP, on ne dort jamais longtemps —
    au-delà, on bascule en mode dégradé, ce qui rend justement la saturation
    visible au lieu de la faire attendre.
    """
    brut = None
    reponse = getattr(erreur, "response", None)
    if reponse is not None:
        try:
            brut = reponse.headers.get("retry-after")
        except Exception:
            brut = None
    if brut is None:
        brut = _derniers_entetes_debit.get("retry-after")
    try:
        delai = float(brut)
    except (TypeError, ValueError):
        delai = 0.5
    return max(0.0, min(delai, IA_RETRY_MAX_S))


def _convertir(erreur: Exception) -> LLMIndisponibleError:
    """Convertit une erreur du SDK en exception typée de la passerelle [CA8]."""
    if isinstance(erreur, groq.RateLimitError):
        return QuotaLLMDepasseError("quota du fournisseur de modèles dépassé (429)")
    if isinstance(erreur, groq.APITimeoutError):
        return DelaiLLMDepasseError(f"délai maximal dépassé ({IA_TIMEOUT_S} s)")
    return FournisseurLLMIndisponibleError(
        f"fournisseur de modèles indisponible ({type(erreur).__name__})"
    )


def _est_rejouable(erreur: Exception) -> bool:
    """[CA12] Une seule nouvelle tentative, sur 429 et 5xx uniquement.
    Un délai dépassé n'est pas rejoué : il emprunte directement le repli."""
    if isinstance(erreur, groq.RateLimitError):
        return True
    if isinstance(erreur, groq.APITimeoutError):
        return False
    statut = getattr(erreur, "status_code", None)
    return isinstance(statut, int) and statut >= 500


def _executer_avec_repli(
    appel, ctx: TenantContext, appel_type: str, modele: str,
    classer: Optional[Callable[[Exception], Optional[AppelLLMError]]] = None,
):
    """Exécute `appel()` en appliquant la politique CA12 puis, en cas d'échec,
    mesure l'appel raté (CA5 — les échecs sont comptés eux aussi) et lève
    l'exception typée correspondante (CA8).

    `classer` : [US-299] reconnaît une erreur propre au type d'appel (voix
    inconnue) avant la conversion en indisponibilité ; rend `None` sinon."""
    debut = time.monotonic()
    derniere: Exception | None = None
    _dernier_appel_simule.set(False)

    for tentative in range(2):  # 1 appel + 1 nouvelle tentative au maximum
        try:
            resultat = appel()
            _dernier_appel_simule.set(_est_factice(resultat))  # [US-306 / CA6]
            return resultat, int((time.monotonic() - debut) * 1000)
        except (groq.APIStatusError, groq.APIConnectionError, groq.APITimeoutError) as e:
            derniere = e
            if tentative == 0 and _est_rejouable(e):
                attente = _delai_retry_after(e)
                log.warning(
                    "🔁 LLM %-14s │ %s → nouvelle tentative dans %.1f s",
                    appel_type, type(e).__name__, attente,
                )
                if attente:
                    time.sleep(attente)
                continue
            break

    latence_ms = int((time.monotonic() - debut) * 1000)
    typee = (classer(derniere) if classer is not None else None) or _convertir(derniere)
    _journaliser(ctx, appel_type, modele, 0, 0, 0, latence_ms, typee.issue)
    _enregistrer_conso(ctx, appel_type, modele, 0, 0, 0, latence_ms, typee.issue)
    raise typee from derniere


# ─────────────────────────────────────────────────────────────────────────────
# Modèles sans `reasoning_effort` — famille "compound" (ex: groq/compound-mini)
# -----------------------------------------------------------------------------
# `groq/compound` et `groq/compound-mini` sont des systèmes agentiques (recherche
# web / exécution de code intégrées côté serveur), pas des modèles de
# raisonnement : passer `reasoning_effort` leur fait renvoyer une erreur 400
# "reasoning_effort is not supported". Comme `reasoning=True` est le défaut de
# la plupart des appels (voir `appeler_chat`), basculer un type d'appel dessus
# via une variable de modèle casserait sans cette exemption. Même exemption pour
# les modèles `mistral/` : l'API Mistral ne connaît pas ce paramètre. Et pour les
# fournisseurs compatibles déclarés dans l'env : ce réglage est propre à Groq, un
# modèle qui ne raisonne pas (gpt-4o…) le refuserait.
# ─────────────────────────────────────────────────────────────────────────────
def _accepte_reasoning_effort(modele: str) -> bool:
    return not (modele.startswith("groq/compound") or _est_mistral(modele)
                or _fournisseur_compatible(modele))


# ─────────────────────────────────────────────────────────────────────────────
# Étapes communes aux appels de chat (avec ou sans outils)
# ─────────────────────────────────────────────────────────────────────────────
def _construire_messages(
    prompt_fixe: str, prompt_variable: str,
    message_utilisateur: Optional[str], role_prompt: str = "system",
) -> list[dict]:
    """[CA6] Partie fixe en tête, variables ensuite, message utilisateur à part."""
    contenu_prompt = prompt_fixe + prompt_variable
    if message_utilisateur is None:
        return [{"role": role_prompt, "content": contenu_prompt}]
    return [
        {"role": "system", "content": contenu_prompt},
        {"role": "user",   "content": message_utilisateur},
    ]


def _clore_appel(
    ctx: TenantContext, appel_type: str, modele: str, chat, latence_ms: int,
) -> tuple[int, int, int]:
    """Mesure, journalise et impute un appel de chat RÉUSSI (CA5, CA7), puis
    alimente l'accumulateur de cascade. Retourne (tokens_in, tokens_out, tokens_cache)."""
    tokens_in, tokens_out, tokens_cache = _mesurer(getattr(chat, "usage", None))
    _journaliser(ctx, appel_type, modele, tokens_in, tokens_out, tokens_cache, latence_ms, ISSUE_OK)
    _enregistrer_conso(ctx, appel_type, modele, tokens_in, tokens_out, tokens_cache,
                       latence_ms, ISSUE_OK)

    # [US-097 / CA5] Alimente l'accumulateur de cascade s'il est armé — voir
    # demarrer_mesure_cascade(). N'a aucun effet hors d'une cascade en cours.
    accumulateur = _accumulateur_cascade.get()
    if accumulateur is not None:
        accumulateur[0] += tokens_in + tokens_out
    return tokens_in, tokens_out, tokens_cache


# ─────────────────────────────────────────────────────────────────────────────
# API publique — chat
# ─────────────────────────────────────────────────────────────────────────────
def appeler_chat(
    *,
    appel_type: str,
    ctx: Optional[TenantContext],
    prompt_fixe: str,
    prompt_variable: str = "",
    message_utilisateur: Optional[str] = None,
    max_tokens: int = 512,
    temperature: float = 0.0,
    reasoning: bool = True,
    role_prompt: str = "system",
) -> ReponseLLM:
    """Unique porte de sortie vers un modèle de chat.

    [CA6] Le prompt est assemblé **partie fixe en tête, variables en fin** :
    `prompt_fixe` (invariant d'un appel à l'autre, donc cacheable côté
    fournisseur) puis `prompt_variable` (date du jour, historique, contexte),
    et enfin `message_utilisateur` dans un message séparé. Les appelants ne
    concatènent jamais eux-mêmes dans l'autre sens.

    Lève `ContexteAppelManquantError` si l'appel n'est pas imputable (CA2), et
    `LLMIndisponibleError` (quota / délai / panne) si le fournisseur n'a pas
    répondu (CA8, CA12).
    """
    ctx = _valider_appel(appel_type, ctx)
    modele = modele_pour(appel_type)
    client = _resoudre_client(ctx, modele)

    messages = _construire_messages(prompt_fixe, prompt_variable, message_utilisateur, role_prompt)

    kwargs = {
        "model": modele,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
        "stream": False,
    }
    if reasoning and IA_GROQ_REASONING_EFFORT and _accepte_reasoning_effort(modele):
        kwargs["reasoning_effort"] = IA_GROQ_REASONING_EFFORT

    chat, latence_ms = _executer_avec_repli(
        lambda: client.chat.completions.create(**_preparer_requete(kwargs, modele)), ctx, appel_type, modele
    )

    tokens_in, tokens_out, tokens_cache = _clore_appel(ctx, appel_type, modele, chat, latence_ms)

    contenu = chat.choices[0].message.content
    return ReponseLLM(
        texte        = _texte_du_contenu(contenu),
        modele       = modele,
        appel_type   = appel_type,
        tokens_in    = tokens_in,
        tokens_out   = tokens_out,
        tokens_cache = tokens_cache,
        latence_ms   = latence_ms,
    )


# ─────────────────────────────────────────────────────────────────────────────
# API publique — chat avec outils [US-233 / CA1, CA4]
# -----------------------------------------------------------------------------
# Le modèle PROPOSE des appels d'outils typés ; la passerelle les rend tels
# quels et n'en exécute aucun. Deux échecs propres à cette famille d'appels ne
# sont pas des indisponibilités et ne lèvent donc pas d'exception :
#   * le modèle ne gère pas les outils (ou refuse `tool_choice`) — détecté au
#     premier appel, MÉMORISÉ : les appels suivants ne coûtent plus un aller-retour ;
#   * le modèle a produit un appel malformé (`tool_use_failed`) — un résultat de
#     mesure, pas une panne.
# Quota, délai et panne fournisseur restent ceux de tous les types d'appel.
# ─────────────────────────────────────────────────────────────────────────────
@dataclass(frozen=True)
class _EchecOutils:
    """Marqueur interne : un 400 propre aux outils, sorti de la boucle de repli."""

    statut: str


#: (clé du client, modèle) → False quand ce modèle a refusé les outils. Seuls les
#: refus sont mémorisés : un modèle qui les gère n'a rien à retenir.
_CAPACITE_OUTILS: dict[tuple[str, str], bool] = {}


def reinitialiser_capacites_outils() -> None:
    """Oublie les modèles mémorisés comme « sans outils » (changement de clé, tests)."""
    _CAPACITE_OUTILS.clear()


def _cle_capacite(client: Groq, ctx: TenantContext, modele: str) -> tuple[str, str]:
    """Un client propre à un potager (BYOK, US-143) a sa propre capacité : le même
    modèle peut être gelé chez l'un et pas chez l'autre."""
    plateforme = client in (_client, _client_mistral) or client in _clients_compatibles.values()
    return ("plateforme" if plateforme else f"potager:{ctx.potager_id}", modele)


def _statut_echec_outils(erreur: Exception) -> Optional[str]:
    """Reconnaît les deux 400 propres aux outils ; None pour toute autre erreur.

    Le SDK range le détail dans `body` (parfois sous la clé `error`). On lit le
    code d'abord, le texte ensuite, car les fournisseurs ne disent pas « outils
    non supportés » d'une seule façon.
    """
    corps = getattr(erreur, "body", None)
    detail = corps.get("error", corps) if isinstance(corps, dict) else {}
    if not isinstance(detail, dict):
        detail = {}
    if str(detail.get("code", "")).lower() == "tool_use_failed":
        return STATUT_APPEL_INVALIDE
    message = (str(detail.get("message", "")) or str(erreur)).lower()
    if ("tool" in message or "function" in message) and any(
        marque in message
        for marque in ("not support", "unsupported", "does not support", "not available")
    ):
        return STATUT_SANS_OUTILS
    return None


#: [INC-018] Longueur gardée de la génération rejetée dans le journal.
_LONGUEUR_GENERATION_REJETEE = 600


def _generation_rejetee(erreur: Exception) -> str:
    """[INC-018] Ce que le modèle a tenté d'appeler quand le serveur a refusé l'appel
    (`failed_generation` du 400 `tool_use_failed`), tronqué. Vide si absent."""
    corps = getattr(erreur, "body", None)
    detail = corps.get("error", corps) if isinstance(corps, dict) else {}
    generation = detail.get("failed_generation") if isinstance(detail, dict) else None
    texte = " ".join(str(generation or "").split())
    if len(texte) > _LONGUEUR_GENERATION_REJETEE:
        texte = texte[:_LONGUEUR_GENERATION_REJETEE] + "…"
    return texte


def _extraire_appels(message) -> tuple[AppelOutil, ...]:
    """Appels d'outils du message du modèle. Un argument illisible n'est jamais
    pris pour « aucun argument » : il est signalé (`arguments_valides=False`)."""
    appels = []
    for brut in getattr(message, "tool_calls", None) or []:
        fonction = getattr(brut, "function", None)
        texte = getattr(fonction, "arguments", None)
        arguments: dict = {}
        valides = True
        if isinstance(texte, dict):
            arguments = texte
        elif isinstance(texte, str) and texte.strip():
            try:
                lu = json.loads(texte)
            except ValueError:
                lu = None
            if isinstance(lu, dict):
                arguments = lu
            else:
                valides = False
        elif texte not in (None, ""):
            valides = False
        appels.append(AppelOutil(
            nom=str(getattr(fonction, "name", "") or ""),
            arguments=arguments,
            arguments_valides=valides,
            id=str(getattr(brut, "id", "") or ""),
            brut=texte if isinstance(texte, str) else "",
        ))
    return tuple(appels)


def appeler_chat_outils(
    *,
    ctx: Optional[TenantContext],
    outils: list[dict],
    prompt_fixe: str,
    prompt_variable: str = "",
    message_utilisateur: Optional[str] = None,
    historique: Optional[list[dict]] = None,
    tool_choice: "str | dict" = "required",
    appel_type: str = TYPE_AGENT,
    max_tokens: int = 1024,
    temperature: float = 0.0,
    reasoning: bool = True,
    reflexion: Optional[str] = None,
) -> ReponseOutils:
    """Appel de chat avec outils typés (*function calling*) — le modèle propose.

    `outils` : schémas au format OpenAI (`{"type": "function", "function": {...}}`).
    `tool_choice` : `"required"` par défaut — à cet étage le modèle choisit
    TOUJOURS un outil, il ne répond jamais en texte libre (architecture §3.3).
    `reflexion` [US-395] : niveau de raisonnement demandé EXPLICITEMENT, quel que soit
    le fournisseur (sans lui, Mistral Large 4 prend « high »). Il prime sur `reasoning`.
    `historique` [US-237] : les tours précédents de la boucle bornée (appels de
    l'assistant, résultats des outils de lecture), ajoutés après la phrase ; le
    préfixe (système, phrase) reste identique d'un tour à l'autre.

    Retourne une `ReponseOutils`. `statut` vaut `ok`, ou `outils_non_supportes` /
    `appel_invalide` (alors sans appels, jamais d'exception brute du SDK). Lève
    `ContexteAppelManquantError` pour un appel non imputable (CA2) et
    `LLMIndisponibleError` pour quota / délai / panne, comme `appeler_chat`.
    """
    if not outils:
        raise ValueError("appeler_chat_outils exige au moins un outil")
    ctx = _valider_appel(appel_type, ctx)
    modele = modele_pour(appel_type)
    client = _resoudre_client(ctx, modele)

    cle = _cle_capacite(client, ctx, modele)
    if _CAPACITE_OUTILS.get(cle) is False:
        log.info("🔌 LLM %-14s │ modele=%s │ outils refusés (mémorisé) → aucun appel réseau",
                 appel_type, modele)
        return ReponseOutils(texte="", modele=modele, appel_type=appel_type,
                             statut=STATUT_SANS_OUTILS)

    kwargs = {
        "model": modele,
        "messages": _construire_messages(prompt_fixe, prompt_variable, message_utilisateur)
                    + list(historique or []),
        "temperature": temperature,
        "max_tokens": max_tokens,
        "stream": False,
        "tools": outils,
        "tool_choice": tool_choice,
    }
    if reflexion:
        kwargs["reasoning_effort"] = reflexion
    elif reasoning and IA_GROQ_REASONING_EFFORT and _accepte_reasoning_effort(modele):
        kwargs["reasoning_effort"] = IA_GROQ_REASONING_EFFORT

    def _appel():
        try:
            return client.chat.completions.create(**_preparer_requete(kwargs, modele))
        except groq.BadRequestError as e:
            statut = _statut_echec_outils(e)
            if statut is None:
                raise
            if statut == STATUT_APPEL_INVALIDE:
                # Sans cette trace, un schéma trop strict est indiscernable d'un modèle
                # qui comprend mal : l'appel disparaît et la phrase part ailleurs.
                log.warning("🔌 LLM %-14s │ modele=%s │ appel d'outil rejeté │ generation=%s",
                            appel_type, modele, _generation_rejetee(e) or "(absente)")
            return _EchecOutils(statut)

    brut, latence_ms = _executer_avec_repli(_appel, ctx, appel_type, modele)

    if isinstance(brut, _EchecOutils):
        if brut.statut == STATUT_SANS_OUTILS:
            _CAPACITE_OUTILS[cle] = False
        _journaliser(ctx, appel_type, modele, 0, 0, 0, latence_ms, ISSUE_ERREUR, brut.statut)
        _enregistrer_conso(ctx, appel_type, modele, 0, 0, 0, latence_ms, ISSUE_ERREUR)
        return ReponseOutils(texte="", modele=modele, appel_type=appel_type,
                             latence_ms=latence_ms, statut=brut.statut)

    tokens_in, tokens_out, tokens_cache = _clore_appel(ctx, appel_type, modele, brut, latence_ms)
    message = brut.choices[0].message
    return ReponseOutils(
        texte        = _texte_du_contenu(getattr(message, "content", None)),
        modele       = modele,
        appel_type   = appel_type,
        tokens_in    = tokens_in,
        tokens_out   = tokens_out,
        tokens_cache = tokens_cache,
        latence_ms   = latence_ms,
        appels       = _extraire_appels(message),
    )


# ─────────────────────────────────────────────────────────────────────────────
# API publique — transcription [CA4]
# ─────────────────────────────────────────────────────────────────────────────
def transcrire(
    *,
    ctx: Optional[TenantContext],
    chemin_fichier: str,
    nom_fichier: str = "audio.ogg",
    langue: str = "fr",
) -> ReponseLLM:
    """Transcription vocale — même passerelle, même mesure, même mode dégradé.

    [CA4] Le modèle et le quota restent propres à la transcription (Whisper est
    compté séparément côté fournisseur) : c'est précisément le quota qui
    saturera le premier en usage vocal, et il serait invisible hors passerelle.
    Le nombre de jetons n'a pas de sens ici (facturation à la seconde d'audio) :
    la ligne `conso_tokens` porte la latence et l'issue, jetons à zéro.
    """
    ctx = _valider_appel(TYPE_TRANSCRIPTION, ctx)
    modele = modele_pour(TYPE_TRANSCRIPTION)
    client = _resoudre_client(ctx, modele)

    def _appel():
        with open(chemin_fichier, "rb") as audio:
            return client.audio.transcriptions.create(
                file=(nom_fichier, audio),
                model=_modele_envoye(modele),
                language=langue,
                response_format="text",
            )

    brut, latence_ms = _executer_avec_repli(_appel, ctx, TYPE_TRANSCRIPTION, modele)

    _journaliser(ctx, TYPE_TRANSCRIPTION, modele, 0, 0, 0, latence_ms, ISSUE_OK)
    _enregistrer_conso(ctx, TYPE_TRANSCRIPTION, modele, 0, 0, 0, latence_ms, ISSUE_OK)

    # Selon le fournisseur, `response_format="text"` rend une chaîne ou un objet `Transcription` (champ `text`).
    texte = brut if isinstance(brut, str) else getattr(brut, "text", None)

    return ReponseLLM(
        texte      = (texte or "").strip(),
        modele     = modele,
        appel_type = TYPE_TRANSCRIPTION,
        latence_ms = latence_ms,
    )


# ─────────────────────────────────────────────────────────────────────────────
# API publique — compagnon vocal de la PWA [US-299]
# -----------------------------------------------------------------------------
# Dictée et voix sont deux types d'appel à part, distincts de `transcription`
# (Telegram, Groq Whisper) : la PWA peut changer de fournisseur sans toucher le
# bot (D7). Facturation à l'audio, pas au jeton : `conso_tokens.tokens_in` porte
# les SECONDES d'audio pour `dictee` et les CARACTÈRES envoyés pour `voix`
# (`tokens_out` à zéro) — le type d'appel dit l'unité, sans migration.
# ─────────────────────────────────────────────────────────────────────────────
FORMATS_VOIX: frozenset[str] = frozenset({"mp3", "opus", "wav", "flac", "pcm"})


@dataclass(frozen=True)
class ReponseDictee:
    """[US-299 / CA1] Texte transcrit d'une dictée, et sa mesure."""

    texte: str
    modele: str
    duree_audio_s: int = 0
    latence_ms: int = 0


@dataclass(frozen=True)
class ReponseVoix:
    """[US-299 / CA2] Audio synthétisé (octets bruts, jamais écrits en base), et sa mesure."""

    audio: bytes = field(repr=False)
    format_audio: str = "mp3"
    modele: str = ""
    nb_caracteres: int = 0
    latence_ms: int = 0


def _client_mesure(ctx: TenantContext, appel_type: str, modele: str) -> Groq:
    """Client du fournisseur, l'échec compris dans la mesure : sans `MISTRAL_API_KEY`,
    l'appel est journalisé et compté (issue `erreur`) avant de rendre l'indisponibilité."""
    try:
        return _resoudre_client(ctx, modele)
    except LLMIndisponibleError as e:
        _journaliser(ctx, appel_type, modele, 0, 0, 0, 0, e.issue, "client indisponible")
        _enregistrer_conso(ctx, appel_type, modele, 0, 0, 0, 0, e.issue)
        raise


def _echec_reponse(ctx: TenantContext, appel_type: str, modele: str,
                   latence_ms: int, motif: str) -> FournisseurLLMIndisponibleError:
    """Réponse 200 inexploitable : mesurée comme un échec, rendue en indisponibilité."""
    _journaliser(ctx, appel_type, modele, 0, 0, 0, latence_ms, ISSUE_ERREUR, motif)
    _enregistrer_conso(ctx, appel_type, modele, 0, 0, 0, latence_ms, ISSUE_ERREUR)
    return FournisseurLLMIndisponibleError(f"réponse du fournisseur inexploitable ({motif})")


def _duree_audio(brut, duree_s: Optional[float]) -> int:
    """Secondes d'audio facturées : `usage.prompt_audio_seconds` de Mistral s'il est
    rendu, sinon la durée fournie par l'appelant, arrondies à la seconde supérieure."""
    usage = getattr(brut, "usage", None)
    if isinstance(usage, dict):
        valeur = usage.get("prompt_audio_seconds")
    else:
        valeur = getattr(usage, "prompt_audio_seconds", None)
    if not isinstance(valeur, (int, float)) or isinstance(valeur, bool):
        valeur = duree_s
    try:
        return max(0, math.ceil(float(valeur))) if valeur is not None else 0
    except (TypeError, ValueError):
        return 0


def lister_voix_mistral() -> list[dict]:
    """[US-300 / CA4] Voix prédéfinies du catalogue Mistral, telles que l'API les rend
    (`id` UUID, `slug` = identifiant à envoyer à la synthèse, `name`, `languages`,
    `gender`). Le filtre `language` de l'API est ignoré et la page fait 10 voix par
    défaut : on demande 100 voix et le tri par langue est fait par l'appelant.

    Pas un appel de modèle (rien n'est facturé, rien n'est compté dans `conso_tokens`).
    Lève `LLMIndisponibleError` sans clé, en délai dépassé ou en panne : l'appelant
    se replie sur sa liste de secours.
    """
    try:
        client = _client_pour_mistral()
        brut = client.get("/v1/audio/voices", cast_to=object,
                          options={"params": {"limit": 100, "type": "preset"}})
    except LLMIndisponibleError:
        raise
    except (groq.APIStatusError, groq.APIConnectionError, groq.APITimeoutError) as e:
        raise _convertir(e) from e
    elements = brut.get("items") if isinstance(brut, dict) else None
    if not isinstance(elements, list):
        raise FournisseurLLMIndisponibleError("liste des voix inexploitable")
    return [e for e in elements if isinstance(e, dict)]


def extrait_voix_mistral(voix_uuid: str) -> Optional[bytes]:
    """[US-300 / CA6] Extrait audio fourni par Mistral pour une voix (`voices.get_sample_audio`),
    ou `None` si l'API n'en rend pas. Ne lève jamais : l'appelant synthétise alors la
    phrase d'essai. Réponse acceptée en octets bruts ou en JSON `audio_data` base64."""
    try:
        client = _client_pour_mistral()
        brut = client.get(f"/v1/audio/voices/{voix_uuid}/sample", cast_to=object)
    except Exception as e:  # noqa: BLE001 — l'extrait est un confort, jamais une erreur
        log.info("🔊 VOIX │ extrait Mistral indisponible (%s)", type(e).__name__)
        return None
    if isinstance(brut, (bytes, bytearray)):
        return bytes(brut) or None
    encode = brut.get("audio_data") if isinstance(brut, dict) else None
    try:
        return base64.b64decode(encode, validate=True) or None if isinstance(encode, str) else None
    except (binascii.Error, ValueError):
        return None


def dicter(
    *,
    ctx: Optional[TenantContext],
    contenu: bytes,
    nom_fichier: str,
    langue: str = "fr",
    duree_s: Optional[float] = None,
) -> ReponseDictee:
    """[US-299 / CA1, CA3, CA4] Transcrit une dictée de la PWA (type `dictee`).

    L'audio est passé en mémoire : rien n'est écrit sur disque ni en base (CA7).
    `nom_fichier` porte l'extension, d'après laquelle le fournisseur lit le format.
    Lève `LLMIndisponibleError` (clé absente, délai, 5xx, 429), jamais une
    exception brute du SDK.
    """
    ctx = _valider_appel(TYPE_DICTEE, ctx)
    modele = modele_pour(TYPE_DICTEE)
    client = _client_mesure(ctx, TYPE_DICTEE, modele)

    def _appel():
        return client.audio.transcriptions.create(
            file=(nom_fichier, contenu),
            model=_modele_envoye(modele),
            language=langue,
        )

    brut, latence_ms = _executer_avec_repli(_appel, ctx, TYPE_DICTEE, modele)
    texte = getattr(brut, "text", None)
    if not isinstance(texte, str):
        raise _echec_reponse(ctx, TYPE_DICTEE, modele, latence_ms, "sans texte")

    duree = _duree_audio(brut, duree_s)
    _journaliser(ctx, TYPE_DICTEE, modele, duree, 0, 0, latence_ms, ISSUE_OK,
                 f"{duree} s d'audio")
    _enregistrer_conso(ctx, TYPE_DICTEE, modele, duree, 0, 0, latence_ms, ISSUE_OK)
    return ReponseDictee(texte=texte.strip(), modele=modele,
                         duree_audio_s=duree, latence_ms=latence_ms)


def _voix_inconnue(erreur: Exception) -> Optional[VoixInconnueError]:
    """[US-299 / CA2] Mistral refuse une voix par un 404 `invalid_voice` (code 3051) ;
    un identifiant de modèle qui n'accepte pas la voix rend le même motif. Tout autre
    4xx reste une indisponibilité du fournisseur."""
    statut = getattr(erreur, "status_code", None)
    if statut not in (400, 404, 422):
        return None
    try:
        corps = json.dumps(getattr(erreur, "body", None), ensure_ascii=False, default=str)
    except (TypeError, ValueError):
        corps = ""
    corps = (corps + " " + str(getattr(erreur, "message", ""))).lower()
    if "voice" in corps or "3051" in corps:
        return VoixInconnueError(f"voix inconnue du fournisseur ({statut})")
    return None


def synthetiser(
    *,
    ctx: Optional[TenantContext],
    texte: str,
    voix_id: str,
    format_audio: str = "mp3",
) -> ReponseVoix:
    """[US-299 / CA2, CA3, CA4] Synthétise `texte` avec la voix `voix_id` (type `voix`).

    L'API Mistral n'est pas au format OpenAI (`voice_id`, audio rendu en base64
    dans `audio_data`) : appel HTTP dédié à `/v1/audio/speech`, par le même client
    que le chat — donc même délai, mêmes erreurs typées, même mesure.
    Tout autre fournisseur (déclaré dans `FOURNISSEURS_COMPATIBLES`, ou Groq) est
    appelé au format OpenAI (`voice`, audio rendu en octets).
    Lève `VoixInconnueError` si la voix est refusée, `LLMIndisponibleError` sinon.
    Le texte n'est jamais journalisé : seul son nombre de caractères l'est.
    """
    ctx = _valider_appel(TYPE_VOIX, ctx)
    if not texte or not texte.strip():
        raise ValueError("synthèse vocale d'un texte vide")
    if format_audio not in FORMATS_VOIX:
        raise ValueError(
            f"format audio inconnu : {format_audio!r} (attendu parmi {sorted(FORMATS_VOIX)})"
        )
    modele = modele_pour(TYPE_VOIX)
    nb_caracteres = len(texte)
    client = _client_mesure(ctx, TYPE_VOIX, modele)

    if _est_mistral(modele):
        def _appel():
            return client.post(
                "/v1/audio/speech",
                cast_to=object,
                body={
                    "model":           _modele_envoye(modele),
                    "input":           texte,
                    "voice_id":        voix_id,
                    "response_format": format_audio,
                },
            )
    else:
        def _appel():
            # Format OpenAI : l'audio est lu DANS l'appel, pour qu'une coupure en cours
            # de lecture soit une erreur mesurée comme les autres.
            return client.audio.speech.create(
                model=_modele_envoye(modele),
                input=texte,
                voice=voix_id,
                response_format=format_audio,
            ).read()

    brut, latence_ms = _executer_avec_repli(_appel, ctx, TYPE_VOIX, modele,
                                            classer=_voix_inconnue)
    if isinstance(brut, (bytes, bytearray)):
        audio = bytes(brut)
    else:
        encode = brut.get("audio_data") if isinstance(brut, dict) else None
        try:
            audio = base64.b64decode(encode, validate=True) if isinstance(encode, str) else b""
        except (binascii.Error, ValueError):
            audio = b""
    if not audio:
        raise _echec_reponse(ctx, TYPE_VOIX, modele, latence_ms, "sans audio")

    _journaliser(ctx, TYPE_VOIX, modele, nb_caracteres, 0, 0, latence_ms, ISSUE_OK,
                 f"{nb_caracteres} caractères")
    _enregistrer_conso(ctx, TYPE_VOIX, modele, nb_caracteres, 0, 0, latence_ms, ISSUE_OK)
    return ReponseVoix(audio=audio, format_audio=format_audio, modele=modele,
                       nb_caracteres=nb_caracteres, latence_ms=latence_ms)


# ─────────────────────────────────────────────────────────────────────────────
# [US-097 / CA5] Mesure des jetons d'une cascade complète (routage inclus)
# -----------------------------------------------------------------------------
# `conso_tokens` compte chaque appel isolément ; le routeur (`llm/routeur.py`)
# a besoin du TOTAL des jetons consommés pour produire UNE réponse, y compris
# l'appel de classification qui la précède. Plutôt qu'une nouvelle table ou un
# identifiant de corrélation à threader partout, un accumulateur de contexte
# borné à la durée de la cascade suffit : `demarrer_mesure_cascade()` l'arme,
# chaque `appeler_chat()` qui s'exécute pendant que l'accumulateur est actif y
# ajoute ses jetons, `cumul_mesure_cascade()` lit le total et désarme.
# ─────────────────────────────────────────────────────────────────────────────
_accumulateur_cascade: "contextvars.ContextVar[Optional[list[int]]]" = contextvars.ContextVar(
    "accumulateur_tokens_cascade", default=None
)


def demarrer_mesure_cascade() -> contextvars.Token:
    """[US-097] Arme l'accumulateur pour la cascade en cours. Retourne un jeton
    à passer à `cumul_mesure_cascade()` une fois la cascade terminée."""
    return _accumulateur_cascade.set([0])


def cumul_mesure_cascade(jeton: contextvars.Token) -> int:
    """[US-097] Total des jetons consommés depuis `demarrer_mesure_cascade()`,
    puis désarme l'accumulateur (restaure l'état précédent)."""
    accumulateur = _accumulateur_cascade.get()
    total = accumulateur[0] if accumulateur else 0
    _accumulateur_cascade.reset(jeton)
    return total


def contexte_courant() -> TenantContext:
    """Contexte tenant à imputer quand l'appelant n'en fournit pas explicitement.

    [CA2] Ce n'est PAS une dérogation à l'interdiction des appels anonymes :
    `current_context()` (US-046) résout le potager actif réellement armé pour
    l'Update / la requête en cours. La passerelle, elle, refuse toujours un
    contexte absent.
    """
    return current_context()
