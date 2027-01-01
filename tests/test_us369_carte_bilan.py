"""[US-369] Carte bilan d'une culture : la part serveur (où le lot a été planté ailleurs, CA3).

Le rendu (frise, entonnoir, récolte, carnet) est testé côté frontend (`carteBilan.test.js`)."""
from datetime import date

from app.services import bilan_saison as svc_bilan
from tests.test_us366_bilan_saison import (  # noqa: F401  (fixtures et aides partagées)
    db, patisson, _par_parcelle, LU_LE,
)


def test_ca3_entonnoir_dit_ou_le_lot_a_ete_plante_ailleurs(db, patisson):
    g = patisson
    cultures = svc_bilan.cultures_de_saison(db, g.ctx, 2026, LU_LE)
    centrale = _par_parcelle(cultures, g.centrale)
    p17 = _par_parcelle(cultures, g.p17)
    assert centrale["pepiniere"]["ailleurs"] == [
        {"parcelle_id": g.p17.id, "parcelle": g.p17.nom, "pieds": 3}]
    assert p17["pepiniere"]["ailleurs"] == [
        {"parcelle_id": g.centrale.id, "parcelle": g.centrale.nom, "pieds": 4}]


def test_ca3_pas_de_pepiniere_sans_lot(db, patisson):
    cultures = svc_bilan.cultures_de_saison(db, patisson.ctx, 2026, LU_LE)
    assert all(c["pepiniere"] is None or "ailleurs" in c["pepiniere"] for c in cultures)


def test_ca3_tous_les_lots_d_origine_de_la_parcelle(db, patisson):
    """La carte dit les mêmes lots d'origine que la fiche commune (`_lots_d_origine`)."""
    cultures = svc_bilan.cultures_de_saison(db, patisson.ctx, 2026, LU_LE)
    for c in cultures:
        carte = svc_bilan.culture_de_saison(db, patisson.ctx, c["id"], LU_LE)
        attendu = [c["pepiniere"]["numero_lot"]] if c.get("pepiniere") else []
        assert [x["numero_lot"] for x in carte["lots_d_origine"]] == attendu
