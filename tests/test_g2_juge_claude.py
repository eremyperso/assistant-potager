"""Claude en juge de la mesure [G2, 26/12/2026] : l'appel, sans aucun appel réel."""
from types import SimpleNamespace

import pytest

from llm.passerelle import LLMIndisponibleError
from tools.jeu_evaluation import juge


class _Client:
    def __init__(self, stop="end_turn", erreur=None):
        self.recu, self.stop, self.erreur = None, stop, erreur
        self.messages = SimpleNamespace(create=self._create)

    def _create(self, **arguments):
        if self.erreur:
            raise self.erreur
        self.recu = arguments
        blocs = [SimpleNamespace(type="thinking", thinking=""), SimpleNamespace(type="text", text='{"utile": true}')]
        return SimpleNamespace(content=blocs, stop_reason=self.stop,
                               usage=SimpleNamespace(input_tokens=12, output_tokens=34))


def test_appel_du_juge_claude():
    client = _Client()
    texte, entree, sortie = juge.appeler_claude("claude-sonnet-5-5", "cle", client=client)("grille", "dialogue")
    assert (texte, entree, sortie) == ('{"utile": true}', 12, 34)
    assert client.recu["model"] == "claude-sonnet-5-5" and client.recu["system"] == "grille"
    assert client.recu["output_config"] == {"effort": "medium"}
    assert "temperature" not in client.recu


def test_reponse_coupee_ou_refusee_n_est_pas_lue():
    assert juge.appeler_claude("claude-sonnet-5-5", "cle", client=_Client(stop="max_tokens"))("g", "d")[0] == ""


def test_coupure_reseau_rendue_comme_la_passerelle():
    import anthropic
    erreur = anthropic.APIConnectionError(request=None)
    with pytest.raises(LLMIndisponibleError):
        juge.appeler_claude("claude-sonnet-5-5", "cle", client=_Client(erreur=erreur))("g", "d")


def test_reconnaissance_du_modele():
    assert juge.est_claude("claude-sonnet-5-5") and not juge.est_claude(juge.MODELE_JUGE)


def test_un_juge_qui_reflechit_a_la_place_de_repondre():
    assert juge.jetons_max_juge("mistral/mistral-5-flash") > juge.jetons_max_juge(juge.MODELE_JUGE) == 300


def test_mistral_5_recoit_la_temperature_un():
    from llm.passerelle import _preparer_requete

    messages = [{"role": "user", "content": "bonjour"}]
    cinq = _preparer_requete({"temperature": 0.2, "messages": messages}, "mistral/mistral-5-flash")
    autre = _preparer_requete({"temperature": 0.2, "messages": messages}, "mistral/mistral-small-2603")
    assert cinq["temperature"] == 1.0
    assert autre["temperature"] == 0.2
