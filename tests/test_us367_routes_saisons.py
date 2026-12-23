"""[US-367] Routes /saisons : adaptateurs minces du service bilan_saison (US-366)."""
from datetime import date

import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch

from app.services import potagers as svc_potagers
from tests.test_us366_bilan_saison import (  # noqa: F401  (fixtures et aides partagées)
    db, patisson, _potager,
)


@pytest.fixture
def client(db, patisson):
    from app.api.main import app, get_current_user_ctx
    app.dependency_overrides[get_current_user_ctx] = lambda: patisson.ctx
    with patch("app.api.main.SessionLocal", return_value=db), patch.object(db, "close", lambda: None):
        with TestClient(app) as c:
            yield c
    app.dependency_overrides.pop(get_current_user_ctx, None)


REF = "date_ref=2026-12-15"


def test_ca1_saisons_avec_resume(client):
    r = client.get(f"/saisons?{REF}")
    assert r.status_code == 200
    saisons = r.json()["saisons"]
    s2026 = next(s for s in saisons if s["saison"] == 2026)
    assert s2026["nb_cultures"] == 2
    assert set(s2026["par_statut"]) == {"en_cours", "a_clore", "terminee", "vivace"}
    assert s2026["kg_recoltes"] == 2.0


def test_ca2_saison_synthese_et_cultures(client):
    r = client.get(f"/saisons/2026?{REF}")
    assert r.status_code == 200
    corps = r.json()
    assert corps["synthese"]["saison"] == 2026
    assert len(corps["cultures"]) == 2


def test_ca2_filtre_statut_a_clore_rend_la_parcelle_17(client, patisson):
    r = client.get(f"/saisons/2026?{REF}&statut=a_clore")
    assert r.status_code == 200
    cultures = r.json()["cultures"]
    assert [c["parcelle_id"] for c in cultures] == [patisson.p17.id]


def test_ca2_filtres_parcelle_culture_famille(client, patisson):
    r = client.get(f"/saisons/2026?{REF}&parcelle_id={patisson.centrale.id}")
    assert [c["parcelle_id"] for c in r.json()["cultures"]] == [patisson.centrale.id]
    assert len(client.get(f"/saisons/2026?{REF}&culture=pâtisson").json()["cultures"]) == 2
    assert client.get(f"/saisons/2026?{REF}&culture=tomate").json()["cultures"] == []
    famille = client.get(f"/saisons/2026?{REF}").json()["cultures"][0]["famille"]
    if famille:
        assert len(client.get(f"/saisons/2026?{REF}&famille={famille}").json()["cultures"]) == 2


def test_ca2_statut_inconnu_422(client):
    assert client.get(f"/saisons/2026?{REF}&statut=nimporte").status_code == 422


def test_ca3_culture_de_saison_avec_gestes_et_rattachement(client, patisson):
    cultures = client.get(f"/saisons/2026?{REF}").json()["cultures"]
    cid = next(c["id"] for c in cultures if c["parcelle_id"] == patisson.p17.id)
    r = client.get(f"/saisons/2026/cultures/{cid}?{REF}")
    assert r.status_code == 200
    corps = r.json()
    assert corps["id"] == cid and corps["etapes"] is not None
    assert corps["gestes"] and all("rattachement" in g for g in corps["gestes"])


def test_ca5_culture_inconnue_ou_autre_saison_404(client, patisson):
    assert client.get(f"/saisons/2026/cultures/999-999?{REF}").status_code == 404
    assert client.get(f"/saisons/2026/cultures/abc?{REF}").status_code == 404
    cid = client.get(f"/saisons/2026?{REF}").json()["cultures"][0]["id"]
    assert client.get(f"/saisons/2019/cultures/{cid}?{REF}").status_code == 404


def test_ca5_annee_sans_geste_synthese_vide(client):
    r = client.get(f"/saisons/2010?{REF}")
    assert r.status_code == 200
    assert r.json()["cultures"] == [] and r.json()["synthese"]["nb_cultures"] == 0


def test_ca4_date_ref_recule_la_lecture(client):
    r = client.get("/saisons/2026?date_ref=2026-05-10")
    assert r.status_code == 200
    assert r.json()["synthese"]["date_ref"] == "2026-05-10"
    assert r.json()["synthese"]["kg_recoltes"] == 0


def test_ca4_potager_d_un_autre_jardinier_404(client, db):
    autre = _potager(db, "autre@example.com")
    for url in (f"/saisons?potager_id={autre.potager_id}",
                f"/saisons/2026?potager_id={autre.potager_id}",
                f"/saisons/2026/cultures/1-1?potager_id={autre.potager_id}"):
        assert client.get(url).status_code == 404


def test_ca4_potager_id_propre_accepte(client, patisson):
    assert client.get(f"/saisons/2026?{REF}&potager_id={patisson.ctx.potager_id}").status_code == 200
