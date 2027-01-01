"""app/services/operations/contrat.py — [US-394] La fiche `noter` : ce que le modèle peut dire, et la consigne qui l'accompagne.

Rien n'est branché : seul le banc d'essai (`tools/essai_lecture.py`) s'en sert, jusqu'au GO écrit du porteur (CA19).

* Une demande porte une LISTE d'opérations (CA1) ; chacune porte ses valeurs dans leurs cases (CA2).
* Parcelle, variété, quantité, poids et date disent d'où vient la valeur : dite, déduite ou inconnue (CA3).
* Ni la fiche ni la consigne ne citent une phrase du scénario ou des reformulations (CA16, contrôlé par un test).
"""
from __future__ import annotations

#: Ce que le modèle peut dire → le geste du référentiel (`utils.actions.ACTION_MAP`) qui sera écrit.
#: `perte` en couvre deux : c'est la case `touche` qui les sépare (CA5). `don` sort des plants comme `vendu` (CA7).
GESTES: dict[str, tuple[str, ...]] = {
    **{g: (g,) for g in ("semis", "levee", "mise_en_godet", "deplacement", "plantation", "recolte", "vendu", "cloture_lot",
                         "fin_culture", "arrosage", "desherbage", "binage", "paillage", "amendement", "eclaircie", "taille",
                         "tuteurage", "protection", "traitement", "observation")},
    "perte": ("perte", "perte_godet"),
    "don": ("vendu",),
}

TYPES: dict[str, str] = {
    "semis": "graines mises en terre ou en pépinière",
    "levee": "des graines semées ont germé",
    "mise_en_godet": "jeunes plants repiqués en pots, encore en pépinière",
    "deplacement": "des plants changent de parcelle ou d'abri ; `parcelle` est l'arrivée",
    "plantation": "plants, tubercules ou bulbes installés à leur place définitive",
    "recolte": "ce qui est cueilli pour être consommé",
    "perte": "des plants meurent, sont détruits ou jetés, et la culture ou le lot continue avec ce qui reste ; remplis `touche`",
    "vendu": "plants vendus",
    "don": "plants offerts, sans argent ; remplis `destinataire` et `motif` s'ils sont dits",
    "cloture_lot": "un lot de pépinière est abandonné ou soldé en entier",
    "fin_culture": "une culture en place est terminée ou retirée en entier, même à cause d'une maladie ; elle clôt tout ce qui reste",
    "arrosage": "apport d'eau", "desherbage": "herbes retirées", "binage": "sol travaillé en surface",
    "paillage": "sol couvert d'une matière", "amendement": "matière qui nourrit le sol", "eclaircie": "plants en surnombre retirés",
    "taille": "tiges ou feuilles coupées sur un plant qui reste", "tuteurage": "plants soutenus ou attachés",
    "protection": "voile, filet ou cloche posé", "traitement": "produit ou préparation contre une maladie ou un ravageur",
    "observation": "un constat du jour sur le jardin, sans autre geste ; le constat va dans `note`",
    "creer_parcelle": "ajouter une parcelle ou un abri au potager",
    "modifier_parcelle": "renommer une parcelle ou un abri existant, ou changer sa surface ou son type d'abri",
    "correction": "changer une valeur d'un geste déjà noté ; `cibles` est ce geste, et seules les cases à changer sont remplies",
    "annulation": "effacer un geste déjà noté ; `cibles` est ce geste",
    "note_carnet": "une habitude ou une préférence du jardinier à retenir durablement ; elle va dans `note`",
    "rappel": "quelque chose à lui rappeler plus tard ; `date` est le jour du rappel, `note` ce qu'il faut rappeler",
}

DITE, DEDUITE, INCONNUE = "dite", "deduite", "inconnue"
SOURCES = {
    DITE: "le jardinier la donne, dans ce message ou dans les derniers échanges",
    DEDUITE: "il ne la donne pas, mais l'état du potager ou le calendrier n'en permet qu'une",
    INCONNUE: "le geste en a besoin et rien ne permet de la savoir, ou plusieurs sont possibles ; alors sans `valeur`",
}
#: Les cases qui disent d'où vient leur valeur.
CASES_SOURCEES = ("date", "variete", "quantite", "poids", "parcelle")
EN_PLACE, GODETS, TOUCHE_INCONNUE = "en_place", "godets", "inconnu"


def _texte(description: str) -> dict:
    return {"type": "string", "description": description}


def _nombre(description: str) -> dict:
    return {"type": "number", "description": description}


def _sourcee(description: str, valeur: dict, **autres: dict) -> dict:
    """Une case qui porte sa valeur et d'où elle vient."""
    return {"type": "object", "description": description, "required": ["source"],
            "properties": {"valeur": valeur, **autres, "source": {"type": "string", "enum": list(SOURCES)}}}


def outil_noter() -> dict:
    """La fiche, au format des outils du modèle. Une copie neuve à chaque appel."""
    operation = {
        "type": {"type": "string", "enum": list(TYPES), "description": " ; ".join(f"`{k}` : {v}" for k, v in TYPES.items())},
        "date": _sourcee("Jour du geste. S'il n'est pas donné, c'est aujourd'hui, déduit", _texte("AAAA-MM-JJ")),
        "culture": _texte("Nom courant de la plante, au singulier, sans la variété"),
        "variete": _sourcee("Variété. `inconnue` si plusieurs sont possibles et qu'il ne précise pas", _texte("Nom de la variété")),
        "quantite": _sourcee("Ce qui est compté ou mesuré, sauf un poids. Case absente s'il ne dit aucun nombre",
                             _nombre("Le nombre"), unite=_texte("Unité telle que dite : plants, pieds, graines, bottes, sachet, m…")),
        "poids": _sourcee("Ce qui est pesé. Se remplit en plus de `quantite` quand il donne un poids et un nombre",
                          _nombre("Le poids"), unite={"type": "string", "enum": ["kg", "g"]}),
        "parcelle": _sourcee("Lieu du geste", _texte("Nom exact d'une parcelle du potager ; pour `creer_parcelle`, le nouveau nom")),
        "cibles": {"type": "array", "items": {"type": "string"},
                   "description": "Identifiants des cultures (C…), des lots (L…) ou du geste (G…) concernés, tels qu'écrits dans l'état "
                                  "du potager. Plusieurs si le geste les touche tous"},
        "touche": {"type": "string", "enum": [EN_PLACE, GODETS, TOUCHE_INCONNUE],
                   "description": "Seulement pour `perte` : plants installés à leur place, ou plants encore en godet. `inconnu` si le "
                                  "potager a les deux et que rien ne les départage"},
        "origine": {"type": "string", "enum": ["achete", "godets", "autre", "inconnue"],
                    "description": "Seulement pour `plantation` : plants achetés, ou pris dans un lot de pépinière, à désigner dans `cibles`"},
        "destinataire": _texte("Seulement pour `vendu` et `don` : à qui"),
        "motif": _texte("Seulement pour `perte`, `vendu`, `don` et `fin_culture` : la raison dite"),
        "note": _texte("Ce qui mérite d'être gardé en plus : constat, circonstance. Une valeur qui a sa case va dans sa case"),
        "nouveau_nom": _texte("Seulement pour `modifier_parcelle`"),
        "superficie_m2": _nombre("Seulement pour `creer_parcelle` et `modifier_parcelle`"),
        "pepiniere": {"type": "string", "enum": ["chaude", "froide"], "description": "Seulement pour un abri de pépinière"},
    }
    return {"type": "function", "function": {
        "name": "noter",
        "description": "Prépare la fiche de ce que le jardinier a fait, constaté ou demandé. Il la verra et la confirmera avant l'écriture.",
        "parameters": {"type": "object", "required": ["operations"], "properties": {"operations": {
            "type": "array", "minItems": 1, "items": {"type": "object", "properties": operation, "required": ["type"]}}}}}}


CONSIGNE = """Tu tiens le carnet d'un jardinier. Il te parle comme à un ami, avec des fautes et des raccourcis.

Quand il raconte un geste ou un constat, ou demande une parcelle, une correction, une annulation, un rappel ou de retenir quelque \
chose, appelle `noter`. La fiche lui sera montrée : inutile de lui demander la permission avant.
- Une opération par geste, par culture et par parcelle. N'en oublie aucune.
- Sers-toi de l'état du potager pour comprendre de quelle culture, de quel lot et de quelle parcelle il parle, et donne leurs identifiants. \
Une culture qui a plusieurs lignes peut être visée en entier : donne alors tous ses identifiants.
- Les derniers échanges portent leur jour et leur heure : il peut continuer ce qu'il vient de dire sans tout répéter.
- Garde les quantités, les poids et les unités comme il les dit, chacun dans sa case.
- Pour chaque case qui demande sa `source`, sois exact :
""" + "\n".join(f"  `{k}` : {v}." for k, v in SOURCES.items()) + """
- N'invente rien. Une valeur inconnue n'empêche pas de noter : l'application la lui demandera.
- Note même si le compte ne colle pas avec l'état du potager.
- Pose une question, sans appeler `noter`, seulement si tu ne peux pas savoir quel geste il raconte.

Quand il pose une question, ou renonce à ce qu'il allait dire, réponds-lui sans appeler `noter`."""


# ═════════════════════════════════════════════════════════════════════════════
# [US-395] La conversation : accord, correction, abandon, et ce qui n'est pas un geste
# ═════════════════════════════════════════════════════════════════════════════
NOTER, ACCORDER, ABANDONNER, DEMANDER, HORS_CARNET = "noter", "accorder", "abandonner", "demander", "hors_carnet"
#: Sur une opération de `noter` : le numéro de l'opération en préparation qu'elle remplace.
REPREND = "reprend"


def _outil(nom: str, description: str, proprietes: dict, requis: tuple = ()) -> dict:
    return {"type": "function", "function": {"name": nom, "description": description, "parameters": {
        "type": "object", "properties": proprietes, "required": list(requis)}}}


def outils_lecture() -> list[dict]:
    """[US-395 / CA1] La fiche `noter` de l'US-394, avec de quoi suivre une demande en préparation."""
    noter = outil_noter()
    noter["function"]["parameters"]["properties"]["operations"]["items"]["properties"][REPREND] = {
        "type": "integer", "description": "Numéro de l'opération en préparation que celle-ci remplace (correction, ou réponse à "
                                          "une question). Absent pour un geste nouveau"}
    return [
        noter,
        _outil(ACCORDER, "Le jardinier donne son accord à la demande en préparation qui lui a été montrée.", {}),
        _outil(ABANDONNER, "Le jardinier renonce à la demande en préparation, ou à certaines de ses opérations.", {
            "operations": {"type": "array", "items": {"type": "integer"},
                           "description": "Numéros des opérations abandonnées. Absent : toute la demande"}}),
        _outil(DEMANDER, "Poser au jardinier une question, quand tu ne peux pas savoir ce qu'il raconte.",
               {"question": _texte("La question, en une phrase courte")}, ("question",)),
        _outil(HORS_CARNET, "Son message n'est pas un geste à noter : une question ou du bavardage.",
               {"nature": {"type": "string", "enum": ["question", "bavardage"]}}, ("nature",)),
    ]


CONSIGNE_LECTURE = CONSIGNE + """

Une demande est peut-être en préparation : des opérations numérotées que l'application lui a montrées et qui ne sont PAS encore \
notées. Lis son message d'après elle et d'après les derniers échanges. Tu réponds toujours par un outil, ou par plusieurs si son \
message fait plusieurs choses :
- il donne son accord à ce qui lui a été montré : `accorder`. Ne répète pas la demande avec `noter`.
- il corrige une opération en préparation, ou répond à une question à son sujet : `noter`, avec `reprend` égal à son numéro et la \
fiche de cette opération EN ENTIER : recopie les cases inchangées, ne change que ce qu'il dit. Ne rends pas les opérations qu'il \
ne touche pas.
- il raconte un nouveau geste : `noter`, sans `reprend`. Ce qui attendait reste en attente.
- il renonce à la demande, ou à certaines de ses opérations : `abandonner`.
- il pose une question ou bavarde : `hors_carnet`. N'y réponds pas toi-même.
- tu ne peux pas savoir quel geste il raconte, ou à quoi son message se rattache : `demander`.
Tu n'écris jamais qu'un geste est noté ou préparé : seule l'application le dit. Ces règles priment sur celle de répondre sans \
appeler `noter`."""

#: [CA2] Ce qui accompagne les faits rendus au modèle après le contrôle.
RETOUR_CONTROLE = ("Rien n'est noté. Le contrôle de ta fiche sur le potager donne ceci :\n{faits}\n"
                   "Si le message et le potager permettent de corriger sans rien inventer, rappelle `noter` avec ta fiche EN ENTIER "
                   "(toutes ses opérations, mêmes `reprend`) : elle remplace la précédente. Sinon, pose la question au jardinier "
                   "avec `demander`.")
