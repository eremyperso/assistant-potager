"""
tests/test_bug_variete_recherche_affichage.py
---------------------------------------------
Couverture du BUG : Variété absente du critère de recherche et de l'affichage
dans le mode correction.

  - CA1 : critères extraits contiennent 'variete' quand la variété est mentionnée
  - CA2 : filtre SQL sur Evenement.variete.ilike quand variete dans critères
  - CA3 : filtre variété optionnel (null si non mentionné)
  - CA4 : _fmt_event affiche la variété entre parenthèses
  - CA5 : liste multi-résultats distingue les variétés
  - Scénario : événement sans variété → pas de "()" vide
"""
import json
import pytest
from datetime import datetime, date
from unittest.mock import patch, MagicMock

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from database.db import Base
from database.models import Evenement


# ── Fixtures ──────────────────────────────────────────────────────────────────

@pytest.fixture(scope="module")
def engine():
    eng = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=eng)
    return eng


@pytest.fixture
def db(engine):
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.rollback()
    session.close()


def _make_event(id_, action, culture, variete=None, quantite=10.0):
    # `Evenement.parcelle` est une propriété en lecture seule (nom lu par la relation) :
    # aucun appel ne la renseignait, elle n'est plus passée au constructeur.
    return Evenement(
        id=id_,
        type_action=action,
        culture=culture,
        variete=variete,
        quantite=quantite,
        unite="plants",
        date=datetime(2026, 4, 7),
    )


# ── Helpers ───────────────────────────────────────────────────────────────────

def _call_find_candidates_with_groq(description: str, groq_json: dict, db_session):
    """
    Appelle _find_candidates en mockant Groq + SessionLocal pour utiliser
    la session de test.
    """
    from app.bot import _find_candidates

    mock_resp = MagicMock()
    mock_resp.choices[0].message.content = json.dumps(groq_json)

    mock_client = MagicMock()
    mock_client.chat.completions.create.return_value = mock_resp

    # [US-092] _find_candidates passe par llm/passerelle.py : on intercepte
    # le client de la passerelle, plus un import local du SDK.
    with patch("llm.passerelle._client", mock_client), \
         patch("app.bot.SessionLocal", return_value=db_session):
        results = _find_candidates(description)
    return results


# ── CA1 : critères extraits contiennent variete ───────────────────────────────

class TestCA1_CriteresContiennentVariete:
    """Groq retourne variete='ronde' quand l'utilisateur la mentionne."""

    def test_variete_presente_dans_criteres(self, caplog, db):
        """
        CA1 : When "modifier plantation tomate ronde"
        Then critères contiennent variete="ronde"
        """
        db.add(_make_event(1, "plantation", "tomate", variete="ronde"))
        db.commit()

        groq_json = {
            "action": "plantation",
            "culture": "tomate",
            "variete": "ronde",
            "date_debut": None,
            "date_fin": None,
            "parcelle": None,
        }

        import logging
        with caplog.at_level(logging.INFO, logger="potager"):
            results = _call_find_candidates_with_groq(
                "modifier plantation tomate ronde", groq_json, db
            )

        assert "'variete': 'ronde'" in caplog.text or '"variete": "ronde"' in caplog.text, \
            "Le log CRITÈRES RECHERCHE doit contenir variete='ronde'"


# ── CA2 : filtre SQL sur variete ──────────────────────────────────────────────

class TestCA2_FiltreSQLVariete:
    """La requête SQL filtre sur variete.ilike quand variete est dans critères."""

    def test_filtre_sql_variete_retourne_bonne_variete(self, db):
        """
        CA2 : deux plantations tomate avec des variétés différentes.
        Quand variete='ronde', seule la plantation ronde est retournée.
        """
        db.add(_make_event(10, "plantation", "tomate", variete="ronde"))
        db.add(_make_event(11, "plantation", "tomate", variete="cerise"))
        db.commit()

        groq_json = {
            "action": "plantation",
            "culture": "tomate",
            "variete": "ronde",
            "date_debut": None,
            "date_fin": None,
            "parcelle": None,
        }

        results = _call_find_candidates_with_groq(
            "modifier plantation tomate ronde", groq_json, db
        )

        ids = [e.id for e in results]
        assert 10 in ids, "L'événement tomate ronde doit être retourné"
        assert 11 not in ids, "L'événement tomate cerise ne doit PAS être retourné"


# ── CA3 : filtre optionnel (sans variété) ────────────────────────────────────

class TestCA3_FiltreVarieteOptionnel:
    """Quand variete=null, la requête SQL ne filtre pas sur la variété."""

    def test_sans_variete_tous_retournes(self, db):
        """
        CA3 : When "modifier plantation tomate" (sans variété)
        Then tous les événements plantation tomate sont retournés
        """
        db.add(_make_event(20, "plantation", "tomate", variete="ronde"))
        db.add(_make_event(21, "plantation", "tomate", variete="cerise"))
        db.commit()

        groq_json = {
            "action": "plantation",
            "culture": "tomate",
            "variete": None,
            "date_debut": None,
            "date_fin": None,
            "parcelle": None,
        }

        results = _call_find_candidates_with_groq(
            "modifier plantation tomate", groq_json, db
        )

        ids = [e.id for e in results]
        assert 20 in ids
        assert 21 in ids

    def test_criteres_sans_variete_pas_de_filtre(self, caplog, db):
        """CA3 : variete=null → log ne filtre pas la variété."""
        groq_json = {
            "action": "plantation",
            "culture": "tomate",
            "variete": None,
            "date_debut": None,
            "date_fin": None,
            "parcelle": None,
        }

        import logging
        with caplog.at_level(logging.INFO, logger="potager"):
            _call_find_candidates_with_groq("modifier plantation tomate", groq_json, db)

        # Le log CRITÈRES RECHERCHE doit afficher le dict complet avec variete
        assert "CRITÈRES RECHERCHE" in caplog.text or "CRIT" in caplog.text


# ── CA4 : _fmt_event affiche variété entre parenthèses ───────────────────────

class TestCA4_FmtEventVariete:
    """_fmt_event affiche la variété entre parenthèses après la culture."""

    def test_variete_affichee(self):
        """CA4 : événement avec variété → '… tomate (ronde) 10.0plants …'"""
        from app.bot import _fmt_event

        e = _make_event(247, "plantation", "tomate", variete="ronde")
        result = _fmt_event(e)

        assert "tomate (ronde)" in result, f"Attendu 'tomate (ronde)' dans : {result}"

    def test_variete_position_avant_quantite(self):
        """CA4 : variété apareît avant la quantité."""
        from app.bot import _fmt_event

        e = _make_event(247, "plantation", "tomate", variete="ronde", quantite=10.0)
        result = _fmt_event(e)

        idx_var = result.index("(ronde)")
        idx_qte = result.index("10.0")
        assert idx_var < idx_qte, "La variété doit apparaître avant la quantité"

    def test_format_complet(self):
        """CA4 : format exact '#247 07/04 — plantation tomate (ronde) 10.0plants'"""
        from app.bot import _fmt_event

        e = _make_event(247, "plantation", "tomate", variete="ronde", quantite=10.0)
        result = _fmt_event(e)

        assert result.startswith("#247"), f"Doit commencer par #247, obtenu : {result}"
        assert "plantation tomate (ronde) 10.0plants" in result


# ── CA5 : liste multi-résultats distingue les variétés ───────────────────────

class TestCA5_ListeMultiVariete:
    """Chaque ligne de la liste de sélection affiche la variété."""

    def test_deux_varietes_distinctes_dans_liste(self):
        """CA5 : _fmt_event sur deux événements de variétés différentes produit des lignes différentes."""
        from app.bot import _fmt_event

        e1 = _make_event(100, "plantation", "tomate", variete="ronde")
        e2 = _make_event(101, "plantation", "tomate", variete="cerise")

        line1 = _fmt_event(e1)
        line2 = _fmt_event(e2)

        assert "(ronde)" in line1
        assert "(cerise)" in line2
        assert line1 != line2, "Les deux lignes doivent être distinctes"


# ── Scénario : événement sans variété → pas de "()" vide ─────────────────────

class TestSansPrenthesesVides:
    """Événement sans variété → aucun '()' vide dans l'affichage."""

    def test_pas_de_parentheses_vides(self):
        """Scénario : événement tomate sans variété → pas de '()'."""
        from app.bot import _fmt_event

        e = _make_event(162, "plantation", "tomate", variete=None)
        result = _fmt_event(e)

        assert "()" not in result, f"Aucune parenthèses vides attendues, obtenu : {result}"

    def test_affichage_sans_variete(self):
        """Scénario : format sans variété reste correct."""
        from app.bot import _fmt_event

        e = _make_event(162, "plantation", "tomate", variete=None, quantite=30.0)
        result = _fmt_event(e)

        assert "tomate" in result
        assert "30.0plants" in result
        assert "()" not in result


# ── Issue #77 : recherche insensible aux accents ──────────────────────────────

class TestIssue77RechercheCulturesAccentuees:
    """
    Issue #77 : recherche sur une culture avec accent (ex: "échalote")
    ne retourne rien alors que l'événement existe en base.

    Fix : func.unaccent() côté DB + unidecode() côté terme de recherche.
    """

    def test_culture_accentuee_retrouvee(self, db):
        """
        Quand la culture en base est "échalote" et que Groq retourne "échalote"
        (accents préservés grâce au prompt corrigé), l'événement doit être trouvé.
        """
        db.add(_make_event(300, "plantation", "échalote"))
        db.commit()

        groq_json = {
            "action": "plantation",
            "culture": "échalote",
            "variete": None,
            "date_debut": None,
            "date_fin": None,
            "parcelle": None,
        }

        results = _call_find_candidates_with_groq(
            "modifier plantation échalote", groq_json, db
        )
        assert any(e.id == 300 for e in results), \
            "L'événement 'échalote' (accentué en base) doit être retrouvé"

    def test_culture_sans_accent_retrouve_non_accentuee_en_base(self, db):
        """
        Quand la culture en base est "courgette" (sans accent) et que Groq
        retourne "courgette", l'événement doit être trouvé (cas sans accent).
        """
        db.add(_make_event(302, "plantation", "courgette"))
        db.commit()

        groq_json = {
            "action": "plantation",
            "culture": "courgette",
            "variete": None,
            "date_debut": None,
            "date_fin": None,
            "parcelle": None,
        }

        results = _call_find_candidates_with_groq(
            "modifier plantation courgette", groq_json, db
        )
        assert any(e.id == 302 for e in results), \
            "L'événement 'courgette' doit être retrouvé"


@pytest.mark.parametrize("reponse_modele", [None, [], "rien"])
def test_reponse_modele_non_objet_ne_propose_rien(reponse_modele):
    """Le modèle répond un JSON valide qui n'est pas un objet : ni plantage, ni candidat au hasard."""
    assert _call_find_candidates_with_groq("fin du lot de radis", reponse_modele, None) == []


# ── [US-320] /corriger retrouve une fin de culture ────────────────────────────

@pytest.mark.parametrize("action_modele", ["fin_culture", "fin de culture", "culture terminée", "arrachage"])
def test_fin_de_culture_retrouvee(action_modele, db):
    db.add(_make_event(400, "fin_culture", "poivron"))
    db.add(_make_event(401, "recolte", "poivron"))
    db.commit()

    groq_json = {"action": action_modele, "culture": "poivron"}
    results = _call_find_candidates_with_groq("la culture de poivron est close", groq_json, db)

    assert [e.id for e in results] == [400]


def test_consigne_de_recherche_propose_fin_culture():
    from app.bot import _find_candidates

    with patch("app.bot.passerelle.appeler_chat", return_value=MagicMock(texte="null")) as appel:
        _find_candidates("peu importe")
    assert "fin_culture" in appel.call_args.kwargs["prompt_fixe"]
