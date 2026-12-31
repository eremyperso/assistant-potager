"""
app/api/main.py — Assistant Potager v2 (moteur Groq, gratuit)
─────────────────────────────────────────────────────
Endpoints :
  GET  /health      → vérifier que l'API tourne
  POST /ask         → poser une question analytique
  GET  /stats       → stats JSON instantanées (sans LLM)
  GET  /historique  → derniers événements avec filtres

Authentification [US-044] :
  POST /auth/register            → créer un compte (e-mail + mot de passe)
  POST /auth/login                → connexion → access token (15 min) + refresh token (30 j)
  POST /auth/refresh               → nouvel access token à partir d'un refresh token valide
  GET  /auth/verify-email          → valide le lien de vérification reçu par e-mail (CA9/CA10)
  POST /auth/resend-verification   → renvoie un e-mail de vérification (CA12)

Connexion Google — OpenID Connect [US-090] :
  GET  /auth/oauth/providers          → connecteurs réellement disponibles ici (CA4)
  GET  /auth/oauth/google/start       → redirige vers Google (Authorization Code + PKCE)
  GET  /auth/oauth/google/callback    → retour Google → jetons applicatifs US-044
Tous les endpoints métier ci-dessus exigent désormais un access token valide
(en-tête `Authorization: Bearer <token>`), sauf /health. La connexion est
refusée (403 EMAIL_NOT_VERIFIED) tant que l'e-mail du compte n'est pas
vérifié (CA11) — sauf pour les comptes créés avant cette fonctionnalité,
réputés vérifiés (migration_v24.sql).

Onboarding self-service [US-048] :
  POST   /potagers                              → créer un potager (owner + potager actif)
  GET    /potagers/{id}                          → détail d'un potager, réservé à ses membres [US-082]
  PATCH  /potagers/{id}                          → modifier nom/ville/localisation (owner) [US-074]
  POST   /parcelles                              → créer une parcelle (editor min.) [US-058]
  POST   /potagers/{id}/invitations              → inviter un membre par code (owner)
  POST   /invitations/{code}/accepter            → accepter une invitation
  GET    /potagers/{id}/membres                  → lister les membres d'un potager
  DELETE /potagers/{id}/membres/{membre_user_id} → retirer un membre (owner)
  PATCH  /potagers/{id}/membres/{membre_user_id} → changer le rôle d'un membre / passer la main (owner) [US-085]
  POST   /potagers/{id}/quitter                  → se retirer soi-même d'un potager (tout membre, sauf le dernier owner) [US-086]
  POST   /potagers/{id}/archiver                → archiver un potager, lecture seule (owner) [US-083]
  POST   /potagers/{id}/desarchiver              → désarchiver un potager (owner) [US-083]
  GET    /potagers/{id}/impact-suppression       → décompte réel avant suppression (owner) [US-084]
  DELETE /potagers/{id}                          → supprimer un potager archivé, délai de grâce 30 j (owner) [US-084]
  GET    /potagers/corbeille                     → potagers supprimés restaurables (owner) [US-084]
  POST   /potagers/{id}/restaurer                → restaurer un potager supprimé (owner) [US-084]

Geste préparé dans la PWA, confirmé au compagnon [US-196] :
  POST   /gestes/intentions  → dépose un geste dans la file, rend le lien profond Telegram
  GET    /gestes/file        → ce qui attend d'être confirmé, et ce qui vient d'en sortir
  DELETE /gestes/file/{id}   → retire un geste de la file depuis l'application
  DELETE /gestes/file/sortis → acquitte ce qui a été vidé (US-224 / CA18)
                            et la phrase équivalente à dicter — n'écrit AUCUN événement

Météo personnalisée [US-075] :
  GET /meteo → météo du jour + prévision 5 jours, sur la localisation du potager actif

Observabilité de la cascade de réponses + retour du jardinier [US-097] :
  POST /routage/{routage_log_id}/retour  → avis 👍/👎 sur une réponse de savoir/raisonnement
  GET  /admin/routage/metriques          → métriques de routage (réservé à ADMIN_EMAIL)
  GET  /admin/savoir/lacunes             → questions que la base de connaissance ne sert pas [US-098]
  GET  /admin/routage/retours-negatifs   → questions les plus souvent jugées mauvaises (réservé)

Pilotage de la consommation du modèle [US-310] — lecture seule, réservé à ADMIN_EMAIL :
  GET  /admin/pilotage/synthese          → chiffres de la période et de la période précédente
  GET  /admin/pilotage/series            → une mesure par jour (ou par heure), ventilée
  GET  /admin/pilotage/ventilation       → classement d'une dimension pour une mesure
  GET  /admin/pilotage/echanges          → coût, jetons et appels par échange (médiane, P95, max)
  GET  /admin/pilotage/cout              → coût, mois en cours, projection, jardiniers actifs [US-313]
  GET  /admin/pilotage/fiabilite         → issues, quotas, latences, grille de quotas, échecs [US-314]
  GET  /admin/pilotage/derives           → appels et échanges par version de l'application [US-315]
  GET  /admin/pilotage/potagers          → consommation par potager, bandeau, usage élevé [US-319]
  GET  /admin/pilotage/potagers/{id}     → fiche d'un potager [US-319]
  GET  /admin/pilotage/utilisateurs      → consommation par jardinier + tâches automatiques [US-319]
  GET  /admin/pilotage/utilisateurs/{id} → fiche d'un jardinier [US-319]
  GET  /admin/pilotage/seuils            → seuils, 50 dernières alertes, interrupteurs [US-316, US-317]
  PATCH /admin/pilotage/seuils/{id}      → active/désactive un seuil ou change sa valeur [US-316]
"""
import logging
import os
import re
from datetime import date
from ipaddress import ip_address
from typing import Annotated, Literal, Optional
from urllib.parse import urlencode
from fastapi import FastAPI, HTTPException, Query, Depends, Request, UploadFile, File, Form
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.staticfiles import StaticFiles
from fastapi import Response
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

# app/api/main.py -> app/api -> app -> racine du dépôt (VERSION, frontend/dist, static/)
_RACINE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# ── Version [US-008] ────────────────────────────────────────────────────────────
def _lire_version() -> str:
    try:
        _base = _RACINE
        with open(os.path.join(_base, "VERSION"), encoding="utf-8") as _f:
            return _f.read().strip()
    except OSError:
        return "inconnue"

_APP_VERSION = _lire_version()

from database.db import Base, engine, SessionLocal, tenant_scope, current_potager_id
import utils.stock as _stock_mod
from utils.observations import build_observations_index
# [US-092] Mode dégradé : une indisponibilité du fournisseur de modèles est
# convertie en 503 explicite portant le message de repli, jamais en erreur brute.
from llm import contexte_appel  # [US-307]
from llm.passerelle import LLMIndisponibleError, MESSAGE_REPLI_IA
from database.models import User, Potager
from app.services.context import default_context, TenantContext, DEFAULT_POTAGER_ID
from app.services.compagnon.actions_menees import CANAL_PWA, canal_courant  # [US-261]
from app.services import auth as svc_auth
from app.services import bilan_saison as svc_bilan_saison  # [US-367]
from app.services import cloture_saison as svc_cloture  # [US-374]
from app.services import email as svc_email
from app.services import previsions_meteo as svc_previsions_meteo  # [US-182]
from app.services import liaison_telegram as svc_liaison_telegram
from app.services.compagnon import decisions as svc_decisions  # [US-260, US-270]
from app.services.compagnon import echange_pwa as svc_echange_pwa  # [US-270]
from app.services.compagnon import deux_canaux as svc_deux_canaux  # [US-272]
from app.services.compagnon import gestes_conversation as svc_gestes_dits  # [US-270]
from app.services.compagnon import orchestrateur as svc_orchestrateur  # [US-270]
from app.services import telegram_notify as svc_telegram_notify  # [US-091]
from app.services import oauth_google as svc_oauth_google  # [US-090]
from app.services import potager_actif as svc_potager_actif
from app.services import potagers as svc_potagers
from app.services import evenements as svc_evenements
from app.services import gestes_lot_ecran as svc_gestes_lot_ecran  # [US-362]
from app.services import carnet_compagnon as svc_carnet  # [US-265]
from app.services import voix as svc_voix  # [US-300]
from app.services.voix import transcription as svc_dictee  # [US-302]
from app.services.voix import oral as svc_oral  # [US-303]
from app.services.voix import lecture as svc_lecture  # [US-304]
from app.services import lots_pepiniere as svc_lots_pepiniere  # [US-216]
from app.services.permissions import PermissionInsuffisanteError, PotagerArchiveError  # [US-047, US-083]
from app.services import stats as svc_stats
from app.services import plan as svc_plan
from app.services import taches_plan as svc_taches_plan  # [US-328]
from app.services import parcelles as svc_parcelles
from app.services import stock as svc_stock  # [US-065]
from app.services import familles as svc_familles  # [US-067]
from app.services import calendrier_cultural as svc_calendrier  # [US-068]
from app.services import recalage_calendrier as svc_recalage  # [US-070]
from app.services import etapes_culture as svc_etapes  # [US-320]
from app.services import geometrie as svc_geometrie  # [US-326]
from app.services import suivi_culture as svc_suivi  # [US-322]
from app.services import culture_de_saison as svc_saison  # [US-365]
from app.services import repartition_rangs as svc_rangs  # [US-198]
from app.services import rotation as svc_rotation  # [US-163, US-231]
from app.services import confiance_semis as svc_confiance  # [US-178]
from app.services import echeances_lots as svc_echeances  # [US-214]
from app.services import fiche_culture as svc_fiche_culture  # [US-164, US-206]
from app.services import vue_cultures as svc_vue_cultures  # [US-204]
from utils.culture_resolve import normaliser_culture
from utils.parcelles import largeur_deduite  # [US-225]
from utils.reste_pieds import libelle_sans_nombre, poids_et_pieds  # [US-402]
from app.services import retours as svc_retours  # [US-097]
from app.services import metriques_routage as svc_metriques_routage  # [US-097]
from app.services.pilotage import acteurs as svc_pilotage_acteurs  # [US-319]
from app.services.pilotage import agregats as svc_pilotage_agregats  # [US-310]
from app.services.pilotage import cout as svc_pilotage_cout  # [US-313]
from app.services.pilotage import derives as svc_pilotage_derives  # [US-315]
from app.services.pilotage import fiabilite as svc_pilotage_fiabilite  # [US-314]
from app.services.pilotage import seuils as svc_pilotage_seuils  # [US-316]
from app.services import file_gestes as svc_file_gestes  # [US-196, US-224]
from app.services import relances_file as svc_relances_file  # [US-224]
from app.services import contexte_semis as svc_contexte_semis  # [US-069]
from app.config import APP_ENV, FRONTEND_URL, ADMIN_EMAIL  # [US-044, US-090, US-097]
from app import config as app_config  # [US-302] réglages de la dictée

# ── Logs de l'API : sans cette configuration, les log.info du logger « potager »
# (orchestrateur, commandes, passerelle LLM) ne sortent pas côté API. Même format
# que le bot ; no-op si app.bot.noyau a déjà configuré le logging.
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s │ %(levelname)s │ %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logging.getLogger("httpx").setLevel(logging.WARNING)

log = logging.getLogger("potager")


# ── [US-090 / CA19] Masquage des secrets OAuth dans les logs d'accès ───────────
# Le code d'autorisation Google transite en clair dans la query string du
# callback : sans ce filtre, le logger d'accès d'uvicorn l'écrirait tel quel
# dans les journaux du serveur. Le filtre s'applique à la source (le logger
# `uvicorn.access`) plutôt qu'au format de log, pour couvrir aussi les
# éventuelles traces d'exception qui reprennent l'URL.
class _FiltreSecretsOAuth(logging.Filter):
    """Remplace la valeur des paramètres sensibles par `[masqué]` dans les logs."""

    _MOTIF = re.compile(r"\b(code|id_token|code_verifier|client_secret)=[^&\s\"']+")

    def _masquer(self, texte: str) -> str:
        return self._MOTIF.sub(r"\1=[masqué]", texte)

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            record.msg = self._masquer(record.msg)
        if isinstance(record.args, tuple):
            record.args = tuple(
                self._masquer(arg) if isinstance(arg, str) else arg for arg in record.args
            )
        return True


logging.getLogger("uvicorn.access").addFilter(_FiltreSecretsOAuth())

def _ips_proxies_confiance() -> set[str]:
    """[US-044] Proxies autorisés à fournir l'IP client via X-Forwarded-For."""
    valeur = os.environ.get("API_TRUSTED_PROXY_IPS", "127.0.0.1,::1")
    return {ip.strip() for ip in valeur.split(",") if ip.strip()}


_PROXIES_CONFIANCE = _ips_proxies_confiance()


def _urls_documentation_api(app_env: str) -> dict[str, Optional[str]]:
    """[US-044] URLs de documentation ouvertes hors prod, fermées en production."""
    if app_env.strip().lower() == "prod":
        return {"docs_url": None, "redoc_url": None, "openapi_url": None}
    return {"docs_url": "/docs", "redoc_url": "/redoc", "openapi_url": "/openapi.json"}


def _ip_valide(candidate: str) -> bool:
    try:
        ip_address(candidate)
        return True
    except ValueError:
        return False


def _cle_rate_limit_ip(request: Request) -> str:
    """[US-044 / CA8] Clé de rate limit par IP réelle derrière Nginx.

    X-Forwarded-For n'est honoré que si la requête arrive d'un proxy local de
    confiance ; sinon un client pourrait forger l'en-tête et contourner les
    limites applicatives.
    """
    ip_proxy = request.client.host if request.client else ""
    forwarded_for = request.headers.get("X-Forwarded-For", "")
    if ip_proxy in _PROXIES_CONFIANCE and forwarded_for:
        ip_client = forwarded_for.split(",")[0].strip()
        if _ip_valide(ip_client):
            return ip_client
        log.warning("[US-044] X-Forwarded-For invalide ignoré — proxy=%s", ip_proxy)
    return get_remote_address(request)


app = FastAPI(
    title="Les bons gestes 🌿",
    version=_APP_VERSION,
    **_urls_documentation_api(APP_ENV),
)
Base.metadata.create_all(bind=engine)   # crée la table si elle n'existe pas

# ── Rate limiting [US-044 / CA8] — protège /auth/login et /auth/register ──────
limiter = Limiter(key_func=_cle_rate_limit_ip, default_limits=["60/minute"])
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)


def _cle_rate_limit_par_compte(request: Request) -> str:
    """[US-091 / CA17] Clé de débit par compte plutôt que par IP — un même
    utilisateur ne doit pas pouvoir contourner la limite en changeant de
    réseau, et plusieurs comptes derrière la même IP (box familiale, réseau
    partagé) ne doivent pas se limiter mutuellement, alors que le deep-link
    multiplie les appels à cet endpoint.

    Décode directement le Bearer token plutôt que de dépendre de
    `get_current_user` (les dépendances FastAPI ne sont pas résolues avant que
    slowapi n'évalue la clé) — retombe sur l'IP si l'en-tête est absent ou
    invalide, la dépendance de la route rejettera alors la requête avec le bon
    code d'erreur ; la limite par IP reste un filet de sécurité dans ce cas."""
    entete = request.headers.get("authorization", "")
    if entete.lower().startswith("bearer "):
        try:
            payload = svc_auth.decoder_access_token(entete[7:].strip())
            return f"user:{payload['sub']}"
        except (svc_auth.TokenExpireError, svc_auth.TokenInvalideError):
            pass
    return _cle_rate_limit_ip(request)

# ── CORS — autorise le frontend Netlify + dev local ────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",        # dev React local
        "http://localhost:5173",        # dev Vite local
        "http://localhost:3001",        # dev de la PWA d'administration [US-311]
        "https://*.netlify.app",        # frontend Netlify (prod)
    ],
    allow_methods=["GET", "POST", "PUT", "DELETE", "PATCH"],  # DELETE [US-048] membres, PATCH [US-074] modifier_potager, PUT [US-265, US-301] carnet et voix (en dev, Vite → API)
    allow_headers=["Authorization", "Content-Type"],
)


# [US-043] Arme app.potager_id (défense en profondeur RLS) pour toute la durée
# de traitement de chaque requête HTTP. [US-044] Le potager_id reste celui de
# default_context() (DEFAULT_POTAGER_ID) tant que US-046 (potager actif choisi
# par l'utilisateur authentifié) n'est pas livrée — seul user_id/role varient
# désormais avec get_current_user_ctx() ci-dessous.
@app.middleware("http")
async def _tenant_context_middleware(request, call_next):
    # [US-261] Une écriture faite par l'API est une action menée depuis la PWA.
    canal_courant.set(CANAL_PWA)
    # [US-307 / CA3] Chaque requête ouvre un échange ; toutes les lignes de consommation écrites
    # pendant son traitement le partagent. La PWA peut en reprendre un (dictée → message).
    contexte_appel.ouvrir_echange()
    with tenant_scope(default_context().potager_id):
        return await call_next(request)


# ── Authentification [US-044] ──────────────────────────────────────────────────
_security = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(_security),
) -> User:
    """[CA4/CA5] Dépendance FastAPI : exige un access token JWT valide, renvoie
    l'utilisateur authentifié — SANS résoudre de potager (identité seule).

    Renvoie 401 avec un `code` distinct selon le cas (absent / invalide /
    expiré) pour permettre au front de déclencher un refresh automatique
    uniquement sur `token_expired`. Utilisée pour les endpoints qui n'ont pas
    besoin de scope potager (ex. génération de code de liaison Telegram,
    listing des potagers — un utilisateur peut agir sur ces endpoints avant
    même d'appartenir à un potager).
    """
    if credentials is None:
        raise HTTPException(
            status_code=401,
            detail={"code": "token_missing", "message": "Authentification requise"},
        )
    try:
        payload = svc_auth.decoder_access_token(credentials.credentials)
    except svc_auth.TokenExpireError:
        raise HTTPException(
            status_code=401,
            detail={"code": "token_expired", "message": "Session expirée, veuillez la rafraîchir"},
        )
    except svc_auth.TokenInvalideError:
        raise HTTPException(
            status_code=401,
            detail={"code": "token_invalid", "message": "Token invalide"},
        )

    db = SessionLocal()
    try:
        user = svc_auth.obtenir_utilisateur_par_id(db, int(payload["sub"]))
        if user is None:
            raise HTTPException(
                status_code=401,
                detail={"code": "token_invalid", "message": "Utilisateur introuvable"},
            )
        return user
    finally:
        db.close()


def get_current_user_ctx(user: User = Depends(get_current_user)) -> TenantContext:
    """[US-046 / CA6] Dépendance FastAPI : identité + potager actif réel — pour
    tous les endpoints métier qui lisent/écrivent des données scopées par
    potager. Renvoie 409 explicite si l'utilisateur n'appartient à aucun
    potager (CA5) — plus de DEFAULT_POTAGER_ID en dur."""
    db = SessionLocal()
    try:
        try:
            tenant_ctx = svc_potager_actif.resoudre_tenant_context(db, user.id)
            # [US-043] Réarme le GUC RLS avec le vrai potager (le middleware
            # l'avait initialisé sur default_context().potager_id avant que
            # cette dépendance ne s'exécute).
            current_potager_id.set(tenant_ctx.potager_id)
            return tenant_ctx
        except svc_potager_actif.AucunPotagerError:
            raise HTTPException(
                status_code=409,
                detail={"code": "no_potager", "message": "Aucun potager associé à ce compte"},
            )
    finally:
        db.close()


def est_administrateur(user: User) -> bool:
    """[US-097 / US-311] Vrai si le compte est l'administrateur de la plateforme (`ADMIN_EMAIL`,
    comparaison insensible à la casse). `ADMIN_EMAIL` absent ou vide → faux pour tout le monde."""
    return bool(ADMIN_EMAIL) and (user.email or "").strip().lower() == ADMIN_EMAIL.strip().lower()


def require_admin_user(user: User = Depends(get_current_user)) -> User:
    """[US-097 / CA7] Dépendance FastAPI : réserve un endpoint au compte
    administrateur de la plateforme (`ADMIN_EMAIL`, variable d'environnement).
    `ADMIN_EMAIL` absent/vide → 403 systématique, jamais de repli implicite."""
    if not est_administrateur(user):
        raise HTTPException(status_code=403, detail="Réservé à l'administrateur de la plateforme")
    return user


def ctx_pour_potager_consulte(db, ctx: TenantContext, potager_id: Optional[int]) -> TenantContext:
    """[US-083 / CA7] `potager_id` optionnel permet de consulter un autre
    potager que l'actif (typiquement un potager archivé, en lecture seule) —
    vérifie l'accès de l'utilisateur et renvoie un TenantContext ciblant ce
    potager. Sans `potager_id`, renvoie `ctx` (potager actif) inchangé.

    [Test] `isinstance` plutôt que `is None` : les tests qui appellent les
    fonctions d'endpoint directement (hors résolution FastAPI, cf.
    `test_us039_observations_frontend.py`) laissent `potager_id` à sa valeur
    par défaut `Query(default=None)` quand il n'est pas explicitement passé —
    jamais résolue en `None` puisque `Depends`/`Query` ne s'exécutent pas."""
    if not isinstance(potager_id, int):
        return ctx
    potager_detail = svc_potager_actif.obtenir_potager(db, ctx.user_id, potager_id)
    if potager_detail is None:
        raise HTTPException(status_code=403, detail="Vous n'êtes pas membre de ce potager")
    return TenantContext(user_id=ctx.user_id, potager_id=potager_id, role=potager_detail.get("role"))


class RegisterRequest(BaseModel):
    email: str
    mot_de_passe: str
    nom: Optional[str] = None
    website: Optional[str] = None


class LoginRequest(BaseModel):
    email: str
    mot_de_passe: str


class RefreshRequest(BaseModel):
    refresh_token: str


class ResendVerificationRequest(BaseModel):
    email: str


class MotDePasseOublieRequest(BaseModel):
    email: str


class ReinitialiserMotDePasseRequest(BaseModel):
    token: str
    nouveau_mot_de_passe: str


@app.post("/auth/register", status_code=201)
@limiter.limit("3/hour")
def auth_register(request: Request, req: RegisterRequest):
    """[CA1/CA7] Inscription par e-mail + mot de passe. Mot de passe haché (bcrypt),
    jamais stocké ni loggé en clair. 409 si l'e-mail est déjà utilisé."""
    if req.website and req.website.strip():
        log.warning("[US-044] Honeypot inscription déclenché — ip=%s", _cle_rate_limit_ip(request))
        return {"message": "Compte créé. Vérifiez votre boîte mail."}

    if not req.email or "@" not in req.email:
        raise HTTPException(status_code=400, detail="E-mail invalide")
    if not req.mot_de_passe or len(req.mot_de_passe) < 8:
        raise HTTPException(status_code=400, detail="Mot de passe trop court (8 caractères minimum)")

    db = SessionLocal()
    try:
        user = svc_auth.inscrire_utilisateur(db, req.email, req.mot_de_passe, req.nom)
        # [CA9] Envoi de l'e-mail de vérification — un échec d'envoi (réseau,
        # API Brevo indisponible) est loggé côté service mais ne fait pas
        # échouer l'inscription (l'utilisateur peut redemander via
        # /auth/resend-verification).
        token = svc_auth.demarrer_verification_email(db, user)
        svc_email.envoyer_email_verification(user.email, token)
        return {"id": user.id, "email": user.email}
    except svc_auth.EmailDejaUtiliseError:
        db.rollback()
        # [CA7] Message générique — ne confirme pas explicitement que le compte existe
        raise HTTPException(status_code=409, detail="Inscription impossible avec ces informations")
    finally:
        db.close()


@app.post("/auth/login")
@limiter.limit("10/minute")
def auth_login(request: Request, req: LoginRequest):
    """[CA2] Connexion — renvoie un access token (15 min) et un refresh token (30 j).
    [CA11] 403 EMAIL_NOT_VERIFIED si l'e-mail du compte n'est pas encore vérifié."""
    db = SessionLocal()
    try:
        user = svc_auth.authentifier_utilisateur(db, req.email, req.mot_de_passe)
    except svc_auth.IdentifiantsInvalidesError:
        raise HTTPException(status_code=401, detail="E-mail ou mot de passe incorrect")
    except svc_auth.EmailNonVerifieError:
        raise HTTPException(
            status_code=403,
            detail={"code": "EMAIL_NOT_VERIFIED", "message": "Vérifiez votre e-mail avant de vous connecter"},
        )
    finally:
        db.close()

    return {
        "access_token": svc_auth.creer_access_token(user.id),
        "refresh_token": svc_auth.creer_refresh_token(user.id),
        "token_type": "bearer",
    }


@app.post("/auth/refresh")
@limiter.limit("30/minute")
def auth_refresh(req: RefreshRequest, request: Request = None):
    """[CA3] Nouvel access token à partir d'un refresh token valide, sans redemander le mot de passe."""
    try:
        payload = svc_auth.decoder_refresh_token(req.refresh_token)
    except svc_auth.TokenExpireError:
        raise HTTPException(status_code=401, detail={"code": "token_expired", "message": "Refresh token expiré"})
    except svc_auth.TokenInvalideError:
        raise HTTPException(status_code=401, detail={"code": "token_invalid", "message": "Refresh token invalide"})

    return {
        "access_token": svc_auth.creer_access_token(int(payload["sub"])),
        "token_type": "bearer",
    }


@app.get("/auth/verify-email")
def auth_verify_email(token: str):
    """[CA10] Valide le lien de vérification reçu par e-mail (clic direct, GET).
    Usage unique : un rejeu du même token renvoie la même erreur qu'un token
    invalide, sans distinction exploitable."""
    db = SessionLocal()
    try:
        svc_auth.verifier_email(db, token)
        return {"message": "E-mail vérifié avec succès"}
    except svc_auth.TokenVerificationInvalideError:
        raise HTTPException(
            status_code=400,
            detail={"code": "TOKEN_INVALID", "message": "Lien de vérification invalide"},
        )
    except svc_auth.TokenVerificationExpireError:
        raise HTTPException(
            status_code=400,
            detail={"code": "TOKEN_EXPIRED", "message": "Lien de vérification expiré, demandez-en un nouveau"},
        )
    finally:
        db.close()


@app.post("/auth/resend-verification")
@limiter.limit("2/hour")
def auth_resend_verification(request: Request, req: ResendVerificationRequest):
    """[CA12] Renvoie un e-mail de vérification si le compte existe et n'est
    pas encore vérifié. Réponse générique identique dans tous les cas
    (compte inconnu, déjà vérifié, ou renvoi effectif) — anti-énumération,
    cohérent avec CA7."""
    db = SessionLocal()
    try:
        token = svc_auth.renvoyer_verification_email(db, req.email)
        if token:
            svc_email.envoyer_email_verification(req.email, token)
    finally:
        db.close()
    return {"message": "Si un compte existe pour cet e-mail, un lien de vérification a été envoyé"}


@app.post("/auth/mot-de-passe-oublie")
@limiter.limit("5/minute")
def auth_mot_de_passe_oublie(request: Request, req: MotDePasseOublieRequest):
    """[US-057 / CA1] Envoie un e-mail de réinitialisation si le compte existe
    et a un mot de passe défini. Réponse générique identique dans tous les cas
    (compte inconnu, Telegram-only, ou envoi effectif) — anti-énumération,
    même principe que /auth/resend-verification (CA12)."""
    db = SessionLocal()
    try:
        # [US-090 / CA17] Un compte créé via Google est éligible lui aussi —
        # l'e-mail envoyé l'oriente alors vers « Continuer avec Google » ou vers
        # la définition d'un premier mot de passe.
        resultat = svc_auth.demander_reset_mot_de_passe(db, req.email)
        if resultat:
            token, definition_initiale = resultat
            svc_email.envoyer_email_reset_mdp(req.email, token, definition_initiale=definition_initiale)
    finally:
        db.close()
    return {"message": "Si un compte existe pour cet e-mail, un lien de réinitialisation a été envoyé"}


@app.post("/auth/reinitialiser-mot-de-passe")
@limiter.limit("10/minute")
def auth_reinitialiser_mot_de_passe(request: Request, req: ReinitialiserMotDePasseRequest):
    """[US-057 / CA3, CA4] Valide le token reçu par e-mail et remplace le mot
    de passe. Usage unique : un rejeu du même token renvoie la même erreur
    qu'un token invalide, sans distinction exploitable."""
    if not req.nouveau_mot_de_passe or len(req.nouveau_mot_de_passe) < 8:
        raise HTTPException(status_code=400, detail="Mot de passe trop court (8 caractères minimum)")

    db = SessionLocal()
    try:
        svc_auth.reinitialiser_mot_de_passe(db, req.token, req.nouveau_mot_de_passe)
        return {"message": "Mot de passe mis à jour"}
    except svc_auth.TokenResetMdpInvalideError:
        raise HTTPException(
            status_code=400,
            detail={"code": "TOKEN_INVALID", "message": "Lien de réinitialisation invalide"},
        )
    except svc_auth.TokenResetMdpExpireError:
        raise HTTPException(
            status_code=400,
            detail={"code": "TOKEN_EXPIRED", "message": "Lien de réinitialisation expiré, demandez-en un nouveau"},
        )
    finally:
        db.close()


# ── Connexion Google — OpenID Connect [US-090] ────────────────────────────────
# Cookie d'état signé (state + nonce + code_verifier), `HttpOnly` + `SameSite=Lax`
# et cantonné au chemin du flux : jamais de `localStorage` (CA6). `Lax` suffit —
# le retour de Google est une navigation GET de premier niveau, le seul cas où
# un cookie `Lax` est bien transmis depuis un site tiers.
_COOKIE_OAUTH_GOOGLE = "potager_oauth_google"
_CHEMIN_COOKIE_OAUTH = "/auth/oauth/google"


def _retour_pwa(**fragment: str) -> RedirectResponse:
    """Renvoie l'utilisateur sur la PWA, résultat de la fédération dans le
    fragment d'URL.

    Le fragment (`#…`) plutôt que la query string : il n'est jamais transmis au
    serveur, n'apparaît donc ni dans les logs d'accès ni dans l'en-tête
    `Referer` (CA19). L'URL de destination vient de la configuration, jamais
    d'un paramètre de la requête — aucune redirection ouverte possible.
    Le cookie d'état est détruit dans tous les cas : succès comme échec."""
    url = f"{FRONTEND_URL.rstrip('/')}/auth/callback#{urlencode(fragment)}"
    reponse = RedirectResponse(url, status_code=302)
    reponse.delete_cookie(_COOKIE_OAUTH_GOOGLE, path=_CHEMIN_COOKIE_OAUTH)
    return reponse


@app.get("/auth/oauth/providers")
def auth_oauth_providers():
    """[CA4] Connecteurs réellement utilisables dans cet environnement.

    La PWA masque purement et simplement le bouton Google quand il vaut `false`
    — pas de bouton en erreur, pas de « bientôt disponible » : sans identifiants
    Google configurés, le connecteur n'existe pas pour l'utilisateur."""
    return {"google": svc_oauth_google.est_configure()}


@app.get("/auth/oauth/google/start")
@limiter.limit("10/minute")
def auth_oauth_google_start(request: Request):
    """[CA5, CA6] Démarre le flux Authorization Code + PKCE et redirige vers
    l'écran de consentement Google.

    Rien de sensible n'est confié au navigateur : `code_verifier`, `state` et
    `nonce` partent dans un cookie signé `HttpOnly`, seul le `code_challenge`
    (leur empreinte) circule dans l'URL."""
    if not svc_oauth_google.est_configure():
        raise HTTPException(status_code=404, detail="Connexion Google non disponible")

    demande = svc_oauth_google.preparer_autorisation()
    reponse = RedirectResponse(demande.url, status_code=302)
    reponse.set_cookie(
        key=_COOKIE_OAUTH_GOOGLE,
        value=svc_oauth_google.signer_etat(demande),
        max_age=600,
        httponly=True,
        samesite="lax",
        # `Secure` dès que le flux est en HTTPS — laissé à False en dev local
        # sur http://localhost, où le navigateur refuserait le cookie sinon.
        secure=demande.redirect_uri.startswith("https://"),
        path=_CHEMIN_COOKIE_OAUTH,
    )
    log.info("[US-090] Demande d'autorisation émise — fournisseur=google")
    return reponse


@app.get("/auth/oauth/google/callback")
def auth_oauth_google_callback(
    request: Request,
    code: Optional[str] = None,
    state: Optional[str] = None,
    error: Optional[str] = None,
):
    """[CA3, CA5, CA7, CA10-CA14] Retour de Google : vérifie l'état, échange le
    code côté serveur, valide l'id_token, puis résout ou crée le compte et émet
    les jetons **applicatifs** US-044 (access 15 min + refresh 30 j).

    Aucun jeton Google n'est conservé. Tous les chemins d'échec ramènent
    l'utilisateur sur l'écran de connexion avec un code de message
    compréhensible (CA3) — jamais de page blanche ni de trace technique."""
    if error:
        # Consentement refusé, fenêtre fermée, accès révoqué côté compte Google.
        log.info("[US-090] Autorisation non accordée (%s) — fournisseur=google", error)
        return _retour_pwa(erreur="acces_refuse")

    try:
        etat = svc_oauth_google.lire_etat(request.cookies.get(_COOKIE_OAUTH_GOOGLE), state)
    except svc_oauth_google.EtatOAuthInvalideError:
        log.warning("[US-090] État de connexion invalide — fournisseur=google")
        return _retour_pwa(erreur="etat_invalide")

    if not code:
        return _retour_pwa(erreur="echec_google")

    try:
        profil = svc_oauth_google.recuperer_profil(
            code=code,
            code_verifier=etat["code_verifier"],
            redirect_uri=etat["redirect_uri"],
            nonce=etat["nonce"],
        )
    except svc_oauth_google.OAuthGoogleError:
        return _retour_pwa(erreur="echec_google")

    db = SessionLocal()
    try:
        try:
            resultat = svc_auth.connecter_ou_creer_via_google(
                db,
                sub=profil.sub,
                email=profil.email,
                email_verifie=profil.email_verifie,
                nom=profil.nom,
            )
        except svc_auth.RattachementNonVerifieError:
            # [CA13] Compte existant + e-mail non attesté : pas de rattachement
            # automatique, l'utilisateur passe par son mot de passe.
            return _retour_pwa(erreur="email_non_verifie")
        except (svc_auth.EmailGoogleAbsentError, svc_auth.FederationImpossibleError):
            return _retour_pwa(erreur="echec_google")

        if resultat.evenement == svc_auth.FEDERATION_CREATION_NON_VERIFIEE:
            # [CA13] Création avec un e-mail non attesté : le compte reste non
            # vérifié et repasse par le parcours Brevo d'US-044.
            token = svc_auth.demarrer_verification_email(db, resultat.user)
            svc_email.envoyer_email_verification(resultat.user.email, token)
            return _retour_pwa(info="verification_requise")

        return _retour_pwa(
            access_token=svc_auth.creer_access_token(resultat.user.id),
            refresh_token=svc_auth.creer_refresh_token(resultat.user.id),
            evenement=resultat.evenement,
        )
    finally:
        db.close()


@app.get("/auth/me")
def auth_me(user: User = Depends(get_current_user)):
    """[US-055 / CA1] Identité du compte connecté + état de la liaison Telegram,
    pour le menu Compte de la PWA (nom, e-mail, « relié / à faire »).

    Lecture seule sur des colonnes existantes — aucune règle métier nouvelle.
    Identité seule (pas de potager requis, même dépendance que
    /auth/lien/generer-code) : le menu Compte doit rester consultable par un
    compte qui n'appartient encore à aucun potager (cf. US-046 / CA5).
    Le rôle n'est volontairement pas renvoyé ici : il dépend du potager actif
    et vient déjà de GET /potagers.
    """
    return {
        "id": user.id,
        "email": user.email,
        "nom": user.nom,
        # Booléen plutôt que le chat_id lui-même : le front n'a besoin que de
        # l'état, et l'identifiant Telegram n'a pas à circuler côté navigateur.
        "telegram_lie": user.telegram_chat_id is not None,
        # [US-311 / CA3] La PWA d'administration décide d'ouvrir ou non ses vues AVANT toute
        # requête `/admin/...` : un compte qui n'est pas l'administrateur ne déclenche aucun appel.
        "administrateur": est_administrateur(user),
        # [US-091] Identifiant public du bot, déduit du token via l'API
        # Telegram (getMe, mis en cache) — jamais une variable d'environnement
        # séparée à maintenir en double par environnement, cf.
        # app/services/telegram_notify.py::obtenir_username_bot. Vide en cas
        # d'échec : le front retombe alors sur le seul code manuel, sans
        # bouton ni QR.
        "bot_username": svc_telegram_notify.obtenir_username_bot(),
    }


@app.post("/auth/lien/generer-code")
@limiter.limit("5/hour", key_func=_cle_rate_limit_par_compte)
def auth_generer_code_liaison(request: Request, user: User = Depends(get_current_user)):
    """[US-045 / CA1 ; US-091 / CA17] Génère un code à usage unique (TTL 10 min)
    pour lier ce compte web à un chat Telegram via la commande /lier du bot (ou
    le deep-link /start). Identité seule (pas de potager requis) : on doit
    pouvoir lier son Telegram avant même d'appartenir à un potager.

    Limité à 5 générations/heure/compte (CA17) : le deep-link et le QR de
    l'écran d'activation en multiplient les appels par rapport à la simple
    modale existante."""
    db = SessionLocal()
    try:
        liaison = svc_liaison_telegram.creer_code_liaison(db, user.id)
        # [Fix] expire_le est un datetime naïf en UTC (datetime.utcnow()) — sans
        # suffixe "Z", le navigateur interprète l'ISO string comme une heure
        # locale et décale le compte à rebours de l'offset du fuseau client.
        return {"code": liaison.code, "expire_le": liaison.expire_le.isoformat() + "Z"}
    finally:
        db.close()


@app.post("/auth/lien/delier")
def auth_delier(user: User = Depends(get_current_user)):
    """[US-050 / CA1] Dissocie le chat Telegram actuellement lié à ce compte.
    Identité seule (pas de potager requis, CA5) — même dépendance que
    /auth/lien/generer-code, jamais get_current_user_ctx pour cette action."""
    db = SessionLocal()
    try:
        svc_liaison_telegram.delier_chat_id(db, user.id)
        return {"success": True}
    finally:
        db.close()


@app.get("/potagers")
def lister_potagers(etat: str = "actif", user: User = Depends(get_current_user)):
    """[US-046 / CA2, CA5] Liste les potagers de l'utilisateur connecté, potager
    actif marqué. Identité seule : une liste vide est une réponse valide (CA5),
    pas une erreur — c'est au frontend de proposer la création/adhésion.

    [US-080 / CA5] `etat` filtre le cycle de vie : `actif` (défaut),
    `archive` ou `tous`. Un potager supprimé n'apparaît dans aucun cas."""
    db = SessionLocal()
    try:
        try:
            potagers = svc_potager_actif.lister_potagers_utilisateur(db, user.id, etat)
        except svc_potager_actif.FiltreEtatInvalideError as e:
            raise HTTPException(status_code=400, detail=str(e))
        potager_actif_id = None
        if potagers:
            try:
                potager_actif_id = svc_potager_actif.resoudre_tenant_context(db, user.id).potager_id
            except svc_potager_actif.AucunPotagerError:
                pass
        # [US-054 / CA1] Compteurs affichés dans le sélecteur de potager —
        # deux requêtes groupées, indépendantes du nombre de potagers.
        ids = [p.id for p in potagers]
        nb_parcelles = svc_potager_actif.compter_parcelles_par_potager(db, ids)
        nb_membres = svc_potager_actif.compter_membres_par_potager(db, ids)
        return {
            "potagers": [
                {
                    "id": p.id,
                    "nom": p.nom,
                    "actif": p.id == potager_actif_id,
                    # [US-080 / CA5] État du cycle de vie ('actif' | 'archive'),
                    # à ne pas confondre avec `actif` ci-dessus qui désigne le
                    # potager actuellement sélectionné par l'utilisateur.
                    "etat": p.etat,
                    # [US-048] rôle exposé pour que le frontend affiche la gestion
                    # des membres (inviter/retirer) uniquement aux owners.
                    "role": svc_potager_actif.role_utilisateur(db, user.id, p.id),
                    "nb_parcelles": nb_parcelles.get(p.id, 0),
                    "nb_membres": nb_membres.get(p.id, 0),
                    # [US-074 / CA5, CA6] Pré-remplissage du formulaire « Modifier le
                    # potager » — jamais de valeur par défaut inventée, `None` tel quel
                    # tant que la localisation n'a pas été renseignée.
                    "ville": p.ville,
                    "latitude": p.latitude,
                    "longitude": p.longitude,
                    "altitude": p.altitude,  # [US-193 / CA1]
                    # [US-068 / CA7, CA8] Zone lue par le potager et son origine
                    # (jardinier | localisation | defaut) — jamais une supposition
                    # présentée comme un choix.
                    "zone_climatique": svc_calendrier.zone_effective(p)[0],
                    "zone_climatique_origine": svc_calendrier.zone_effective(p)[1],
                    # [US-294 / CA6] Le propriétaire ferme le potager aux assistants IA externes.
                    "assistants_externes_interdits": bool(p.assistants_externes_interdits),
                }
                for p in potagers
            ],
        }
    finally:
        db.close()


@app.get("/potagers/corbeille")
def lister_corbeille_potagers(user: User = Depends(get_current_user)):
    """[US-084 / CA6] Potagers supprimés restaurables — point d'accès dédié du
    droit au remords, réservé à leur owner.

    ⚠️ Déclarée AVANT `/potagers/{potager_id}` : FastAPI résout les routes dans
    l'ordre de déclaration, l'ordre inverse ferait tomber « corbeille » dans le
    paramètre entier `potager_id` (422). Un potager supprimé n'apparaît nulle
    part ailleurs (US-080 / CA7), y compris avec `etat=tous`."""
    db = SessionLocal()
    try:
        return {
            "potagers": [
                {
                    "id": p["id"],
                    "nom": p["nom"],
                    "etat": p["etat"],
                    "supprime_le": p["supprime_le"].isoformat() + "Z" if p["supprime_le"] else None,
                    "purge_prevue_le": p["purge_prevue_le"].isoformat() + "Z" if p["purge_prevue_le"] else None,
                }
                for p in svc_potagers.lister_potagers_supprimes(db, user.id)
            ],
            "delai_grace_jours": svc_potagers.DELAI_GRACE_JOURS,
        }
    finally:
        db.close()


@app.get("/potagers/{potager_id}")
def detail_potager(potager_id: int, user: User = Depends(get_current_user)):
    """[US-082 / CA2, CA6, CA7, CA8] Détail d'un potager pour l'écran Paramètres
    — réservé à ses membres, quel que soit leur rôle (CA6 : le frontend adapte
    l'affichage aux droits, cette lecture reste ouverte à tout membre). Un
    potager inexistant, supprimé ou dont l'appelant n'est pas membre reçoit le
    même refus générique, sans révéler laquelle de ces situations s'applique
    (même principe que GET /potagers/{id}/membres)."""
    db = SessionLocal()
    try:
        detail = svc_potager_actif.obtenir_potager(db, user.id, potager_id)
        if detail is None:
            raise HTTPException(status_code=403, detail="Vous n'êtes pas membre de ce potager")
        return detail
    finally:
        db.close()


@app.post("/potagers/{potager_id}/activer")
def activer_potager(potager_id: int, user: User = Depends(get_current_user)):
    """[US-046 / CA2, CA3, CA4] Change le potager actif de l'utilisateur connecté."""
    db = SessionLocal()
    try:
        try:
            nouveau_ctx = svc_potager_actif.definir_potager_actif(db, user.id, potager_id)
        except svc_potager_actif.PotagerNonMembreError:
            raise HTTPException(status_code=403, detail="Vous n'êtes pas membre de ce potager")
        except svc_potager_actif.PotagerInactifError as e:
            # [US-080 / CA6] 409 et non 403 : les droits sont là, c'est l'état du
            # potager qui bloque — le désarchivage (US-083) lève l'obstacle.
            raise HTTPException(status_code=409, detail=str(e))
        return {"potager_id": nouveau_ctx.potager_id, "role": nouveau_ctx.role}
    finally:
        db.close()


class CreerPotagerRequest(BaseModel):
    nom: str
    ville: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    # [US-193 / CA1] Altitude de la ville choisie, rendue par la recherche de ville.
    altitude: Optional[float] = None
    # [US-081 / CA3, CA4] Bascule sur le potager créé. `True` par défaut :
    # l'onboarding (US-058) n'envoie pas ce champ et ne doit rien changer.
    activer: bool = True


class ModifierPotagerRequest(BaseModel):
    nom: Optional[str] = None
    ville: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    # [US-193 / CA2] Accompagne TOUJOURS latitude/longitude : des coordonnées
    # envoyées sans altitude effacent celle de l'ancienne ville.
    altitude: Optional[float] = None
    # [US-068 / CA7] Zone choisie par le jardinier. Omise = inchangée ;
    # "auto" (ou "") = rendre la main à la localisation.
    zone_climatique: Optional[str] = None


class InviterMembreRequest(BaseModel):
    role_propose: str
    email_invite: Optional[str] = None


class ModifierRoleMembreRequest(BaseModel):
    # [US-085 / CA1] Mêmes valeurs que `role_propose` de l'invitation (US-048),
    # plus 'owner' : 'owner' | 'editor' | 'lecteur'.
    role: str


@app.post("/potagers", status_code=201)
def creer_potager(req: CreerPotagerRequest, user: User = Depends(get_current_user)):
    """[US-048 / CA1, CA2] Crée un potager — l'utilisateur en devient owner et
    ce potager devient son potager actif. Identité seule (pas de potager requis
    au préalable, CA7). [US-074 / CA3] `ville` est optionnelle, choisie via le
    module de recherche de ville unifié.

    [US-081 / CA3, CA4, CA7] Sert aussi la création d'un potager **additionnel**
    depuis la PWA : `activer=false` crée le potager sans quitter le potager
    courant. Un nom déjà porté par un autre potager de l'utilisateur reste
    autorisé (l'avertissement est purement informatif, côté interface)."""
    if not req.nom or not req.nom.strip():
        raise HTTPException(status_code=400, detail="Nom de potager requis")
    db = SessionLocal()
    try:
        potager = svc_potagers.creer_potager(
            db, user.id, req.nom.strip(), req.ville, req.latitude, req.longitude, activer=req.activer,
            altitude=req.altitude,
        )
        utilisateur = db.query(User).filter(User.id == user.id).first()
        return {
            "id": potager.id,
            "nom": potager.nom,
            "ville": potager.ville,
            "etat": potager.etat,  # [US-080] toujours 'actif' à la création
            # Bascule réellement effectuée : `activer=false` reste sans effet
            # pour un utilisateur qui n'avait encore aucun potager actif.
            "actif": utilisateur.potager_actif_id == potager.id,
        }
    finally:
        db.close()


class CreerParcelleRequest(BaseModel):
    nom: str
    exposition: Optional[str] = None
    superficie_m2: Optional[float] = None
    est_pepiniere: bool = False
    type_sol: Optional[str] = None


@app.post("/parcelles", status_code=201)
def creer_parcelle(req: CreerParcelleRequest, ctx: TenantContext = Depends(get_current_user_ctx)):
    """[US-058 / CA3, CA5] Première porte d'entrée HTTP pour créer une parcelle —
    jusqu'ici réservée au bot Telegram (`utils/parcelles.create_parcelle`, commande
    `/parcelle ajouter`). Utilisée par l'assistant de création du premier potager
    juste après POST /potagers (le potager créé est déjà le potager actif à ce
    moment, cf. `svc_potagers.creer_potager`)."""
    if not req.nom or not req.nom.strip():
        raise HTTPException(status_code=400, detail="Nom de parcelle requis")
    db = SessionLocal()
    try:
        try:
            parcelle = svc_parcelles.creer_parcelle(
                db, ctx, req.nom.strip(),
                exposition=req.exposition, superficie_m2=req.superficie_m2,
                est_pepiniere=req.est_pepiniere, type_sol=req.type_sol,
            )
        except PermissionInsuffisanteError as e:
            raise HTTPException(status_code=403, detail=str(e))
        except ValueError as e:
            raise HTTPException(status_code=409, detail=str(e))
        return {
            "id": parcelle.id, "nom": parcelle.nom, "exposition": parcelle.exposition,
            "superficie_m2": parcelle.superficie_m2, "est_pepiniere": parcelle.est_pepiniere,
            "type_sol": parcelle.type_sol,
            "abri": parcelle.abri, "paillage": parcelle.paillage,
        }
    finally:
        db.close()


class ModifierParcelleRequest(BaseModel):
    """[US-230 / CA1, E4] Un seul appel porte tous les champs modifiés, et
    **eux seuls** : `exclude_unset` distingue « champ non touché » de « champ
    remis à non renseigné » (`null`). Les deux ne veulent pas dire la même
    chose, et confondre les deux écraserait silencieusement le travail d'un
    autre jardinier (CA14).

    `extra="allow"` n'ouvre rien : c'est ce qui permet de **nommer** le champ
    refusé plutôt que de renvoyer une erreur de schéma illisible (CA1). La
    largeur, en particulier, tombe ici — elle se déduit, elle ne se déclare pas.
    """
    model_config = {"extra": "allow"}

    nom: Optional[str] = None
    superficie_m2: Optional[float] = None
    longueur_m: Optional[float] = None
    nb_rangs: Optional[int] = None
    exposition: Optional[str] = None
    ensoleillement: Optional[str] = None
    type_sol: Optional[str] = None
    abri: Optional[str] = None
    paillage: Optional[bool] = None
    est_pepiniere: Optional[bool] = None
    type_pepiniere: Optional[str] = None   # [US-331 / CA6] « chaude » / « froide », avec est_pepiniere
    actif: Optional[bool] = None
    # [US-326 / CA2] Géométrie sur le plan. La longueur est `longueur_m` ci-dessus
    # (G1) ; `aligner_superficie` recopie L × l dans la fiche (G2).
    forme: Optional[str] = None
    x_m: Optional[float] = None
    y_m: Optional[float] = None
    largeur_m: Optional[float] = None
    rotation_deg: Optional[float] = None
    sens_rangs: Optional[str] = None
    aligner_superficie: Optional[bool] = None


@app.patch("/parcelles/{parcelle_id}")
def modifier_parcelle(
    parcelle_id: int,
    req: ModifierParcelleRequest,
    ctx: TenantContext = Depends(get_current_user_ctx),
):
    """[US-230] Le second chemin d'écriture des caractéristiques d'une parcelle
    — le premier restant la phrase dite au compagnon.

    Le handler ne connaît aucune borne : elles vivent toutes dans
    `utils.parcelles`, et c'est `svc_parcelles.modifier_parcelle` qui les y
    appelle (CA2, CA3). Une valeur hors borne envoyée sans passer par le
    formulaire se heurte donc au **même refus, mot pour mot**, que le
    compagnon (CA5, CA11)."""
    extras = sorted(req.model_extra or {})
    if extras:
        raise HTTPException(
            status_code=400,
            detail=f"Champ(s) non modifiable(s) depuis la fiche : {', '.join(extras)}",
        )
    champs = req.model_dump(exclude_unset=True)
    if not champs:
        raise HTTPException(status_code=400, detail="Aucune modification transmise")
    if "nom" in champs and not (champs["nom"] or "").strip():
        raise HTTPException(status_code=400, detail="Nom de parcelle requis")
    db = SessionLocal()
    try:
        try:
            parcelle, modifs = svc_parcelles.modifier_parcelle(db, ctx, parcelle_id, champs)
        except PermissionInsuffisanteError as e:
            raise HTTPException(status_code=403, detail=str(e))
        except LookupError:
            raise HTTPException(status_code=404, detail="Parcelle introuvable")
        except ValueError as e:
            # [E5] Le message vient du domaine et nomme la borne ; le champ
            # fautif l'accompagne pour que l'écran le place SOUS lui, sans
            # perdre les autres modifications à l'écran.
            raise HTTPException(
                status_code=400,
                detail={"message": str(e), "champ": getattr(e, "champ", None)},
            )
        # [CA9] La réponse porte l'état complet de la parcelle, largeur déduite
        # comprise : l'écran met à jour son en-tête et la Vue plan sans
        # recharger, et sans recalculer la largeur de son côté (CA3).
        largeur, incoherente = largeur_deduite(parcelle.superficie_m2, parcelle.longueur_m)
        if svc_geometrie.largeur_posee(parcelle) is not None:   # [US-326] posée : plus déduite
            largeur, incoherente = svc_geometrie.largeur_posee(parcelle), False
        return {
            "id": parcelle.id, "nom": parcelle.nom,
            "geometrie": svc_geometrie.geometrie_parcelle(parcelle),   # [US-326 / CA2]
            "superficie_m2": parcelle.superficie_m2, "longueur_m": parcelle.longueur_m,
            "largeur_m": largeur, "largeur_incoherente": incoherente,
            "nb_rangs": parcelle.nb_rangs, "exposition": parcelle.exposition,
            "ensoleillement": parcelle.ensoleillement,
            "type_sol": parcelle.type_sol, "abri": parcelle.abri,
            "paillage": parcelle.paillage, "est_pepiniere": parcelle.est_pepiniere,
            "type_pepiniere": parcelle.type_pepiniere,
            "actif": parcelle.actif,
            "modifications": modifs,
        }
    finally:
        db.close()


class GeometriePotagerRequest(BaseModel):
    """[US-326] Emprise (m), angle du plan (°) et orientation du nord du potager courant."""
    model_config = {"extra": "forbid"}

    emprise_longueur_m: Optional[float] = None
    emprise_largeur_m: Optional[float] = None
    angle_deg: Optional[float] = None
    orientation_nord: Optional[str] = None


@app.patch("/plan/geometrie")
def modifier_geometrie_potager(
    req: GeometriePotagerRequest, ctx: TenantContext = Depends(get_current_user_ctx),
):
    """[US-326] Pose la géométrie du potager courant, réservée à un éditeur. Seuls les
    champs transmis sont écrits ; `null` remet un champ à « non posé »."""
    champs = req.model_dump(exclude_unset=True)
    if not champs:
        raise HTTPException(status_code=400, detail="Aucune modification transmise")
    db = SessionLocal()
    try:
        try:
            potager = svc_geometrie.modifier_geometrie_potager(db, ctx, champs)
        except PermissionInsuffisanteError as e:
            raise HTTPException(status_code=403, detail=str(e))
        except LookupError:
            raise HTTPException(status_code=404, detail="Potager introuvable")
        except svc_geometrie.GeometrieInvalideError as e:
            raise HTTPException(status_code=400, detail={"message": str(e), "champ": e.champ})
        return svc_geometrie.geometrie_potager(potager)
    finally:
        db.close()


class EditionPlanRequest(BaseModel):
    """[US-333 / CA3] Tout ce que l'éditeur a modifié, écrit en un seul appel : les parcelles (leur
    `id` + les champs touchés) et la géométrie du potager (emprise, angle, nord)."""
    model_config = {"extra": "forbid"}

    parcelles: list[dict] = []
    potager: Optional[dict] = None


@app.post("/plan/edition")
def enregistrer_edition_plan(req: EditionPlanRequest, ctx: TenantContext = Depends(get_current_user_ctx)):
    """[US-333 / CA3, CA7] « Enregistrer » de l'éditeur du plan, réservé à un éditeur : un refus
    n'écrit RIEN, et nomme la parcelle et le champ. Une nouvelle forme ne passe pas par ici : elle
    se crée par Gaston, après confirmation (US-332)."""
    if not req.parcelles and not req.potager:
        raise HTTPException(status_code=400, detail="Aucune modification transmise")
    db = SessionLocal()
    try:
        try:
            return svc_geometrie.enregistrer_plan(db, ctx, req.parcelles, req.potager)
        except PermissionInsuffisanteError as e:
            raise HTTPException(status_code=403, detail=str(e))
        except LookupError:
            raise HTTPException(status_code=404, detail="Parcelle introuvable")
        except svc_geometrie.PlanRefuseError as e:
            db.rollback()
            raise HTTPException(status_code=400, detail={"message": str(e), "champ": e.champ, "parcelle": e.parcelle})
        except (svc_geometrie.GeometrieInvalideError, ValueError) as e:
            db.rollback()
            raise HTTPException(status_code=400, detail={"message": str(e), "champ": getattr(e, "champ", None)})
    finally:
        db.close()


@app.patch("/potagers/{potager_id}")
def modifier_potager(potager_id: int, req: ModifierPotagerRequest, user: User = Depends(get_current_user)):
    """[US-074 / CA4] Un owner corrige nom/ville/latitude/longitude d'un potager
    déjà créé — seul moyen de localiser un potager existant qui n'a jamais eu
    de localisation. Vise le potager de l'URL, pas nécessairement le potager
    actif de l'appelant (même principe que POST /potagers/{id}/invitations)."""
    if req.nom is not None and not req.nom.strip():
        raise HTTPException(status_code=400, detail="Nom de potager requis")
    # [US-068 / CA7] Zone validée AVANT toute écriture : une valeur refusée ne
    # doit pas laisser derrière elle un nom ou une localisation à moitié modifiés.
    if req.zone_climatique is not None and req.zone_climatique.strip().lower() not in ("", "auto"):
        try:
            svc_calendrier.normaliser_zone(req.zone_climatique)
        except svc_calendrier.ValeurCalendrierInvalideError as e:
            raise HTTPException(status_code=400, detail=str(e))
    db = SessionLocal()
    try:
        try:
            potager = svc_potagers.modifier_potager(
                db, user.id, potager_id,
                nom=req.nom.strip() if req.nom is not None else None,
                ville=req.ville, latitude=req.latitude, longitude=req.longitude,
                altitude=req.altitude,
            )
            if req.zone_climatique is not None:
                svc_calendrier.definir_zone(
                    db,
                    TenantContext(
                        user_id=user.id, potager_id=potager_id,
                        role=svc_potager_actif.role_utilisateur(db, user.id, potager_id),
                    ),
                    req.zone_climatique,
                )
                db.refresh(potager)
        except PermissionInsuffisanteError as e:
            raise HTTPException(status_code=403, detail=str(e))
        except PotagerArchiveError as e:
            raise HTTPException(status_code=409, detail=str(e))
        zone, origine = svc_calendrier.zone_effective(potager)
        return {
            "id": potager.id, "nom": potager.nom, "ville": potager.ville,
            "latitude": potager.latitude, "longitude": potager.longitude,
            "altitude": potager.altitude,
            "zone_climatique": zone, "zone_climatique_origine": origine,
        }
    finally:
        db.close()


@app.post("/potagers/{potager_id}/invitations", status_code=201)
def creer_invitation(potager_id: int, req: InviterMembreRequest, user: User = Depends(get_current_user)):
    """[US-048 / CA3] Un owner invite un membre par code, avec un rôle proposé
    (editor|lecteur). Vise le potager de l'URL, pas nécessairement le potager
    actif de l'appelant."""
    db = SessionLocal()
    try:
        try:
            invitation = svc_potagers.creer_invitation(
                db, user.id, potager_id, req.role_propose, req.email_invite,
            )
        except PermissionInsuffisanteError as e:
            raise HTTPException(status_code=403, detail=str(e))
        except svc_potagers.RoleInvalideError as e:
            raise HTTPException(status_code=400, detail=str(e))
        return {
            "code": invitation.code,
            "role_propose": invitation.role_propose,
            "expire_le": invitation.expire_le.isoformat() + "Z",
        }
    finally:
        db.close()


@app.post("/invitations/{code}/accepter")
def accepter_invitation(code: str, user: User = Depends(get_current_user)):
    """[US-048 / CA4, CA8] Accepte une invitation — insère le membre dans
    potager_membres avec le rôle proposé. Identité seule (l'utilisateur peut
    n'avoir encore aucun potager, CA7)."""
    db = SessionLocal()
    try:
        try:
            membre = svc_potagers.accepter_invitation(db, user.id, code)
        except svc_potagers.InvitationInvalideError as e:
            raise HTTPException(status_code=404, detail=str(e))
        except svc_potagers.InvitationExpireeError as e:
            raise HTTPException(status_code=410, detail=str(e))
        except svc_potagers.InvitationDejaUtiliseeError as e:
            raise HTTPException(status_code=409, detail=str(e))
        except svc_potagers.DejaMembreError as e:
            raise HTTPException(status_code=409, detail=str(e))
        return {"potager_id": membre.potager_id, "role": membre.role}
    finally:
        db.close()


@app.get("/potagers/{potager_id}/membres")
def lister_membres_potager(potager_id: int, user: User = Depends(get_current_user)):
    """[US-048] Liste les membres d'un potager — réservé à ses membres."""
    db = SessionLocal()
    try:
        role = svc_potager_actif.role_utilisateur(db, user.id, potager_id)
        if role is None:
            raise HTTPException(status_code=403, detail="Vous n'êtes pas membre de ce potager")
        # [US-294 / CA5] Les assistants IA que chaque membre a connectés à ce potager.
        from app.services.mcp import connexions as svc_connexions_mcp

        assistants = svc_connexions_mcp.assistants_du_potager(db, potager_id)
        return {"membres": [
            {**m, "assistants": assistants.get(m["user_id"], [])} for m in svc_potagers.lister_membres(db, potager_id)
        ]}
    finally:
        db.close()


@app.delete("/potagers/{potager_id}/membres/{membre_user_id}")
def retirer_membre_potager(potager_id: int, membre_user_id: int, user: User = Depends(get_current_user)):
    """[US-048 / CA5, CA6] Un owner retire un membre — celui-ci perd l'accès
    immédiatement (potager actif invalidé s'il pointait vers ce potager).
    [US-085 / CA4] 409 si ce retrait laisserait le potager sans owner."""
    db = SessionLocal()
    try:
        try:
            svc_potagers.retirer_membre(db, user.id, potager_id, membre_user_id)
        except PermissionInsuffisanteError as e:
            raise HTTPException(status_code=403, detail=str(e))
        except svc_potagers.MembreInconnuError as e:
            raise HTTPException(status_code=404, detail=str(e))
        except svc_potagers.DernierOwnerError as e:
            raise HTTPException(status_code=409, detail=str(e))
        return {"success": True}
    finally:
        db.close()


@app.patch("/potagers/{potager_id}/membres/{membre_user_id}")
def modifier_role_membre_potager(
    potager_id: int, membre_user_id: int, req: ModifierRoleMembreRequest,
    user: User = Depends(get_current_user),
):
    """[US-085 / CA1-CA6] Un owner change le rôle d'un membre : 'owner' | 'editor' |
    'lecteur'. Vise le potager de l'URL, pas nécessairement le potager actif de
    l'appelant (même principe que POST /potagers/{id}/invitations). 403 pour tout
    non-owner, y compris sur son propre rôle ; 409 si le changement laisserait le
    potager sans owner. Effet immédiat : le rôle est relu à chaque requête."""
    db = SessionLocal()
    try:
        try:
            membre = svc_potagers.modifier_role_membre(db, user.id, potager_id, membre_user_id, req.role)
        except PermissionInsuffisanteError as e:
            raise HTTPException(status_code=403, detail=str(e))
        except svc_potagers.RoleInvalideError as e:
            raise HTTPException(status_code=400, detail=str(e))
        except svc_potagers.MembreInconnuError as e:
            raise HTTPException(status_code=404, detail=str(e))
        except svc_potagers.DernierOwnerError as e:
            raise HTTPException(status_code=409, detail=str(e))
        return {"user_id": membre.user_id, "role": membre.role}
    finally:
        db.close()


@app.post("/potagers/{potager_id}/quitter")
def quitter_potager(potager_id: int, user: User = Depends(get_current_user)):
    """[US-086 / CA1-CA5, CA7, CA8] Le membre se retire lui-même du potager — identité
    seule, aucune permission particulière autre que d'en être membre (403 sinon,
    comme POST /potagers/{id}/activer). 409 pour le dernier owner, avec la marche à
    suivre dans le message (désigner un autre propriétaire, ou archiver puis
    supprimer). Aucune donnée métier n'est effacée ; l'accès est coupé dès la
    requête suivante et le potager actif est invalidé s'il pointait ici."""
    db = SessionLocal()
    try:
        try:
            svc_potagers.quitter_potager(db, user.id, potager_id)
        except svc_potager_actif.PotagerNonMembreError:
            raise HTTPException(status_code=403, detail="Vous n'êtes pas membre de ce potager")
        except svc_potagers.DernierOwnerError as e:
            raise HTTPException(status_code=409, detail=str(e))
        return {"success": True}
    finally:
        db.close()


def _potager_lifecycle_response(potager: Potager) -> dict:
    """[US-083, US-084] Forme unique des réponses de cycle de vie — un seul
    contrat pour archiver/désarchiver/supprimer/restaurer, chaque champ à
    `None` quand l'état courant ne le concerne pas."""
    purge_prevue_le = svc_potagers.date_purge_prevue(potager)
    return {
        "id": potager.id,
        "etat": potager.etat,
        "archive_le": potager.archive_le.isoformat() + "Z" if potager.archive_le else None,
        # [US-084 / CA2, CA7] Date de suppression logique et date effective de purge.
        "supprime_le": potager.supprime_le.isoformat() + "Z" if potager.supprime_le else None,
        "purge_prevue_le": purge_prevue_le.isoformat() + "Z" if purge_prevue_le else None,
    }


@app.post("/potagers/{potager_id}/archiver")
def archiver_potager(potager_id: int, user: User = Depends(get_current_user)):
    """[US-083 / CA1, CA2, CA5, CA9] Archive un potager — owner uniquement.
    Passe en lecture seule (CA4) ; invalide le potager actif des membres qui
    pointaient dessus (CA5) ; notifie les autres membres liés à Telegram (CA9)."""
    db = SessionLocal()
    try:
        try:
            potager = svc_potagers.archiver_potager(db, user.id, potager_id)
        except PermissionInsuffisanteError as e:
            raise HTTPException(status_code=403, detail=str(e))
        return _potager_lifecycle_response(potager)
    finally:
        db.close()


@app.post("/potagers/{potager_id}/desarchiver")
def desarchiver_potager(potager_id: int, user: User = Depends(get_current_user)):
    """[US-083 / CA2, CA8, CA9] Désarchive un potager — owner uniquement.
    Rend l'écriture immédiatement possible, sans rebasculer le potager actif
    de qui que ce soit (CA8) ; notifie les autres membres liés à Telegram (CA9)."""
    db = SessionLocal()
    try:
        try:
            potager = svc_potagers.desarchiver_potager(db, user.id, potager_id)
        except PermissionInsuffisanteError as e:
            raise HTTPException(status_code=403, detail=str(e))
        return _potager_lifecycle_response(potager)
    finally:
        db.close()

class SupprimerPotagerRequest(BaseModel):
    # [US-084 / CA4] Re-saisie du mot de passe du compte web (US-044) — la
    # confirmation ne peut pas être un simple clic sur une action irréversible.
    mot_de_passe: str


@app.get("/potagers/{potager_id}/impact-suppression")
def impact_suppression_potager(potager_id: int, user: User = Depends(get_current_user)):
    """[US-084 / CA3, CA10] Décompte réel de ce que la suppression fera perdre —
    alimente l'écran de confirmation, owner uniquement (un editor/lecteur n'a
    même pas à connaître ce décompte, l'action lui étant interdite)."""
    db = SessionLocal()
    try:
        try:
            return svc_potagers.compter_impact_suppression(db, user.id, potager_id)
        except PermissionInsuffisanteError as e:
            raise HTTPException(status_code=403, detail=str(e))
    finally:
        db.close()


@app.delete("/potagers/{potager_id}")
def supprimer_potager(
    potager_id: int, req: SupprimerPotagerRequest, user: User = Depends(get_current_user)
):
    """[US-084 / CA1, CA2, CA4, CA5, CA10] Supprime un potager ARCHIVÉ — owner
    uniquement. Suppression logique : le potager disparaît immédiatement pour
    tous les membres (CA5), ses données ne sont effacées qu'au terme du délai
    de grâce (CA7), pendant lequel il reste restaurable (CA6).

    409 (et non 403) sur un potager non archivé : les droits sont là, c'est
    l'état qui bloque — même convention que POST /potagers/{id}/activer face à
    un potager archivé (US-080 / CA6)."""
    db = SessionLocal()
    try:
        try:
            potager = svc_potagers.supprimer_potager(db, user.id, potager_id, req.mot_de_passe)
        except PermissionInsuffisanteError as e:
            raise HTTPException(status_code=403, detail=str(e))
        except svc_potagers.PotagerNonArchiveError as e:
            raise HTTPException(status_code=409, detail=str(e))
        except svc_potagers.MotDePasseInvalideError as e:
            raise HTTPException(
                status_code=403,
                detail={
                    "code": "mot_de_passe_invalide",
                    "message": str(e),
                    "tentatives_restantes": e.tentatives_restantes,
                },
            )
        except svc_potagers.TropDEchecsMotDePasseError as e:
            # [CA4] L'opération est abandonnée, pas seulement refusée : le
            # frontend referme la confirmation au lieu de proposer un 4e essai.
            raise HTTPException(
                status_code=403,
                detail={"code": "trop_d_echecs", "message": str(e)},
            )
        return _potager_lifecycle_response(potager)
    finally:
        db.close()


@app.post("/potagers/{potager_id}/restaurer")
def restaurer_potager(potager_id: int, user: User = Depends(get_current_user)):
    """[US-084 / CA6] Droit au remords — restaure un potager supprimé encore
    dans son délai de grâce. Il revient à l'état `archive`, jamais `actif`."""
    db = SessionLocal()
    try:
        try:
            potager = svc_potagers.restaurer_potager(db, user.id, potager_id)
        except PermissionInsuffisanteError as e:
            raise HTTPException(status_code=403, detail=str(e))
        except svc_potagers.PotagerNonSupprimeError as e:
            raise HTTPException(status_code=409, detail=str(e))
        return _potager_lifecycle_response(potager)
    finally:
        db.close()


# ── Frontend React ────────────────────────────────────────────────────────────
# [US-274] L'ancienne PWA `static/` (qui dictait des gestes à /voice) est retirée : sans
# `frontend/dist`, l'API ne sert aucune page.
_DIST = os.path.join(_RACINE, "frontend", "dist")

if os.path.isdir(_DIST):
    # Dashboard React buildé
    _DIST_ASSETS = os.path.join(_DIST, "assets")
    if os.path.isdir(_DIST_ASSETS):
        app.mount("/assets", StaticFiles(directory=_DIST_ASSETS), name="assets")
    # Favicon et icônes de la marque (frontend/public/brand, copiés dans dist par Vite).
    _DIST_BRAND = os.path.join(_DIST, "brand")
    if os.path.isdir(_DIST_BRAND):
        app.mount("/brand", StaticFiles(directory=_DIST_BRAND), name="brand")

    @app.get("/", include_in_schema=False)
    def serve_frontend():
        """Sert le dashboard React (frontend/dist/index.html)."""
        return FileResponse(os.path.join(_DIST, "index.html"))


# ── PWA d'administration [US-311] ─────────────────────────────────────────────
# Application distincte de celle des jardiniers (`admin/`, Vite + React), servie sous `/pilotage/`
# uniquement : son manifeste et son service worker n'ont pas d'autre portée. Sans build
# (`admin/dist` absent), rien n'est servi — les routes du jardinier et `/admin/...` ne bougent pas.
_ADMIN_DIST = os.path.join(_RACINE, "admin", "dist")

if os.path.isdir(_ADMIN_DIST):
    # `/pilotage` SANS barre finale n'est pas capté par le montage (qui exige `/pilotage/…`) : sans
    # cette redirection, le repli SPA des jardiniers répondait à sa place (écran de connexion du jardinier).
    @app.get("/pilotage", include_in_schema=False)
    def pilotage_sans_barre():
        return RedirectResponse("/pilotage/")

    app.mount("/pilotage", StaticFiles(directory=_ADMIN_DIST, html=True), name="pilotage")


# ── Modèle de requête ──────────────────────────────────────────────────────────
class TexteRequest(BaseModel):
    texte: str


class RetourRequest(BaseModel):
    avis: str  # 'positif' | 'negatif'


# ══════════════════════════════════════════════════════════════════════════════
# ENDPOINTS
# ══════════════════════════════════════════════════════════════════════════════

@app.get("/health")
def health():
    """Vérification que le serveur est opérationnel."""
    db = SessionLocal()
    nb = svc_evenements.compter_evenements(db, default_context())
    db.close()
    return {
        "status"          : "ok",
        "version"         : _APP_VERSION,
        "moteur_llm"      : "Groq (gratuit)",
        "date"            : str(date.today()),
        "evenements_total": nb
    }


@app.get("/cultures")
def get_cultures(ctx: TenantContext = Depends(get_current_user_ctx)):
    """
    Retourne la liste des cultures configurées avec leur type d'organe récolté.
    Utile pour l'interface PWA et la validation des saisies.
    """
    db = SessionLocal()
    try:
        cultures = svc_parcelles.lister_cultures_config(db, ctx)
        result = [
            {
                "nom": c.nom,
                "type_organe_recolte": c.type_organe_recolte,
                "description_agronomique": c.description_agronomique
            }
            for c in cultures
        ]
        return {"cultures": result, "total": len(result)}
    finally:
        db.close()


@app.get("/cultures/{culture}/calendrier")
def get_calendrier_culture(
    culture: str,
    variete: Annotated[Optional[str], Query()] = None,
    ctx: TenantContext = Depends(get_current_user_ctx),
):
    """[US-068 / CA1-CA4, CA8, CA11-CA13] Calendrier cultural d'une culture, tel que
    le lit le potager actif : itinéraires, fenêtres de SA zone, durées communes.

    Aucun écran ne le consomme encore (US-060, US-070, vue Cultures du Lot E) :
    c'est la forme de lecture qu'ils trouveront. Toujours 200 — une culture
    inconnue ou sans référentiel rend `culture_connue` / `renseigne` à faux, une
    frise vide et des durées nulles. Jamais une période ni un délai inventés, et
    jamais une date calculée : des mois et des jours, rien d'autre."""
    db = SessionLocal()
    try:
        calendrier = svc_calendrier.lire_calendrier(db, culture, ctx.potager_id, variete)
        return svc_calendrier.calendrier_en_dict(calendrier)
    finally:
        db.close()


@app.get("/cultures/vue")
def get_vue_cultures(
    date_cible: date = Query(default=None, alias="date"),
    potager_id: int = Query(default=None),
    ctx: TenantContext = Depends(get_current_user_ctx),
):
    """[US-204 / CA1-CA10] Lecture unique de l'écran Cultures : pour chaque
    culture du référentiel visible par le potager (et celles hors référentiel
    plantées quand même), présence au potager, calendrier de la zone
    et fenêtre utile (sans confiance : US-361) — une seule requête, une seule
    lecture météo, aucune règle recalculée côté front (CA7)."""
    db = SessionLocal()
    try:
        use_ctx = ctx_pour_potager_consulte(db, ctx, potager_id)
        vue = svc_vue_cultures.composer_vue_cultures(
            db, use_ctx, date_cible or date.today(),
        )
        return svc_vue_cultures.vue_cultures_en_dict(vue)
    finally:
        db.close()


def _ctx_saisons(db, ctx: TenantContext, potager_id: Optional[int]) -> TenantContext:
    """[US-367 / CA4] Comme les autres lectures, mais un potager d'un autre jardinier répond 404."""
    try:
        return ctx_pour_potager_consulte(db, ctx, potager_id)
    except HTTPException:
        raise HTTPException(status_code=404, detail="Potager introuvable")


@app.get("/saisons")
def get_saisons(
    date_ref: date = Query(default=None),
    potager_id: int = Query(default=None),
    ctx: TenantContext = Depends(get_current_user_ctx),
):
    """[US-367 / CA1] Les années qui ont des gestes, chacune avec son résumé
    (kg, cultures par statut) : sélecteur d'année et comparaison."""
    db = SessionLocal()
    try:
        use_ctx = _ctx_saisons(db, ctx, potager_id)
        return {"saisons": svc_bilan_saison.resume_des_saisons(db, use_ctx, date_ref)}
    finally:
        db.close()


_JourDeFin = date   # un champ nommé `date` masquerait le type


class ClotureChoix(BaseModel):
    """[US-374] Une ligne cochée de la revue."""
    id: str
    date: Optional[_JourDeFin] = None
    note: Optional[str] = None  # [US-378 / CA10] longueur contrôlée par le service


class ClotureRequest(BaseModel):
    cultures: list[ClotureChoix] = Field(min_length=1, max_length=200)


class DateDeFinRequest(BaseModel):
    date: _JourDeFin


def _ecrire_cloture(ctx: TenantContext, potager_id: Optional[int], action):
    """[US-374] Les écritures de la clôture : mêmes refus que les autres écritures de gestes."""
    db = SessionLocal()
    try:
        use_ctx = _ctx_saisons(db, ctx, potager_id)
        try:
            with tenant_scope(use_ctx.potager_id):
                return action(db, use_ctx)
        except PermissionInsuffisanteError as e:
            raise HTTPException(status_code=403, detail=str(e))
        except PotagerArchiveError as e:
            raise HTTPException(status_code=409, detail=str(e))
        except LookupError:
            raise HTTPException(status_code=404, detail="Culture ou geste introuvable")
        except ValueError as e:
            raise HTTPException(status_code=422, detail=str(e))
    finally:
        db.close()


# [US-374] Déclarées avant `/saisons/{annee}`, qui les lirait comme une année.
@app.get("/saisons/cloture")
def get_revue_de_cloture(
    date_ref: date = Query(default=None),
    potager_id: int = Query(default=None),
    ctx: TenantContext = Depends(get_current_user_ctx),
):
    """[US-374 / CA1, CA2] Les cultures à clore, leur dernier geste et la date proposée."""
    db = SessionLocal()
    try:
        return svc_cloture.lire_revue(db, _ctx_saisons(db, ctx, potager_id), date_ref)
    finally:
        db.close()


@app.post("/saisons/cloture")
def post_cloture(
    req: ClotureRequest,
    date_ref: date = Query(default=None),
    potager_id: int = Query(default=None),
    ctx: TenantContext = Depends(get_current_user_ctx),
):
    """[US-374 / CA3, CA4] Clôt les cultures cochées en une confirmation."""
    choix = [c.model_dump() for c in req.cultures]
    return _ecrire_cloture(ctx, potager_id, lambda db, u: svc_cloture.clore(db, u, choix, date_ref))


@app.post("/saisons/cloture/proposee", status_code=204)
def post_cloture_proposee(
    potager_id: int = Query(default=None),
    ctx: TenantContext = Depends(get_current_user_ctx),
):
    """[US-374 / CA6] La proposition spontanée a été montrée : elle ne revient plus."""
    _ecrire_cloture(ctx, potager_id, lambda db, u: svc_cloture.noter_proposition(db, u))


@app.patch("/evenements/{evenement_id}/date-fin")
def patch_date_de_fin(
    evenement_id: int,
    req: DateDeFinRequest,
    potager_id: int = Query(default=None),
    ctx: TenantContext = Depends(get_current_user_ctx),
):
    """[US-374 / CA5] Corrige la date d'une fin de culture, et rien d'autre."""
    return _ecrire_cloture(ctx, potager_id, lambda db, u: {
        "evenement_id": svc_cloture.corriger_date_de_fin(db, u, evenement_id, req.date).id,
        "date": req.date.isoformat(),
    })


@app.get("/saisons/{annee}")
def get_saison(
    annee: int,
    statut: Optional[Literal["en_cours", "a_clore", "terminee", "vivace"]] = Query(default=None),
    parcelle_id: int = Query(default=None),
    famille: str = Query(default=None),
    culture: str = Query(default=None),
    date_ref: date = Query(default=None),
    potager_id: int = Query(default=None),
    ctx: TenantContext = Depends(get_current_user_ctx),
):
    """[US-367 / CA2, CA5] Synthèse et cultures de saison d'une année, filtrables ;
    une année sans geste rend une synthèse vide, pas une erreur."""
    db = SessionLocal()
    try:
        use_ctx = _ctx_saisons(db, ctx, potager_id)
        return svc_bilan_saison.lire_saison(
            db, use_ctx, annee, date_ref, statut=statut, parcelle_id=parcelle_id,
            famille=famille, culture=culture,
        )
    finally:
        db.close()


@app.get("/saisons/cultures/{culture_id}")
def get_acces_au_bilan(
    culture_id: str,
    date_ref: date = Query(default=None),
    potager_id: int = Query(default=None),
    ctx: TenantContext = Depends(get_current_user_ctx),
):
    """[US-371 / CA3] La saison, le statut et le nombre de récoltes d'une culture de saison :
    ce que la fiche commune lit pour proposer « Voir le bilan »."""
    db = SessionLocal()
    try:
        use_ctx = _ctx_saisons(db, ctx, potager_id)
        try:
            return svc_bilan_saison.acces_au_bilan(db, use_ctx, culture_id, date_ref)
        except LookupError:
            raise HTTPException(status_code=404, detail="Culture de saison introuvable")
    finally:
        db.close()


@app.get("/saisons/{annee}/cultures/{culture_id}")
def get_culture_de_saison(
    annee: int,
    culture_id: str,
    date_ref: date = Query(default=None),
    potager_id: int = Query(default=None),
    ctx: TenantContext = Depends(get_current_user_ctx),
):
    """[US-367 / CA3, CA5] Une culture de saison : chiffres, étapes, gestes, lot
    et manière dont chaque geste a été rattaché. 404 si inconnue ou d'une autre saison."""
    db = SessionLocal()
    try:
        use_ctx = _ctx_saisons(db, ctx, potager_id)
        try:
            return svc_bilan_saison.culture_de_saison(db, use_ctx, culture_id, date_ref, saison=annee)
        except LookupError:
            raise HTTPException(status_code=404, detail="Culture de saison introuvable")
    finally:
        db.close()


@app.get("/cultures/{culture}/fiche")
def get_fiche_culture(
    culture: str,
    date_cible: date = Query(default=None, alias="date"),
    potager_id: int = Query(default=None),
    variete: Annotated[Optional[str], Query()] = None,
    ctx: TenantContext = Depends(get_current_user_ctx),
):
    """[US-376] `variete` : calendrier propre à la variété, repli sur celui de la culture.

    [US-206 / CA1-CA13] Fiche structurée d'une culture pour la PWA :
    identité, attributs de conduite, durées, variétés cultivées, voisinages et
    bioagresseurs — réutilise les mêmes fonctions de lecture que `/fiche` au
    bot (CA10), zéro jeton, zéro appel réseau (CA11).

    Toujours 200 : une culture inconnue du référentiel rend `fiche_absente`
    à vrai, jamais une 404 ni une culture voisine proposée (CA8)."""
    db = SessionLocal()
    try:
        use_ctx = ctx_pour_potager_consulte(db, ctx, potager_id)
        fiche = svc_fiche_culture.composer_fiche_pwa(
            db, culture, use_ctx.potager_id, date_cible or date.today(), variete,
        )
        return svc_fiche_culture.fiche_pwa_en_dict(fiche)
    finally:
        db.close()


@app.get("/cultures/{culture}/confiance")
def get_confiance_culture(
    culture: str,
    action: str = Query(default=None),
    date_cible: date = Query(default=None, alias="date"),
    parcelle_id: int = Query(default=None),
    itineraire: str = Query(default=None),
    variete: Annotated[Optional[str], Query()] = None,
    ctx: TenantContext = Depends(get_current_user_ctx),
):
    """[US-178 / CA9] Confiance d'un semis ou d'une plantation : 1 à 3 étoiles, un
    score 0-100 et ses motifs — scopé au potager actif, en lecture seule et sans
    aucun appel LLM (CA2).

    `date` vaut aujourd'hui par défaut ; `action` non précisée vaut « semis », que
    la parcelle tranche en pépinière ou pleine terre (CA8). Toujours 200 — une
    culture sans fenêtre pour la zone rend `etoiles: null` et le motif qui le dit
    (CA4), jamais une fenêtre empruntée."""
    db = SessionLocal()
    try:
        confiance = svc_confiance.evaluer(
            db, culture, action, date_cible or date.today(),
            ctx.potager_id, parcelle_id, itineraire, variete=variete,
        )
        return svc_confiance.confiance_en_dict(confiance)
    except svc_confiance.ActionInvalideError as e:
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        db.close()


@app.get("/plan/suivi")
def get_suivi_culture(
    parcelle_id: int = Query(default=None),
    culture: str = Query(default=None),
    variete: str = Query(default=None),
    serie_id: int = Query(default=None),
    date_ref: date = Query(default=None),
    potager_id: int = Query(default=None),
    ctx: TenantContext = Depends(get_current_user_ctx),
):
    """[US-322 / CA4] Le suivi d'une culture en place — origine, localisation, place
    sur le rang, étapes, cumul récolté, notes — en UNE lecture. 404 si la parcelle
    n'est pas de ce potager ou si la culture n'y est pas en place à la date.

    [US-365 / CA1] Avec `serie_id`, la lecture porte sur cette culture de saison, en
    place ou terminée (`parcelle_id` départage un lot planté sur deux parcelles), et
    rend en plus `en_place`, `terminee_le` et son `carnet`."""
    par_serie = isinstance(serie_id, int)
    if not par_serie and (parcelle_id is None or culture is None):
        raise HTTPException(status_code=422, detail="parcelle_id et culture sont requis sans serie_id")
    db = SessionLocal()
    try:
        use_ctx = ctx_pour_potager_consulte(db, ctx, potager_id)
        if par_serie:
            try:
                suivi = svc_saison.suivi_serie(db, use_ctx, serie_id, parcelle_id, date_ref)
            except LookupError:
                raise HTTPException(status_code=404, detail="Culture de saison introuvable")
            suivi["carnet"] = _lignes_historique(suivi["carnet"])
            return suivi
        try:
            return svc_suivi.suivi_culture(db, use_ctx, parcelle_id, culture, variete, date_ref)
        except LookupError:
            raise HTTPException(status_code=404, detail="Culture introuvable sur cette parcelle")
    finally:
        db.close()


@app.get("/plan/confiances")
def get_confiances_plan(
    culture: list[str] = Query(default=[]),
    action: str = Query(default=None),
    date_cible: date = Query(default=None, alias="date"),
    parcelle_id: int = Query(default=None),
    itineraire: str = Query(default=None),
    potager_id: int = Query(default=None),
    ctx: TenantContext = Depends(get_current_user_ctx),
):
    """[US-178 / CA9, CA10] Confiance de PLUSIEURS cultures à une même date, en UN
    appel (`?culture=tomate&culture=haricot`) et une seule lecture météo — ce dont
    l'écran Plan (US-180) a besoin pour ne pas multiplier les requêtes."""
    db = SessionLocal()
    try:
        use_ctx = ctx_pour_potager_consulte(db, ctx, potager_id)
        confiances = svc_confiance.evaluer_cultures(
            db, culture, action, date_cible or date.today(),
            use_ctx.potager_id, parcelle_id, itineraire,
        )
        return {
            "date": (date_cible or date.today()).isoformat(),
            "cultures": {
                nom: svc_confiance.confiance_en_dict(c) for nom, c in confiances.items()
            },
        }
    except svc_confiance.ActionInvalideError as e:
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        db.close()


class PreparerGesteRequest(BaseModel):
    """[US-196 / CA1] Un geste pré-parsé — tout facultatif sauf l'action."""
    action: str
    culture: Optional[str] = None
    variete: Optional[str] = None
    quantite: Optional[float] = None
    unite: Optional[str] = None
    parcelle_id: Optional[int] = None
    rang: Optional[str] = None
    lot_id: Optional[int] = None
    # [US-241 / CA9] La pépinière de l'étiquette d'où part le geste (écran Parcours) :
    # d'où viennent les godets d'un lot réparti.
    emplacement_id: Optional[int] = None
    date: Optional[str] = None
    contexte_semis: Optional[str] = None
    ecran: Optional[str] = None
    potager_id: Optional[int] = None


@app.post("/gestes/intentions", status_code=201)
def deposer_geste_en_file(
    req: PreparerGesteRequest,
    ctx: TenantContext = Depends(get_current_user_ctx),
):
    """[US-224 / CA1, CA2, CA4, CA21] Dépose un geste dans la file d'attente.

    ⚠️ **N'écrit aucun événement.** Le dépôt range un geste pré-parsé dans la
    file du compte, pour trois jours, et rend de quoi ouvrir le compagnon
    dessus. L'enregistrement, lui, reste le flux du bot, confirmation comprise :
    c'est la règle « les boutons d'action ouvrent le flux existant avec des
    champs pré-remplis, ils n'écrivent pas eux-mêmes » (arbitrage A16).

    Ni Journal, ni stock, ni statistique ne voient passer un geste en attente.

    [CA21] Le dépôt NE dépend PAS d'un compagnon activé — c'est l'inverse
    d'US-196 / CA10, et c'est voulu : on prépare sa journée d'abord, on active
    une fois. `compagnon_actif` dit à l'écran s'il doit inviter à l'activation.
    """
    db = SessionLocal()
    try:
        use_ctx = ctx_pour_potager_consulte(db, ctx, req.potager_id)
        try:
            depot = svc_file_gestes.deposer_geste(
                db, use_ctx,
                action=req.action, culture=req.culture, variete=req.variete,
                quantite=req.quantite, unite=req.unite, parcelle_id=req.parcelle_id,
                rang=req.rang, lot_id=req.lot_id, date=req.date,
                contexte_semis=req.contexte_semis, ecran=req.ecran,
                emplacement_id=req.emplacement_id,
            )
        except PermissionInsuffisanteError as e:
            # [CA24] Un membre en lecture seule est refusé ici aussi, et pas
            # seulement privé de bouton côté PWA : l'écran cache, le serveur
            # interdit — jamais l'un sans l'autre.
            raise HTTPException(status_code=403, detail=str(e))
        except PotagerArchiveError as e:
            raise HTTPException(status_code=403, detail=str(e))
        except svc_file_gestes.ActionNonOuverteError as e:
            raise HTTPException(status_code=400, detail=str(e))
        except (svc_file_gestes.QuantiteSuperieureAuLotError,
                svc_file_gestes.GesteDeLotDejaEnAttenteError,
                svc_file_gestes.LotClotureError) as e:
            # [INC-014] Plus assez de plants dans le lot : conflit d'état, pas une erreur de saisie.
            raise HTTPException(status_code=409, detail=str(e))
        except (svc_file_gestes.ParcelleHorsPotagerError,
                svc_file_gestes.LotHorsPotagerError) as e:
            raise HTTPException(status_code=404, detail=str(e))

        geste = depot.geste
        item = svc_file_gestes.item_du_geste(geste)

        # [CA14] Une invitation au premier dépôt sur une file vide, et une
        # seule. Best-effort : un compagnon injoignable ne fait pas échouer un
        # dépôt, la file l'attendra (CA21).
        compagnon_actif = False
        try:
            svc_relances_file.inviter_si_premier_depot(db, use_ctx.user_id, depot)
            compagnon_actif = svc_relances_file.compagnon_joignable(db, use_ctx.user_id)
        except Exception as e:  # noqa: BLE001 — observabilité, jamais bloquant
            log.warning("[US-224 / CA14] Invitation impossible : %s", e)

        return {
            "id": geste.id,
            "code": geste.code,
            # Suffixe « Z » explicite, même correctif que /auth/lien/generer-code :
            # `expire_le` est un datetime naïf en UTC, sans lui le navigateur le
            # lirait comme une heure locale et décalerait l'échéance affichée.
            "expire_le": geste.expire_le.isoformat() + "Z",
            # [CA11] Le lien ne transporte QUE le code (point de vigilance de
            # l'US), et il n'est plus à usage unique : il reste valide tant que
            # le geste l'est. `None` si l'identifiant public du bot est
            # introuvable — la PWA retombe alors sur la seule phrase à dicter.
            "lien": svc_file_gestes.lien_profond(
                geste.code, svc_telegram_notify.obtenir_username_bot(),
            ),
            # [US-196 / CA9] La phrase équivalente, copiable, reconnue par le
            # parseur déterministe — le repli de qui préfère dicter.
            "phrase": svc_file_gestes.phrase_a_dicter(item),
            # [CA4] Signalé, pas interdit : semer deux fois la même chose le
            # même jour est un cas réel.
            "doublon": depot.doublon,
            # [CA22] Le compte que l'application affiche en permanence.
            "en_attente": depot.nb_en_attente,
            # [CA21] Faux → l'application invite à activer le compagnon, sans
            # jamais bloquer le dépôt.
            "compagnon_actif": compagnon_actif,
            # Ce que la PWA affiche sur le bouton et son récapitulatif — jamais
            # de champ que l'écran n'a pas envoyé.
            "geste": {
                "action": item.get("action"),
                "culture": item.get("culture"),
                "parcelle": item.get("parcelle"),
                "date": item.get("date"),
                "contexte_semis": item.get("contexte_semis"),
            },
        }
    finally:
        db.close()


def _geste_pour_pwa(geste) -> dict:
    """[CA22, CA23] Ce qu'un écran a besoin de savoir d'un geste en attente.

    Ni le code, ni l'item complet : une liste de file se lit, elle ne se rejoue
    pas depuis l'application — la confirmation reste au compagnon (A16).
    """
    item = geste.contenu or {}
    return {
        "id": geste.id,
        "potager_id": geste.potager_id,
        "action": item.get("action"),
        "culture": item.get("culture"),
        "variete": item.get("variete"),
        "parcelle": item.get("parcelle"),
        "date": item.get("date"),
        "contexte_semis": item.get("contexte_semis"),
        # [INC-014] Le lot et la quantité réservée : l'écran en déduit les plants
        # déjà promis à la terre et grise le bouton quand il n'en reste plus.
        "lot_id": item.get("_lot_id"),
        # Un repiquage porte son nombre dans `nb_plants_godets`, les autres dans `quantite`.
        "quantite": item.get("nb_plants_godets") if item.get("action") == "mise_en_godet" else item.get("quantite"),
        "ecran": geste.ecran,
        "depose_le": geste.cree_le.isoformat() + "Z" if geste.cree_le else None,
        "expire_le": geste.expire_le.isoformat() + "Z" if geste.expire_le else None,
        "etat": geste.etat,
        "motif_refus": geste.motif_refus,
    }


@app.get("/gestes/file")
def lire_file_gestes(ctx: TenantContext = Depends(get_current_user_ctx)):
    """[US-224 / CA22, CA23] Ce qui attend d'être confirmé, et ce qui vient d'en sortir.

    Deux listes, et elles ne disent pas la même chose :

    * `en_attente` — la file, tous potagers confondus : c'est elle que
      l'application montre en permanence et sur tous les écrans concernés. Une
      file invisible serait une file oubliée (CA22).
    * `sortis` — ce qui a été confirmé, abandonné ou **vidé** récemment. La
      notification de purge du CA18 est best-effort et peut se perdre : cette
      liste est le second porteur de l'information, pour qu'un geste jamais
      confirmé ne puisse pas passer pour enregistré.

    Une seule lecture, au retour d'onglet — aucune interrogation périodique.
    """
    db = SessionLocal()
    try:
        en_attente = svc_file_gestes.lister_en_attente(db, ctx.user_id)
        sortis = svc_file_gestes.lister_sortis_recents(db, ctx.user_id)
        return {
            "en_attente": [_geste_pour_pwa(g) for g in en_attente],
            "nb_en_attente": len(en_attente),
            "sortis": [_geste_pour_pwa(g) for g in sortis],
            # [CA20] L'état de la soupape, pour que l'application puisse le dire
            # plutôt que de laisser croire à des relances qui ne viendront pas.
            "relances_actives": svc_relances_file.relances_actives(db, ctx.user_id),
        }
    finally:
        db.close()


@app.delete("/gestes/file/sortis", status_code=204)
def acquitter_gestes_sortis(ctx: TenantContext = Depends(get_current_user_ctx)):
    """[US-224 / CA18] Le jardinier a vu ce qui avait été vidé — la trace peut partir.

    Déclenché par l'écran, jamais par le bot : c'est l'application qui sait que
    l'information a été lue.

    ⚠️ Déclaré AVANT `/gestes/file/{geste_id}` : FastAPI résout les routes dans
    l'ordre de déclaration, et « sortis » se laisserait sinon capturer comme un
    identifiant.
    """
    db = SessionLocal()
    try:
        svc_file_gestes.acquitter_sortis(db, ctx.user_id)
        return Response(status_code=204)
    finally:
        db.close()


@app.delete("/gestes/file/{geste_id}", status_code=204)
def retirer_geste_de_la_file(
    geste_id: int,
    ctx: TenantContext = Depends(get_current_user_ctx),
):
    """[US-224 / CA23] Retirer un geste de la file depuis l'application.

    On peut l'y consulter et l'y retirer ; on ne peut pas l'y confirmer. La
    confirmation reste au compagnon — c'est l'arbitrage A16, et c'est ce qui
    empêche cette US d'ouvrir un second chemin d'écriture.
    """
    db = SessionLocal()
    try:
        geste = svc_file_gestes.geste_par_id(db, geste_id, ctx.user_id)
        if geste is None:
            raise HTTPException(status_code=404, detail="Ce geste n'attend plus dans votre file.")
        svc_file_gestes.abandonner(geste)
        # [CA19] Retirer un geste est une activité sur la file : le compteur de
        # relance repart de zéro, la vie des autres gestes ne bouge pas.
        svc_relances_file.noter_activite(db, ctx.user_id)
        return Response(status_code=204)
    finally:
        db.close()


@app.get("/plan/confiances/candidates")
def get_confiances_candidates_plan(
    culture: list[str] = Query(default=[]),
    date_cible: date = Query(default=None, alias="date"),
    potager_id: int = Query(default=None),
    variete: Annotated[Optional[str], Query()] = None,
    ctx: TenantContext = Depends(get_current_user_ctx),
):
    """[US-180 / CA1, CA3, CA6] Ce que chaque tuile de l'écran Plan peut proposer à
    la date de référence : les actions EN FENÊTRE OU À UN MOIS, de la mieux placée
    à la moins bonne, avec leurs motifs et la récolte attendue.

    Un seul appel pour tout l'écran, une seule lecture météo (US-178 / CA9, CA10).
    Toujours 200 : une culture sans fenêtre pour la zone rend `a_calendrier: false`
    et aucune candidate — la tuile n'affiche alors rien, jamais une valeur de repli
    (CA7). `potager_id` optionnel, comme `/plan` : consultation d'un potager archivé.
    """
    db = SessionLocal()
    try:
        use_ctx = ctx_pour_potager_consulte(db, ctx, potager_id)
        confiances = svc_confiance.confiances_du_plan(
            db, culture, date_cible or date.today(), use_ctx.potager_id, variete,
        )
        return {
            "date": (date_cible or date.today()).isoformat(),
            "cultures": {
                nom: svc_confiance.confiances_culture_en_dict(c)
                for nom, c in confiances.items()
            },
        }
    finally:
        db.close()


@app.get("/plan/calendriers")
def get_calendriers_plan(
    culture: list[str] = Query(default=[]),
    potager_id: int = Query(default=None),
    date_ref: date = Query(default=None),
    variete: Annotated[Optional[str], Query()] = None,
    ctx: TenantContext = Depends(get_current_user_ctx),
):
    """[US-176 / CA1, CA2, CA11] Calendrier conseillé de toutes les cultures de
    l'écran Plan, en UN appel (`?culture=tomate&culture=ail`). Relu à chaque
    chargement : une correction au bot se voit au suivant, sans cache.
    `potager_id` optionnel, comme `/plan` : consultation d'un potager archivé.

    [US-070] `projections` : le calendrier RECALÉ de chaque tuile (parcelle ×
    culture × variété) sur ses événements réels, à `date_ref` (bornée à
    aujourd'hui, comme `/plan`). Lecture seule — aucun événement modifié."""
    today = date.today()
    date_ref_effective = min(date_ref, today) if date_ref else today
    db = SessionLocal()
    try:
        use_ctx = ctx_pour_potager_consulte(db, ctx, potager_id)
        corps = svc_calendrier.calendriers_du_plan(db, culture, use_ctx.potager_id, variete)
        corps["date_ref_effective"] = date_ref_effective.isoformat()
        corps["projections"] = svc_recalage.projections_du_plan(
            db, culture, use_ctx.potager_id, date_ref_effective
        )
        return corps
    finally:
        db.close()


@app.post("/ask")
def ask(req: TexteRequest, ctx: TenantContext = Depends(get_current_user_ctx)):
    """
    Répond en langage naturel à une question sur l'historique du potager.
    Exemples : 'Combien de kg de tomates ?', 'Historique traitements courgettes'

    [US-270 / CA5] Par la cascade COMMUNE aux canaux (`routeur.repondre_avec_cascade`, étape E0) :
    la même réponse que `/ask` dans Telegram — données, savoir ou raisonnement. `routage_log_id`
    et `etage` permettent le retour 👍/👎 (`POST /routage/{id}/retour`) sur une réponse de savoir.
    """
    try:
        resultat = svc_orchestrateur.repondre_a_une_question(ctx, req.texte)
    except LLMIndisponibleError:
        # [US-092 / CA9, CA10] /stats, /plan, la météo et la consultation web
        # restent fonctionnels : seule l'analyse en langage naturel est dégradée.
        raise HTTPException(status_code=503, detail=MESSAGE_REPLI_IA)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Erreur agent SQL : {e}")

    return {"reponse": resultat.texte, "routage_log_id": resultat.routage_log_id, "etage": resultat.etage_resolveur}


@app.post("/routage/{routage_log_id}/retour")
def deposer_retour_routage(
    routage_log_id: int,
    req: RetourRequest,
    ctx: TenantContext = Depends(get_current_user_ctx),
):
    """[US-097 / CA9-CA11] Dépose un avis 👍/👎 sur une réponse de savoir ou de
    raisonnement, rattaché à son entrée de journal. Facultatif, ne bloque
    rien : un doublon (avis déjà donné) renvoie 409, pas une erreur bloquante
    pour l'appelant. Point d'accroche pour un futur contrôle web (CA9) — aucune
    vue Q&A n'existe encore côté PWA pour l'exposer directement."""
    db = SessionLocal()
    try:
        try:
            svc_retours.enregistrer_retour(db, ctx.potager_id, routage_log_id, req.avis)
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))
        except svc_retours.RoutageLogIntrouvableError:
            raise HTTPException(status_code=404, detail="Réponse introuvable pour ce potager")
        except svc_retours.RetourDejaEnregistreError:
            raise HTTPException(status_code=409, detail="Un avis a déjà été enregistré pour cette réponse")
    finally:
        db.close()
    return {"ok": True}


@app.get("/admin/routage/metriques")
def admin_routage_metriques(_admin: User = Depends(require_admin_user)):
    """[US-097 / CA5-CA8] Métriques de routage — lecture seule, réservée à
    l'administrateur de la plateforme. Aucun calcul ici n'appelle un modèle
    (CA8) ; aucun tableau de bord graphique n'est construit (CA7)."""
    db = SessionLocal()
    try:
        return {
            "par_etage": svc_metriques_routage.resume_par_etage(db),
            "jetons_moyens_par_question": svc_metriques_routage.jetons_moyens_par_question(db),
            "taux_remontee_cascade": svc_metriques_routage.taux_remontee_cascade(db),
            # [US-096 / CA6] Indicateur principal des gabarits sur agrégats SQL.
            "taux_donnees_sans_modele": svc_metriques_routage.taux_donnees_sans_modele(db),
            "taux_service_cache": svc_metriques_routage.taux_service_cache(db),
            # [US-095 / CA12] Cache de RÉPONSES (étage 0bis) — à ne pas
            # confondre avec `taux_service_cache` ci-dessus, qui mesure le
            # cache en mémoire des classifications. Publié avec son écart à
            # l'hypothèse de 40 %, jamais renormalisé.
            "taux_service_cache_reponses": svc_metriques_routage.taux_service_cache_reponses(db),
            "part_parseur_deterministe": svc_metriques_routage.part_parseur_deterministe(db),
            "comparaison_hypotheses": svc_metriques_routage.comparaison_hypotheses(db),
            # [US-098 / CA14] Ce que la base de connaissance sert, sert à moitié
            # ou ne sert pas. Le détail question par question est sur
            # /admin/savoir/lacunes.
            "savoir": svc_metriques_routage.resume_savoir(db),
        }
    finally:
        db.close()


@app.get("/admin/savoir/lacunes")
def admin_savoir_lacunes(
    limite: int = Query(default=20, ge=1, le=200),
    _admin: User = Depends(require_admin_user),
):
    """[US-098 / CA14] Questions de savoir que la base n'a pas su servir.

    C'est la liste de travail éditorial d'US-099, US-140 et US-141 : elle dit
    quoi écrire, dans quel ordre, sur la foi de questions réellement posées —
    et non d'une intuition sur ce dont un jardinier aurait besoin."""
    db = SessionLocal()
    try:
        return {"questions": svc_metriques_routage.questions_sans_savoir(db, limite=limite)}
    finally:
        db.close()


@app.get("/admin/routage/retours-negatifs")
def admin_routage_retours_negatifs(
    limite: int = Query(default=20, ge=1, le=200),
    _admin: User = Depends(require_admin_user),
):
    """[US-097 / CA12] Questions les plus souvent jugées mauvaises — alimente
    le corpus de routage (US-093/CA9) et la liste des lacunes de la base de
    connaissance."""
    db = SessionLocal()
    try:
        return {"questions": svc_metriques_routage.top_questions_mal_notees(db, limite=limite)}
    finally:
        db.close()


# ── Pilotage de la consommation du modèle [US-310] ─────────────────────────────
# Lecture seule, réservée à l'administrateur (CA7). Aucune route n'appelle un modèle (CA9) ;
# toute la lecture est dans `app/services/pilotage/agregats.py` (CA11).

def _filtres_pilotage(
    depuis: Optional[date] = Query(default=None, description="Premier jour (inclus) ; défaut : 7 jours glissants"),
    jusqu_a: Optional[date] = Query(default=None, description="Dernier jour (inclus) ; défaut : aujourd'hui"),
    provenance: Optional[str] = Query(
        default=None,
        description="usage, mesure, test, fond, historique (séparées par une virgule) ; défaut : usage et fond",
    ),
    canal: Optional[str] = Query(default=None),
    modele: Optional[str] = Query(default=None),
    appel_type: Optional[str] = Query(default=None),
    potager_id: Optional[int] = Query(default=None),
) -> svc_pilotage_agregats.Filtres:
    """[US-310 / CA5] Les filtres communs aux quatre routes ; une valeur hors vocabulaire → 422."""
    try:
        return svc_pilotage_agregats.construire_filtres(
            depuis=depuis, jusqu_a=jusqu_a, provenance=provenance, canal=canal,
            modele=modele, appel_type=appel_type, potager_id=potager_id,
        )
    except svc_pilotage_agregats.FiltreInvalideError as e:
        raise HTTPException(status_code=422, detail=str(e))


def _lire_pilotage(lecture, *args, **kwargs) -> dict:
    """Ouvre une session, appelle la fonction du service et traduit ses erreurs de paramètre."""
    db = SessionLocal()
    try:
        return lecture(db, *args, **kwargs)
    except svc_pilotage_agregats.FiltreInvalideError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except svc_pilotage_agregats.LectureHorsPerimetreError as e:
        log.error("pilotage : %s", e)
        raise HTTPException(status_code=500, detail="Lecture de la consommation indisponible")
    finally:
        db.close()


@app.get("/admin/pilotage/synthese")
def admin_pilotage_synthese(
    filtres: svc_pilotage_agregats.Filtres = Depends(_filtres_pilotage),
    _admin: User = Depends(require_admin_user),
):
    """[US-310 / CA1] Appels, jetons, taux de cache, audio, caractères, coût, issues et latences
    de la période, avec les mêmes valeurs pour la période précédente de même durée."""
    return _lire_pilotage(svc_pilotage_agregats.synthese, filtres)


@app.get("/admin/pilotage/series")
def admin_pilotage_series(
    mesure: str = Query(default="jetons_entree"),
    dimension: Optional[str] = Query(
        default=None, description="modele, appel_type, canal, provenance, issue ou version",
    ),
    pas: Optional[str] = Query(default=None, description="jour, ou heure sur une période d'un jour"),
    filtres: svc_pilotage_agregats.Filtres = Depends(_filtres_pilotage),
    _admin: User = Depends(require_admin_user),
):
    """[US-310 / CA2] Une série par jour (par heure sur une journée) d'une mesure, ventilée par
    la dimension choisie. Un pas sans appel vaut zéro."""
    return _lire_pilotage(svc_pilotage_agregats.serie, filtres, mesure=mesure, dimension=dimension, pas=pas)


@app.get("/admin/pilotage/ventilation")
def admin_pilotage_ventilation(
    dimension: str = Query(description="modele, appel_type, canal, provenance, issue, version, potager ou utilisateur"),
    mesure: str = Query(default="appels"),
    limite: int = Query(default=10, ge=1, le=200),
    filtres: svc_pilotage_agregats.Filtres = Depends(_filtres_pilotage),
    _admin: User = Depends(require_admin_user),
):
    """[US-310 / CA3] Le classement d'une dimension pour une mesure, avec limite."""
    return _lire_pilotage(
        svc_pilotage_agregats.ventilation, filtres, dimension=dimension, mesure=mesure, limite=limite,
    )


@app.get("/admin/pilotage/echanges")
def admin_pilotage_echanges(
    filtres: svc_pilotage_agregats.Filtres = Depends(_filtres_pilotage),
    _admin: User = Depends(require_admin_user),
):
    """[US-310 / CA4] Distribution du coût, des jetons et du nombre d'appels par échange
    (médiane, P95, maximum)."""
    return _lire_pilotage(svc_pilotage_agregats.echanges, filtres)


@app.get("/admin/pilotage/cout")
def admin_pilotage_cout(
    filtres: svc_pilotage_agregats.Filtres = Depends(_filtres_pilotage),
    _admin: User = Depends(require_admin_user),
):
    """[US-313] Coût de la période et du mois, projection de fin de mois, jardiniers actifs, coût par
    jardinier (médiane, P95), coût d'un échange par canal, lignes non chiffrées, version de grille."""
    return _lire_pilotage(svc_pilotage_cout.cout, filtres)


@app.get("/admin/pilotage/fiabilite")
def admin_pilotage_fiabilite(
    filtres: svc_pilotage_agregats.Filtres = Depends(_filtres_pilotage),
    _admin: User = Depends(require_admin_user),
):
    """[US-314] Taux de succès, de quota et d'erreur, latences (succès / échecs), par modèle et par
    type d'appel, grille heure × jour des quotas, vingt derniers échecs."""
    return _lire_pilotage(svc_pilotage_fiabilite.fiabilite, filtres)


@app.get("/admin/pilotage/derives")
def admin_pilotage_derives(
    type_courbe: Optional[str] = Query(default=None, description="Type d'appel de la courbe ; défaut : agent"),
    filtres: svc_pilotage_agregats.Filtres = Depends(_filtres_pilotage),
    _admin: User = Depends(require_admin_user),
):
    """[US-315] Taille des appels et appels par échange, par version de l'application."""
    return _lire_pilotage(svc_pilotage_derives.derives, filtres, appel_type=type_courbe)


@app.get("/admin/pilotage/potagers")
def admin_pilotage_potagers(
    filtres: svc_pilotage_agregats.Filtres = Depends(_filtres_pilotage),
    _admin: User = Depends(require_admin_user),
):
    """[US-319 / CA1, CA3] Tous les potagers (ceux sans appel à zéro), le bandeau, la règle d'usage élevé."""
    return _lire_pilotage(svc_pilotage_acteurs.potagers, filtres)


@app.get("/admin/pilotage/utilisateurs")
def admin_pilotage_utilisateurs(
    filtres: svc_pilotage_agregats.Filtres = Depends(_filtres_pilotage),
    _admin: User = Depends(require_admin_user),
):
    """[US-319 / CA2, CA8] Tous les comptes (e-mail, potagers, inscription) et les tâches automatiques."""
    return _lire_pilotage(svc_pilotage_acteurs.utilisateurs, filtres)


@app.get("/admin/pilotage/potagers/{cible_id}")
def admin_pilotage_fiche_potager(
    cible_id: int,
    filtres: svc_pilotage_agregats.Filtres = Depends(_filtres_pilotage),
    _admin: User = Depends(require_admin_user),
):
    """[US-319 / CA5] La fiche d'un potager."""
    fiche = _lire_pilotage(svc_pilotage_acteurs.fiche_potager, filtres, cible_id)
    if fiche is None:
        raise HTTPException(status_code=404, detail="Potager introuvable")
    return fiche


@app.get("/admin/pilotage/utilisateurs/{cible_id}")
def admin_pilotage_fiche_utilisateur(
    cible_id: int,
    filtres: svc_pilotage_agregats.Filtres = Depends(_filtres_pilotage),
    _admin: User = Depends(require_admin_user),
):
    """[US-319 / CA6] La fiche d'un jardinier, répartie entre ses potagers."""
    fiche = _lire_pilotage(svc_pilotage_acteurs.fiche_utilisateur, filtres, cible_id)
    if fiche is None:
        raise HTTPException(status_code=404, detail="Jardinier introuvable")
    return fiche


class SeuilPilotageMiseAJour(BaseModel):
    """[US-316 / CA10] Ce que la vue « Seuils » peut changer : activation, valeur, comparaison, fenêtre, gravité."""
    actif: Optional[bool] = None
    valeur: Optional[float] = None
    comparaison: Optional[str] = None
    fenetre_jours: Optional[int] = None
    gravite: Optional[str] = None


@app.get("/admin/pilotage/seuils")
def admin_pilotage_seuils(
    etats: bool = Query(default=True, description="false : ne mesure pas chaque seuil (lecture légère)"),
    _admin: User = Depends(require_admin_user),
):
    """[US-316 / CA10, US-317 / CA7] Les seuils (valeur, activation, état courant, alerte ouverte), les
    alertes ouvertes, les 50 dernières alertes, les canaux joignables et les interrupteurs de
    configuration. Aucun contenu de jardinier."""
    db = SessionLocal()
    try:
        return svc_pilotage_seuils.vue_seuils(db, avec_etats=etats)
    finally:
        db.close()


@app.patch("/admin/pilotage/seuils/{seuil_id}")
def admin_pilotage_modifier_seuil(
    seuil_id: int,
    corps: SeuilPilotageMiseAJour,
    _admin: User = Depends(require_admin_user),
):
    """[US-316 / CA10] Active ou désactive un seuil, change sa valeur (qui le valide), sa comparaison, sa fenêtre ou sa gravité."""
    db = SessionLocal()
    try:
        try:
            seuil = svc_pilotage_seuils.modifier_seuil(
                db, seuil_id, actif=corps.actif, valeur=corps.valeur, comparaison=corps.comparaison,
                fenetre_jours=corps.fenetre_jours, gravite=corps.gravite,
            )
        except svc_pilotage_seuils.SeuilInvalideError as e:
            raise HTTPException(status_code=422, detail=str(e))
        if seuil is None:
            raise HTTPException(status_code=404, detail="Seuil introuvable")
        return seuil
    finally:
        db.close()


@app.get("/stats")
def stats(
    date_ref: date = Query(default=None),
    potager_id: int = Query(default=None),
    ctx: TenantContext = Depends(get_current_user_ctx)
):
    """[US-002/CA4] Statistiques JSON avec stock agronomique différencié.
    [US-030] date_ref optionnel (YYYY-MM-DD) : reconstitue l'état à une date passée.
    [US-083 / CA7] potager_id optionnel : consulte un potager archivé (non-actif)."""
    db = SessionLocal()
    try:
        use_ctx = ctx_pour_potager_consulte(db, ctx, potager_id)

        result = svc_stats.calculer_stats(db, use_ctx, date_ref)
        date_ref_effective = result.date_ref_effective
        total = result.total_evenements
        stocks = result.stocks
        godets = result.godets
        traitements = result.traitements
        cultures_avec_godet = result.cultures_avec_godet

        # [US-026 / semis pleine terre] Semis directement associés à une parcelle
        semis_data = result.semis
        cultures_semis_pt = {c.lower() for c, s in semis_data.items() if s.get("parcelles_pleine_terre")}
        semis_pleine_terre = [
            {
                "culture":    c,
                "total_seme": int(s["total_seme"]),
                "unite":      s["unite"],
                "type_organe": s["type_organe"],
                "parcelles":  s["parcelles_pleine_terre"],
            }
            for c, s in semis_data.items()
            if s.get("parcelles_pleine_terre")
        ]

        # [US-039 / CA2, CA6] Indicateur d'observations agrégées par culture (Stocks)
        obs_index = build_observations_index(db)

        stock_enrichi = _stock_mod.format_stock_stats_json(stocks)
        for entry in stock_enrichi:
            nom = (entry.get("culture") or "").lower()
            if nom in cultures_avec_godet:
                entry["origine"] = "pépinière"
            elif nom in cultures_semis_pt:
                entry["origine"] = "semis_pleine_terre"
            else:
                entry["origine"] = "pied_acheté"
            nb_obs = len(obs_index["stocks"].get(nom, []))
            entry["has_observations"] = nb_obs > 0
            entry["nb_observations"]  = nb_obs

        return {
            "date_ref_effective" : date_ref_effective.isoformat(),
            "total_evenements"   : total,
            "stock_par_culture"  : stock_enrichi,
            "godets"             : [
                {
                    "culture":           v["culture"],
                    "variete":           v["variete"],
                    "nb_plants_godets":  v["nb_plants_godets"],
                    "nb_graines_semees": v["nb_graines_semees"],
                    "nb_vendus":         v.get("nb_vendus", 0),
                    "nb_pertes_godet":   v.get("nb_pertes_godet", 0),
                    "stock_residuel_godet": v["stock_residuel_godet"],
                    "taux_reussite":     v["taux_reussite"],
                }
                for v in godets.values()
            ],
            "semis_pleine_terre" : semis_pleine_terre,
            # [US-069 / CA6] Trois totaux par culture et par saison — pépinière,
            # pleine terre, sans contexte. Clé ajoutée : aucune clé existante ne change.
            "semis_par_contexte" : [
                t.en_dict()
                for t in svc_contexte_semis.semis_par_contexte(db, use_ctx.potager_id, date_ref=date_ref_effective)
            ],
            "traitements"        : [{"produit": t or "?", "nb_applications": n} for t, n in traitements],
        }
    finally:
        db.close()


@app.get("/stats/varietes")
def get_stats_varietes(
    date_ref: date = Query(default=None),
    potager_id: int = Query(default=None),
    ctx: TenantContext = Depends(get_current_user_ctx),
):
    """[US-072] Détail par variété, toutes cultures et tous états confondus (potager /
    semis / pépinière), avec leurs parcelles d'origine réelles — alimente l'écran Stocks
    transverse (US-073). Nouvelle agrégation en lecture seule : ne modifie ni /stats ni
    /godets (CA8), aucune migration BDD (CA9).
    [US-030] date_ref optionnel (YYYY-MM-DD) : reconstitue l'état à une date passée.
    [US-083 / CA7] potager_id optionnel : consulte un potager archivé (non-actif)."""
    today = date.today()
    dr = min(date_ref, today) if date_ref else None
    date_ref_effective = dr or today
    db = SessionLocal()
    try:
        use_ctx = ctx_pour_potager_consulte(db, ctx, potager_id)
        varietes = svc_stock.calcul_stock_varietes(db, use_ctx, date_ref=dr)
        # [US-073 CA15] Observations agrégées par culture, même index que /stats —
        # pas de granularité variété côté observations (US-039), le badge remonte
        # donc sur chaque ligne d'une même culture.
        obs_index = build_observations_index(db)
        # [US-067 / CA5, CA6] Famille botanique par culture, relue à chaque appel
        # (pas de copie mémorisée) — None si non renseignée, l'écran Stocks
        # applique son propre repli "Autres" (CA3), comme avant cette US.
        familles = svc_familles.familles_par_culture(db, use_ctx)
        for entry in varietes:
            nom = (entry.get("culture") or "").lower()
            nb_obs = len(obs_index["stocks"].get(nom, []))
            entry["has_observations"] = nb_obs > 0
            entry["nb_observations"]  = nb_obs
            entry["famille"] = familles.get(normaliser_culture(entry.get("culture") or ""), None)
        return {
            "varietes":           varietes,
            "total":              len(varietes),
            "date_ref_effective": date_ref_effective.isoformat(),
        }
    finally:
        db.close()


@app.get("/stats/rendement")
def get_rendement(
    annee: int = Query(default=None),
    date_ref: date = Query(default=None),
    potager_id: int = Query(default=None),
    ctx: TenantContext = Depends(get_current_user_ctx),
):
    """[US_Stats_rendement_timeline] Timeline mensuelle des récoltes par culture.
    [US-030] date_ref optionnel (YYYY-MM-DD) : plafonne la borne haute à cette date.
    [US-083 / CA7] potager_id optionnel : consulte un potager archivé (non-actif)."""
    from utils.stock import calcul_rendement_mensuel
    today = date.today()
    annee_eff = annee or today.year
    dr = min(date_ref, today) if date_ref else None
    db = SessionLocal()
    try:
        use_ctx = ctx_pour_potager_consulte(db, ctx, potager_id)
        data = calcul_rendement_mensuel(db, annee_eff, dr, potager_id=use_ctx.potager_id)
        return {"annee": annee_eff, **data}
    finally:
        db.close()


@app.get("/stats/activite")
def get_activite(
    annee: int = Query(default=None),
    date_ref: date = Query(default=None),
    potager_id: int = Query(default=None),
    ctx: TenantContext = Depends(get_current_user_ctx),
):
    """[US_Stats_activite_potager] Heatmap d'activité quotidienne (nb événements/jour).
    [US-030] date_ref optionnel (YYYY-MM-DD) : plafonne la borne haute à cette date.
    [US-083 / CA7] potager_id optionnel : consulte un potager archivé (non-actif)."""
    from utils.stock import calcul_activite_quotidienne
    today = date.today()
    annee_eff = annee or today.year
    dr = min(date_ref, today) if date_ref else None
    db = SessionLocal()
    try:
        use_ctx = ctx_pour_potager_consulte(db, ctx, potager_id)
        jours = calcul_activite_quotidienne(db, annee_eff, dr, potager_id=use_ctx.potager_id)
        return {
            "annee":         annee_eff,
            "jours":         jours,
            "total_actions": sum(jours.values()),
            "jours_actifs":  len(jours),
        }
    finally:
        db.close()


class ReportEtapeRequest(BaseModel):
    """[US-320 / E7] « Pas encore » : la série (son geste d'origine) et l'étape à taire."""
    serie_id: int
    etape: str


@app.post("/plan/etapes/pas-encore")
def post_etape_pas_encore(req: ReportEtapeRequest, ctx: TenantContext = Depends(get_current_user_ctx)):
    """
    [US-320 / E7, CA9] « Pas encore » sur une étape à confirmer : aucune étape n'est
    écrite, le rappel est repoussé de trois jours (un rappel US-266 sur l'étape).
    """
    db = SessionLocal()
    try:
        try:
            rappel = svc_etapes.reporter_etape(db, ctx, req.serie_id, req.etape)
        except PermissionInsuffisanteError as e:
            raise HTTPException(status_code=403, detail=str(e))
        except svc_etapes.EtapeError as e:
            raise HTTPException(status_code=404, detail=str(e))
        except ValueError as e:   # RappelError (trop de rappels en attente)
            raise HTTPException(status_code=409, detail=str(e))
        return {
            "serie_id": req.serie_id, "etape": req.etape,
            "rappel_le": rappel.echeance_le.date().isoformat(),
        }
    finally:
        db.close()


@app.get("/plan")
def get_plan(
    date_ref: date = Query(default=None),
    potager_id: int = Query(default=None),
    ctx: TenantContext = Depends(get_current_user_ctx)
):
    """
    [US-024] Plan d'occupation des parcelles pour le dashboard frontend.
    [US-030] date_ref optionnel (YYYY-MM-DD) : reconstitue l'état à une date passée.
    [US-083 / CA7] potager_id optionnel : consulte un potager archivé (non-actif).

    Retourne la liste des parcelles actives avec leurs cultures en cours.
    Les parcelles sans culture sont incluses avec cultures=[].
    """
    today = date.today()
    dr = min(date_ref, today) if date_ref else None
    date_ref_effective = dr or today
    db = SessionLocal()
    try:
        use_ctx = ctx_pour_potager_consulte(db, ctx, potager_id)

        parcelles     = svc_plan.get_parcelles(db, use_ctx)
        occupation    = svc_plan.get_occupation(db, use_ctx, dr)

        # Index des attributs de fiche culture par nom (insensible à la casse) —
        # surface au sol et, [US-226 / CA4, CA5], espacement SUR LE RANG dérivé
        # de la chaîne du référentiel. Une seule lecture de `culture_config`
        # pour les deux : la dérivation ne coûte aucune requête de plus.
        attributs_culture = svc_plan.attributs_par_culture(db, use_ctx)

        # [US-067 / CA5, CA6, CA8] Famille botanique par culture — remplace la
        # table figée frontend/src/lib/familles.js (supprimée), relue à chaque
        # appel. None si non renseignée : Plan.jsx affiche "—", pas "Autres"
        # (une tuile de culture seule n'a pas besoin d'un groupe fourre-tout).
        familles_par_culture = svc_familles.familles_par_culture(db, use_ctx)

        # [US-039 / CA1, CA5] Indicateur d'observations par parcelle / ligne de culture
        obs_index = build_observations_index(db)

        # [US-232 / CA1, CA3] Le journal du SOL de chaque parcelle — paillage,
        # amendement, désherbage, binage — en UNE lecture pour tout le plan :
        # changer de parcelle dans l'onglet Parcelles ne déclenche aucune
        # requête de plus. Le service filtre et regroupe des événements qui
        # existent déjà ; il n'en crée aucun type nouveau.
        sol_index = svc_evenements.interventions_sol(db, use_ctx, jusqua=dr.isoformat() if dr else None)

        # [US-194 / CA1, CA6] Phase du moment de chaque ligne en place — semée,
        # en place, en récolte. Calculée par le service de recalage, jamais ici :
        # l'API ne fait que rapprocher la clé (parcelle, culture, variété).
        cultures_du_plan = {
            c.get("culture") for lignes in occupation.values() for c in lignes if c.get("culture")
        }
        phases = svc_recalage.phases_du_plan(
            db, cultures_du_plan, use_ctx.potager_id, date_ref_effective
        )

        # [US-320 / CA1, E9] Étapes de chaque ligne en place (prévues, validées, à
        # confirmer) et cultures « à libérer », calculées par `etapes_culture` : ni
        # l'API ni l'écran ne déduisent une étape.
        en_place = {
            svc_etapes.cle_ligne(p.id, c.get("culture"), c.get("variete"))
            for p in parcelles for c in occupation.get(p.nom, []) if c.get("culture")
        }
        etapes_lignes, a_liberer = svc_etapes.etapes_du_plan(
            db, use_ctx.potager_id, date_ref_effective, en_place,
        )

        # [US-198 / CA1, CA2, CA3] Répartition en rangs — calculée à un seul
        # endroit, en lecture seule, pour que le Plan et la Pépinière ne comptent
        # jamais différemment la place qui reste. L'API ne fait que recopier.
        # [US-227 / CA1, CA6] L'index de fiches culture déjà lu plus haut lui est
        # passé tel quel : les places d'un rang se calculent dans la même lecture,
        # sans dupliquer la dérivation d'espacement d'US-226.
        repartition = svc_rangs.repartition_du_plan(
            db, parcelles, occupation, use_ctx.potager_id, dr,
            attributs_culture=attributs_culture,
        )

        # [US-231 / CA1, CA3] La carte « Rotation » de chaque parcelle — trois
        # campagnes passées et le conseil de la campagne à venir. Calculée par
        # `app/services/rotation.py`, le MÊME service que l'avertissement de
        # plantation (US-163) : la fiche et le geste ne peuvent pas se
        # contredire. Une seule lecture pour tout l'onglet : changer de parcelle
        # ne déclenche aucune requête de plus (RT6). [R8] Les pépinières n'y
        # figurent pas — une rotation n'a pas de sens sur des godets.
        rotations = svc_rotation.historique_du_plan(db, use_ctx, parcelles)

        result = []
        for p in parcelles:
            cultures_raw = occupation.get(p.nom, [])
            cultures = [
                {
                    "culture":    c.get("culture", ""),
                    "variete":    c.get("variete"),
                    # [US-037 / CA10] Une surface m² est fractionnable (ex: 1.5 m²) —
                    # ne jamais tronquer en int comme pour un nombre de plants/graines.
                    # [US-402] None quand la quantité ne se dit pas (`etat_reste`) : `libelle_quantite`
                    # porte alors la phrase, `emprise` ce qui a été installé, pour la place.
                    "nb_plants":  None if c.get("etat_reste") else (c.get("nb_plants") or 0) if c.get("unite") in ("m²", "ml") else int(c.get("nb_plants") or 0),
                    "emprise":    c.get("emprise", c.get("nb_plants")) or 0,
                    "etat_reste": c.get("etat_reste"),
                    "libelle_quantite": libelle_sans_nombre(c),
                    "recolte_texte": c.get("recolte_texte"),
                    "recolte_cumul": c.get("recolte_cumul") or [],
                    "unite":      c.get("unite") or "plants",
                    "type_organe": c.get("type_organe") or "végétatif",
                    "surface_m2_par_plant": (
                        attributs_culture.get((c.get("culture") or "").lower()) or {}
                    ).get("surface_m2"),
                    # [US-226 / CA4] L'espacement sur le rang, en cm entiers ou
                    # None (« non renseigné »). La chaîne d'origine reste exposée
                    # telle quelle partout où elle l'était déjà : aucun affichage
                    # existant ne change.
                    "espacement_rang_cm": (
                        attributs_culture.get((c.get("culture") or "").lower()) or {}
                    ).get("espacement_rang_cm"),
                    "famille": familles_par_culture.get(
                        normaliser_culture(c.get("culture") or ""), None
                    ),
                    "nb_observations": (
                        len(obs_index["culture_row"].get((p.id, c["culture"].lower(), c["variete"]), []))
                        if c.get("variete") and c.get("culture") else 0
                    ),
                }
                for c in cultures_raw
            ]
            for c, brut in zip(cultures, cultures_raw):
                c["has_observations"] = c["nb_observations"] > 0
                # [US-198 / CA2] La ligne telle que la Vue plan la dessinera :
                # son mode d'implantation, ses rangs et ce que chacun porte.
                # Champs toujours présents ; `rangs` à None pour une culture non
                # localisée, qui n'occupe aucun rang (R9).
                rang = repartition["lignes"].get(svc_rangs.cle_ligne(p.nom, brut), {})
                c["mode_implantation"] = rang.get("mode_implantation")
                c["rangs"] = rang.get("rangs")
                c["quantite_par_rang"] = rang.get("quantite_par_rang")
                c["date_installation"] = (
                    rang["date_installation"].isoformat()
                    if rang.get("date_installation") else None
                )
                c["numeros_rangs"] = rang.get("numeros_rangs", [])
                # [US-194 / CA2, CA6] Toujours les trois champs, même sans
                # référentiel ; None seulement quand la ligne n'a aucune série
                # en place (semis de pépinière exclu par CA4).
                phase = phases.get((
                    p.id,
                    normaliser_culture(c["culture"] or ""),
                    (c["variete"] or "").strip().lower(),
                )) or {}
                c["phase"] = phase.get("phase")
                c["phase_depuis"] = phase.get("phase_depuis")
                c["phase_depuis_nature"] = phase.get("phase_depuis_nature")
                c["nb_series"] = phase.get("nb_series")
                # [US-320 / CA1] Étape courante, statut, date, à confirmer, et la
                # séquence complète. None : ligne sans série en place (pépinière).
                c["etapes"] = etapes_lignes.get(
                    svc_etapes.cle_ligne(p.id, c["culture"], c["variete"])
                )

            # [US-037 / CA10] Calcul occupation réel : une culture semée en m² occupe
            # directement cette surface (aucune conversion via une empreinte au pied) ;
            # les autres unités (graines, pieds, plants) restent multipliées par
            # surface_m2_par_plant comme avant.
            occupation_pct = None
            if p.superficie_m2:
                surface_utilisee = sum(
                    c["emprise"] if c["unite"] == "m²"
                    else c["emprise"] * c["surface_m2_par_plant"]
                    for c in cultures
                    if c["unite"] == "m²" or c["surface_m2_par_plant"]
                )
                if surface_utilisee > 0:
                    occupation_pct = min(100, round(surface_utilisee / p.superficie_m2 * 100))

            # [US-225 / CA6, CA7] La largeur ne se déclare pas : elle se déduit
            # ici, à la lecture, et n'est jamais réinjectée dans un calcul.
            largeur_m, largeur_incoherente = largeur_deduite(
                p.superficie_m2, p.longueur_m
            )
            # [US-326 / G1] Une largeur POSÉE sur le plan l'emporte sur la déduction.
            largeur_posee = svc_geometrie.largeur_posee(p) is not None
            if largeur_posee:
                largeur_m, largeur_incoherente = svc_geometrie.largeur_posee(p), False

            nb_obs_parcelle = len(obs_index["parcelle"].get(p.id, []))
            result.append({
                "id":            p.id,
                "nom":           p.nom,
                "exposition":    p.exposition,
                # [US-239 / CA6] L'ensoleillement voyage à côté de l'orientation.
                "ensoleillement": p.ensoleillement,
                "superficie_m2": p.superficie_m2,
                # [US-229 / CA1] Le type de sol (US-058) et le statut actif
                # (US-009) rejoignent la réponse : la carte « Caractéristiques »
                # de la fiche parcelle les nomme, et changer de parcelle ne doit
                # déclencher aucune lecture de plus. `actif` est toujours vrai
                # ici — `get_all_parcelles` ne sert que les parcelles actives —
                # mais le champ fait partie du contrat, et c'est lui qui dit
                # « Active » plutôt qu'une valeur supposée par l'écran.
                "type_sol":      p.type_sol,
                "actif":         bool(p.actif),
                "abri":          p.abri,        # [US-181] None = non renseigné ≠ "aucun"
                "paillage":      p.paillage,
                # [US-197 / CA6] Le dénominateur en RANGS de la Vue plan (US-200),
                # avec l'ordre d'affichage et la nature pépinière qu'elle lit
                # déjà en base mais que cet endpoint ne servait pas encore.
                # None = non renseigné, jamais 0 : c'est la Vue plan qui dira
                # quelle commande prononcer pour le déclarer.
                "nb_rangs":      p.nb_rangs,
                # [US-225 / CA6, CA7] La longueur de la planche — base de calcul
                # des places de TOUS ses rangs (US-227) — et la largeur qui s'en
                # DÉDUIT. `largeur_deduite` à True dit qu'aucun jardinier n'a
                # saisi cette largeur : elle n'existe pas en base et ne rentre
                # dans aucun calcul. `largeur_incoherente` signale une planche
                # trop étroite pour être vraie, sans jamais corriger la valeur.
                "longueur_m":    p.longueur_m,
                "largeur_m":     largeur_m,
                "largeur_deduite": largeur_m is not None and not largeur_posee,
                "largeur_incoherente": largeur_incoherente,
                "ordre":         p.ordre,
                "est_pepiniere": bool(p.est_pepiniere),
                # [US-208 / CA5] « chaude », « froide », ou None = type non
                # renseigné (toujours None hors pépinière).
                "type_pepiniere": p.type_pepiniere,
                "cultures":      cultures,
                "occupation_pct": occupation_pct,
                "has_observations": nb_obs_parcelle > 0,
                "nb_observations":  nb_obs_parcelle,
                # [US-198 / CA2] Occupation de la parcelle EN RANGS — rangs
                # déclarés, occupés, libres (ou inconnus), dépassement assumé,
                # liste ordonnée des rangs et mode de numérotation.
                "disposition": repartition["dispositions"].get(p.nom),
                # [US-232 / S2, S5] Les huit dernières interventions de sol, du
                # plus récent au plus ancien, et le total réel — c'est lui qui
                # dit s'il faut proposer « Tout voir ».
                "sol": sol_index.get(p.id, {"interventions": [], "total": 0}),
                # [US-231 / R8] None pour une pépinière : l'absence de rotation
                # est une absence de SENS, pas une donnée manquante.
                "rotation": rotations.get(p.id),
                # [US-320 / E8] Cultures terminées dont le rang n'est pas libéré :
                # elles ne sont plus dans `cultures`, une fin de culture les libère.
                "a_liberer": [l for l in a_liberer if l["parcelle_id"] == p.id],
                # [US-326 / G6, CA3] Forme, position, dimensions, rotation, sens des
                # rangs ; « à placer » sans coordonnées si la parcelle n'est pas posée.
                "geometrie": svc_geometrie.geometrie_parcelle(p),
            })

        # [US-200 / V17, CA1] Les cultures dont la parcelle n'a jamais été dite.
        # Elles n'occupent aucun rang (R9) mais la Vue plan leur consacre une
        # dernière carte : servies ici pour qu'elle n'ait pas de seconde requête
        # à faire. Le bloc est toujours présent, vide le plus souvent.
        non_localisees = []
        for brut in occupation.get(None, []) or []:
            rang = repartition["lignes"].get(svc_rangs.cle_ligne(None, brut), {})
            unite = brut.get("unite") or "plants"
            non_localisees.append({
                "culture": brut.get("culture", ""),
                "variete": brut.get("variete"),
                "nb_plants": (
                    None if brut.get("etat_reste")
                    else (brut.get("nb_plants") or 0) if unite in ("m²", "ml")
                    else int(brut.get("nb_plants") or 0)
                ),
                "etat_reste": brut.get("etat_reste"),
                "libelle_quantite": libelle_sans_nombre(brut),
                "recolte_texte": brut.get("recolte_texte"),
                "unite": unite,
                "mode_implantation": rang.get("mode_implantation"),
            })

        return {
            "parcelles": result,
            "total": len(result),
            "date_ref_effective": date_ref_effective.isoformat(),
            "non_localisees": non_localisees,
            # [US-326] Emprise, angle et nord du potager, et vocabulaires du plan.
            "potager_geometrie": svc_geometrie.geometrie_du_potager(db, use_ctx.potager_id),
            # [US-327 / P7] Les parcelles inactives restent sur le plan, grisées :
            # servies à part pour que `parcelles` garde son contrat (actives seules).
            "parcelles_inactives": svc_plan.parcelles_inactives(db, use_ctx),
            # [US-327 / CA4] Les compteurs des filtres du plan, calculés par le
            # service : l'écran n'en recompte aucun.
            "filtres_plan": svc_plan.compteurs_filtres(result),
            # [US-328 / CA1-CA3] « Aujourd'hui au potager » : à confirmer, à libérer, à placer,
            # à la date de référence. Les lots prêts suivent la règle de la Pépinière (US-217).
            "taches_du_jour": svc_taches_plan.taches_du_jour(
                result, non_localisees,
                svc_echeances.lots_prets_pour_le_plan(db, use_ctx, dr),
            ),
            # [US-198 / CA3] Totaux du plan en rangs — le pourcentage ne mêle
            # jamais une parcelle sans dénominateur.
            "totaux": repartition["totaux"],
            # [US-230 / CA3] Les listes fermées de la fiche viennent du DOMAINE,
            # jamais du frontend : un vocabulaire recopié dans l'écran serait un
            # second endroit où la règle vivrait, et il dériverait. Servies ici
            # plutôt que par un appel dédié — US-229 / CA1 interdit d'ajouter
            # une lecture à l'onglet Parcelles.
            "vocabulaires": svc_parcelles.vocabulaires_fiche(),
            # [US-232 / CA2] La liste des gestes tenus pour « sol et entretien »
            # est définie dans le DOMAINE, à un seul endroit. La carte de la
            # fiche parcelle et le filtre du Journal la reçoivent tous les deux
            # d'ici : les deux ne peuvent pas diverger.
            "gestes_sol": list(svc_evenements.GESTES_SOL),
        }
    finally:
        db.close()


@app.get("/observations")
def get_observations(
    parcelle_id: int = Query(default=None),
    culture: str = Query(default=None),
    variete: str = Query(default=None),
    ctx: TenantContext = Depends(get_current_user_ctx),
):
    """
    [US-039 / CA3] Détail des observations pour un point d'accès du dashboard :
      - parcelle_id + culture + variete → ligne de culture précise (Plan)
      - parcelle_id seul                → carte parcelle (Plan)
      - culture seule                   → agrégat culture (Stocks)
    """
    db = SessionLocal()
    try:
        index = build_observations_index(db)
        if parcelle_id is not None and culture and variete:
            items = index["culture_row"].get((parcelle_id, culture.lower(), variete), [])
        elif parcelle_id is not None:
            items = index["parcelle"].get(parcelle_id, [])
        elif culture:
            items = index["stocks"].get(culture.lower(), [])
        else:
            items = []
        return {"items": items}
    finally:
        db.close()


@app.get("/godets")
def get_godets(
    date_ref: date = Query(default=None),
    potager_id: int = Query(default=None),
    ctx: TenantContext = Depends(get_current_user_ctx),
):
    """
    [US-026] État de la pépinière : godets en attente de plantation + cultures tout plantées.
    [US-030] date_ref optionnel (YYYY-MM-DD) : reconstitue l'état à une date passée.
    [US-083 / CA7] potager_id optionnel : consulte un potager archivé (non-actif).

    Utilise calcul_godets() pour un stock agrégé par (culture, variété) avec déduction
    des plantations. Retourne deux listes :
    - en_attente  : cultures avec stock_residuel_godet > 0
    - tout_plante : cultures entièrement plantées (stock = 0), listées dans l'encart "Tout planté"
    """
    from utils.stock import calcul_godets
    today = date.today()
    dr = min(date_ref, today) if date_ref else None
    date_ref_effective = dr or today
    db = SessionLocal()
    try:
        use_ctx = ctx_pour_potager_consulte(db, ctx, potager_id)
        tous = calcul_godets(db, include_epuises=True, date_ref=dr, potager_id=use_ctx.potager_id)
        en_attente  = [v for v in tous.values() if v["stock_residuel_godet"] > 0 or v.get("graines_en_germination", 0) > 0]
        tout_plante = [v for v in tous.values() if v["stock_residuel_godet"] == 0 and not v.get("graines_en_germination")]
        return {
            "en_attente": en_attente,
            "tout_plante": tout_plante,
            "total": len(en_attente),
            "date_ref_effective": date_ref_effective.isoformat(),
        }
    finally:
        db.close()



def _lot_pepiniere_json(lot: dict, familles: dict) -> dict:
    """[US-065, US-209] Un lot de pépinière tel que l'API le rend (dates en ISO court, famille)."""
    return {
        **lot,
        "date_semis": str(lot["date_semis"])[:10] if lot["date_semis"] else None,
        "date_derniere_mise_en_godet": (
            str(lot["date_derniere_mise_en_godet"])[:10]
            if lot["date_derniere_mise_en_godet"] else None
        ),
        # [US-214] Les deux dates dont le calcul des échéances a besoin, en ISO court.
        "date_dernier_geste": str(lot["date_dernier_geste"])[:10] if lot.get("date_dernier_geste") else None,
        "date_deplacement": str(lot["date_deplacement"])[:10] if lot.get("date_deplacement") else None,
        # [US-216] Le jour où le lot a été clôturé (None s'il ne l'est pas).
        "date_cloture": str(lot["date_cloture"])[:10] if lot.get("date_cloture") else None,
        # [US-212 / CA6] Le jour du dernier comptage de levée (None si aucune levée notée).
        "date_derniere_levee": str(lot["date_derniere_levee"])[:10] if lot.get("date_derniere_levee") else None,
        # [US-241 / CA7] Godets par pépinière, dates d'arrivée en ISO court.
        "repartition_godets": [
            {**r, "depuis": str(r["depuis"])[:10] if r.get("depuis") else None}
            for r in lot.get("repartition_godets") or []
        ],
        # [US-242] Mises en terre (avec parcelle), ventes et pertes du lot, à leur date :
        # le journal du lot les place sur sa frise. Champ AJOUTÉ.
        "sorties_datees": [
            {**x, "date": str(x["date"])[:10] if x.get("date") else None}
            for x in lot.get("sorties_datees") or []
        ],
        "famille": familles.get(normaliser_culture(lot.get("culture") or ""), None),
    }


@app.get("/pepiniere/lots/{numero}")
def get_pepiniere_lot_par_numero(
    numero: int,
    date_ref: date = Query(default=None),
    potager_id: int = Query(default=None),
    ctx: TenantContext = Depends(get_current_user_ctx),
):
    """
    [US-209 / CA9] Un lot de pépinière désigné par son numéro court, dans le potager
    consulté. Un numéro inconnu — ou celui d'un autre potager — répond 404
    « Aucun lot n° N dans ce potager ».
    """
    db = SessionLocal()
    try:
        use_ctx = ctx_pour_potager_consulte(db, ctx, potager_id)
        # [US-362] Lu à la même date que la liste, sinon la fiche et le Parcours se contredisent.
        dr = min(date_ref, date.today()) if date_ref else None
        lot = svc_stock.lot_pepiniere_par_numero(db, use_ctx, numero, dr)
        if lot is None:
            raise HTTPException(status_code=404, detail=f"Aucun lot n° {numero} dans ce potager")
        familles = svc_familles.familles_par_culture(db, use_ctx)
        # [US-216 / CA2] La fiche du lot s'ouvre sur CE seul appel : échéances et
        # action suggérée (US-214) y sont jointes, comme dans la liste.
        suite = svc_echeances.echeances_d_un_lot(db, use_ctx, lot, dr or date.today())
        return {**_lot_pepiniere_json(lot, familles), **suite}
    finally:
        db.close()


@app.post("/pepiniere/lots/{numero}/cloture", status_code=201)
def cloturer_pepiniere_lot(
    numero: int,
    date_geste: date = Query(default=None),
    potager_id: int = Query(default=None),
    ctx: TenantContext = Depends(get_current_user_ctx),
):
    """[US-362] Clôture un lot, confirmée sur sa carte du Parcours : 404 lot inconnu, 409 clôture impossible."""
    db = SessionLocal()
    try:
        use_ctx = ctx_pour_potager_consulte(db, ctx, potager_id)
        try:
            return svc_gestes_lot_ecran.cloturer_lot(db, use_ctx, numero, date_geste)
        except svc_gestes_lot_ecran.LotIntrouvableError as e:
            raise HTTPException(status_code=404, detail=str(e))
        except svc_gestes_lot_ecran.ClotureImpossibleError as e:
            raise HTTPException(status_code=409, detail=str(e))
        except (PermissionInsuffisanteError, PotagerArchiveError) as e:
            raise HTTPException(status_code=403, detail=str(e))
    finally:
        db.close()


@app.delete("/pepiniere/lots/{numero}/gestes/{evenement_id}", status_code=204)
def annuler_geste_pepiniere_lot(
    numero: int,
    evenement_id: int,
    potager_id: int = Query(default=None),
    ctx: TenantContext = Depends(get_current_user_ctx),
):
    """[US-362] « Annuler » après une clôture ou une mise en terre : seul un geste de ce lot part."""
    db = SessionLocal()
    try:
        use_ctx = ctx_pour_potager_consulte(db, ctx, potager_id)
        try:
            svc_gestes_lot_ecran.annuler_geste_du_lot(db, use_ctx, numero, evenement_id)
        except (svc_gestes_lot_ecran.LotIntrouvableError, svc_gestes_lot_ecran.GesteDuLotIntrouvableError) as e:
            raise HTTPException(status_code=404, detail=str(e))
        except (PermissionInsuffisanteError, PotagerArchiveError) as e:
            raise HTTPException(status_code=403, detail=str(e))
    finally:
        db.close()


@app.get("/pepiniere/lots")
def get_pepiniere_lots(
    date_ref: date = Query(default=None),
    potager_id: int = Query(default=None),
    ctx: TenantContext = Depends(get_current_user_ctx),
):
    """
    [US-065 / CA1, CA7] État de la pépinière LOT DE SEMIS PAR LOT DE SEMIS.

    Un lot = un événement de semis en pépinière, identifié par sa date ; les mises
    en godet sans semis rattaché forment un lot distinct (`sans_semis_rattache`).
    Chaque lot porte son propre avancement (`taux_germination`), son état de
    germination à trois valeurs (`etat_germination` : en_cours / close /
    indeterminee) et le signalement d'une éventuelle incohérence de saisie
    (`incoherence_saisie`).

    Cette lecture **s'ajoute** à `GET /godets` (agrégée par culture + variété), qui
    conserve exactement son contrat actuel — écrans Stocks, Statistiques et bot
    inchangés (CA5).

    [US-030] date_ref optionnel (YYYY-MM-DD) : reconstitue l'état à une date passée.
    [US-083 / CA7] potager_id optionnel : consulte un potager archivé (non-actif).

    [US-214 / CA7, CA8] Chaque lot gagne `echeances`, `action_suggeree` et
    `rang_urgence` ; la réponse gagne `resume` (à repiquer, à endurcir, prêts pour
    le plan, à semer). Champs AJOUTÉS : aucun n'est retiré ni renommé. Le calcul
    vit dans `app/services/echeances_lots.py` ; l'API recopie.

    [US-240 / CA1] La réponse gagne `parcours` (onglet Parcours, US-218).
    """
    today = date.today()
    dr = min(date_ref, today) if date_ref else None
    date_ref_effective = dr or today
    db = SessionLocal()
    try:
        use_ctx = ctx_pour_potager_consulte(db, ctx, potager_id)
        lots = svc_stock.calcul_lots_pepiniere(db, use_ctx, date_ref=dr)
        pepinieres = svc_lots_pepiniere.pepinieres_du_potager(db, use_ctx)
        echeances = svc_echeances.lire_echeances(
            db, use_ctx, lots, date_ref_effective, pepinieres=pepinieres,
        )
        # [US-067 / CA5, CA6, CA8] Famille botanique par culture — remplace la
        # table figée frontend/src/lib/familles.js (supprimée) qui alimentait le
        # regroupement de cet écran (US-061). Relue à chaque appel : une
        # correction de famille depuis le bot (CA4) se reflète au rechargement
        # suivant, sans copie mémorisée nulle part.
        familles = svc_familles.familles_par_culture(db, use_ctx)
        return {
            "lots": [
                {**_lot_pepiniere_json(lot, familles), **echeances["par_lot"][lot["lot_id"]]}
                for lot in lots
            ],
            "total": len(lots),
            "date_ref_effective": date_ref_effective.isoformat(),
            "resume": echeances["resume"],
            # [US-216 / CA8] Les pépinières du potager : la fiche d'un lot ne propose
            # « Déplacer » qu'à partir de deux. Champ AJOUTÉ, aucun n'est retiré.
            "pepinieres": pepinieres,
            # [US-240 / CA1] Le parcours du plant : étiquettes par (lot, stade,
            # emplacement), compteurs, dormants, à semer. Bloc AJOUTÉ.
            "parcours": echeances["parcours"],
        }
    finally:
        db.close()


@app.get("/godets/detail")
def get_godet_detail(
    culture: str = Query(...),
    variete: str = Query(default=None),
    semis_id: int = Query(default=None, description="[US-065 CA6] Cible le lot issu de ce semis"),
    sans_semis_rattache: bool = Query(default=False, description="[US-065 CA6] Cible le lot des godets sans semis parent"),
    ctx: TenantContext = Depends(get_current_user_ctx),
):
    """
    [US-029] Cycle de vie complet semis → godets → plantations pour une (culture, variété).
    Utilisé par le panneau de détail de la pépinière frontend.

    [US-065 / CA6] `semis_id` (ou `sans_semis_rattache`) restreint le détail à un lot
    précis. Sans ces paramètres, le comportement historique agrégé est conservé.
    """
    db = SessionLocal()
    try:
        cycle = svc_evenements.cycle_vie_culture(
            db, ctx, culture, variete,
            semis_id=semis_id, sans_semis_rattache=sans_semis_rattache,
        )
        semis_events        = cycle["semis"]
        godet_events        = cycle["godets"]
        linked_plantations  = cycle["plantations"]
        vendu_events        = cycle["ventes"]
        perte_events        = cycle["pertes_godet"]
        taux                = cycle["taux_germination"]

        return {
            "culture": culture,
            "variete": variete,
            # [US-065 CA6] Rappel du lot ciblé, pour que le panneau de détail sache
            # ce qu'il affiche (lot précis vs agrégat culture + variété).
            "semis_id": semis_id,
            "sans_semis_rattache": sans_semis_rattache,
            "semis": [
                {
                    "id":        s.id,
                    "date":      str(s.date)[:10],
                    "nb_graines": int(s.quantite or 0),
                    "unite":     s.unite or "graines",
                    "parcelle":  s.parcelle_rel.nom if s.parcelle_rel else None,
                }
                for s in semis_events
            ],
            "godets": [
                {
                    "id":              g.id,
                    "date":            str(g.date)[:10],
                    "nb_plants":       int(g.nb_plants_godets or 0),
                    "nb_graines_lot":  int(g.nb_graines_semees) if g.nb_graines_semees else None,
                    "origine_semis_id": g.origine_graines_id,
                    "parcelle":        g.parcelle_rel.nom if g.parcelle_rel else None,   # [US-211]
                }
                for g in godet_events
            ],
            "plantations": [
                {
                    "id":              p.id,
                    "date":            str(p.date)[:10],
                    "quantite":        int(p.quantite or 0),
                    "parcelle":        p.parcelle_rel.nom if p.parcelle_rel else None,
                    "source_godet_ids": p.source_evenement_ids.split(";") if p.source_evenement_ids else [],
                }
                for p in linked_plantations
            ],
            "ventes": [
                {
                    "id":       v.id,
                    "date":     str(v.date)[:10],
                    "quantite": int(v.quantite or 0),
                }
                for v in vendu_events
            ],
            "dons": [   # [US-394 / CA7]
                {"id": d.id, "date": str(d.date)[:10], "quantite": int(d.quantite or 0)}
                for d in cycle.get("dons", [])
            ],
            "pertes_godet": [
                {
                    "id":       p.id,
                    "date":     str(p.date)[:10],
                    "quantite": int(p.quantite or 0),
                }
                for p in perte_events
            ],
            # [US-216] La clôture du lot et ce qu'elle a soldé, figé à la confirmation.
            "clotures": [
                {
                    "id":              c.id,
                    "date":            str(c.date)[:10],
                    "godets_soldes":   int(c.quantite or 0),
                    "graines_soldees": int(c.nb_graines_semees or 0),
                }
                for c in cycle.get("clotures", [])
            ],
            # [US-212] Les comptages de levée : levés, « sur N » dicté, levée terminée.
            "levees": [
                {
                    "id":       l.id,
                    "date":     str(l.date)[:10],
                    "nb_leves": int(l.quantite or 0),
                    "sur":      int(l.nb_graines_semees) if l.nb_graines_semees else None,
                    "terminee": bool(l.levee_terminee),
                }
                for l in cycle.get("levees", [])
            ],
            # [US-211 / CA8] Déplacements du lot, avec origine et destination ;
            # [US-241 / CA11] et la quantité de godets (None : le lot entier).
            "deplacements": [
                {
                    "id":          d["id"],
                    "date":        str(d["date"])[:10],
                    "origine":     d["origine"],
                    "destination": d["destination"],
                    "quantite":    d.get("quantite"),
                }
                for d in cycle.get("deplacements", [])
            ],
            "taux_germination": taux,
        }
    finally:
        db.close()


@app.get("/meteo")
def meteo_potager(ctx: TenantContext = Depends(get_current_user_ctx)):
    """
    [US-075 / CA3, CA4] Météo du jour + prévision 5 jours, calculées sur la
    localisation réelle du potager actif (`Potager.ville`/`latitude`/`longitude`,
    US-074) — pas les coordonnées globales du bot Telegram.

    Si le potager actif n'a pas encore de localisation renseignée, retourne
    `localisation_manquante: true` plutôt qu'un repli silencieux sur une météo
    qui ne correspondrait à aucun lieu réel du potager (CA4).

    [US-182] Lu via le cache partagé par localisation ; ajoute
    `previsions_etendues` (14 jours), `age_donnees_secondes` et `source_donnees`.
    Open-Meteo indisponible : l'entrée du jour en cache si elle existe, sinon 502.
    """
    db = SessionLocal()
    try:
        potager = db.query(Potager).filter(Potager.id == ctx.potager_id).first()
        lecture = svc_previsions_meteo.lire_prevision_potager(potager)
        if lecture.statut == svc_previsions_meteo.STATUT_LOCALISATION_MANQUANTE:
            return {"localisation_manquante": True}
        if not lecture.disponible:
            raise HTTPException(status_code=502, detail="Impossible de récupérer les données Open-Meteo")

        return {
            "localisation_manquante": False,
            "ville": potager.ville,
            **lecture.meteo,
            "age_donnees_secondes": lecture.age_secondes,
            "source_donnees": lecture.source,
        }
    finally:
        db.close()


# ═════════════════════════════════════════════════════════════════════════════
# [US-270] Le compagnon dans la PWA — la même parole que dans Telegram
# ═════════════════════════════════════════════════════════════════════════════
# Aucune logique ici (CA8) : tout est dans `app/services/compagnon/echange_pwa.py`, qui passe
# par l'orchestrateur que le bot utilise aussi. Le potager est celui du compte connecté (RLS) :
# une proposition d'un autre jardinier ou d'un autre potager n'existe pas pour lui (CA7).
class ContexteEcranRequest(BaseModel):
    """[US-323 / C4] Le contexte d'écran : des identifiants, jamais de texte reconstruit."""
    parcelle_id: Optional[int] = None
    culture: Optional[str] = None
    variete: Optional[str] = None
    rang: Optional[int] = None
    #: [US-362] Gaston ouvert sur un lot de pépinière (« Mettre en terre » d'un dormant) : son numéro.
    numero_lot: Optional[int] = None


class MessageCompagnonRequest(BaseModel):
    texte: str
    #: [US-271] « normal » (défaut) ou « support » : la documentation de l'application d'abord.
    mode: str = "normal"
    #: [US-323 / C4] Ce que le jardinier a sous les yeux. Absent : tout le potager.
    contexte: Optional[ContexteEcranRequest] = None
    #: [US-324 / CA2] Une pastille de « Noter » (etape_levee, recolte, culture_terminee,
    #: rang_libere, arrose, paille, desherbe) : le geste est construit sans modèle.
    raccourci: Optional[str] = None
    #: [US-328 / CA4] Une carte « À placer » glissée sur un rang libre (le rang est dans
    #: `contexte`) : culture, variete, quantite, unite, numero_lot, part (fraction du rang).
    placement: Optional[dict] = None
    #: [US-332, US-333] Une demande née de l'écran du plan : `{"action": "creer", forme, longueur_m,
    #: largeur_m, x_m, y_m, sens_rangs, nb_rangs}` (forme posée dans l'éditeur) ou
    #: `{"action": "retirer", "parcelle_id": N}` (« Rendre inactive ou supprimer… »).
    plan: Optional[dict] = None
    #: [US-307 / CA3] L'échange ouvert par la dictée de cette phrase (rendu par `transcrire`) :
    #: la dictée et la réponse partagent ainsi leurs lignes de consommation. Ignoré s'il est mal formé.
    echange_ref: Optional[str] = None


def _erreur_compagnon(e: Exception) -> HTTPException:
    """Traduit un refus du service en réponse HTTP lisible (404, 409, 422, 403, 503)."""
    if isinstance(e, (svc_echange_pwa.TexteVideError, svc_echange_pwa.ModeInconnuError,
                      svc_echange_pwa.svc_noter.RaccourciInconnuError,
                      svc_echange_pwa.svc_placement.PlacementInvalideError,
                      svc_echange_pwa.svc_plan_gaston.DemandePlanInvalideError)):
        return HTTPException(status_code=422, detail=str(e))
    if isinstance(e, svc_gestes_dits.GesteIntrouvableError):
        return HTTPException(status_code=404, detail="Proposition introuvable")
    if isinstance(e, (svc_gestes_dits.ChoixManquantError, svc_gestes_dits.ChoixInconnuError)):
        return HTTPException(status_code=422, detail=str(e))   # [US-364 / CA3]
    if isinstance(e, svc_echange_pwa.svc_contexte_ecran.ContexteIntrouvableError):
        # [US-323 / CA2] Sans dire ce qui manque : ni l'existence d'une parcelle, ni d'un potager.
        return HTTPException(status_code=404, detail="Contexte introuvable")
    if isinstance(e, svc_gestes_dits.GesteDejaTraiteError):
        return HTTPException(status_code=409, detail={
            "code": "deja_traitee", "etat": e.etat,
            # [US-272 / CA2] « Déjà confirmé depuis Telegram à 14:32 : rien n'est refait. »
            "message": svc_deux_canaux.texte_deja_traitee(e.etat, e.canal, e.traite_le),
        })
    if isinstance(e, svc_echange_pwa.NonConfirmableDansLaPwaError):
        return HTTPException(status_code=409, detail={"code": "confirmable_dans_telegram", "message": str(e)})
    if isinstance(e, PermissionInsuffisanteError):
        return HTTPException(status_code=403, detail=str(e))
    if isinstance(e, PotagerArchiveError):
        return HTTPException(status_code=409, detail=str(e))
    if isinstance(e, LLMIndisponibleError):
        return HTTPException(status_code=503, detail=MESSAGE_REPLI_IA)
    raise e


@app.post("/compagnon/messages")
def envoyer_message_compagnon(req: MessageCompagnonRequest, ctx: TenantContext = Depends(get_current_user_ctx)):
    """[US-270 / CA1] Transmet une phrase à l'orchestrateur ; rend la réponse et les cartes éventuelles."""
    contexte_appel.reprendre_echange(req.echange_ref)  # [US-307 / CA3]
    try:
        contexte = req.contexte.model_dump(exclude_none=True) if req.contexte is not None else None
        return svc_echange_pwa.repondre(
            ctx, req.texte, req.mode, contexte, req.raccourci, req.placement, req.plan,
        ).en_donnees()
    except Exception as e:
        raise _erreur_compagnon(e)


class ConfirmerPropositionRequest(BaseModel):
    """[US-364 / CA3] Le bouton touché quand la carte demande « Quels pâtissons ? »."""
    choix: Optional[int] = None


@app.post("/compagnon/propositions/{proposition_id}/confirmer")
def confirmer_proposition_compagnon(
    proposition_id: int, req: Optional[ConfirmerPropositionRequest] = None,
    ctx: TenantContext = Depends(get_current_user_ctx),
):
    """[US-270 / CA2] Confirme une carte : sortie atomique de l'attente (US-259), puis écriture.
    [US-364 / CA3] `choix` : la culture désignée au bouton, quand la carte en propose plusieurs."""
    try:
        choix = req.choix if req is not None else None
        return svc_echange_pwa.confirmer(ctx, proposition_id, choix=choix).en_donnees()
    except Exception as e:
        raise _erreur_compagnon(e)


@app.post("/compagnon/recoltes/{evenement_id}/derniere")
def noter_derniere_recolte(evenement_id: int, ctx: TenantContext = Depends(get_current_user_ctx)):
    """[US-402 / CA12] « C'était la dernière » : note la fin de la culture de cette récolte, une seule fois."""
    try:
        return svc_echange_pwa.noter_derniere_recolte(ctx, evenement_id)
    except LookupError:
        raise HTTPException(status_code=404, detail="Cette récolte n'est plus au carnet.")
    except Exception as e:
        raise _erreur_compagnon(e)


@app.post("/compagnon/propositions/{proposition_id}/abandonner")
def abandonner_proposition_compagnon(proposition_id: int, ctx: TenantContext = Depends(get_current_user_ctx)):
    """[US-270 / CA2] Laisse tomber une carte : sortie atomique de l'attente, rien n'est écrit."""
    try:
        return svc_echange_pwa.abandonner(ctx, proposition_id).en_donnees()
    except Exception as e:
        raise _erreur_compagnon(e)


@app.get("/compagnon/historique")
def historique_compagnon(ctx: TenantContext = Depends(get_current_user_ctx)):
    """[US-270 / CA3] Les échanges récents (30 min glissantes, 10 au plus) et les cartes en cours."""
    return svc_echange_pwa.historique(ctx)


@app.get("/compagnon/etat")
def etat_compagnon(ctx: TenantContext = Depends(get_current_user_ctx)):
    """[US-272 / CA5] L'état réel des cartes et les messages spontanés, relus à intervalle court (sans WebSocket)."""
    return svc_echange_pwa.etat(ctx)


# ═════════════════════════════════════════════════════════════════════════════
# [US-300] Voix du compagnon — préférences et catalogue (aucune logique ici : app/services/voix/)
# ═════════════════════════════════════════════════════════════════════════════
class PreferencesVoixRequest(BaseModel):
    """Champs tous facultatifs : seuls ceux fournis sont modifiés. `voix_id: null` = voix par défaut."""
    mode_vocal: Optional[bool] = None
    voix_id: Optional[str] = None
    lecture_auto: Optional[bool] = None


@app.get("/compagnon/voix/preferences")
def lire_preferences_voix(ctx: TenantContext = Depends(get_current_user_ctx)):
    """[US-300 / CA2] Réglages vocaux du jardinier (défauts s'il n'en a jamais enregistré)."""
    db = SessionLocal()
    try:
        # [US-302 / CA3] La durée maximale d'une dictée, pour que la PWA s'arrête seule au bon moment.
        return {**svc_voix.preferences.lire(db, ctx).public(),
                "dictee_duree_max_s": app_config.VOIX_DICTEE_DUREE_MAX_S}
    finally:
        db.close()


@app.put("/compagnon/voix/preferences")
def enregistrer_preferences_voix(req: PreferencesVoixRequest, ctx: TenantContext = Depends(get_current_user_ctx)):
    """[US-300 / CA3] Enregistre les réglages fournis ; une voix hors catalogue est refusée (422)."""
    champs = {nom: getattr(req, nom) for nom in req.model_fields_set}
    for booleen in ("mode_vocal", "lecture_auto"):
        if champs.get(booleen, True) is None:
            champs.pop(booleen)
    db = SessionLocal()
    try:
        try:
            return svc_voix.preferences.enregistrer(db, ctx, **champs).public()
        except svc_voix.catalogue.VoixInconnueDuCatalogue as e:
            raise HTTPException(status_code=422, detail={
                "message": f"Voix « {e.voix_id} » inconnue.", "voix_valides": e.valides})
    finally:
        db.close()


@app.get("/compagnon/voix/catalogue")
def catalogue_voix(ctx: TenantContext = Depends(get_current_user_ctx)):
    """[US-300 / CA4, CA5] Voix françaises (cache 24 h) ; liste de secours si Mistral ne répond pas."""
    return svc_voix.catalogue.lire_catalogue().public()


@app.get("/compagnon/voix/catalogue/{voix_id}/extrait")
def extrait_voix(voix_id: str, ctx: TenantContext = Depends(get_current_user_ctx)):
    """[US-300 / CA6] MP3 court de la voix (extrait Mistral, sinon phrase d'essai gardée en cache)."""
    try:
        audio = svc_voix.catalogue.extrait(ctx, voix_id)
    except svc_voix.catalogue.VoixInconnueDuCatalogue as e:
        raise HTTPException(status_code=404, detail={
            "message": f"Voix « {e.voix_id} » inconnue.", "voix_valides": e.valides})
    except svc_voix.VoixInconnueError:
        # Au catalogue mais refusée par le fournisseur (catalogue du .env qui ne correspond
        # pas au fournisseur de la synthèse) : une erreur claire, jamais un 500.
        raise HTTPException(status_code=404, detail={
            "message": f"Voix « {voix_id} » inconnue du fournisseur de la voix."})
    except svc_voix.LLMIndisponibleError:
        raise HTTPException(status_code=503, detail=svc_voix.MESSAGE_VOIX_INDISPONIBLE)
    return Response(content=audio, media_type="audio/mpeg",
                    headers={"Cache-Control": "private, max-age=86400"})


@app.post("/compagnon/voix/transcrire")
def transcrire_dictee(
    audio: UploadFile = File(...),
    duree_s: Optional[float] = Form(None),
    ctx: TenantContext = Depends(get_current_user_ctx),
):
    """[US-302 / CA5] Dictée de la PWA (multipart) → `{ texte }`, que la PWA envoie ensuite à
    `/compagnon/messages` comme une phrase tapée. 403 sans mode vocal, 413 trop longue ou trop
    lourde, 429 au-delà du plafond du jour, 503 si Voxtral ne répond pas."""
    # Lecture bornée : un fichier énorme n'est jamais chargé en entier.
    contenu = audio.file.read(svc_dictee.taille_max_octets() + 1)
    db = SessionLocal()
    try:
        texte = svc_dictee.transcrire(db, ctx, contenu, audio.filename or "", audio.content_type, duree_s)
    except svc_dictee.DicteeRefuseeError as e:
        raise HTTPException(status_code=e.statut, detail={"code": e.code, "message": e.message})
    except ValueError:
        raise HTTPException(status_code=422, detail={"code": "dictee_vide", "message": "Aucun audio reçu."})
    except (svc_voix.LLMIndisponibleError, svc_voix.FormatAudioNonConvertibleError):
        raise HTTPException(status_code=503, detail={
            "code": "dictee_indisponible", "message": svc_dictee.MESSAGE_DICTEE_INDISPONIBLE})
    finally:
        db.close()
    # [US-307 / CA3] La PWA renvoie cet identifiant avec la phrase : dictée et réponse font un échange.
    return {"texte": texte, "echange_ref": contexte_appel.echange_courant()}


@app.get("/compagnon/voix/oral/{echange_id}")
def resume_oral(echange_id: int, ctx: TenantContext = Depends(get_current_user_ctx)):
    """[US-303 / CA7, CA8] Le résumé parlé d'une réponse de Gaston, calculé à la première demande
    puis gardé. 404 pour un échange d'un autre jardinier ou d'un autre potager, 403 sans mode vocal.
    La synthèse de ce texte (MP3) est l'affaire de la lecture (US-304)."""
    db = SessionLocal()
    try:
        if not svc_voix.preferences.lire(db, ctx).mode_vocal:
            raise HTTPException(status_code=403, detail={
                "code": "mode_vocal_eteint", "message": svc_dictee.MESSAGE_MODE_VOCAL_ETEINT})
    finally:
        db.close()
    try:
        resume = svc_oral.texte_oral(ctx, echange_id)
    except svc_oral.EchangeIntrouvableError:
        raise HTTPException(status_code=404, detail="Échange introuvable")
    return {"echange_id": echange_id, "texte_oral": resume.texte}


@app.post("/compagnon/voix/lecture/{echange_id}")
def lecture_voix(echange_id: int, ctx: TenantContext = Depends(get_current_user_ctx)):
    """[US-304 / CA1, CA8, CA9] Le MP3 du résumé parlé d'un échange, dans la voix du jardinier.
    Lecture PAR IDENTIFIANT : aucun texte de la PWA n'est synthétisé. 403 sans mode vocal, 404 hors
    de son compte ou de son potager, 429 au-delà du plafond du jour, 503 si Voxtral ne répond pas."""
    db = SessionLocal()
    try:
        audio = svc_lecture.lire_echange(db, ctx, echange_id)
    except svc_lecture.LectureRefuseeError as e:
        raise HTTPException(status_code=e.statut, detail={"code": e.code, "message": e.message})
    except (svc_voix.LLMIndisponibleError, svc_voix.VoixInconnueError):
        raise HTTPException(status_code=503, detail={
            "code": "lecture_indisponible", "message": svc_lecture.MESSAGE_LECTURE_INDISPONIBLE})
    finally:
        db.close()
    # [CA6] La PWA garde le MP3 en mémoire ; le navigateur, lui, ne le met pas en cache.
    return Response(content=audio, media_type="audio/mpeg", headers={"Cache-Control": "private, no-store"})


# ═════════════════════════════════════════════════════════════════════════════
# [US-265] « Mon compagnon » — le carnet du compagnon
# ═════════════════════════════════════════════════════════════════════════════
class FaitCarnetRequest(BaseModel):
    texte: str


class NiveauCarnetRequest(BaseModel):
    niveau: Optional[str] = None


class ObjectifsCarnetRequest(BaseModel):
    objectifs: list[str] = []


def _carnet_json(db, ctx: TenantContext) -> dict:
    """[CA3] Le carnet tel que l'écran « Mon compagnon » l'affiche."""
    carnet = svc_carnet.lire(db, ctx)
    return {
        "faits": [{"id": f.id, "texte": f.texte, "origine": f.origine,
                   "cree_le": f.cree_le.isoformat() if f.cree_le else None} for f in carnet.faits],
        "niveau": carnet.niveau,
        "niveau_propose": svc_carnet.niveau_a_proposer(db, ctx),
        "objectifs": list(carnet.objectifs),
        "limites": {"fait": svc_carnet.FAIT_LONGUEUR_MAX, "faits": svc_carnet.FAITS_MAX,
                    "objectifs": svc_carnet.OBJECTIFS_MAX, "objectif": svc_carnet.OBJECTIF_LONGUEUR_MAX},
    }


@app.get("/compagnon/carnet")
def lire_carnet(ctx: TenantContext = Depends(get_current_user_ctx)):
    """[US-265 / CA3] Faits, niveau, niveau proposé et objectifs de saison du jardinier sur ce potager."""
    db = SessionLocal()
    try:
        return _carnet_json(db, ctx)
    finally:
        db.close()


def _carnet_ecrire(ecriture):
    """Exécute `ecriture(db)` ; un refus du service devient un 422 lisible, un fait inconnu un 404."""
    db = SessionLocal()
    try:
        try:
            ecriture(db)
        except svc_carnet.CarnetError as e:
            raise HTTPException(status_code=404 if str(e) == svc_carnet.ERREUR_INCONNU else 422, detail=str(e))
    finally:
        db.close()


@app.patch("/compagnon/carnet/faits/{fait_id}")
def modifier_fait_carnet(fait_id: int, req: FaitCarnetRequest, ctx: TenantContext = Depends(get_current_user_ctx)):
    """[US-265 / CA3] Corrige un fait (200 caractères au plus)."""
    _carnet_ecrire(lambda db: svc_carnet.modifier(db, ctx, fait_id, req.texte))
    db = SessionLocal()
    try:
        return _carnet_json(db, ctx)
    finally:
        db.close()


@app.delete("/compagnon/carnet/faits/{fait_id}", status_code=204)
def oublier_fait_carnet(fait_id: int, ctx: TenantContext = Depends(get_current_user_ctx)):
    """[US-265 / CA3] Oublie un fait."""
    _carnet_ecrire(lambda db: svc_carnet.oublier(db, ctx, fait_id))


@app.delete("/compagnon/carnet", status_code=204)
def tout_oublier_carnet(ctx: TenantContext = Depends(get_current_user_ctx)):
    """[US-265 / CA3, CA6] Efface faits, niveau et objectifs (droit à l'effacement)."""
    _carnet_ecrire(lambda db: svc_carnet.tout_oublier(db, ctx))


@app.put("/compagnon/carnet/niveau")
def regler_niveau_carnet(req: NiveauCarnetRequest, ctx: TenantContext = Depends(get_current_user_ctx)):
    """[US-265 / CA5] Confirme le niveau proposé (`debutant` | `confirme`), ou l'efface avec null."""
    _carnet_ecrire(lambda db: svc_carnet.definir_niveau(db, ctx, req.niveau))
    db = SessionLocal()
    try:
        return _carnet_json(db, ctx)
    finally:
        db.close()


@app.put("/compagnon/carnet/objectifs")
def regler_objectifs_carnet(req: ObjectifsCarnetRequest, ctx: TenantContext = Depends(get_current_user_ctx)):
    """[US-265 / CA5] Remplace les objectifs de saison (3 au plus)."""
    _carnet_ecrire(lambda db: svc_carnet.definir_objectifs(db, ctx, req.objectifs))
    db = SessionLocal()
    try:
        return _carnet_json(db, ctx)
    finally:
        db.close()


@app.get("/meteo/history")
def meteo_history(
    days    : int   = Query(default=30, ge=7, le=365, description="Nombre de jours d'historique"),
    lat     : float = Query(default=None, description="Latitude GPS (défaut : potager configuré)"),
    lon     : float = Query(default=None, description="Longitude GPS (défaut : potager configuré)"),
    timezone: str   = Query(default=None, description="Fuseau IANA (défaut : Europe/Paris)"),
    ctx: TenantContext = Depends(get_current_user_ctx),
):
    """
    Historique météo journalier (températures min/max + précipitations) depuis Open-Meteo Archive.
    Gratuit, sans authentification, zéro token Groq.

    Paramètres optionnels lat/lon permettent d'interroger n'importe quel potager.
    Retourne : { jours: [...], meta: { lat, lon, timezone, days, start_date, end_date } }
    """
    from utils.meteo import fetch_meteo_history, METEO_LATITUDE, METEO_LONGITUDE, METEO_TIMEZONE

    eff_lat = lat      if lat      is not None else METEO_LATITUDE
    eff_lon = lon      if lon      is not None else METEO_LONGITUDE
    eff_tz  = timezone if timezone is not None else METEO_TIMEZONE

    jours = fetch_meteo_history(lat=eff_lat, lon=eff_lon, days=days, timezone=eff_tz)

    if jours is None:
        raise HTTPException(status_code=502, detail="Impossible de récupérer les données Open-Meteo Archive")

    return {
        "jours": jours,
        "meta": {
            "lat"       : eff_lat,
            "lon"       : eff_lon,
            "timezone"  : eff_tz,
            "days"      : days,
            "start_date": jours[0]["date"]  if jours else None,
            "end_date"  : jours[-1]["date"] if jours else None,
        },
    }


def _ligne_historique(e) -> dict:
    """Un événement tel que le Journal et le carnet d'une culture le lisent."""
    return {
        "id"         : e.id,
        "date"       : str(e.date)[:10] if e.date else None,
        # [US-394 / CA7] Un don est enregistré comme une sortie de vente ; il se LIT « don ».
        "type_action": "don" if getattr(e, "est_don", None) is True else e.type_action,
        "culture"    : e.culture,
        "variete"    : e.variete,
        "quantite"   : e.quantite,
        "unite"      : e.unite,
        # [US-063] Une mise en godet ne renseigne pas `quantite` : son
        # compte réel vit dans `nb_plants_godets`. Sans ce champ, le
        # journal affichait ces événements sans aucune quantité.
        "nb_plants_godets": e.nb_plants_godets,
        "parcelle"   : e.parcelle,
        "traitement" : e.traitement,
        # [US-354 / CA7] Le Journal regroupe les notes du jour et montre la première
        # en Kalam : il lui faut le texte du jardinier et le rang.
        "commentaire": e.commentaire,
        "rang"       : e.rang,
    }


def _lignes_historique(events) -> list[dict]:
    """[US-402 / CA7] Une récolte dite en pieds et en poids tient en deux événements : le poids désigne
    l'autre (`accompagne_id`), pour ne se lire qu'une fois."""
    jumeaux = poids_et_pieds(e for e in events if e.type_action == "recolte")
    return [{**_ligne_historique(e), "accompagne_id": jumeaux.get(e.id)} for e in events]


@app.get("/historique")
def historique(
    limit     : int  = Query(default=20, le=100),
    offset    : int  = Query(default=0, ge=0),
    action    : str  = Query(default=None),
    culture   : str  = Query(default=None),
    parcelle  : str  = Query(default=None),
    from_date : str  = Query(default=None, alias="from"),
    to_date   : str  = Query(default=None, alias="to"),
    date_ref  : date = Query(default=None),
    potager_id: int = Query(default=None),
    series    : bool = Query(default=False),
    ctx: TenantContext = Depends(get_current_user_ctx),
):
    """
    [US-027] Retourne les événements paginés avec filtres optionnels.
    [US-030] date_ref optionnel (YYYY-MM-DD) : borne haute, prioritaire sur to_date.
    [US-083 / CA7] potager_id optionnel : consulte un potager archivé (non-actif).
    Ex: /historique?culture=tomate&action=recolte&from=2026-05-01&to=2026-05-31&offset=20
    Retourne : { total: int, evenements: [...], date_ref_effective: str }
    [US-365 / CA2] series=true : chaque événement porte `serie_id` et `serie_parcelle_id`,
    sa culture de saison (None s'il n'en a pas).
    """
    today = date.today()
    dr = min(date_ref, today) if date_ref else None
    date_ref_effective = dr or today
    # date_ref prend priorité sur to_date
    effective_to = dr.isoformat() if dr else to_date
    db = SessionLocal()
    try:
        use_ctx = ctx_pour_potager_consulte(db, ctx, potager_id)

        total, events = svc_evenements.lister_evenements(
            db, use_ctx,
            limit=limit, offset=offset, action=action, culture=culture,
            parcelle=parcelle, from_date=from_date, to_date=effective_to,
        )
        lignes = _lignes_historique(events)
        if series is True:
            # [US-371 / CA4] `bilan_annee` : la saison de la carte bilan d'une culture terminée.
            cles, annees = svc_bilan_saison.series_et_bilans(db, use_ctx, events, dr)
            for ligne in lignes:
                ligne["serie_id"], ligne["serie_parcelle_id"] = cles.get(ligne["id"], (None, None))
                ligne["bilan_annee"] = annees.get(ligne["id"])
        return {
            "total": total,
            "date_ref_effective": date_ref_effective.isoformat(),
            "evenements": lignes,
        }
    finally:
        db.close()


# ── [US-290] Canal MCP : OAuth 2.1 + serveur MCP sur /mcp ───────────────────────
# Inclus AVANT le repli SPA (sinon GET /.well-known/… et /oauth/authorize rendraient
# index.html). CORS ouvert sur ces seuls chemins (clients MCP tiers, jetons Bearer sans
# cookie) : middleware ajouté après CORSMiddleware, donc exécuté avant lui.
from app.api import mcp as _api_mcp  # noqa: E402

app.include_router(_api_mcp.creer_routeur(get_current_user, limiter))
app.middleware("http")(_api_mcp.middleware_cors_mcp)


# ── Repli SPA — sert index.html pour les routes front sans backend (US-044) ────
# Enregistrée en dernier : toute route API définie plus haut (health, auth/*,
# stats, historique...) est essayée en premier par Starlette (ordre
# d'enregistrement) ; seuls les chemins non reconnus (ex. /verifier-email,
# ouvert depuis le lien de vérification e-mail) retombent ici.
if os.path.isdir(_DIST):
    @app.get("/{chemin_complet:path}", include_in_schema=False)
    def serve_frontend_spa_fallback(chemin_complet: str):
        return FileResponse(os.path.join(_DIST, "index.html"))


# ── [US-274] Un point d'API retiré répond 404, pas 405 ───────────────────────────
# Sans cette route, le repli SPA ci-dessus (GET seulement) transforme un POST sur un chemin
# retiré (`/parse`, `/voice`) en « 405 méthode non permise » : il laisserait croire que la route
# existe encore. Un chemin connu avec une autre méthode garde son 405 ; tout autre chemin, 404.
@app.api_route("/{chemin_complet:path}", methods=["POST", "PUT", "PATCH", "DELETE"], include_in_schema=False)
def refuser_chemin_inconnu(request: Request, chemin_complet: str):
    from starlette.routing import Match

    for route in request.app.router.routes:
        if getattr(route, "name", "") in ("refuser_chemin_inconnu", "serve_frontend_spa_fallback"):
            continue
        correspondance, _ = route.matches(request.scope)
        if correspondance == Match.PARTIAL:
            raise HTTPException(status_code=405, detail="Méthode non permise")
    raise HTTPException(status_code=404, detail="Introuvable")
