"""La patience d'une mesure devant un fournisseur qui refuse [Porte G2, 24/12/2026].

Le 24/12, 15 notes sur 25 et 15 sur 19 manquaient pour un quota atteint (429) : la mesure entière était invalide.
"""
from __future__ import annotations

import time
from typing import Callable


class Patience:
    """Attend quand le fournisseur refuse (quota, délai, coupure) au lieu de perdre la note ou le tour.

    La passerelle ne réessaie qu'une fois, après 2 s au plus : c'est ce qu'il faut à un jardinier qui attend, pas à une
    mesure. Un refus de quota n'est pas facturé : il ne compte pas dans le volume annoncé. Le nombre d'attentes est borné (`ATTENTES_S`), et après
    `EPUISEMENTS_MAX` appels abandonnés de suite plus rien n'attend jusqu'au prochain succès : un crédit épuisé ne
    bloque pas la mesure des heures."""

    ATTENTES_S = (2, 5, 15, 30, 60)
    EPUISEMENTS_MAX = 3

    def __init__(self, appeler: Callable, dormir: Callable[[float], None] = time.sleep):
        self._appeler, self._dormir = appeler, dormir
        self._epuises = 0

    def __call__(self, *arguments, **options):
        from llm.passerelle import LLMIndisponibleError

        attentes = self.ATTENTES_S if self._epuises < self.EPUISEMENTS_MAX else ()
        for attente in (*attentes, None):
            try:
                reponse = self._appeler(*arguments, **options)
            except LLMIndisponibleError:
                if attente is None:
                    self._epuises += 1
                    raise
                self._dormir(attente)
                continue
            self._epuises = 0
            return reponse
