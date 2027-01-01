"""
tests/test_liens_pwa.py — Chaque adresse écrite par le serveur est comprise par la PWA
=======================================================================================
Le serveur écrit des liens (`/?vue=…&parcelle=…`), la PWA les lit (`frontend/src/lib/intentions.js`,
`lireIntentionAdresse`). Chacun avait ses tests, personne ne vérifiait qu'ils s'accordaient : le 26/12/2026,
le lien « Statistiques » n'ouvrait rien et celui d'une parcelle perdait la parcelle, tests au vert.

Ici, les liens sont produits par le vrai code du serveur puis lus par le VRAI code de la PWA, exécuté par
Node (aucune dépendance npm). Sans Node sur la machine, ces tests sont ignorés, et le disent.
"""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import parse_qsl, urlsplit

import pytest

from app.services.capacites.commandes import ACTIONS_DANS_L_APPLICATION, ECRANS
from database.models import Parcelle
from tests.test_us290_serveur_mcp import _appeler, client, fabrique, jardin  # noqa: F401 — fixtures partagées
from tests.test_us292_geste_assistant_ia import _donnees, ecrivain, sans_telegram, sessions  # noqa: F401

FRONTEND = Path(__file__).resolve().parents[1] / "frontend" / "src"
NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(NODE is None, reason="Node absent : le code de la PWA ne peut pas être exécuté")

#: Ce que la PWA fait de chaque adresse : la vue et l'intention lues, et l'état de départ de Gaston.
_LECTEUR = """
import { readFileSync } from 'node:fs'
import { lireIntentionAdresse, vueRedirigee } from './lib/intentions.js'
import { etatInitial } from './lib/compagnon.js'
const liens = JSON.parse(readFileSync(0, 'utf8'))
const stockage = { getItem: () => null, setItem: () => {} }
console.log(JSON.stringify(liens.map((lien) => {
  const { pathname, search, searchParams } = new URL(lien)
  return {
    lue: lireIntentionAdresse({ pathname, search }),
    attendue: vueRedirigee(searchParams.get('vue')),
    gaston: etatInitial(stockage, search),
  }
})))
"""


def _lire_dans_la_pwa(liens: list[str]) -> list[dict]:
    """Les adresses passées au code de la PWA, toutes en un seul lancement de Node."""
    rendu = subprocess.run([NODE, "--input-type=module", "-e", _LECTEUR], cwd=FRONTEND, input=json.dumps(liens),
                           capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert rendu.returncode == 0, rendu.stderr
    return json.loads(rendu.stdout)


def _ecarts(liens: dict[str, str], potager_id: int) -> dict[str, str]:
    """Pour chaque lien mal compris : pourquoi. Une clé de l'adresse que la PWA écarte est un écart."""
    ecarts = {}
    for (nom, lien), pwa in zip(liens.items(), _lire_dans_la_pwa(list(liens.values()))):
        parametres = dict(parse_qsl(urlsplit(lien).query))
        parametres.pop("vue")
        assert parametres.pop("potager") == str(potager_id), lien
        lue = pwa["lue"]
        if lue is None:
            ecarts[nom] = f"écran non reconnu : {lien}"
        elif (lue["vue"], lue["potager"]) != (pwa["attendue"], potager_id):
            ecarts[nom] = f"mauvais écran ou mauvais potager : {lien} → {lue}"
        elif set(parametres) != set(lue["intention"] or {}):
            ecarts[nom] = f"contexte perdu : {lien} → {lue['intention']}"
    return ecarts


@pytest.fixture
def nord(fabrique, jardin):
    """Une parcelle au nom qui se code dans une adresse, parmi d'autres."""
    with fabrique() as db:
        lignes = [Parcelle(nom=nom, nom_normalise=norme, potager_id=jardin["mesanges"], actif=True)
                  for nom, norme in (("Sud", "sud"), ("Planche nord & été", "planchenord&ete"))]
        db.add_all(lignes)
        db.commit()
        return {"id": lignes[1].id, "nom": lignes[1].nom}


def _lien(client, jeton, **arguments) -> str:
    return _donnees(_appeler(client, jeton, "ouvrir_dans_l_application", arguments))["lien"]


def test_chaque_ecran_propose_s_ouvre(client, ecrivain, jardin):
    liens = {ecran: _lien(client, ecrivain, ecran=ecran) for ecran in ECRANS}
    assert _ecarts(liens, jardin["mesanges"]) == {}


def test_chaque_action_arrive_a_son_ecran(client, ecrivain, jardin, nord):
    """Les cartes en attente ouvrent Gaston, pas un écran : elles ont leur test."""
    liens = {action: _lien(client, ecrivain, action=action, **({"parcelle": nord["nom"]} if avec_parcelle else {}))
             for action, (ecran, avec_parcelle, _) in ACTIONS_DANS_L_APPLICATION.items() if ecran}
    assert _ecarts(liens, jardin["mesanges"]) == {}


@pytest.mark.parametrize("action", [a for a, (_, avec_parcelle, _f) in ACTIONS_DANS_L_APPLICATION.items() if avec_parcelle])
def test_la_bonne_parcelle_est_designee(client, ecrivain, nord, action):
    """Le Plan retrouve une parcelle par son identifiant ; le texte, lui, garde le nom."""
    donnees = _donnees(_appeler(client, ecrivain, "ouvrir_dans_l_application", {"action": action, "parcelle": nord["nom"]}))
    assert _lire_dans_la_pwa([donnees["lien"]])[0]["lue"]["intention"] == {"parcelle": nord["id"]}
    assert nord["nom"] in donnees["texte"]


def test_les_cartes_en_attente_ouvrent_gaston(client, ecrivain):
    assert _lire_dans_la_pwa([_lien(client, ecrivain, action="voir_cartes_en_attente")])[0]["gaston"] == "chat"


def test_les_liens_des_lots_et_de_la_saison():
    """Les autres liens profonds du serveur : pépinière (`lectures`), saison (`bilan_reponse`, bouton du bot)."""
    from app.bot.bilan import _lien as lien_du_bot
    from app.services.bilan_reponse import _lien as lien_de_saison
    from app.services.capacites.lectures import LIENS_DE_LOTS_MAX, _liens_vers_les_lots

    ctx = SimpleNamespace(potager_id=4)
    appel = SimpleNamespace(ctx=ctx)
    lots = [{"numero_lot": n} for n in range(1, LIENS_DE_LOTS_MAX + 2)]
    liens = {
        "un lot": _liens_vers_les_lots(appel, lots[:1])[0]["url"],
        "les lots": _liens_vers_les_lots(appel, lots)[0]["url"],
        "saison": lien_de_saison(ctx, annee="2026"),
        "carte bilan": lien_de_saison(ctx, bilan="12-3", annee="2026"),
        "revue": lien_de_saison(ctx, revue="oui", annee="2026"),
        "bouton du bot": lien_du_bot(ctx, {"id": "12-3", "annee": 2026}),
    }
    assert _ecarts(liens, 4) == {}
