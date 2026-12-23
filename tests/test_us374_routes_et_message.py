"""[US-374] Les routes de la clôture et le lien du message de novembre."""
from datetime import datetime
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from app.services.compagnon import redaction_signal
from app.services.context import TenantContext
from database.models import Evenement
from tests.test_us374_cloture_saison import CTX, _geste, _gherkin, db  # noqa: F401  (fixtures et aides partagées)

REF = "date_ref=2026-12-15"


@pytest.fixture
def client(db):
    from app.api.main import app, get_current_user_ctx
    contexte = {"ctx": CTX}
    app.dependency_overrides[get_current_user_ctx] = lambda: contexte["ctx"]
    with patch("app.api.main.SessionLocal", return_value=db), patch.object(db, "close", lambda: None), \
            patch("app.api.main._ctx_saisons", lambda _db, ctx, _p: ctx):
        with TestClient(app) as c:
            c.contexte = contexte
            yield c
    app.dependency_overrides.pop(get_current_user_ctx, None)


def test_us374_routes_revue_ecarter_clore(db, client):
    _gherkin(db)
    revue = client.get(f"/saisons/cloture?{REF}")
    assert revue.status_code == 200, "déclarée avant /saisons/{annee}"
    ids = {c["culture"]: c["id"] for c in revue.json()["cultures"]}
    assert client.post(f"/saisons/cloture/ecarter?{REF}", json={"id": ids["pâtisson"]}).status_code == 204
    assert client.post("/saisons/cloture/reproposer", json={"id": ids["pâtisson"]}).status_code == 204
    assert len(client.get(f"/saisons/cloture?{REF}").json()["cultures"]) == 2
    assert client.post(f"/saisons/cloture/ecarter?{REF}", json={"id": ids["pâtisson"]}).status_code == 204
    assert client.post("/saisons/cloture/proposee").status_code == 204
    assert client.get(f"/saisons/cloture?{REF}").json()["deja_proposee"] is True
    r = client.post(f"/saisons/cloture?{REF}", json={"cultures": [{"id": ids["salade"], "date": "2026-09-20"}]})
    assert r.status_code == 200 and len(r.json()["closes"]) == 1 and not r.json()["refus"]


def test_us374_routes_refus(db, client):
    _gherkin(db)
    assert client.post("/saisons/cloture", json={"cultures": []}).status_code == 422
    assert client.post(f"/saisons/cloture/ecarter?{REF}", json={"id": "999-9"}).status_code == 404
    client.contexte["ctx"] = TenantContext(user_id=None, potager_id=1, role="lecteur")
    for chemin, corps in (("/saisons/cloture", {"cultures": [{"id": "1-1"}]}), ("/saisons/cloture/proposee", None)):
        assert client.post(chemin, json=corps).status_code == 403


def test_us374_route_date_de_fin(db, client):
    _geste(db, "plantation", "pâtisson", "2026-05-10", 4, "plants")
    _geste(db, "recolte", "pâtisson", "2026-08-14", 2, "kg")
    fin = _geste(db, "fin_culture", "pâtisson", "2026-12-13", 4, "plants")
    plantation = db.query(Evenement).filter(Evenement.type_action == "plantation").one()
    assert client.patch(f"/evenements/{plantation.id}/date-fin", json={"date": "2026-08-20"}).status_code == 404
    assert client.patch(f"/evenements/{fin.id}/date-fin", json={"date": "2026-08-01"}).status_code == 422
    r = client.patch(f"/evenements/{fin.id}/date-fin", json={"date": "2026-08-20"})
    assert r.status_code == 200 and r.json() == {"evenement_id": fin.id, "date": "2026-08-20"}
    assert db.query(Evenement).filter(Evenement.type_action == "fin_culture").count() == 1


def test_us374_ca7_le_message_de_novembre_porte_le_lien_de_la_revue():
    signal = redaction_signal.SignalARediger(
        theme="suivis", cle_unique="cloture:2026", expire_le=datetime(2026, 12, 31), donnees={"nb": 2})
    texte = redaction_signal.composer(
        [signal], CTX, maintenant=datetime(2026, 11, 5, 9), avec_modele=False).texte
    assert "vue=saison&revue=oui&potager=1" in texte
