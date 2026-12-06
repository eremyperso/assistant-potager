"""
tools/creer_potager_test_neuf.py — Le potager neuf du jeu d'évaluation [US-336 / CA3]
=====================================================================================
Crée (ou remet dans son état de départ) le compte et le potager de test calqués sur le potager 34 de la mesure du
14/11/2026 : UNE parcelle « planche légumes », 20 m², plein sud, ni ville ni zone choisie (variante `--ville` : La Rochelle), rien en stock, aucun geste, aucun
échange. Le potager neuf du jeu n'est jamais monté à la main dans `potager_test` : on rejoue ce script.

* **rejouable** : un second passage ne recrée rien — il constate le compte et le potager, vide leurs données, et
  remet l'unique parcelle ;
* **jamais sur une vraie base** : le script refuse de tourner si la base visée n'a pas « test » dans son nom
  (SQLite accepté), comme `/reset_test` ;
* il ne touche que le potager du compte d'évaluation, jamais un autre.

Utilisation :
    $env:APP_ENV="test"; python tools/creer_potager_test_neuf.py
    python tools/creer_potager_test_neuf.py --email eval-neuf@test.invalid
    python tools/creer_potager_test_neuf.py --ville      # variante La Rochelle (B01-B04, B06)

Il affiche les numéros à passer au lanceur (`--potager-neuf`, `--utilisateur-neuf`).
"""
from __future__ import annotations

import argparse
import secrets
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

RACINE = Path(__file__).resolve().parent.parent
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))

try:
    sys.stdout.reconfigure(encoding="utf-8")
except (AttributeError, OSError):
    pass

EMAIL = "eval-compagnon-neuf@test.invalid"
NOM_UTILISATEUR = "Jardinier d'évaluation"
NOM_POTAGER = "Potager neuf d'évaluation"
NOM_PARCELLE = "planche légumes"
SUPERFICIE_M2 = 20.0
EXPOSITION = "plein sud"
ZONE_CLIMATIQUE = "oceanique"

#: Variante AVEC ville : La Rochelle. Aucune zone n'est choisie : la zone océanique se DÉDUIT de la localisation, comme
#: pour un vrai jardinier (US-068). Compte et potager distincts de la variante sans ville.
EMAIL_VILLE = "eval-compagnon-neuf-ville@test.invalid"
NOM_POTAGER_VILLE = "Potager neuf d'évaluation (La Rochelle)"
VILLE = {"ville": "La Rochelle", "latitude": 46.1603, "longitude": -1.1511, "altitude": 4.0}


class BaseNonTestError(Exception):
    """La base visée n'est pas une base de test : le script ne touche à rien."""


@dataclass(frozen=True)
class PotagerNeuf:
    utilisateur_id: int
    potager_id: int
    parcelle_id: int
    #: Vrai quand le compte ou le potager viennent d'être créés ; faux quand ils existaient et ont été remis à neuf.
    cree: bool
    #: `{table: lignes supprimées}` de la remise à neuf.
    purge: dict


def creer_ou_reinitialiser(db, *, email: str = EMAIL, url_base: Optional[str] = None,
                           nom_potager: str = NOM_POTAGER, zone: Optional[str] = None,
                           ville: Optional[dict] = None) -> PotagerNeuf:
    """Le potager neuf dans son état de départ. Idempotent. La session sort de là vidée de ses objets : ne garder
    que les identifiants du résultat.

    Par défaut le potager n'a NI ville NI zone choisie (rien n'est supposé : le compagnon doit demander la ville).
    `ville` lui donne une localisation (clés `ville`, `latitude`, `longitude`, `altitude`) ; `zone` fixe une zone
    choisie (réservé aux jeux qui la veulent explicitement, par exemple le potager multi-parcelles)."""
    from unittest.mock import patch

    from app.services import auth, mode_test, parcelles, potagers
    from app.services.context import TenantContext
    from database.db import tenant_scope
    from database.models import Potager, User

    # La base écrite, pas la configuration : c'est la connexion de la session qui décide (la config peut être rechargée).
    if not mode_test.base_de_test(url_base or str(db.get_bind().url)):
        raise BaseNonTestError("la base visée n'a pas « test » dans son nom : rien n'est créé, rien n'est vidé")

    cree = False
    user = db.query(User).filter(User.email == email).first()
    if user is None:
        user = auth.inscrire_utilisateur(db, email, secrets.token_urlsafe(24), nom=NOM_UTILISATEUR)
        user.email_verifie = True
        db.commit()
        cree = True
    potager = (db.query(Potager).filter(Potager.proprietaire_id == user.id, Potager.nom == nom_potager)
               .order_by(Potager.id).first())
    if potager is None:
        potager = potagers.creer_potager(db, user.id, nom_potager)
        cree = True
    potager.zone_climatique = zone
    for champ in ("ville", "latitude", "longitude", "altitude"):
        setattr(potager, champ, (ville or {}).get(champ))
    db.commit()

    utilisateur_id, potager_id = user.id, potager.id
    ctx = TenantContext(user_id=utilisateur_id, potager_id=potager_id, role="owner")
    # La remise à zéro de `/reset_test` exige APP_ENV=test ; ce script exige, lui, une base de test (vérifiée plus haut).
    with patch.object(mode_test, "actif", lambda: True):
        with tenant_scope(potager_id):
            purge = mode_test.remettre_a_zero(db, potager_id)
            db.expunge_all()  # la purge a supprimé des lignes que la session croit encore connaître
            parcelle = parcelles.creer_parcelle(db, ctx, NOM_PARCELLE, exposition=EXPOSITION,
                                                superficie_m2=SUPERFICIE_M2)
            db.commit()
            return PotagerNeuf(utilisateur_id, potager_id, parcelle.id, cree, purge)


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Crée le potager neuf du jeu d'évaluation (US-336)")
    parser.add_argument("--email", default=None, help=f"compte d'évaluation (défaut : {EMAIL}, ou {EMAIL_VILLE})")
    parser.add_argument("--ville", action="store_true",
                        help="variante avec ville (La Rochelle) pour B01-B04 et B06 ; sans cette option : ni ville ni zone")
    args = parser.parse_args(argv)
    from database.db import SessionLocal

    db = SessionLocal()
    try:
        if args.ville:
            resultat = creer_ou_reinitialiser(db, email=args.email or EMAIL_VILLE, nom_potager=NOM_POTAGER_VILLE,
                                              ville=VILLE)
        else:
            resultat = creer_ou_reinitialiser(db, email=args.email or EMAIL)
    except BaseNonTestError as e:
        print(f"❌ {e}", file=sys.stderr)
        return 2
    finally:
        db.close()
    print(f"{'✅ créé' if resultat.cree else '♻️  remis à neuf'} : utilisateur {resultat.utilisateur_id}, "
          f"potager {resultat.potager_id}, parcelle « {NOM_PARCELLE} » ({resultat.parcelle_id})")
    option, env = (("neuf-ville", "NEUF_VILLE") if args.ville else ("neuf", "NEUF"))
    print(f"\nPour le lanceur :\n  --potager-{option} {resultat.potager_id} --utilisateur-{option} {resultat.utilisateur_id}\n"
          f"  (ou JEU_EVAL_POTAGER_{env}={resultat.potager_id} JEU_EVAL_UTILISATEUR_{env}={resultat.utilisateur_id})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
