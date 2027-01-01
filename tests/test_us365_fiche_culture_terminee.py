"""
tests/test_us365_fiche_culture_terminee.py — [US-365] La fiche d'une culture terminée
-------------------------------------------------------------------------------------
Côté serveur : à quelle culture de saison appartient un geste (`/historique?series=true`)
et le suivi de cette culture, en place ou terminée (`/plan/suivi?serie_id=`). L'état
« Terminée » de la fiche se teste côté frontend (`us365_fiche_terminee.test.js`).
"""
from datetime import date, datetime
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.services import auth as svc_auth
from app.services import culture_de_saison as svc_saison
from app.services import potagers as svc_potagers
from app.services.context import TenantContext
from database.db import Base
from database.models import CultureConfig, Evenement
from utils.parcelles import create_parcelle

LU_LE = date(2026, 12, 15)


@pytest.fixture
def _engine():
    engine = create_engine(
        "sqlite:///:memory:", connect_args={"check_same_thread": False}, poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    yield engine
    engine.dispose()


@pytest.fixture
def client(_engine, monkeypatch):
    from app.api import main
    monkeypatch.setattr(main, "SessionLocal", sessionmaker(bind=_engine))
    main.app.state.limiter.reset()
    with TestClient(main.app) as c:
        yield c


@pytest.fixture
def db(_engine):
    session = sessionmaker(bind=_engine)()
    yield session
    session.close()


def _potager(db, email="jardinier@example.com"):
    user = svc_auth.inscrire_utilisateur(db, email, "motdepasse123")
    potager = svc_potagers.creer_potager(db, user.id, "Potager de test")
    return user, potager, TenantContext(user_id=user.id, potager_id=potager.id, role="owner")


def _headers(user):
    return {"Authorization": f"Bearer {svc_auth.creer_access_token(user.id)}"}


def _geste(db, potager, action, jour, culture="pâtisson", parcelle=None, **champs) -> Evenement:
    if action in ("plantation", "fin_culture"):
        champs.setdefault("unite", "plants")
    e = Evenement(
        potager_id=potager.id, type_action=action, culture=culture,
        parcelle_id=parcelle.id if parcelle is not None else None,
        date=datetime.combine(jour, datetime.min.time()).replace(hour=9), **champs,
    )
    db.add(e)
    db.commit()
    return e


@pytest.fixture
def patissons(db):
    """Gherkin : terminé le 13/12 sur la planche centrale, un autre en place sur la parcelle 17."""
    user, potager, ctx = _potager(db)
    # Une reproductrice : la cueillette au kilo laisse ses pieds en place (US-402 / CA15).
    db.add(CultureConfig(nom="pâtisson", type_organe_recolte="reproducteur"))
    centrale = create_parcelle(db, "planche centrale", potager_id=potager.id)
    autre = create_parcelle(db, "parcelle 17", potager_id=potager.id)
    g = SimpleNamespace(user=user, potager=potager, ctx=ctx, centrale=centrale, autre=autre)
    g.plantation = _geste(db, potager, "plantation", date(2026, 5, 20), parcelle=centrale, quantite=4)
    g.recolte = _geste(db, potager, "recolte", date(2026, 8, 14), parcelle=centrale, quantite=2, unite="kg")
    g.note = _geste(db, potager, "observation", date(2026, 8, 15), parcelle=centrale,
                    commentaire="un vrai régal farci")
    g.arrosage = _geste(db, potager, "arrosage", date(2026, 7, 1), parcelle=centrale)
    g.fin = _geste(db, potager, "fin_culture", date(2026, 12, 13), parcelle=centrale, quantite=4)
    g.plantation_17 = _geste(db, potager, "plantation", date(2026, 6, 2), parcelle=autre, quantite=2)
    g.recolte_17 = _geste(db, potager, "recolte", date(2026, 9, 3), parcelle=autre, quantite=1, unite="kg")
    return g


def _suivi(db, g, origine=None, jour=LU_LE):
    origine = origine or g.plantation
    return svc_saison.suivi_serie(db, g.ctx, origine.id, date_ref=jour)


# ── CA2 : le geste ouvre SA culture ──────────────────────────────────────────

def test_ca2_chaque_geste_va_a_sa_culture(db, patissons):
    g = patissons
    gestes = [g.plantation, g.recolte, g.note, g.arrosage, g.fin, g.plantation_17, g.recolte_17]
    cles = svc_saison.series_des_evenements(db, g.ctx, gestes, LU_LE)
    ici, la = (g.plantation.id, g.centrale.id), (g.plantation_17.id, g.autre.id)
    assert [cles[e.id] for e in gestes] == [ici, ici, ici, ici, ici, la, la]


def test_ca2_le_lien_ecrit_prime_sur_la_date(db):
    """[US-364] Deux séries sur la même ligne : la récolte liée va à la seconde."""
    _, potager, ctx = _potager(db)
    p = create_parcelle(db, "planche", potager_id=potager.id)
    premiere = _geste(db, potager, "plantation", date(2026, 4, 1), "salade", p, quantite=6)
    seconde = _geste(db, potager, "plantation", date(2026, 6, 1), "salade", p, quantite=6)
    liee = _geste(db, potager, "recolte", date(2026, 7, 1), "salade", p, quantite=1, unite="kg",
                  source_evenement_ids=str(seconde.id))
    libre = _geste(db, potager, "recolte", date(2026, 7, 2), "salade", p, quantite=1, unite="kg")
    cles = svc_saison.series_des_evenements(db, ctx, [liee, libre], LU_LE)
    assert cles[liee.id] == (seconde.id, p.id)
    assert cles[libre.id] == (premiere.id, p.id)


def test_ca2_soin_lie_va_a_sa_seule_serie(db):
    _, potager, ctx = _potager(db)
    p = create_parcelle(db, "planche", potager_id=potager.id)
    _geste(db, potager, "plantation", date(2026, 4, 1), "salade", p, quantite=6)
    seconde = _geste(db, potager, "plantation", date(2026, 6, 1), "salade", p, quantite=6)
    soin = _geste(db, potager, "paillage", date(2026, 7, 1), "salade", p,
                  source_evenement_ids=str(seconde.id))
    lecture = svc_saison.lire_saisons(db, ctx, ["salade"], LU_LE)
    assert lecture.appartenance[soin.id] == [(seconde.id, p.id)]


def test_ca2_une_fin_separe_deux_cultures_de_la_meme_ligne(db):
    """Replantée après une fin : les gestes d'après vont à la nouvelle culture."""
    _, potager, ctx = _potager(db)
    p = create_parcelle(db, "planche", potager_id=potager.id)
    avant = _geste(db, potager, "plantation", date(2026, 3, 1), "courgette", p, quantite=3)
    fin = _geste(db, potager, "fin_culture", date(2026, 6, 1), "courgette", p, quantite=3)
    apres = _geste(db, potager, "plantation", date(2026, 7, 1), "courgette", p, quantite=2)
    recolte = _geste(db, potager, "recolte", date(2026, 9, 1), "courgette", p, quantite=1, unite="kg")
    perte = _geste(db, potager, "perte", date(2026, 9, 2), "courgette", p, quantite=1)
    cles = svc_saison.series_des_evenements(db, ctx, [fin, recolte, perte], LU_LE)
    assert cles == {fin.id: (avant.id, p.id), recolte.id: (apres.id, p.id), perte.id: (apres.id, p.id)}


def test_ca2_fin_qui_cite_ses_series(db):
    _, potager, ctx = _potager(db)
    p = create_parcelle(db, "planche", potager_id=potager.id)
    a = _geste(db, potager, "plantation", date(2026, 4, 1), "salade", p, quantite=6)
    b = _geste(db, potager, "plantation", date(2026, 6, 1), "salade", p, quantite=6)
    _geste(db, potager, "fin_culture", date(2026, 9, 1), "salade", p, quantite=12,
           source_evenement_ids=f"{a.id};{b.id}")
    for origine in (a, b):
        s = svc_saison.suivi_serie(db, ctx, origine.id, date_ref=LU_LE)
        assert s["terminee_le"] == "2026-09-01"


def test_ca2_geste_sans_culture_de_saison(db, patissons):
    g = patissons
    orphelin = _geste(db, g.potager, "recolte", date(2026, 8, 1), "courge", quantite=1, unite="kg")
    sans_culture = _geste(db, g.potager, "arrosage", date(2026, 8, 1), None, g.centrale)
    assert svc_saison.series_des_evenements(db, g.ctx, [orphelin, sans_culture], LU_LE) == {}
    assert svc_saison.series_des_evenements(db, g.ctx, [sans_culture], LU_LE) == {}


# ── CA1, CA3 : le suivi d'une culture terminée ───────────────────────────────

def test_ca3_culture_terminee_avec_etapes_et_parcelle(db, patissons):
    s = _suivi(db, patissons)
    assert s["en_place"] is False
    assert s["terminee_le"] == "2026-12-13"
    assert s["parcelle"] == "planche centrale"
    assert s["etapes"]["etape"] == "terminee"
    assert s["etapes"]["a_liberer"] is False
    assert [(e["code"], e["statut"]) for e in s["etapes"]["etapes"]] == [
        ("plantee", "validee"), ("en_recolte", "validee"), ("terminee", "validee"),
    ]
    assert s["recolte"] == {"quantite": 2.0, "unite": "kg"}


def test_ca1_culture_en_place_par_sa_serie(db, patissons):
    s = _suivi(db, patissons, patissons.plantation_17)
    assert s["en_place"] is True and s["terminee_le"] is None
    assert s["parcelle"] == "parcelle 17" and s["quantite"] == 2


def test_ca1_serie_inconnue_ou_d_un_autre_potager(db, patissons):
    _, _, voisin = _potager(db, "voisin@example.com")
    with pytest.raises(LookupError):
        svc_saison.suivi_serie(db, voisin, patissons.plantation.id, date_ref=LU_LE)
    with pytest.raises(LookupError):
        svc_saison.suivi_serie(db, patissons.ctx, 999_999, date_ref=LU_LE)


def test_ca1_parcelle_qui_n_est_pas_celle_de_la_serie(db, patissons):
    with pytest.raises(LookupError):
        svc_saison.suivi_serie(db, patissons.ctx, patissons.plantation.id, patissons.autre.id, LU_LE)


def test_ca3_culture_soldee_sans_fin(db):
    """Tout perdu, sans fin de culture : terminée au jour du dernier geste, à libérer."""
    _, potager, ctx = _potager(db)
    p = create_parcelle(db, "planche", potager_id=potager.id)
    o = _geste(db, potager, "plantation", date(2026, 9, 1), "chou", p, quantite=3)
    _geste(db, potager, "perte", date(2026, 11, 20), "chou", p, quantite=3, unite="plants")
    s = svc_saison.suivi_serie(db, ctx, o.id, date_ref=LU_LE)
    assert s["en_place"] is False and s["terminee_le"] == "2026-11-20"
    assert s["etapes"]["etape"] == "terminee" and s["etapes"]["a_liberer"] is True


def test_recolte_en_pieces(db):
    _, potager, ctx = _potager(db)
    p = create_parcelle(db, "planche", potager_id=potager.id)
    o = _geste(db, potager, "plantation", date(2026, 5, 1), "courge", p, quantite=2)
    _geste(db, potager, "recolte", date(2026, 9, 1), "courge", p, quantite=5, unite="pièces")
    _geste(db, potager, "fin_culture", date(2026, 10, 1), "courge", p, quantite=2)
    assert svc_saison.suivi_serie(db, ctx, o.id, date_ref=LU_LE)["recolte"] == {"quantite": 5.0, "unite": "pièces"}


# ── CA4 : le carnet de la culture de saison ──────────────────────────────────

def test_ca4_carnet_complet_et_rien_d_une_autre_parcelle(db, patissons):
    g = patissons
    carnet = _suivi(db, g)["carnet"]
    assert [e.id for e in carnet] == [g.fin.id, g.note.id, g.recolte.id, g.arrosage.id, g.plantation.id]


def test_ca4_le_carnet_remonte_au_semis_et_aux_godets(db):
    _, potager, ctx = _potager(db)
    serre = create_parcelle(db, "serre", potager_id=potager.id)
    serre.est_pepiniere = True
    p = create_parcelle(db, "planche", potager_id=potager.id)
    db.commit()
    semis = _geste(db, potager, "semis", date(2026, 3, 1), "tomate", serre, quantite=20, unite="graines",
                   numero_lot=7)
    levee = _geste(db, potager, "levee", date(2026, 3, 12), "tomate", serre, origine_graines_id=semis.id)
    godet = _geste(db, potager, "mise_en_godet", date(2026, 4, 1), "tomate", serre, nb_plants_godets=8,
                   origine_graines_id=semis.id)
    plantation = _geste(db, potager, "plantation", date(2026, 5, 15), "tomate", p, quantite=6,
                        source_evenement_ids=str(godet.id))
    _geste(db, potager, "fin_culture", date(2026, 10, 30), "tomate", p, quantite=6)
    s = svc_saison.suivi_serie(db, ctx, semis.id, date_ref=LU_LE)
    assert {semis.id, levee.id, godet.id, plantation.id} <= {e.id for e in s["carnet"]}
    assert s["origine"]["type"] == "pepiniere" and s["origine"]["numero_lot"] == 7


def test_semis_de_pepiniere_non_plante_n_est_pas_une_culture_de_saison(db):
    _, potager, ctx = _potager(db)
    serre = create_parcelle(db, "serre", potager_id=potager.id)
    serre.est_pepiniere = True
    db.commit()
    semis = _geste(db, potager, "semis", date(2026, 11, 1), "laitue", serre, quantite=20, unite="graines")
    assert svc_saison.series_des_evenements(db, ctx, [semis], LU_LE) == {}


# ── CA5 : jamais placée ──────────────────────────────────────────────────────

def test_ca5_culture_jamais_placee_sans_serie(db):
    _, potager, ctx = _potager(db)
    plantation = _geste(db, potager, "plantation", date(2026, 5, 1), "basilic", quantite=3)
    assert svc_saison.series_des_evenements(db, ctx, [plantation], LU_LE) == {}


# ── CA6 : la règle des temps ─────────────────────────────────────────────────

def test_ca6_en_cours_a_une_date_passee(db, patissons):
    s = _suivi(db, patissons, jour=date(2026, 9, 1))
    assert s["en_place"] is True and s["terminee_le"] is None
    assert s["etapes"]["etape"] == "en_recolte"
    assert patissons.fin.id not in {e.id for e in s["carnet"]}


def test_ca6_terminee_le_jour_meme_de_la_fin(db, patissons):
    s = _suivi(db, patissons, jour=date(2026, 12, 13))
    assert s["en_place"] is False and s["terminee_le"] == "2026-12-13"


def test_ca6_avant_la_plantation(db, patissons):
    with pytest.raises(LookupError):
        _suivi(db, patissons, jour=date(2026, 4, 1))


def test_deux_series_sur_une_ligne_recolte_cumulee_de_la_sienne(db):
    _, potager, ctx = _potager(db)
    p = create_parcelle(db, "planche", potager_id=potager.id)
    _geste(db, potager, "plantation", date(2026, 4, 1), "tomate", p, quantite=6)
    b = _geste(db, potager, "plantation", date(2026, 6, 1), "tomate", p, quantite=6)
    _geste(db, potager, "recolte", date(2026, 8, 1), "tomate", p, quantite=3, unite="kg",
           source_evenement_ids=str(b.id))
    s = svc_saison.suivi_serie(db, ctx, b.id, date_ref=LU_LE)
    assert s["en_place"] is True
    assert s["recolte"] == {"quantite": 3.0, "unite": "kg"}
    assert s["etapes"]["serie_id"] == b.id


# ── API ──────────────────────────────────────────────────────────────────────

def test_api_gherkin_la_recolte_du_14_aout_ouvre_le_patisson_termine(client, patissons):
    g = patissons
    h = _headers(g.user)
    r = client.get("/historique", params={"series": "true", "date_ref": LU_LE.isoformat()}, headers=h)
    assert r.status_code == 200, r.text
    geste = next(e for e in r.json()["evenements"] if e["id"] == g.recolte.id)
    assert geste["serie_id"] == g.plantation.id and geste["serie_parcelle_id"] == g.centrale.id

    r = client.get("/plan/suivi", headers=h, params={
        "serie_id": geste["serie_id"], "parcelle_id": geste["serie_parcelle_id"], "date_ref": LU_LE.isoformat(),
    })
    assert r.status_code == 200, r.text
    s = r.json()
    assert s["terminee_le"] == "2026-12-13" and s["parcelle"] == "planche centrale"
    carnet = {e["id"]: e for e in s["carnet"]}
    assert carnet[g.recolte.id]["quantite"] == 2
    assert carnet[g.note.id]["commentaire"] == "un vrai régal farci"
    assert g.recolte_17.id not in carnet


def test_api_historique_inchange_sans_series(client, patissons):
    r = client.get("/historique", headers=_headers(patissons.user))
    assert r.status_code == 200
    assert all("serie_id" not in e for e in r.json()["evenements"])


def test_api_serie_introuvable_404(client, patissons):
    r = client.get("/plan/suivi", params={"serie_id": 999_999}, headers=_headers(patissons.user))
    assert r.status_code == 404


def test_api_culture_sans_parcelle_reste_422(client, patissons):
    r = client.get("/plan/suivi", params={"culture": "pâtisson"}, headers=_headers(patissons.user))
    assert r.status_code == 422
