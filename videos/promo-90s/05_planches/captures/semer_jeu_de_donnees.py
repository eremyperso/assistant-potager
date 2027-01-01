"""
videos/promo-90s/05_planches/captures/semer_jeu_de_donnees.py — base de recette du film 1 min 30
================================================================================================
Remplit une base SQLite JETABLE avec le jeu de données du film (`06_jeu_de_donnees/JEU_DE_DONNEES.md`) :
le potager des Tilleuls, ses trois membres, ses parcelles posées sur le plan, ses lots de pépinière, ses
gestes et ses notes, au 12 mai 2026. Les gestes passent par les services de l'app (`enregistrer_gestes`),
comme un geste confirmé.

Jamais sur une vraie base : `APP_ENV=pytest_isole` et `DATABASE_URL=sqlite:///…` sont posés ICI, avant
tout import de l'app, et vérifiés.

Usage (depuis la racine du dépôt) :
    .venv/Scripts/python.exe -I videos/promo-90s/05_planches/captures/semer_jeu_de_donnees.py <base.sqlite> <lib_time_machine>
Imprime les jetons d'accès des trois membres (JSON) pour l'écran de recette.
"""
import json
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

BASE = Path(sys.argv[1]).resolve()
LIB = sys.argv[2] if len(sys.argv) > 2 else None
RACINE = Path(__file__).resolve().parents[4]
os.environ.update({
    "APP_ENV": "pytest_isole", "DATABASE_URL": f"sqlite:///{BASE.as_posix()}", "JWT_SECRET": "recette-film-90s",
    "TELEGRAM_BOT_TOKEN": "0:recette", "IA_GROQ_API_KEY": "", "MISTRAL_API_KEY": "", "JWT_ACCESS_TTL_MIN": "1440",
})
sys.path.insert(0, str(RACINE))
if LIB:
    sys.path.insert(0, LIB)
sys.stdout.reconfigure(encoding="utf-8")

import time_machine  # noqa: E402

MAINTENANT = datetime(2026, 5, 12, 18, 30)

with time_machine.travel(MAINTENANT, tick=False):
    from app import config  # noqa: E402
    assert config.DATABASE_URL.startswith("sqlite"), config.DATABASE_URL

    from database.db import Base, SessionLocal, engine  # noqa: E402
    from database.models import Evenement, Parcelle, PotagerMembre  # noqa: E402
    from app.services import auth as svc_auth, potagers as svc_potagers  # noqa: E402
    from app.services import evenements as svc_evenements  # noqa: E402
    from app.services.context import TenantContext  # noqa: E402
    from app.services.gestes import enregistrer_gestes  # noqa: E402
    from utils.parcelles import normalize_parcelle_name  # noqa: E402

    if BASE.exists():
        BASE.unlink()
    Base.metadata.create_all(bind=engine)
    # Cultures communes (potager_id NULL) : semées par les migrations SQL v5, v6, v13 ; on rejoue
    # leurs seuls INSERT INTO culture_config, que SQLite comprend tels quels.
    import re as _re
    import sqlite3 as _sqlite3
    with _sqlite3.connect(BASE) as cx:
        for v in (5, 6, 13):
            sql = (RACINE / f"migrations/migration_v{v}.sql").read_text(encoding="utf-8")
            for bloc in _re.findall(r"INSERT INTO culture_config.*?;", sql, _re.S):
                cx.executescript(bloc)
        print("cultures communes :", cx.execute("select count(*) from culture_config").fetchone()[0])
    env = dict(os.environ)
    r = subprocess.run([sys.executable, "-I", str(RACINE / "tools/importer_referentiel_deploiement.py")],
                       cwd=RACINE, env={**env, "PYTHONPATH": str(RACINE)}, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    print("référentiel :", "ok" if r.returncode == 0 else f"KO {r.returncode}\n{r.stdout[-800:]}\n{r.stderr[-800:]}")

    db = SessionLocal()
    membres = {}
    for prenom, email in [("Camille", "camille@film.invalid"), ("Hugo", "hugo@film.invalid"),
                          ("Nadia", "nadia@film.invalid"), ("Sam", "sam@film.invalid")]:
        u = svc_auth.inscrire_utilisateur(db, email, "film-90s-recette", nom=prenom)
        u.email_verifie = True
        membres[prenom] = u
    db.commit()

    potager = svc_potagers.creer_potager(db, membres["Camille"].id, "Le potager des Tilleuls")
    potager.emprise_longueur_m, potager.emprise_largeur_m, potager.orientation_nord = 10.0, 7.0, "n"
    for prenom, role in [("Hugo", "editor"), ("Nadia", "lecteur")]:
        db.add(PotagerMembre(user_id=membres[prenom].id, potager_id=potager.id, role=role))
        membres[prenom].potager_actif_id = potager.id
    db.commit()

    # (nom, forme, x, y, longueur, largeur, nb_rangs, pépinière)
    parcelles = [("Planche 1", "planche", 0.5, 0.5, 4.0, 1.2, 3, False),
                 ("Planche 2", "planche", 0.5, 2.3, 4.0, 1.2, 2, False),
                 ("Planche 3", "planche", 0.5, 4.1, 4.0, 1.2, 2, False),
                 ("Carré d'aromates", "bac", 5.6, 0.5, 1.2, 1.2, 3, False),
                 ("Pépinière", "serre", 5.6, 2.6, 2.0, 1.0, None, True)]
    for i, (nom, forme, x, y, lg, la, rangs, pep) in enumerate(parcelles):
        db.add(Parcelle(nom=nom, nom_normalise=normalize_parcelle_name(nom), superficie_m2=round(lg * la, 2),
                        ordre=i, est_pepiniere=pep, type_pepiniere="froide" if pep else None,
                        nb_rangs=rangs, longueur_m=lg, forme=forme, x_m=x, y_m=y, largeur_m=la,
                        rotation_deg=0, sens_rangs="longueur", ensoleillement="soleil", potager_id=potager.id))
    db.commit()

    camille = TenantContext(user_id=membres["Camille"].id, potager_id=potager.id, role="owner")
    hugo = TenantContext(user_id=membres["Hugo"].id, potager_id=potager.id, role="editor")

    def geste(ctx, texte, **p):
        res = enregistrer_gestes(db, ctx, [p], texte)
        if res.erreur:
            print("❌", texte, "→", res.erreur)
        return res

    def a_heure(heure, minute):
        """Pose l'heure du dernier événement (les gestes sont datés au jour)."""
        ev = db.query(Evenement).order_by(Evenement.id.desc()).first()
        ev.date = ev.date.replace(hour=heure, minute=minute)
        db.commit()

    # Pépinière : tomates (lot suivi jusqu'à l'endurcissement), basilic, courgettes
    geste(camille, "J'ai semé 20 graines de tomate Cœur de bœuf en pépinière", action="semis", culture="tomate",
          variete="Cœur de bœuf", quantite=20, unite="graines", parcelle="Pépinière", date="2026-04-02")
    lot_tomate = db.query(Evenement).filter_by(type_action="semis", culture="tomate").first()
    geste(camille, "14 tomates ont levé", action="levee", culture="tomate", quantite=14, unite="plants",
          numero_lot_cite=lot_tomate.numero_lot, levee_terminee=True, date="2026-04-10")
    geste(camille, "J'ai repiqué 12 tomates en godets", action="mise_en_godet", culture="tomate",
          variete="Cœur de bœuf", nb_plants_godets=12, nb_graines_semees=12, origine_graines_id=lot_tomate.id,
          parcelle="Pépinière", date="2026-04-24")
    geste(camille, "J'ai semé 12 graines de basilic", action="semis", culture="basilic", quantite=12,
          unite="graines", parcelle="Pépinière", date="2026-04-20")
    geste(camille, "J'ai semé 8 godets de courgette", action="semis", culture="courgette", quantite=8,
          unite="graines", parcelle="Pépinière", date="2026-04-15")
    geste(camille, "J'ai planté 8 courgettes sur la planche 2", action="plantation", culture="courgette",
          quantite=8, unite="plants", parcelle="Planche 2", date="2026-05-09")
    # Pleine terre
    geste(camille, "Semé 3 rangs de radis sur la planche 1", action="semis", culture="radis",
          variete="de 18 jours", quantite=150, unite="graines", parcelle="Planche 1", date="2026-04-10")
    geste(hugo, "Semé des carottes sur la planche 1", action="semis", culture="carotte", variete="Nantaise",
          quantite=400, unite="graines", parcelle="Planche 1", date="2026-04-28")
    geste(camille, "Planté 12 laitues sur la planche 3", action="plantation", culture="laitue",
          variete="Batavia", quantite=12, unite="plants", parcelle="Planche 3", date="2026-04-25")
    for c in ("ciboulette", "thym", "persil"):
        geste(hugo, f"Planté {c}", action="plantation", culture=c, quantite=3, unite="plants",
              parcelle="Carré d'aromates", date="2026-04-15")
    # Récoltes de radis : 4 kg depuis début mai
    for jour in ("2026-05-03", "2026-05-06", "2026-05-09"):
        geste(hugo, "Récolté 1 kg de radis", action="recolte", culture="radis", quantite=1, unite="kg",
              parcelle="Planche 1", date=jour)
    geste(hugo, "Arrosé la planche 2", action="arrosage", parcelle="Planche 2", date="2026-05-12")
    a_heure(8, 40)
    geste(camille, "Arrosé la planche trois, récolté un kilo de radis", action="arrosage", parcelle="Planche 3",
          date="2026-05-12")
    a_heure(18, 5)
    geste(camille, "Arrosé la planche trois, récolté un kilo de radis", action="recolte", culture="radis",
          quantite=1, unite="kg", parcelle="Planche 1", date="2026-05-12")
    a_heure(18, 5)
    # Notes (une de cette saison, deux de l'an dernier)
    for jour, texte, culture in [("2025-07-08", "Oïdium sur les courgettes après la canicule, feuilles du bas.", None),
                                 ("2025-08-21", "Tomates Cœur de bœuf : belles, mais tardives. Semer plus tôt.", None),
                                 ("2026-05-11", "Feuilles jaunes sur les courgettes.", "courgette")]:
        svc_evenements.creer_evenement_observation(
            db, camille, {"culture": culture, "parcelle": "Planche 2", "constat": texte, "date": jour}, texte,
            "Observation")

    db.commit()
    jetons = {p: {"access": svc_auth.creer_access_token(u.id), "refresh": svc_auth.creer_refresh_token(u.id)}
              for p, u in membres.items()}
    print(json.dumps({"potager_id": potager.id, "jetons": jetons}, ensure_ascii=False))
