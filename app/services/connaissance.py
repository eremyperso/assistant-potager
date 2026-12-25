"""
app/services/connaissance.py — Étage 2 : le socle de connaissance [US-098]
================================================================================
Le contenant, pas le contenu. Ce module sait indexer des fragments, les
retrouver en plein texte français et rendre un CONTEXTE — jamais une réponse
rédigée. Le corpus lui-même est écrit ailleurs : US-099 (fonctionnement de
l'application), US-140 (agronomie), US-141 (mémoire du potager).

Trois invariants portent l'US, et ce module les tient tous les trois à un seul
endroit :

- **[CA5] Le filtre d'isolation est porté par la recherche, pas par l'appelant.**
  `_requete_base` est le SEUL constructeur de requête sur `knowledge_chunks` du
  projet, et il pose `potager_id IS NULL OR potager_id = :potager_courant` sans
  condition. Un appelant ne peut pas l'oublier puisqu'il ne l'écrit jamais.
  `tests/test_us098_socle_connaissance.py` vérifie qu'aucun autre module
  n'interroge la table.

- **[CA8] La recherche ne rédige pas.** `rechercher()` retourne un
  `ContexteConnaissance` : des passages, leurs sources, un score. Aucun appel
  modèle n'existe dans ce fichier — il n'importe même pas `llm.passerelle`.
  Servir directement (`restituer`) est un assemblage mécanique du texte
  HUMAINEMENT écrit dans le dépôt, à zéro jeton : c'est une citation, pas une
  génération. La génération reste au seul étage 3.

- **[CA2 amendé — docs/VAGUE0_EPIC6_DECISIONS_ET_EXTRACTIONS.md §1.3] La culture
  d'un fragment est une référence.** La résolution nom → `culture_config.id` se
  fait à la RECHERCHE ; le fragment, lui, ne stocke que l'identifiant. Renommer
  une culture depuis le bot n'orpheline donc rien (CA2bis) : le lien survit au
  libellé.

Deux moteurs, une seule sémantique
----------------------------------
La recherche de production est celle de PostgreSQL, en dictionnaire `french`
(CA4) : `to_tsvector` maintenu à l'écriture, `plainto_tsquery` à la lecture,
classement par `ts_rank`. Les tests tournent en SQLite (voir
`tests/conftest.py`), qui n'a ni dictionnaire ni `tsvector` : le repli
`_SQLITE` ci-dessous reproduit la même sémantique — mêmes lexèmes indexés,
même pondération titre/contenu, même échelle de score — avec un radicalisateur
minimal au lieu du stemmer Snowball. C'est un repli de test, pas un second
moteur : la mesure du CA13 qui conditionne l'activation en production doit être
rejouée sur PostgreSQL, via `tools/mesurer_corpus_savoir.py`.
"""
from __future__ import annotations

import logging
import re
import time
from dataclasses import dataclass, field
from datetime import datetime
from typing import Iterable, Optional

from sqlalchemy import Text, and_, cast, func, or_
from sqlalchemy.dialects.postgresql import TSQUERY
from sqlalchemy.orm import Session
from unidecode import unidecode

from app.services.context import TenantContext
from app.config import RAG_MAX_PASSAGES, RAG_SEUIL_CONFIANCE
from database.models import CultureConfig, KnowledgeChunk, KnowledgeDocument

log = logging.getLogger("potager")


# ─────────────────────────────────────────────────────────────────────────────
# Vocabulaire [CA1, CA2]
# -----------------------------------------------------------------------------
# Fermé et validé ici, pas par un CHECK en base : même arbitrage que
# `culture_config.exposition` (migration_v39) — un vocabulaire révisable en
# produit, dont l'unique point d'écriture est ce module.
# ─────────────────────────────────────────────────────────────────────────────
FAMILLE_AGRONOMIE = "agronomie"
FAMILLE_DOC_APP = "doc_app"
FAMILLE_MEMOIRE_POTAGER = "memoire_potager"
FAMILLES: frozenset[str] = frozenset({
    FAMILLE_AGRONOMIE, FAMILLE_DOC_APP, FAMILLE_MEMOIRE_POTAGER,
})

# [US-283 / CA1, CA4] Les sources admises, par famille. Une liste BLANCHE : un
# document « Assistant Automobile — rédaction interne » ingéré en dev depuis le
# corpus de test `tests/corpus/automobile/` remontait en tête d'une question de
# sécurité, parce qu'il portait la famille `agronomie`. La famille se déclare,
# la source s'affiche au jardinier : c'est elle qu'on ferme.
SOURCE_GUIDE_APPLICATION = "Guide de l'Assistant Potager"
SOURCE_MEMOIRE = "ton carnet du potager"


def _attributions_du_socle() -> frozenset[str]:
    """Les attributions du registre des sources (US-140 / CA4) : une fiche d'agronomie
    affiche celle de sa licence, `controler_corpus_agronomie` le vérifie déjà."""
    from app.services.referentiel_sources import SOURCES_SOCLE

    return frozenset(entree["attribution"] for entree in SOURCES_SOCLE)


SOURCES_PAR_FAMILLE: dict[str, frozenset[str]] = {
    FAMILLE_DOC_APP: frozenset({SOURCE_GUIDE_APPLICATION}),
    FAMILLE_AGRONOMIE: _attributions_du_socle(),
    FAMILLE_MEMOIRE_POTAGER: frozenset({SOURCE_MEMOIRE}),
}

# [US-283 / CA1] Le domaine d'une question de l'agent : il désigne une famille, et
# donc une liste de sources. « comment devenir autonome en tomates ? » ne doit pas
# recevoir le passage du guide sur le plan d'occupation.
DOMAINE_APPLICATION = "application"
DOMAINE_JARDINAGE = "jardinage"
DOMAINE_CARNET = "carnet"
FAMILLE_PAR_DOMAINE: dict[str, str] = {
    DOMAINE_APPLICATION: FAMILLE_DOC_APP,
    DOMAINE_JARDINAGE: FAMILLE_AGRONOMIE,
    DOMAINE_CARNET: FAMILLE_MEMOIRE_POTAGER,
}
DOMAINES: tuple[str, ...] = tuple(FAMILLE_PAR_DOMAINE)


def source_autorisee(famille: str, source: str) -> bool:
    """[US-283 / CA4] Vrai si `source` figure dans la liste blanche de `famille`."""
    return (source or "").strip() in SOURCES_PAR_FAMILLE.get(famille, frozenset())


NIVEAU_VERIFIE = "verifie"
NIVEAU_INDICATIF = "indicatif"
NIVEAUX_CONFIANCE: frozenset[str] = frozenset({NIVEAU_VERIFIE, NIVEAU_INDICATIF})

# [CA14] Issue d'une recherche, journalisée dans `routage_logs.issue_savoir`.
# Trois valeurs, et le journal doit pouvoir les distinguer : « rien trouvé » et
# « trouvé mais pas assez sûr » n'appellent pas le même travail éditorial.
ISSUE_SERVI = "servi"        # confiance élevée → réponse servie telle quelle, zéro jeton
ISSUE_TRANSMIS = "transmis"  # passages trouvés, confiance insuffisante → descend à l'étage 3
ISSUE_VIDE = "vide"          # aucun passage : c'est CETTE ligne qui définit le contenu à écrire

# [CA4] La configuration du dictionnaire est EXPLICITE et partagée avec
# `migrations/migration_v42.sql`, qui la crée. Elle sert à l'ÉCRITURE du vecteur
# comme à l'INTERROGATION : les deux côtés doivent employer la même, sinon rien
# ne se retrouve jamais.
#
# `french_sans_accent` dérive de `french` (lemmatisation intacte : « semé »
# retrouve « semer », « arrosé » retrouve « arroser ») et lui ajoute `unaccent`. Ce n'est pas un raffinement : `french` seule traite « récolter »
# et « recolter » comme DEUX LEXÈMES SANS RAPPORT, et sur un clavier mobile
# taper sans accent est la norme. Constaté en production le 04/09/2026 —
# « quand recolter mes carottes ? » servait une réponse sur les carottes
# fourchues, là où la même question accentuée trouvait la bonne section.
#
# Le repli SQLite passe par `unidecode` (voir `lexemes`), donc il retirait DÉJÀ
# les accents : les deux moteurs divergeaient en silence, et toute mesure locale
# était optimiste sur les termes accentués. Ils s'accordent désormais.
CONFIG_FTS = "french_sans_accent"

# Pondération du classement : un fragment dont le TITRE porte le terme cherché
# répond mieux qu'un fragment qui ne fait que le mentionner. Poids PostgreSQL
# 'A' pour le titre du document et l'intitulé de section, 'B' pour le contenu.
_POIDS_TITRE = "A"
_POIDS_CONTENU = "B"

# `ts_rank_cd(..., 32)` normalise le rang en `rang / (rang + 1)` : le score sort
# borné dans [0, 1[, directement comparable au seuil de confiance, sans
# étalonnage arbitraire côté Python.
_NORMALISATION_RANG = 32


# ─────────────────────────────────────────────────────────────────────────────
# Contrat de retour [CA7, CA8] — des passages, des sources, un score
# ─────────────────────────────────────────────────────────────────────────────
@dataclass(frozen=True)
class Passage:
    """Un fragment retrouvé, tel qu'il est écrit dans le dépôt.

    `contenu` n'est jamais reformulé : c'est le texte relu et versionné, pas une
    paraphrase. `reference` est l'identité stable du fragment — c'est elle qui
    part dans `questions_cache.fragment_id` (CA11) pour qu'une correction de la
    fiche fasse tomber les réponses qui en dérivaient.
    """

    reference: str
    titre_document: str
    intitule: Optional[str]
    contenu: str
    source: str
    niveau_confiance: str
    score: float
    # Vrai si le fragment appartient à un potager précis (US-141). Un passage
    # privé ne peut jamais alimenter une réponse mémorisée en savoir PARTAGÉ —
    # voir `contexte_partageable` ci-dessous.
    prive: bool = False

    @property
    def titre_complet(self) -> str:
        """[CA12] Le titre du document est conservé sur chaque fragment : sans
        lui, « arroser deux fois par semaine » ne dit pas de quelle culture."""
        return f"{self.titre_document} — {self.intitule}" if self.intitule else self.titre_document


@dataclass(frozen=True)
class ContexteConnaissance:
    """[CA8] Ce que l'étage du savoir retourne — et rien d'autre.

    Pas de champ `reponse`, pas de texte rédigé, volontairement : la seule façon
    d'obtenir une phrase depuis cet objet est `restituer()`, qui recopie un
    passage humainement écrit. Aucun appel modèle n'a lieu dans ce chemin.
    """

    question: str
    passages: tuple[Passage, ...] = ()
    # [CA7] Score de confiance GLOBAL de la recherche, dans [0, 1].
    confiance: float = 0.0
    # [CA7] Deux issues, et deux seulement : servie directement, ou transmise.
    suffisant: bool = False
    issue: str = ISSUE_VIDE
    latence_ms: int = 0
    # [CA6] Métadonnées effectivement appliquées — vide si elles ont dû être
    # relâchées pour ne pas vider le résultat. Sert au diagnostic, pas au
    # filtrage.
    metadonnees_appliquees: dict[str, str] = field(default_factory=dict)

    @property
    def sources(self) -> tuple[str, ...]:
        """Sources citées, dédoublonnées, dans l'ordre du classement."""
        vues: list[str] = []
        for passage in self.passages:
            if passage.source and passage.source not in vues:
                vues.append(passage.source)
        return tuple(vues)

    @property
    def references(self) -> tuple[str, ...]:
        return tuple(passage.reference for passage in self.passages)

    @property
    def contexte_partageable(self) -> bool:
        """Vrai si aucun passage privé n'a été retenu — condition pour qu'une
        réponse qui en dérive puisse être mémorisée en savoir partagé
        (`questions_cache`, `potager_id = NULL`). Un seul passage privé suffit à
        interdire le partage : c'est la fuite inter-potagers qu'US-095 / CA8
        contrôle déjà côté texte, refusée ici en amont, à la source."""
        return all(not passage.prive for passage in self.passages)


# ─────────────────────────────────────────────────────────────────────────────
# Indexation du texte — le même découpage en lexèmes des deux côtés
# ─────────────────────────────────────────────────────────────────────────────
_NON_ALPHANUM = re.compile(r"[^a-z0-9]+")

# Mots vides français, pour le repli SQLite uniquement : PostgreSQL les retire
# lui-même via le dictionnaire `french`. Liste courte et assumée — elle ne vise
# que les mots qui, présents dans presque toutes les questions, feraient
# ressortir n'importe quel fragment (« pourquoi mes tomates » ne doit pas
# matcher sur « mes »).
_MOTS_VIDES: frozenset[str] = frozenset({
    "a", "au", "aux", "avec", "ce", "ces", "cet", "cette", "dans", "de", "des",
    "du", "elle", "en", "est", "et", "eux", "il", "ils", "je", "la", "le",
    "les", "leur", "lui", "ma", "mais", "me", "mes", "moi", "mon", "ne", "nos",
    "notre", "nous", "on", "ou", "par", "pas", "peu", "pour", "qu", "que",
    "qui", "sa", "se", "ses", "son", "sur", "ta", "te", "tes", "toi", "ton",
    "tu", "un", "une", "vos", "votre", "vous", "y", "ai", "ont", "sont", "ete",
    "etre", "avoir", "fait", "faire", "plus", "moins", "tres", "bien", "quoi",
    "dois", "doit", "peut", "puis", "quand", "comme",
})

_LONGUEUR_MIN_LEXEME = 3


def _radical(mot: str) -> str:
    """Radicalisation minimale — repli SQLite uniquement.

    Ce n'est PAS un stemmer : il ne coupe que les marques de pluriel et le `e`
    final, ce qui suffit à rapprocher « tomates » de « tomate » et « semis » de
    « semi ». Sur PostgreSQL, c'est Snowball qui fait ce travail, bien mieux.
    Toute divergence de résultat entre les deux moteurs vient d'ici, et c'est
    la raison pour laquelle la mesure du CA13 doit être rejouée sur PostgreSQL.
    """
    for suffixe in ("aux", "es", "s", "x"):
        if len(mot) > len(suffixe) + 2 and mot.endswith(suffixe):
            return mot[: -len(suffixe)]
    return mot


def lexemes(texte: Optional[str]) -> list[str]:
    """Découpe un texte en lexèmes normalisés (minuscules, sans accents, sans
    mots vides). Utilisée pour l'indexation ET pour l'interrogation du repli
    SQLite : les deux côtés doivent produire les mêmes formes, sinon rien ne se
    retrouve jamais."""
    normalise = _NON_ALPHANUM.sub(" ", unidecode((texte or "").strip().lower()))
    retenus = []
    for mot in normalise.split():
        if len(mot) < _LONGUEUR_MIN_LEXEME or mot in _MOTS_VIDES:
            continue
        retenus.append(_radical(mot))
    return retenus


# ─────────────────────────────────────────────────────────────────────────────
# Mécanique plein texte — PUBLIQUE depuis US-165
# -----------------------------------------------------------------------------
# `est_postgresql`, `valeur_recherche_fts` et `tsquery` sont les trois seules
# pièces de ce module qui ne parlent pas de `knowledge_chunks` : elles ne savent
# que construire un vecteur, une requête, et dire quel moteur répond. US-165
# indexe une AUTRE table (`symptome`) avec exactement la même sémantique — même
# dictionnaire `french_sans_accent`, même pondération, même repli SQLite — et
# les réécrire chez elle aurait produit un second moteur qui aurait divergé au
# premier ajustement, du côté où on ne l'aurait pas cherché.
#
# Ce qui reste privé, et le reste : `_requete_base`, seul constructeur de requête
# sur `knowledge_chunks` du projet (CA5). Rendre la mécanique partageable ne
# rend pas la TABLE partageable.
# ─────────────────────────────────────────────────────────────────────────────
def est_postgresql(db: Session) -> bool:
    return db.get_bind().dialect.name == "postgresql"


def valeur_recherche_fts(db: Session, titre: str, intitule: Optional[str], contenu: str,
                          termes_indexation: str = ""):
    """[CA4, note technique] Valeur du vecteur de recherche, calculée À
    L'ÉCRITURE du fragment — jamais à chaque requête.

    Sous PostgreSQL, une expression SQL `setweight(to_tsvector('french', …))`
    qui part telle quelle dans l'INSERT : c'est le moteur qui applique le
    dictionnaire, pas Python. Sous SQLite, la suite des lexèmes indexés, le
    titre répété pour lui donner le poids que `setweight` lui donne côté
    PostgreSQL.

    `termes_indexation` porte les formulations sous lesquelles le jardinier
    désigne le sujet (« cul noir » pour une nécrose apicale, « poudre blanche »
    pour l'oïdium). Elles rejoignent le poids `A`, avec le titre et l'intitulé :
    c'est exactement le rôle d'un alias, peser comme un titre. Elles ne sont
    JAMAIS versées dans `contenu`, qui reste le seul texte que `restituer()`
    recopie — un alias ne doit pas pouvoir fuir vers le jardinier.
    """
    entete = " ".join(filter(None, (titre, intitule)))
    if est_postgresql(db):
        vecteur_entete = func.to_tsvector(CONFIG_FTS, entete)
        poids_a = func.setweight(vecteur_entete, _POIDS_TITRE)
        if termes_indexation:
            # Un alias n'apporte QUE le vocabulaire que la section n'a pas déjà.
            # `ts_rank_cd` compte les occurrences : sans ce retrait, une ligne
            # d'alias qui répète le nom de la culture (« ver carotte ; galeries
            # carotte ; mouche de la carotte ») triple son poids `A` sur un mot
            # que le titre du document porte DÉJÀ sur tous les fragments de la
            # fiche. Le gain est nul pour trouver la fiche — elle est trouvée de
            # toute façon — et la section vole le classement à ses voisines.
            # Mesuré : cette seule section remportait « comment éclaircir mes
            # carottes ? » et « quand récolter mes carottes ? ».
            # Le retrait se fait par lexèmes et côté moteur (`ts_delete` sur
            # `tsvector_to_array`) : le dictionnaire `french` reste maître du
            # stemming, aucun découpage n'est réécrit en Python.
            poids_a = poids_a.op("||")(func.setweight(
                func.ts_delete(
                    func.to_tsvector(CONFIG_FTS, termes_indexation),
                    func.tsvector_to_array(vecteur_entete),
                ),
                _POIDS_TITRE,
            ))
        return poids_a.op("||")(
            func.setweight(func.to_tsvector(CONFIG_FTS, contenu or ""), _POIDS_CONTENU)
        )
    lexemes_entete = lexemes(entete)
    deja = set(lexemes_entete)
    lexemes_entete += [l for l in lexemes(termes_indexation) if l not in deja]
    return " ".join(lexemes_entete + lexemes_entete + lexemes(contenu))


def tsquery(question: str):
    """Requête plein texte PostgreSQL, en OU plutôt qu'en ET.

    `plainto_tsquery` assemble ses termes avec `&` : « pourquoi mes tomates ont
    le cul noir » exigerait alors que le fragment contienne AUSSI « pourquoi »,
    et ne retrouverait donc jamais une fiche qui répond pourtant exactement à la
    question. Le `replace` bascule l'opérateur en `|` sans quitter le
    dictionnaire `french` — c'est lui, et non un découpage écrit en Python, qui
    reste maître du stemming et des mots vides. Le classement par `ts_rank`
    fait ensuite le tri : un fragment qui porte tous les termes passe devant
    celui qui n'en porte qu'un.
    """
    return cast(
        func.replace(cast(func.plainto_tsquery(CONFIG_FTS, question), Text), "&", "|"),
        TSQUERY,
    )


# ─────────────────────────────────────────────────────────────────────────────
# [CA5] LE filtre d'isolation — un seul endroit, jamais chez l'appelant
# ─────────────────────────────────────────────────────────────────────────────
def _requete_base(db: Session, ctx: TenantContext):
    """Unique constructeur de requête sur `knowledge_chunks` du projet.

    Toute lecture de la table passe par ici, et le filtre est posé
    inconditionnellement : c'est ce qui rend vraie — et vérifiable — la phrase
    « il n'existe aucun chemin de code capable d'interroger la table sans ce
    filtre » (CA5). Un `potager_id` absent du contexte est refusé plutôt que
    replié sur une valeur par défaut : sans tenant courant, une recherche n'est
    pas isolable, donc elle n'a pas lieu.

    [US-141 / CA8] La famille `memoire_potager` est EXCLUE de la clause de
    savoir partagé. La différence est subtile et vaut d'être écrite : jusqu'ici,
    une note privée était invisible d'un autre potager parce qu'elle portait un
    `potager_id`, donc parce que l'INDEXATION avait bien fait son travail. Ici,
    elle l'est parce que la RECHERCHE refuse de servir un fragment de cette
    famille autrement que sur l'égalité du potager courant — même si un jour un
    chemin d'écriture en produisait un sans potager, il resterait inatteignable.
    L'isolation cesse d'être une propriété des données pour devenir une
    propriété de la requête, et c'est cette seconde forme que le CA8 demande.
    """
    if ctx is None or ctx.potager_id is None:
        raise ValueError("Aucun potager courant : recherche de connaissance refusée")
    return (
        db.query(KnowledgeChunk, KnowledgeDocument)
        .join(KnowledgeDocument, KnowledgeDocument.id == KnowledgeChunk.document_id)
        .filter(or_(
            and_(
                KnowledgeChunk.potager_id.is_(None),
                KnowledgeDocument.famille != FAMILLE_MEMOIRE_POTAGER,
            ),
            KnowledgeChunk.potager_id == ctx.potager_id,
        ))
    )


# ─────────────────────────────────────────────────────────────────────────────
# [CA6] Métadonnées — elles restreignent quand elles sont là, jamais autrement
# ─────────────────────────────────────────────────────────────────────────────
# Vocabulaire OUVERT côté fragments : ces motifs servent à restreindre une
# recherche, jamais à valider une saisie. Un type absent d'ici reste indexable
# et retrouvable, il ne bénéficie simplement d'aucune restriction.
TYPES_FRAGMENT: dict[str, tuple[str, ...]] = {
    "maladie": ("maladie", "mildiou", "oidium", "rouille", "pourriture", "pourri",
                "tache", "taches", "jaunit", "jaunissent", "fane", "fanent",
                "ravageur", "puceron", "limace", "chenille", "cul noir", "champignon"),
    "semis":   ("semis", "semer", "seme", "germination", "germe", "godet",
                "repiquage", "repiquer", "levee"),
    "association": ("associer", "association", "compagnon", "compagnonnage",
                    "a cote de", "voisinage"),
    "rotation": ("rotation", "assolement", "precedent cultural", "delai de retour",
                 "revenir sur"),
    "arrosage": ("arroser", "arrosage", "irrigation", "paillage", "pailler"),
    "recolte": ("recolter", "recolte", "cueillir", "maturite", "conservation"),
}


def detecter_type(question: str) -> Optional[str]:
    """Type de question déduit du vocabulaire employé — déterministe, zéro jeton.

    Retourne `None` dès qu'aucun motif ne ressort : CA6 exige qu'une métadonnée
    absente soit ignorée, pas devinée. Deviner ici reviendrait à poser un filtre
    faux, donc à vider un résultat qui aurait été bon.
    """
    normalisee = _NON_ALPHANUM.sub(" ", unidecode((question or "").strip().lower()))
    meilleur: Optional[tuple[str, int]] = None
    for type_fragment, motifs in TYPES_FRAGMENT.items():
        for motif in motifs:
            if re.search(rf"\b{re.escape(motif)}", normalisee):
                if meilleur is None or len(motif) > meilleur[1]:
                    meilleur = (type_fragment, len(motif))
    return meilleur[0] if meilleur else None


def resoudre_culture(db: Session, ctx: TenantContext, question: str) -> Optional[int]:
    """[CA2, CA6] Identifiant de la culture nommée dans la question, ou `None`.

    La résolution se fait contre `culture_config`, le référentiel réel — c'est
    ce qui fait que renommer une culture change ce que cette fonction reconnaît,
    sans toucher au moindre fragment (CA2bis). Le libellé le plus long gagne,
    pour que « chou de Bruxelles » l'emporte sur « chou ».
    """
    normalisee = _NON_ALPHANUM.sub(" ", unidecode((question or "").strip().lower()))
    if not normalisee:
        return None
    fiches = (
        db.query(CultureConfig.id, CultureConfig.nom)
        .filter(or_(
            CultureConfig.potager_id.is_(None),
            CultureConfig.potager_id == ctx.potager_id,
        ))
        .all()
    )
    meilleur: Optional[tuple[int, int]] = None
    for culture_id, nom in fiches:
        nom_normalise = _NON_ALPHANUM.sub(" ", unidecode((nom or "").strip().lower())).strip()
        if len(nom_normalise) < _LONGUEUR_MIN_LEXEME:
            continue
        # Chaque mot du nom est réduit à son radical puis rouvert à sa flexion :
        # « courgette verte » doit reconnaître « mes courgettes vertes ». Un nom
        # de culture est accordé dans une question, il ne s'y cite pas au
        # singulier — et un renommage produit précisément des noms composés.
        motif = r"\s+".join(
            rf"{re.escape(_radical(mot))}\w*" for mot in nom_normalise.split()
        )
        if re.search(rf"\b{motif}", normalisee):
            if meilleur is None or len(nom_normalise) > meilleur[1]:
                meilleur = (culture_id, len(nom_normalise))
    return meilleur[0] if meilleur else None


# ─────────────────────────────────────────────────────────────────────────────
# [CA4, CA6, CA7] La recherche
# ─────────────────────────────────────────────────────────────────────────────
def _classer_postgresql(db: Session, ctx: TenantContext, question: str,
                        culture_id: Optional[int], type_fragment: Optional[str],
                        limite: int, famille: Optional[str] = None,
                        sources: Optional[frozenset[str]] = None,
                        culture_ou_general: bool = False) -> list[tuple[KnowledgeChunk, KnowledgeDocument, float]]:
    """Deux mesures, deux rôles, à ne pas confondre.

    L'ORDRE vient de `ts_rank` : il additionne les termes de la question que la
    section porte, et la répétition d'un même terme y compte de moins en moins.
    `ts_rank_cd` ne convient pas ici : sur une requête en OU (voir `tsquery`),
    chaque occurrence compte à plein, si bien qu'une section qui répète vingt
    fois un seul mot de la question battait celle qui les porte tous.

    Le SCORE rendu reste `ts_rank_cd` : c'est l'échelle à laquelle
    `RAG_SEUIL_CONFIANCE` est comparé, et `ts_rank` ne s'y superpose pas (le
    meilleur passage y vaut 0,52 en médiane). Conséquence : les scores d'une liste de passages ne
    sont pas forcément décroissants.
    """
    requete_texte = tsquery(question)
    pertinence = func.ts_rank(KnowledgeChunk.recherche_fts, requete_texte)
    rang = func.ts_rank_cd(
        KnowledgeChunk.recherche_fts, requete_texte, _NORMALISATION_RANG,
    )
    requete = _requete_base(db, ctx).add_columns(rang.label("rang")).filter(
        KnowledgeChunk.recherche_fts.op("@@")(requete_texte)
    )
    requete = _restreindre(requete, culture_id, type_fragment, famille, sources, culture_ou_general)
    lignes = requete.order_by(pertinence.desc(), rang.desc(), KnowledgeChunk.id).limit(limite).all()
    return [(fragment, document, float(score or 0.0)) for fragment, document, score in lignes]


def score_lexical(termes: Iterable[str], indexe: Iterable[str]) -> float:
    """Score du repli SQLite — couverture des termes de la question, pondérée
    par la densité. Rendu dans [0, 1], 0 si rien ne se recoupe.

    PUBLIQUE depuis US-165, qui indexe une autre table avec la même sémantique :
    deux formules de « à quel point ce texte répond-il à cette question » se
    seraient contredites sur les cas limites, et c'est précisément là qu'un
    seuil de confiance se joue.

    Deux moitiés, et il en faut deux :

    - la **couverture** — la part des termes de la question que le texte porte.
      C'est le cœur du score, et c'est volontairement une couverture de la
      QUESTION et non du texte : un texte long (une section de fiche, une longue
      liste de synonymes) répond mieux qu'un texte court, pas moins bien.
      Diviser par la taille du texte punirait exactement ce qu'on cherche à
      encourager.
    - la **densité** — un terme répété (donc porté par le titre, dupliqué à
      l'indexation) pèse davantage. C'est l'équivalent local du `setweight`
      PostgreSQL. Elle module de ±15 %, jamais plus : elle départage, elle ne
      décide pas.
    """
    cherches = set(termes)
    mots = list(indexe)
    if not cherches or not mots:
        return 0.0
    presents = [terme for terme in cherches if any(mot.startswith(terme) for mot in mots)]
    if not presents:
        return 0.0
    couverture = len(presents) / len(cherches)
    densite = sum(1 for mot in mots if any(mot.startswith(t) for t in presents)) / len(mots)
    return round(couverture * (0.85 + 0.15 * min(densite * 4, 1.0)), 6)


def _classer_sqlite(db: Session, ctx: TenantContext, question: str,
                    culture_id: Optional[int], type_fragment: Optional[str],
                    limite: int, famille: Optional[str] = None,
                    sources: Optional[frozenset[str]] = None,
                    culture_ou_general: bool = False) -> list[tuple[KnowledgeChunk, KnowledgeDocument, float]]:
    """Repli de test — même sémantique, moteur sans dictionnaire.

    Le classement est fait en Python sur les seuls fragments qui portent au
    moins un lexème de la question : c'est le pendant exact du `@@` PostgreSQL,
    à ceci près que le score est une couverture de termes plutôt qu'un
    `ts_rank_cd`. Les deux restent dans [0, 1] et rangent dans le même ordre sur
    les cas usuels.
    """
    termes = lexemes(question)
    if not termes:
        return []
    requete = _requete_base(db, ctx).filter(
        or_(*[KnowledgeChunk.recherche_fts.like(f"%{terme}%") for terme in termes])
    )
    requete = _restreindre(requete, culture_id, type_fragment, famille, sources, culture_ou_general)

    classees: list[tuple[KnowledgeChunk, KnowledgeDocument, float]] = []
    for fragment, document in requete.all():
        score = score_lexical(termes, (fragment.recherche_fts or "").split())
        if score:
            classees.append((fragment, document, score))
    classees.sort(key=lambda ligne: (-ligne[2], ligne[0].id))
    return classees[:limite]


def _restreindre(requete, culture_id: Optional[int], type_fragment: Optional[str],
                 famille: Optional[str] = None, sources: Optional[frozenset[str]] = None,
                 culture_ou_general: bool = False):
    """[CA6] Restriction par métadonnée — appliquée seulement quand elle existe.

    [US-141 / CA5] `famille` n'est PAS une métadonnée du même ordre : c'est le
    REGISTRE que la question désigne, et il ne se relâche jamais (voir la boucle
    de tentatives dans `rechercher`). « Qu'ai-je noté sur les tomates ? » ne
    demande pas de conseil sur la tomate — elle demande les notes du jardinier.

    [US-283 / CA1] `sources`, la liste blanche du domaine, ne se relâche pas non plus.

    [US-341 / CA1, CA2] `culture_ou_general` : la culture visée ne se relâche pas non plus. Ne passent que les
    fragments de CETTE culture et les fragments généraux (sans culture) : un passage d'une autre culture n'est
    jamais rendu, quelle que soit sa note.
    """
    if famille:
        requete = requete.filter(KnowledgeDocument.famille == famille)
    if sources is not None:
        requete = requete.filter(KnowledgeDocument.source.in_(sorted(sources)))
    if culture_id is not None:
        if culture_ou_general:
            requete = requete.filter(or_(KnowledgeChunk.culture_id == culture_id, KnowledgeChunk.culture_id.is_(None)))
        else:
            requete = requete.filter(KnowledgeChunk.culture_id == culture_id)
    if type_fragment:
        requete = requete.filter(KnowledgeChunk.type == type_fragment)
    return requete


def rechercher(
    db: Session,
    ctx: TenantContext,
    question: str,
    *,
    culture_id: Optional[int] = None,
    type_fragment: Optional[str] = None,
    famille: Optional[str] = None,
    domaine: Optional[str] = None,
    detecter_metadonnees: bool = True,
    culture_stricte: bool = False,
    limite: int = RAG_MAX_PASSAGES,
    seuil: float = RAG_SEUIL_CONFIANCE,
) -> ContexteConnaissance:
    """[CA4 → CA9] Retrouve les passages qui répondent à la question.

    Ne rédige rien, n'appelle aucun modèle, ne lève pas sur une base vide : une
    recherche sans résultat est une issue légitime (`ISSUE_VIDE`), et c'est même
    l'issue la plus utile au début — c'est elle qui dit quoi écrire (CA14).

    [CA6] Les métadonnées restreignent quand elles sont présentes et sont
    IGNORÉES quand elles ne le sont pas. Mieux : si la restriction vide le
    résultat, elle est relâchée et la recherche est rejouée sans elle. Un filtre
    qui vide un résultat est un filtre faux — mieux vaut un passage un peu large
    qu'aucun passage.

    [US-141 / CA5] `famille` fait exception à ce relâchement, parce qu'elle ne
    relève pas de la même nature : c'est le REGISTRE que la question désigne
    elle-même, pas une métadonnée devinée sur le texte. Relevé en production le
    08/09/2026 : « qu'ai-je noté sur les tomates ? » rendait trois fiches
    d'agronomie sur la tomate et pas une seule note du jardinier — le corpus
    général, bien plus vaste et bien plus riche du vocabulaire de la question,
    remporte le classement à tous les coups. Un filtre qui viderait le résultat
    est un filtre faux ; un filtre qui rend le mauvais registre l'est aussi, et
    aucun assouplissement ne peut réparer cela.

    [US-283 / CA1] `domaine` (`application`, `jardinage`, `carnet`) fixe la famille ET
    la liste blanche de ses sources : une source hors liste n'est jamais rendue.

    [US-341 / CA1, CA2] `culture_stricte` : quand une culture est visée (donnée, ou reconnue dans la question), les
    passages d'une AUTRE culture ne sont jamais rendus, quelle que soit leur note. Le relâchement de la culture est
    supprimé : seul le type de question peut se relâcher. Sans culture visée, rien ne change.
    """
    debut = time.monotonic()
    question = (question or "").strip()
    sources: Optional[frozenset[str]] = None
    if domaine is not None:
        if domaine not in FAMILLE_PAR_DOMAINE:
            raise ValueError(f"Domaine inconnu : {domaine!r} (attendu : {', '.join(DOMAINES)})")
        famille = FAMILLE_PAR_DOMAINE[domaine]
        sources = SOURCES_PAR_FAMILLE[famille]
    if not question:
        return ContexteConnaissance(question=question, issue=ISSUE_VIDE)

    if detecter_metadonnees:
        if culture_id is None:
            culture_id = resoudre_culture(db, ctx, question)
        if type_fragment is None:
            type_fragment = detecter_type(question)

    classer = _classer_postgresql if est_postgresql(db) else _classer_sqlite

    # [CA6] Relâchement PROGRESSIF, du plus restrictif au plus large. Une
    # restriction qui vide le résultat ne vaut rien, mais tout relâcher d'un
    # coup jetterait aussi la métadonnée qui, elle, était bonne : la culture est
    # un signal bien plus sûr que le type de question, elle est donc la dernière
    # abandonnée. « des taches sur les feuilles de courgette » ne doit pas
    # perdre « courgette » parce qu'aucun fragment ne porte le type « maladie ».
    tentatives = [(culture_id, type_fragment)]
    stricte = culture_stricte and culture_id is not None
    if culture_id is not None and type_fragment:
        tentatives.append((culture_id, None))
        if not stricte:
            tentatives.append((None, type_fragment))
    if (culture_id is not None or type_fragment) and not stricte:
        tentatives.append((None, None))

    lignes: list = []
    metadonnees: dict[str, str] = {}
    for culture_essai, type_essai in tentatives:
        lignes = classer(db, ctx, question, culture_essai, type_essai, limite, famille, sources,
                         culture_ou_general=stricte)
        if lignes:
            if culture_essai is not None:
                metadonnees["culture_id"] = str(culture_essai)
            if type_essai:
                metadonnees["type"] = type_essai
            break

    passages = tuple(
        Passage(
            reference=fragment.reference,
            titre_document=fragment.titre_document,
            intitule=fragment.intitule,
            contenu=fragment.contenu,
            source=document.source,
            niveau_confiance=document.niveau_confiance,
            score=score,
            prive=fragment.potager_id is not None,
        )
        for fragment, document, score in lignes
    )

    confiance = _confiance_globale(passages)
    # [CA7] Deux issues, et deux seulement. Un passage seulement `indicatif`
    # n'est jamais servi tel quel : le donner comme réponse ferait passer pour
    # établi ce que le corpus lui-même déclare incertain. Il descend en
    # contexte à l'étage 3, qui peut le nuancer.
    suffisant = bool(
        passages
        and confiance >= seuil
        and passages[0].niveau_confiance == NIVEAU_VERIFIE
    )
    if not passages:
        issue = ISSUE_VIDE
    elif suffisant:
        issue = ISSUE_SERVI
    else:
        issue = ISSUE_TRANSMIS

    if stricte:
        metadonnees.setdefault("culture_id", str(culture_id))
    contexte = ContexteConnaissance(
        question=question,
        passages=passages,
        confiance=confiance,
        suffisant=suffisant,
        issue=issue,
        latence_ms=int((time.monotonic() - debut) * 1000),
        metadonnees_appliquees=metadonnees,
    )
    # [CA14] Trace immédiate : le journal en base (`routage_logs`) n'est écrit
    # qu'en fin de cascade, cette ligne-ci sert au diagnostic à chaud.
    #
    # Elle nomme le passage de tête, et pas seulement leur NOMBRE : un
    # `passages=3` sans dire lesquels se lit comme un échec de recherche alors
    # que la bonne section est là. C'est ce qui a fait conclure à tort, le
    # 04/09/2026, qu'une fiche n'avait pas été trouvée — elle l'était, en tête.
    log.info(
        "📚 SAVOIR         │ issue=%-8s │ score=%.3f │ passages=%d │ %d ms │ %s │ '%s'",
        issue, confiance, len(passages), contexte.latence_ms,
        _passages_lisibles(passages),
        question[:60],
    )
    return contexte


def culture_visee(db: Session, ctx: TenantContext, question: str, culture: Optional[str] = None) -> Optional[CultureConfig]:
    """[US-341 / CA1] La culture dont parle le jardinier : celle qu'il a nommée, sinon celle que la question contient."""
    if culture:
        identifiant = resoudre_culture(db, ctx, culture)
    else:
        identifiant = resoudre_culture(db, ctx, question)
    return db.get(CultureConfig, identifiant) if identifiant is not None else None


def a_une_fiche(db: Session, ctx: TenantContext, culture_id: int, famille: Optional[str] = None) -> bool:
    """[US-341 / CA3] Vrai si le corpus a au moins un fragment propre à cette culture (dans la famille donnée)."""
    requete = _requete_base(db, ctx).filter(KnowledgeChunk.culture_id == culture_id)
    if famille:
        requete = requete.filter(KnowledgeDocument.famille == famille)
    return requete.first() is not None


def savoir_du_referentiel(db: Session, ctx: TenantContext, culture: CultureConfig) -> dict:
    """[US-341 / CA3] Ce que le référentiel sait d'une culture sans fiche : sa famille, ses fenêtres et ses durées
    pour la zone du potager. Le texte l'attribue au référentiel et jamais à une fiche de conduite."""
    from app.services import calendrier_cultural as svc_calendrier

    calendrier = svc_calendrier.calendrier_en_dict(svc_calendrier.lire_calendrier(db, culture.nom, ctx.potager_id))
    fenetres, durees = [], []
    for itineraire in calendrier["itineraires"][:1]:
        fenetres = [{"phase": f["phase"], "fenetre": f["affichage"]} for f in itineraire["fenetres"]]
        durees = [{"etape": d["etape"], "duree": d["affichage"]} for d in itineraire["durees"] if d.get("affichage")]
    famille = culture.famille_rel.nom if culture.famille_rel is not None else None
    return {"culture": culture.nom, "famille": famille, "zone_climatique": calendrier["zone_climatique"],
            "fenetres": fenetres, "durees": durees, "source": "référentiel des cultures de l'application"}


def _passages_lisibles(passages: tuple[Passage, ...]) -> str:
    """TOUS les passages retenus, en une bribe lisible dans le journal.

    Nommer le seul passage de tête est pire que de n'en nommer aucun : sur le
    chemin `transmis`, les trois partent ensemble dans le prompt, et la réponse
    peut très bien se construire sur le deuxième et le troisième. Le 04/09/2026,
    une réponse sur l'enroulement des feuilles de tomate était entièrement tirée
    des passages 2 et 3 — le journal ne montrait que le premier, qui traitait
    d'effeuillage, et la relecture est allée chercher dans la mauvaise fiche.

    Le fichier et l'intitulé, pas la référence complète : celle-ci fait parfois
    cent trente caractères et noierait le reste de la ligne.
    """
    if not passages:
        return "passages=—"
    bribes = []
    for rang, passage in enumerate(passages, start=1):
        fichier = passage.reference.rsplit("/", 1)[-1].split("#", 1)[0]
        intitule = (passage.intitule or "préambule")[:38]
        bribes.append(f"{rang}·{fichier}::{intitule}")
    return " ┊ ".join(bribes)


def _confiance_globale(passages: tuple[Passage, ...]) -> float:
    """[CA7] Score de confiance GLOBAL de la recherche, dans [0, 1].

    Le meilleur passage commande, avec un léger bonus quand un second passage
    le corrobore : deux fragments concordants valent mieux qu'un seul, sans que
    la corroboration puisse jamais compenser un premier passage faible — sinon
    la quantité tiendrait lieu de qualité.
    """
    if not passages:
        return 0.0
    meilleur = passages[0].score
    corroboration = passages[1].score if len(passages) > 1 else 0.0
    return round(min(1.0, meilleur + 0.1 * corroboration), 6)


# ─────────────────────────────────────────────────────────────────────────────
# [US-140 / CA8] La réserve due à un contenu non relu
# -----------------------------------------------------------------------------
# « Le niveau de confiance est renseigné par fiche ; une réponse issue d'un
# contenu `indicatif` est servie avec une réserve explicite. »
#
# Un fragment `indicatif` ne peut pas être servi mot pour mot — `rechercher()`
# le refuse déjà, il descend en contexte vers l'étage de raisonnement. Mais il
# en ressortait jusqu'ici sous la même forme qu'une réponse tirée d'une fiche
# relue : rien, dans le message reçu, ne disait au jardinier que la matière
# n'avait pas été vérifiée par quelqu'un qui jardine. Le niveau de confiance
# était un engagement interne, pas une information qui lui parvenait.
#
# La réserve est une PHRASE, pas un pictogramme : elle doit se comprendre sans
# légende, y compris lue à voix haute par la synthèse vocale.
# ─────────────────────────────────────────────────────────────────────────────
RESERVE_INDICATIF = (
    "Cette réponse s'appuie sur une fiche qui n'a pas encore été relue par un "
    "jardinier : prends-la comme une piste à vérifier, pas comme une certitude."
)


def reserve_a_afficher(contexte: ContexteConnaissance) -> str:
    """[US-140 / CA8] La réserve à joindre à une réponse, ou la chaîne vide.

    Décidée sur le passage de TÊTE, celui qui porte la réponse. Un corpus
    entièrement `verifie` ne déclenche donc jamais rien : la réserve doit
    signaler une exception, sinon elle devient un ornement que plus personne ne
    lit — et le jour où elle compte vraiment, elle ne se voit plus.
    """
    if not contexte.passages:
        return ""
    if contexte.passages[0].niveau_confiance == NIVEAU_VERIFIE:
        return ""
    return RESERVE_INDICATIF


# ─────────────────────────────────────────────────────────────────────────────
# [CA7, CA8] Restitution — citation, jamais génération
# ─────────────────────────────────────────────────────────────────────────────
# [US-141 / CA6] Les deux registres, nommés une fois pour toutes ici.
# « Ta note du 12 mai indique… » et « en général… » ne disent pas la même chose,
# et les confondre revient à faire dire au jardinier ce qu'il n'a pas dit. Le
# vocabulaire est donc écrit à un seul endroit, partagé par le chemin servi (à
# coût nul) et par le contexte qui descend vers l'étage de raisonnement.
REGISTRE_MEMOIRE = "📓 Ce que tu avais noté"
REGISTRE_GENERAL = "🌱 En général"

# [US-141] Combien de NOTES une restitution rend, quand plusieurs répondent.
# Aligné sur `RAG_MAX_PASSAGES`, qui borne déjà la recherche : cette constante ne
# dit rien de plus que « la restitution ne perd plus rien de ce que la recherche
# a trouvé ».
#
# Relevé en production le 09/09/2026, potager 1 : « qu'avais je noté sur mes
# tomates ? » retrouvait les trois notes attendues (evenement-472, 355, 363 ;
# score 0,733 ; issue=servi) et n'en affichait qu'une. Elles n'étaient pas
# manquées, elles étaient JETÉES ici — `restituer` ne gardait qu'un bloc par
# registre. Une note trouvée puis tue est pire qu'une note non trouvée : le
# jardinier conclut qu'il n'avait rien écrit.
MAX_NOTES_RESTITUEES = RAG_MAX_PASSAGES


def _bloc_memoire(passage: Passage) -> str:
    """[CA5] Une note restituée : sa date, sa parcelle, puis son texte CITÉ.

    Les guillemets ne sont pas un ornement : ils disent que ce qui suit n'a pas
    été retouché. `titre_document` porte la date et la parcelle (voir
    `memoire_potager.titre_note`), donc le CA5 est servi par la même chaîne qui
    a permis de retrouver la note — l'un ne peut pas dériver de l'autre.
    """
    return f"{REGISTRE_MEMOIRE} — {passage.titre_document} :\n« {passage.contenu.strip()} »"


def _blocs_memoire(notes: list[Passage]) -> str:
    """[US-141 / CA5] Une OU PLUSIEURS notes, sous un seul en-tête de registre.

    Une note seule garde la forme historique, caractère pour caractère : c'est le
    cas de très loin le plus fréquent, et rien ne justifierait de le remanier.
    Plusieurs notes émettent `REGISTRE_MEMOIRE` une fois, puis un bloc chacune —
    répéter « 📓 Ce que tu avais noté » trois fois de suite lirait comme trois
    réponses là où il n'y a qu'un carnet.

    Chaque note garde son titre : c'est lui qui porte la date et la parcelle
    (voir `memoire_potager.titre_note`), donc ce qui distingue deux notes l'une
    de l'autre. Les fondre en une liste sans dates les rendrait interchangeables.
    """
    if len(notes) == 1:
        return _bloc_memoire(notes[0])
    corps = "\n\n".join(
        f"• {p.titre_document} :\n« {p.contenu.strip()} »" for p in notes
    )
    return f"{REGISTRE_MEMOIRE} :\n\n{corps}"


def _bloc_general(passage: Passage, *, etiquete: bool) -> str:
    """Un passage du savoir partagé, recopié tel quel, avec sa source."""
    corps = passage.contenu.strip()
    if etiquete:
        corps = f"{REGISTRE_GENERAL} :\n{corps}"
    if passage.source:
        corps = f"{corps}\n\n_Source : {passage.source}_"
    return corps


def restituer(
    contexte: ContexteConnaissance,
    max_notes: int = MAX_NOTES_RESTITUEES,
) -> str:
    """Assemble la réponse servie directement, à coût nul (CA7).

    Aucune rédaction : le texte est celui du fragment, recopié tel qu'il a été
    relu et versionné, suivi de sa source. Cette fonction ne fait que coller —
    elle n'a aucune raison d'exister ailleurs qu'ici, et surtout aucune raison
    d'appeler un modèle.

    [US-141 / CA6] Quand les passages retenus mêlent la mémoire du potager et le
    savoir général, les deux sont rendus SÉPARÉMENT et étiquetés. Le passage de
    tête commande l'ordre — c'est lui qui répond. Fondre les deux en un seul
    paragraphe reviendrait à présenter comme une vérité générale ce que le
    jardinier a observé chez lui, ou l'inverse : les deux erreurs sont graves, et
    ce sont précisément celles que le CA6 interdit.

    [US-141 / CA5] Les deux registres ne se comptent PAS de la même façon, et
    c'est le seul point de conception de cette fonction :

    - la mémoire rend jusqu'à `max_notes` notes. Trois notes du jardinier sont
      trois faits datés distincts, dont aucun ne redit l'autre — en taire deux
      lui fait croire qu'il n'avait rien écrit (constat de production du
      09/09/2026, voir `MAX_NOTES_RESTITUEES`) ;
    - le savoir général reste à UN seul passage. Trois fiches d'agronomie sur le
      même sujet sont trois façons de dire la même chose : les empiler est du
      bruit, et le classement a déjà désigné la meilleure.
    """
    if not contexte.passages:
        return ""
    tete = contexte.passages[0]
    notes = [p for p in contexte.passages if p.prive][:max_notes]
    general = next((p for p in contexte.passages if not p.prive), None)
    mixte = bool(notes) and general is not None

    if tete.prive:
        blocs = [_blocs_memoire(notes)]
        if general is not None:
            blocs.append(_bloc_general(general, etiquete=True))
    else:
        blocs = [_bloc_general(tete, etiquete=mixte)]
        if notes:
            blocs.append(_blocs_memoire(notes))
    return "\n\n".join(blocs)


def contexte_pour_raisonnement(contexte: ContexteConnaissance, max_passages: int = RAG_MAX_PASSAGES) -> str:
    """[CA7] Ce qui descend vers l'étage 3 quand la confiance est insuffisante.

    Des passages étiquetés, pas une réponse : l'étage de raisonnement reçoit de
    la matière et reste seul à rédiger. Une confiance insuffisante ne déclare
    donc jamais la question sans réponse — elle change seulement d'étage.

    [US-141 / CA6] L'étiquette dit le REGISTRE avant de dire la source. Un
    modèle à qui l'on donne, dans le même bloc, une note du jardinier et une
    fiche d'agronomie n'a aucun moyen de savoir laquelle est la parole de son
    interlocuteur — et il attribuera l'une à l'autre. La distinction des deux
    registres ne peut donc pas être demandée au seul prompt : elle doit être
    portée par la matière elle-même.
    """
    if not contexte.passages:
        return ""
    blocs = []
    for passage in contexte.passages[:max_passages]:
        if passage.prive:
            registre = (
                "MÉMOIRE DU POTAGER — note écrite par le jardinier lui-même, "
                "à citer sans la reformuler"
            )
        else:
            registre = "SAVOIR GÉNÉRAL"
        blocs.append(
            f"[{registre} | {passage.titre_complet} — {passage.source}, "
            f"{passage.niveau_confiance}]\n{passage.contenu.strip()}"
        )
    return "\n\n".join(blocs)


# ─────────────────────────────────────────────────────────────────────────────
# [CA10, CA11, CA12] Écriture — appelée par l'outil d'ingestion, et par lui seul
# ─────────────────────────────────────────────────────────────────────────────
@dataclass(frozen=True)
class FragmentAIngerer:
    """Un fragment prêt à indexer, tel que le découpage l'a produit."""

    reference: str
    ordre: int
    intitule: Optional[str]
    contenu: str
    culture_id: Optional[int] = None
    type: Optional[str] = None
    saison: Optional[str] = None
    # Alias d'indexation extraits de la fiche : indexés au poids du titre,
    # jamais stockés dans `contenu`, donc jamais affichés.
    termes_indexation: str = ""


def valider_entete(famille: str, niveau_confiance: str,
                   potager_id: Optional[int] = None) -> None:
    """Refuse un vocabulaire hors périmètre à l'écriture — l'ingestion doit
    échouer sur un en-tête fautif, pas indexer un document inclassable.

    [US-141 / CA1] Une note du jardinier s'écrit avec le `potager_id` de son
    potager, **jamais** avec un `potager_id` nul. Le refus est posé ici, au seul
    point d'écriture de la table, plutôt que dans le module qui indexe les
    notes : c'est ce qui rend l'invariant vrai de tout chemin d'écriture, y
    compris de ceux qui n'existent pas encore.
    """
    if famille not in FAMILLES:
        raise ValueError(f"Famille inconnue : {famille!r} (attendu : {', '.join(sorted(FAMILLES))})")
    if niveau_confiance not in NIVEAUX_CONFIANCE:
        raise ValueError(
            f"Niveau de confiance inconnu : {niveau_confiance!r} "
            f"(attendu : {', '.join(sorted(NIVEAUX_CONFIANCE))})"
        )
    if famille == FAMILLE_MEMOIRE_POTAGER and potager_id is None:
        raise ValueError(
            "Un document de la famille 'memoire_potager' doit porter un potager_id : "
            "une note du jardinier n'est jamais un savoir partagé (US-141 / CA1)"
        )


def enregistrer_document(
    db: Session,
    *,
    reference: str,
    titre: str,
    famille: str,
    source: str,
    niveau_confiance: str,
    empreinte: str,
    potager_id: Optional[int] = None,
) -> tuple[KnowledgeDocument, bool]:
    """[CA10] Crée ou met à jour le document. Retourne `(document, inchangé)`.

    `inchangé` vrai signifie « même empreinte » : l'appelant n'a alors rien à
    réécrire, et c'est exactement ce qui rend l'ingestion idempotente — un rejeu
    sans modification ne touche pas une ligne.
    """
    valider_entete(famille, niveau_confiance, potager_id)
    document = (
        db.query(KnowledgeDocument)
        .filter(KnowledgeDocument.reference == reference)
        .first()
    )
    if document is None:
        document = KnowledgeDocument(
            reference=reference, titre=titre, famille=famille, source=source,
            niveau_confiance=niveau_confiance, empreinte=empreinte, potager_id=potager_id,
        )
        db.add(document)
        db.flush()
        return document, False

    if document.empreinte == empreinte:
        return document, True

    document.titre = titre
    document.famille = famille
    document.source = source
    document.niveau_confiance = niveau_confiance
    document.empreinte = empreinte
    document.potager_id = potager_id
    document.mis_a_jour_le = datetime.utcnow()
    db.flush()
    return document, False


def remplacer_fragments(
    db: Session, document: KnowledgeDocument, fragments: Iterable[FragmentAIngerer],
) -> tuple[int, list[str]]:
    """[CA11] Remplace INTÉGRALEMENT les fragments d'un document.

    Retourne le nombre de fragments écrits et **toutes** les références que le
    document portait avant le remplacement — ce sont elles que l'appelant passe
    à `cache_questions.invalider_par_fragment` (US-095 / CA10).

    Toutes, et non les seules références disparues : une section corrigée garde
    son intitulé, donc sa référence, alors que son CONTENU vient de changer. Ne
    retenir que les références disparues laisserait vivre pendant des mois
    exactement la réponse erronée que le CA11 veut faire tomber — la correction
    la plus fréquente étant précisément celle qui ne renomme rien.

    Remplacement complet plutôt que réconciliation fragment par fragment : le
    découpage lui-même change quand le document change (une section coupée en
    deux, deux sections fusionnées), et une réconciliation par intitulé ferait
    survivre des fragments qui n'existent plus dans le texte relu.
    """
    anciennes = [
        reference
        for (reference,) in db.query(KnowledgeChunk.reference)
        .filter(KnowledgeChunk.document_id == document.id)
        .all()
    ]
    db.query(KnowledgeChunk).filter(KnowledgeChunk.document_id == document.id).delete(
        synchronize_session=False
    )
    # Les fragments supprimés peuvent rester dans l'identity map de la session
    # appelante ; sans cela, un moteur qui réattribue les mêmes identifiants
    # (SQLite) déclencherait un avertissement d'identité au réinsertion.
    db.expire_all()

    ecrits = 0
    for fragment in fragments:
        db.add(KnowledgeChunk(
            document_id=document.id,
            # [CA2] Dénormalisation depuis le document : jamais saisie à part,
            # sans quoi les deux valeurs pourraient diverger et le filtre
            # d'isolation porterait sur la mauvaise.
            potager_id=document.potager_id,
            reference=fragment.reference,
            ordre=fragment.ordre,
            titre_document=document.titre,
            intitule=fragment.intitule,
            contenu=fragment.contenu,
            culture_id=fragment.culture_id,
            type=fragment.type,
            saison=fragment.saison,
            recherche_fts=valeur_recherche_fts(
                db, document.titre, fragment.intitule, fragment.contenu,
                fragment.termes_indexation,
            ),
        ))
        ecrits += 1
    db.flush()
    return ecrits, anciennes


def supprimer_document(db: Session, reference: str) -> tuple[int, list[str]]:
    """Retire un document et ses fragments — pour un fichier disparu du dépôt.
    Retourne `(fragments supprimés, références retirées)`, à invalider comme
    pour une réingestion (CA11)."""
    document = (
        db.query(KnowledgeDocument)
        .filter(KnowledgeDocument.reference == reference)
        .first()
    )
    if document is None:
        return 0, []
    references = [
        ref for (ref,) in db.query(KnowledgeChunk.reference)
        .filter(KnowledgeChunk.document_id == document.id).all()
    ]
    db.query(KnowledgeChunk).filter(KnowledgeChunk.document_id == document.id).delete(
        synchronize_session=False
    )
    db.delete(document)
    db.flush()
    return len(references), references


def purger_potager(db: Session, potager_id: int) -> int:
    """Supprime la connaissance PRIVÉE d'un potager — appelée par la purge
    physique (`app.services.potagers.purger_potager`, US-084 / CA7). Le savoir
    global (`potager_id IS NULL`) n'est jamais touché : il n'appartient à
    personne. Ne commit pas — la purge est une transaction unique."""
    supprimes = (
        db.query(KnowledgeChunk)
        .filter(KnowledgeChunk.potager_id == potager_id)
        .delete(synchronize_session=False)
    )
    db.query(KnowledgeDocument).filter(KnowledgeDocument.potager_id == potager_id).delete(
        synchronize_session=False
    )
    return supprimes


def compter(db: Session) -> dict[str, int]:
    """Volumétrie du socle — utilisée par l'outil d'ingestion et la mesure du
    CA13. Lecture d'administration, hors périmètre tenant : elle ne rend aucun
    contenu, seulement des compteurs."""
    return {
        "documents": db.query(func.count(KnowledgeDocument.id)).scalar() or 0,
        "fragments": db.query(func.count(KnowledgeChunk.id)).scalar() or 0,
    }
