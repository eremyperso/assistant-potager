"""
tools/creer_potager_test_rempli.py — Le potager rempli du jeu d'évaluation [US-336 / CA3]
=========================================================================================
Crée dans la base de TEST le potager rempli du jeu d'évaluation : ses propriétés (ville, coordonnées, zone, plan), ses
parcelles, ses gestes, son carnet, ses rappels et ses itinéraires personnalisés. Rien d'autre : ni échanges, ni
propositions, ni journaux, ni consommation.

[Plan G2, 2.5] **Par défaut, depuis l'instantané versionné** `tests/corpus/potager_rempli_evaluation.json` : le même
potager à chaque création, quel que soit l'état de la base de recette. L'instantané se refait seulement à la demande
du porteur (`--exporter`), depuis le potager 33 « Potager de recette » de `potager_dev`. `--depuis-base` garde
l'ancienne copie en direct.

* **la source n'est que lue** : transaction en lecture seule sur la base source ;
* **jamais sur une vraie base** : la cible doit avoir « test » dans son nom (SQLite accepté), comme le potager neuf ;
* **rejouable** : un second passage retrouve le compte et le potager d'évaluation, les vide, puis recopie.

Utilisation :
    $env:APP_ENV="test"; python tools/creer_potager_test_rempli.py          # depuis l'instantané (défaut)
    python tools/creer_potager_test_rempli.py --exporter                    # refaire l'instantané (potager 33 de dev)
    python tools/creer_potager_test_rempli.py --depuis-base --source-env .env.dev --source-potager 33

Il affiche les numéros à passer au lanceur (`--potager-rempli`, `--utilisateur-rempli`).
"""
from __future__ import annotations

import argparse
import json
import re
import secrets
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional

RACINE = Path(__file__).resolve().parent.parent
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))

try:
    sys.stdout.reconfigure(encoding="utf-8")
except (AttributeError, OSError):
    pass

from tools.creer_potager_test_neuf import BaseNonTestError  # noqa: E402

EMAIL = "eval-compagnon-rempli@test.invalid"
NOM_UTILISATEUR = "Jardinier d'évaluation (potager rempli)"
NOM_POTAGER = "Potager rempli d'évaluation"
SOURCE_ENV = ".env.dev"
SOURCE_POTAGER = 33
#: [Plan G2, 2.5] L'instantané versionné du potager rempli.
INSTANTANE = RACINE / "tests" / "corpus" / "potager_rempli_evaluation.json"
#: Les tables recopiées, rangées par potager.
TABLES = ("parcelles", "evenements", "carnet_faits", "rappels", "itineraire_cultural")
TABLES_ITINERAIRE = ("fenetre_culturale", "duree_culturale")

#: Propriétés du potager recopiées (la ville et les coordonnées font la météo ; la zone fait la saison).
CHAMPS_POTAGER = ("latitude", "longitude", "ville", "zone_climatique", "altitude", "plan", "compteur_lots",
                  "emprise_longueur_m", "emprise_largeur_m", "angle_deg", "orientation_nord")


@dataclass
class PotagerRempli:
    utilisateur_id: int
    potager_id: int
    cree: bool
    copie: dict = field(default_factory=dict)


def _lignes(source, table: str, potager_id: int, ordre: str = "id") -> list[dict]:
    from sqlalchemy import text

    return [dict(r._mapping) for r in source.execute(
        text(f'SELECT * FROM "{table}" WHERE potager_id = :p ORDER BY {ordre}'), {"p": potager_id})]


class SourceBase:
    """La base source, lue seulement (connexion SQLAlchemy)."""

    def __init__(self, connexion):
        self.c = connexion

    def potager(self, potager_id: int) -> Optional[dict]:
        from sqlalchemy import text

        ligne = self.c.execute(text("SELECT * FROM potagers WHERE id = :p"), {"p": potager_id}).mappings().first()
        return dict(ligne) if ligne else None

    def lignes(self, table: str, potager_id: int) -> list[dict]:
        return _lignes(self.c, table, potager_id)

    def source_evenement_ids(self, evenement_id: int) -> Optional[str]:
        from sqlalchemy import text

        return self.c.execute(text("SELECT source_evenement_ids FROM evenements WHERE id = :i"),
                              {"i": evenement_id}).scalar()

    def culture_nom(self, culture_id: int) -> Optional[str]:
        from sqlalchemy import text

        return self.c.execute(text("SELECT nom FROM culture_config WHERE id = :c"), {"c": culture_id}).scalar()

    def source_code(self, source_id: int) -> Optional[str]:
        from sqlalchemy import text

        return self.c.execute(text("SELECT code FROM referentiel_source WHERE id = :s"), {"s": source_id}).scalar()

    def lignes_itineraire(self, table: str, itineraire_id: int) -> list[dict]:
        from sqlalchemy import text

        return [dict(l) for l in self.c.execute(text(f'SELECT * FROM "{table}" WHERE itineraire_id = :i'),
                                                {"i": itineraire_id}).mappings()]


class SourceFichier:
    """[Plan G2, 2.5] L'instantané versionné : mêmes réponses que la base dont il a été tiré, à jamais."""

    def __init__(self, contenu: dict):
        self.contenu = contenu
        self.potager_id = contenu["potager"]["id"]

    @classmethod
    def lire(cls, chemin: Path = INSTANTANE) -> "SourceFichier":
        return cls(json.loads(Path(chemin).read_text(encoding="utf-8")))

    def potager(self, potager_id: int) -> Optional[dict]:
        return dict(self.contenu["potager"]) if potager_id == self.potager_id else None

    def lignes(self, table: str, potager_id: int) -> list[dict]:
        return [dict(l) for l in self.contenu["tables"].get(table, [])] if potager_id == self.potager_id else []

    def source_evenement_ids(self, evenement_id: int) -> Optional[str]:
        return next((e.get("source_evenement_ids") for e in self.contenu["tables"]["evenements"]
                     if e["id"] == evenement_id), None)

    def _itineraire(self, cle: str, valeur: int, champ: str) -> Optional[str]:
        return next((i[champ] for i in self.contenu["itineraires"].values() if i.get(cle) == valeur), None)

    def culture_nom(self, culture_id: int) -> Optional[str]:
        return self._itineraire("culture_id", culture_id, "culture_nom")

    def source_code(self, source_id: int) -> Optional[str]:
        return self._itineraire("source_id", source_id, "source_code")

    def lignes_itineraire(self, table: str, itineraire_id: int) -> list[dict]:
        return [dict(l) for l in (self.contenu["itineraires"].get(str(itineraire_id)) or {}).get(table, [])]


def _en_json(valeur: Any) -> Any:
    from datetime import date, datetime, time
    from decimal import Decimal

    if isinstance(valeur, (datetime, date, time)):
        return valeur.isoformat()
    if isinstance(valeur, Decimal):
        return float(valeur)
    return valeur


def exporter(source: SourceBase, potager_id: int = SOURCE_POTAGER) -> dict:
    """[Plan G2, 2.5] L'instantané du potager source : tout ce que `copier` lit, rien d'autre."""
    from datetime import date

    origine = source.potager(potager_id)
    if origine is None:
        raise LookupError(f"potager {potager_id} absent de la base source")
    propre = lambda ligne: {k: _en_json(v) for k, v in ligne.items()}  # noqa: E731
    tables = {t: [propre(l) for l in source.lignes(t, potager_id)] for t in TABLES}
    itineraires = {}
    for i in tables["itineraire_cultural"]:
        itineraires[str(i["id"])] = {
            "culture_id": i["culture_id"], "culture_nom": source.culture_nom(i["culture_id"]),
            "source_id": i["source_id"], "source_code": source.source_code(i["source_id"]),
            **{t: [propre(l) for l in source.lignes_itineraire(t, i["id"])] for t in TABLES_ITINERAIRE}}
    return {"description": f"Instantané du potager {potager_id} « {origine.get('nom')} » de potager_dev, pris le "
                           f"{date.today().isoformat()} [Plan G2, 2.5]. Recréé à l'identique par "
                           "tools/creer_potager_test_rempli.py ; ne se modifie pas à la main.",
            "potager": {"id": potager_id, **{c: _en_json(origine.get(c)) for c in ("nom", *CHAMPS_POTAGER)}},
            "tables": tables, "itineraires": itineraires}


def _inserer(db, table_nom: str, valeurs: dict) -> int:
    from sqlalchemy import insert

    from database.models import Base

    from datetime import date, datetime

    from sqlalchemy import Date, DateTime

    table = Base.metadata.tables[table_nom]
    propres = {k: v for k, v in valeurs.items() if k in table.c and k != "id"}
    for k, v in list(propres.items()):  # une base SQLite rend ses dates en texte
        if isinstance(v, str) and isinstance(table.c[k].type, DateTime):
            propres[k] = datetime.fromisoformat(v)
        elif isinstance(v, str) and isinstance(table.c[k].type, Date):
            propres[k] = date.fromisoformat(v[:10])
    return db.execute(insert(table).values(**propres).returning(table.c.id)).scalar_one()


def _remapper_ids(texte: Optional[str], correspondance: dict[int, int]) -> Optional[str]:
    if not texte:
        return texte
    return re.sub(r"\d+", lambda m: str(correspondance.get(int(m.group(0)), m.group(0))), texte)


def copier(db, source, *, source_potager: int = SOURCE_POTAGER, email: str = EMAIL,
           url_base: Optional[str] = None) -> PotagerRempli:
    """Le potager rempli dans la base de test, recopié de `source` : un `SourceFichier` (l'instantané), un
    `SourceBase`, ou une connexion à la base source (lue seulement)."""
    from unittest.mock import patch

    from sqlalchemy import text

    if not isinstance(source, (SourceBase, SourceFichier)):
        source = SourceBase(source)

    from app.services import auth, mode_test, potagers
    from database.db import tenant_scope
    from database.models import Potager, User

    if not mode_test.base_de_test(url_base or str(db.get_bind().url)):
        raise BaseNonTestError("la base visée n'a pas « test » dans son nom : rien n'est créé, rien n'est vidé")

    origine = source.potager(source_potager)
    if origine is None:
        raise LookupError(f"potager {source_potager} absent de la base source")

    cree = False
    user = db.query(User).filter(User.email == email).first()
    if user is None:
        user = auth.inscrire_utilisateur(db, email, secrets.token_urlsafe(24), nom=NOM_UTILISATEUR)
        user.email_verifie = True
        db.commit()
        cree = True
    potager = (db.query(Potager).filter(Potager.proprietaire_id == user.id, Potager.nom == NOM_POTAGER)
               .order_by(Potager.id).first())
    if potager is None:
        potager = potagers.creer_potager(db, user.id, NOM_POTAGER)
        cree = True
    for champ in CHAMPS_POTAGER:
        if champ in origine:
            setattr(potager, champ, origine[champ])
    db.commit()
    utilisateur_id, potager_id = user.id, potager.id

    copie: dict[str, int] = {}
    with patch.object(mode_test, "actif", lambda: True):
        with tenant_scope(potager_id):
            mode_test.remettre_a_zero(db, potager_id)
            db.expunge_all()

            parcelles: dict[int, int] = {}
            for p in source.lignes("parcelles", source_potager):
                parcelles[p["id"]] = _inserer(db, "parcelles", {**p, "potager_id": potager_id})
            copie["parcelles"] = len(parcelles)

            # Les gestes, dans l'ordre : un geste ne pointe que vers un geste plus ancien (origine des graines).
            evenements: dict[int, int] = {}
            for e in source.lignes("evenements", source_potager):
                e = {**e, "potager_id": potager_id,
                     "parcelle_id": parcelles.get(e.get("parcelle_id")),
                     "parcelle_origine_id": parcelles.get(e.get("parcelle_origine_id")),
                     "origine_graines_id": evenements.get(e.get("origine_graines_id"))}
                evenements[e["id"]] = _inserer(db, "evenements", e)
            for ancien, nouveau in evenements.items():
                brut = source.source_evenement_ids(ancien)
                if brut:
                    db.execute(text("UPDATE evenements SET source_evenement_ids = :s WHERE id = :i"),
                               {"s": _remapper_ids(brut, evenements), "i": nouveau})
            copie["evenements"] = len(evenements)

            faits = source.lignes("carnet_faits", source_potager)
            for f in faits:
                _inserer(db, "carnet_faits", {**f, "potager_id": potager_id, "user_id": utilisateur_id})
            copie["carnet_faits"] = len(faits)

            n_rappels = 0
            for r in source.lignes("rappels", source_potager):
                cible = {"evenement": evenements, "parcelle": parcelles}.get(r.get("cible_type") or "", {})
                _inserer(db, "rappels", {**r, "potager_id": potager_id, "user_id": utilisateur_id,
                                         "proposition_id": None, "cible_id": cible.get(r.get("cible_id"), None)})
                n_rappels += 1
            copie["rappels"] = n_rappels

            # Les itinéraires personnalisés : la culture et la source se retrouvent par leur nom, pas par leur numéro.
            n_iti = 0
            for i in source.lignes("itineraire_cultural", source_potager):
                nom_culture = source.culture_nom(i["culture_id"])
                code_source = source.source_code(i["source_id"])
                culture_id = db.execute(text("SELECT id FROM culture_config WHERE nom = :n"), {"n": nom_culture}).scalar()
                source_id = db.execute(text("SELECT id FROM referentiel_source WHERE code = :c"),
                                       {"c": code_source}).scalar()
                if culture_id is None or source_id is None:
                    print(f"  ⚠️ itinéraire « {i['nom']} » de {nom_culture} non copié : culture ou source absente de la cible")
                    continue
                nouvel = _inserer(db, "itineraire_cultural", {**i, "potager_id": potager_id, "culture_id": culture_id,
                                                              "source_id": source_id})
                for table in TABLES_ITINERAIRE:
                    for ligne in source.lignes_itineraire(table, i["id"]):
                        _inserer(db, table, {**ligne, "itineraire_id": nouvel, "potager_id": potager_id,
                                             "source_id": source_id})
                n_iti += 1
            copie["itineraires"] = n_iti
            db.commit()
    return PotagerRempli(utilisateur_id, potager_id, cree, copie)


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Crée le potager rempli du jeu d'évaluation (US-336)")
    parser.add_argument("--source-env", default=SOURCE_ENV, help=f"fichier .env de la base source (défaut : {SOURCE_ENV})")
    parser.add_argument("--source-potager", type=int, default=SOURCE_POTAGER, help="potager à copier (défaut : 33)")
    parser.add_argument("--email", default=EMAIL, help=f"compte d'évaluation (défaut : {EMAIL})")
    parser.add_argument("--instantane", type=Path, default=INSTANTANE,
                        help="instantané à recréer, ou à écrire avec --exporter (défaut : tests/corpus/potager_rempli_evaluation.json)")
    parser.add_argument("--exporter", action="store_true",
                        help="refaire l'instantané depuis la base source (lecture seule), sans rien créer")
    parser.add_argument("--depuis-base", action="store_true",
                        help="recopier en direct depuis la base source (non reproductible : à éviter pour une mesure)")
    args = parser.parse_args(argv)

    from dotenv import dotenv_values
    from sqlalchemy import create_engine, text

    if not (args.exporter or args.depuis_base):
        return _creer_depuis_instantane(args)

    from database.db import SessionLocal

    url_source = dotenv_values(RACINE / args.source_env).get("DATABASE_URL")
    if not url_source:
        print(f"❌ DATABASE_URL absente de {args.source_env}", file=sys.stderr)
        return 2
    moteur_source = create_engine(url_source)
    db = SessionLocal()
    try:
        with moteur_source.connect() as source:
            if moteur_source.dialect.name == "postgresql":
                source.execute(text("SET TRANSACTION READ ONLY"))
            if args.exporter:
                contenu = exporter(SourceBase(source), args.source_potager)
                source.rollback()
                args.instantane.write_text(json.dumps(contenu, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
                print(f"✅ instantané écrit : {args.instantane} — "
                      + ", ".join(f"{t} {len(v)}" for t, v in contenu["tables"].items()))
                return 0
            resultat = copier(db, source, source_potager=args.source_potager, email=args.email)
            source.rollback()
    except (BaseNonTestError, LookupError) as e:
        print(f"❌ {e}", file=sys.stderr)
        return 2
    finally:
        db.close()
        moteur_source.dispose()
    _afficher(resultat)
    return 0


def _afficher(resultat: PotagerRempli) -> None:
    print(f"{'✅ créé' if resultat.cree else '♻️  recopié'} : utilisateur {resultat.utilisateur_id}, potager "
          f"{resultat.potager_id} — " + ", ".join(f"{k} {v}" for k, v in resultat.copie.items()))
    print(f"\nPour le lanceur :\n  --potager-rempli {resultat.potager_id} --utilisateur-rempli {resultat.utilisateur_id}")


def _creer_depuis_instantane(args) -> int:
    """[Plan G2, 2.5] Le chemin par défaut : le potager rempli recréé depuis l'instantané versionné."""
    from database.db import SessionLocal

    source = SourceFichier.lire(args.instantane)
    db = SessionLocal()
    try:
        resultat = copier(db, source, source_potager=source.potager_id, email=args.email)
    except (BaseNonTestError, LookupError) as e:
        print(f"❌ {e}", file=sys.stderr)
        return 2
    finally:
        db.close()
    _afficher(resultat)
    return 0


if __name__ == "__main__":
    sys.exit(main())
