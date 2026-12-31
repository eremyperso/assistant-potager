"""
database/models.py — Modèles SQLAlchemy pour l'Assistant Potager
-----------------------------------------------------------------
[US-001] Ajout colonne type_organe_recolte sur Evenement
[US-001] Ajout modèle CultureConfig (table culture_config)
[US-040] Ajout socle multi-tenant (User, Potager, PotagerMembre) + potager_id
[US-044] Ajout credentials web (mot_de_passe_hash, email_verifie) sur User
[US-044] Ajout token de vérification d'e-mail (verification_token_*) sur User
[US-045] Ajout modèle LiaisonTelegram (codes de liaison chat_id ⇄ compte web)
[US-046] Ajout User.potager_actif_id (potager sélectionné par l'utilisateur)
[US-048] Ajout modèle Invitation (codes d'invitation à rejoindre un potager)
[US-092] Ajout modèle ConsoTokens (mesure de consommation LLM par potager)
[US-097] Ajout modèles RoutageLog et RoutageRetour (observabilité cascade + retour jardinier)
[US-095] Ajout modèle QuestionCache (table questions_cache — cache de réponses)
[US-166] Ajout modèle ReferentielSource (registre de sources) + rattachement
         source_id sur familles_botaniques et famille_source_id sur culture_config
[US-161] Ajout des attributs agronomiques de conduite sur culture_config
         (exposition, besoin_eau, profondeur_semis_cm, rusticite_min_c) et de
         leur source respective
[US-163] Ajout du modèle AssociationCulture (table association_culture) et
         de l'index composite evenements(parcelle_id, date) pour la rotation
[US-162] Ajout des modèles Bioagresseur et CultureBioagresseur (identités de
         bioagresseurs + arête culture × bioagresseur, isolation potager_id)
[US-098] Ajout des modèles KnowledgeDocument et KnowledgeChunk (socle de
         connaissance interrogeable en plein texte) + colonnes score_savoir /
         issue_savoir sur routage_logs
[US-068] Ajout du référentiel de calendrier cultural (ItineraireCultural,
         FenetreCulturale, DureeCulturale) et de Potager.zone_climatique
[US-224] GesteIntention devient une file (etat, traite_le, motif_refus,
         avertissement_le) et ajout du modèle FileGestesReglage (relance)
[US-259] GesteIntention devient Proposition (table `propositions`, nature
         geste | commande | plan) et ajout du modèle EchangeConversation
"""
from sqlalchemy import Column, Integer, BigInteger, SmallInteger, String, Text, Float, Date, DateTime, Boolean, ForeignKey, Index, UniqueConstraint, CheckConstraint, JSON
# [US-098] TSVECTOR est un type du dialecte PostgreSQL ; l'importer ne charge
# aucun pilote (psycopg2 n'est sollicité qu'à la création du moteur). Le
# `with_variant(Text(), "sqlite")` posé sur la colonne laisse les tests tourner
# en SQLite en mémoire, sans branchement dans le modèle.
from sqlalchemy.dialects.postgresql import TSVECTOR
from sqlalchemy.sql import func, text
from sqlalchemy.orm import relationship
from database.db import Base


class User(Base):
    """[US-040] Utilisateur de la plateforme (compte web et/ou Telegram lié)."""
    __tablename__ = "users"

    id               = Column(Integer, primary_key=True, index=True)
    email            = Column(String(255), unique=True, nullable=True)
    telegram_chat_id = Column(BigInteger, unique=True, nullable=True)
    nom              = Column(String(100), nullable=True)
    cree_le          = Column(DateTime, server_default=func.now())

    # [US-044] Credentials web — NULL pour un compte Telegram-only (US-045)
    mot_de_passe_hash = Column(String(255), nullable=True)
    email_verifie     = Column(Boolean, default=False, nullable=False)

    # [US-044] Token de vérification d'e-mail (CA9-CA12) — seul le hash est
    # stocké, jamais la valeur brute (envoyée uniquement dans l'e-mail Brevo).
    # Usage unique : verification_token_utilise_le suit le même pattern que
    # LiaisonTelegram.utilise_le (US-045).
    verification_token_hash      = Column(String(255), nullable=True)
    verification_token_expire_le = Column(DateTime, nullable=True)
    verification_token_utilise_le = Column(DateTime, nullable=True)

    # [US-057] Token de réinitialisation de mot de passe — même principe que
    # verification_token_* ci-dessus (hash seul stocké, usage unique, TTL 1h
    # géré côté service plutôt qu'en base).
    reset_mdp_token_hash      = Column(String(255), nullable=True)
    reset_mdp_token_expire_le = Column(DateTime, nullable=True)
    reset_mdp_token_utilise_le = Column(DateTime, nullable=True)

    # [US-090] Identité fédérée Google — claim `sub` de l'id_token OIDC, stable
    # et opaque (jamais l'e-mail, qui peut changer côté Google). UNIQUE : un
    # même compte Google ne peut être rattaché qu'à un seul utilisateur (CA14).
    # Volontairement PAS de colonne `auth_provider` mono-valuée (CA15) : un
    # compte peut cumuler mot de passe, Google et Telegram — les méthodes
    # actives se déduisent de mot_de_passe_hash / google_sub / telegram_chat_id,
    # et le fournisseur utilisé est une propriété de l'événement de connexion
    # (journalisé), pas de l'utilisateur.
    google_sub = Column(String(255), unique=True, nullable=True)

    # [US-046] Potager actuellement sélectionné — NULL tant qu'aucun choix n'a
    # encore été fait (sélection auto silencieuse si un seul potager, sinon
    # choix explicite via /potager ou le sélecteur PWA).
    potager_actif_id = Column(Integer, ForeignKey("potagers.id"), nullable=True)

    # [US-272 / CA9] Un compte sans Telegram lié est invité UNE fois, depuis le panneau du
    # compagnon, à le lier (migration_v68). NULL : pas encore invité.
    invitation_telegram_le = Column(DateTime, nullable=True)


class LiaisonTelegram(Base):
    """[US-045] Code à usage unique liant un telegram_chat_id à un compte web."""
    __tablename__ = "liaisons_telegram"

    id         = Column(Integer, primary_key=True, index=True)
    code       = Column(String(8), unique=True, nullable=False, index=True)
    user_id    = Column(Integer, ForeignKey("users.id"), nullable=False)
    cree_le    = Column(DateTime, server_default=func.now())
    expire_le  = Column(DateTime, nullable=False)
    utilise_le = Column(DateTime, nullable=True)


class Potager(Base):
    """[US-040] Un potager (jardin partagé) — le tenant de l'application."""
    __tablename__ = "potagers"

    id               = Column(Integer, primary_key=True, index=True)
    nom              = Column(String(100), nullable=False)
    ville            = Column(String(255), nullable=True)  # [US-074] libellé affichable, jamais géocodé côté serveur
    latitude         = Column(Float, nullable=True)
    longitude        = Column(Float, nullable=True)
    # [US-193 / CA1, CA2] Altitude (m) de la ville choisie, renseignée AVEC les
    # coordonnées (recherche de ville Open-Meteo) — jamais saisie à la main.
    # NULL = inconnue : la zone déduite ne suppose alors jamais « montagnard ».
    altitude         = Column(Float, nullable=True)
    proprietaire_id  = Column(Integer, ForeignKey("users.id"), nullable=False)
    plan             = Column(String(20), default="free")
    cree_le          = Column(DateTime, server_default=func.now())
    # [US-080] Cycle de vie du LIEU physique — 'actif' | 'archive' | 'supprime'
    # (valeurs sans accent en base, libellés accentués côté affichage uniquement).
    # Axe indépendant de `plan` : un potager gratuit comme payant peut être archivé.
    etat             = Column(String(20), nullable=False, default="actif", server_default="actif")
    archive_le       = Column(DateTime, nullable=True)   # renseigné par US-083
    supprime_le      = Column(DateTime, nullable=True)   # soft-delete + délai de grâce, US-084
    # [US-068 / CA7] Zone climatique CHOISIE par le jardinier — 'oceanique' |
    # 'continental' | 'mediterraneen' | 'montagnard' (sans accent en base, comme
    # `etat`). NULL = aucun choix explicite : la zone se DÉDUIT alors de la
    # localisation, à la lecture, puis retombe sur la zone par défaut (CA8).
    # Aucune zone déduite n'est jamais stockée ici — une seule règle de
    # déduction, `app.services.calendrier_cultural.zone_depuis_localisation`,
    # et un potager relocalisé suit sa nouvelle localisation sans rejeu.
    zone_climatique  = Column(String(20), nullable=True)
    # [US-209 / CA1, CA2 / migration_v55] Dernier numéro de lot de pépinière
    # attribué dans CE potager. Incrémenté dans la transaction du semis, jamais
    # abaissé : un numéro n'est pas réutilisé, même après suppression.
    compteur_lots    = Column(Integer, nullable=False, default=0, server_default="0")
    # [US-294 / CA6] Le propriétaire interdit les assistants IA externes (MCP) pour ce potager. Migration v70.
    assistants_externes_interdits = Column(Boolean, nullable=False, default=False, server_default=text("false"))

    # [US-326 / migration_v76] Géométrie du potager sur le plan vue du dessus :
    # emprise (m), angle du plan, orientation du nord (8 directions). Bornes et
    # vocabulaire : CHECK `ck_potagers_geometrie`, revalidés par
    # `app.services.geometrie` (SQLite ne porte pas les CHECK ajoutés après coup).
    emprise_longueur_m = Column(Float, nullable=True)
    emprise_largeur_m  = Column(Float, nullable=True)
    angle_deg          = Column(Float, nullable=True)
    orientation_nord   = Column(String(2), nullable=True)

    # [US-374 / migration_v84] La clôture de saison n'est proposée d'elle-même qu'une fois (D8).
    cloture_proposee_le = Column(DateTime, nullable=True)


class PotagerMembre(Base):
    """[US-040] Appartenance d'un utilisateur à un potager, avec son rôle."""
    __tablename__ = "potager_membres"

    user_id    = Column(Integer, ForeignKey("users.id"), primary_key=True)
    potager_id = Column(Integer, ForeignKey("potagers.id"), primary_key=True)
    role       = Column(String(10), nullable=False)  # 'owner' | 'editor' | 'lecteur'

    # [US-258] Profil d'échange du compagnon : propre au couple (jardinier, potager).
    # `prenom_compagnon` NULL = jamais donné ; le registre ne change que le TON.
    prenom_compagnon    = Column(String(30), nullable=True)
    registre_compagnon  = Column(String(12), nullable=False, default="voisin", server_default="voisin")
    compagnon_accueilli = Column(Boolean, nullable=False, default=False, server_default=text("false"))
    # [US-265] Profil, partie 2 : le niveau n'est écrit que sur confirmation (NULL = pas
    # encore choisi) ; les objectifs de saison sont 3 au plus (JSON : liste de textes).
    niveau_compagnon    = Column(String(10), nullable=True)
    objectifs_saison    = Column(JSON, nullable=True)
    # [US-267] Profil, partie 3 : les messages spontanés. Mode par thème (JSON
    # {theme: {"mode", "le", "auto"}}, thème absent = défaut), plage de silence et heure du
    # point du matin (NULL = 21 h, 8 h, 8 h). Lus par le distributeur.
    proactivite_compagnon = Column(JSON, nullable=True)
    silence_debut         = Column(SmallInteger, nullable=True)
    silence_fin           = Column(SmallInteger, nullable=True)
    heure_resume          = Column(SmallInteger, nullable=True)

    __table_args__ = (
        CheckConstraint("registre_compagnon IN ('sobre', 'voisin', 'gouailleur')",
                        name="ck_potager_membres_registre_compagnon"),
        CheckConstraint("niveau_compagnon IS NULL OR niveau_compagnon IN ('debutant', 'confirme')",
                        name="ck_potager_membres_niveau_compagnon"),
        CheckConstraint(
            "(silence_debut IS NULL OR silence_debut BETWEEN 0 AND 23)"
            " AND (silence_fin IS NULL OR silence_fin BETWEEN 0 AND 23)"
            " AND (heure_resume IS NULL OR heure_resume BETWEEN 0 AND 23)",
            name="ck_potager_membres_heures_compagnon",
        ),
    )


class Invitation(Base):
    """[US-048] Code à usage unique invitant un utilisateur à rejoindre un potager
    avec un rôle proposé — même principe que LiaisonTelegram (US-045), TTL plus
    long (jours, pas minutes) car destiné à être partagé hors ligne (e-mail, lien)."""
    __tablename__ = "invitations"

    id            = Column(Integer, primary_key=True, index=True)
    code          = Column(String(8), unique=True, nullable=False, index=True)
    potager_id    = Column(Integer, ForeignKey("potagers.id"), nullable=False)
    invite_par_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    email_invite  = Column(String(255), nullable=True)
    role_propose  = Column(String(10), nullable=False)  # 'editor' | 'lecteur'
    cree_le       = Column(DateTime, server_default=func.now())
    expire_le     = Column(DateTime, nullable=False)
    utilisee_le   = Column(DateTime, nullable=True)


class Evenement(Base):
    __tablename__ = "evenements"

    id             = Column(Integer, primary_key=True, index=True)
    # ⚠️ Plus de server_default : on passe toujours la date explicitement
    # pour respecter "hier", "lundi dernier", etc.
    date           = Column(DateTime, nullable=True, index=True)

    # Action principale
    type_action    = Column(String, index=True)

    # Culture
    culture        = Column(String, index=True)
    variete        = Column(String)

    # Quantité
    quantite       = Column(Float)
    unite          = Column(String)

    # Localisation
    # [migration_v12] colonne parcelle (texte dénormalisé) supprimée — parcelle_id est l'unique référence
    parcelle_id    = Column(Integer, ForeignKey("parcelles.id"), nullable=True, index=True)
    rang           = Column(Integer)   # [migration_v3] INTEGER (pas String) — MULTIPLICATEUR (US-198)
    # [US-326 / migration_v76] POSITION du premier rang occupé (1 à nb_rangs), dite
    # à l'installation (« au rang 3 »). Rien à voir avec `rang` ci-dessus.
    rang_position   = Column(SmallInteger, nullable=True)
    # [US-326 / P4] Longueur occupée (m) sur un rang PARTAGÉ — n'existe que si la
    # parcelle a une longueur : sans elle, un rang ne porte qu'une culture.
    rang_longueur_m = Column(Float, nullable=True)

    # Détails
    duree          = Column(Integer)
    traitement     = Column(String)
    commentaire    = Column(String)

    # Texte original dicté (+ traces [CORR ...])
    texte_original = Column(String)

    # [US-001] Classification agronomique héritée depuis culture_config
    # Valeurs : "végétatif" | "reproducteur" | null
    type_organe_recolte = Column(String, nullable=True)

    # [US_Enregistrer_mise_en_godet] Pépinière : nb graines semées → nb plants obtenus
    nb_graines_semees   = Column(Integer, nullable=True)
    nb_plants_godets    = Column(Integer, nullable=True)

    # [migration_v12] Traçabilité pépinière : événement source (semis → godet → plantation)
    origine_graines_id  = Column(Integer, ForeignKey("evenements.id", ondelete="SET NULL"), nullable=True)

    # [US-029] Chaînage plantation → godet(s) source (IDs séparés par ";" si multi-lots)
    source_evenement_ids = Column(String, nullable=True)

    # [US-094 / CA10 / migration_v34] Chemin qui a produit cet évènement :
    # "deterministe" (grammaire de llm/parseur_deterministe.py, zéro jeton) |
    # "llm" (parsing par le modèle) | NULL (antérieur à l'US).
    # Instrumentation seule : aucune condition métier, aucun gabarit et aucun
    # message utilisateur ne lit cette colonne.
    origine_parsing = Column(String, nullable=True)

    # [US-169 / CA1 / migration_v35] Origine de `date` : "explicite" (dictée en
    # clair) | "relative_resolue" (ex. "hier") | "presumee" (aucun ancrage,
    # convention "aujourd'hui") | "modele_incertain" (date rendue par le
    # modèle, origine non connaissable) | NULL (antérieur à l'US, ou chemin
    # d'écriture qui ne sait pas conclure — jamais deviné, voir CA7).
    # Instrumentation seule, même invariant que `origine_parsing` ci-dessus.
    date_source = Column(String, nullable=True)

    # [US-069 / CA1 / migration_v47] Contexte d'un SEMIS : "pepiniere" (hors sol,
    # en godet) | "pleine_terre" (semis direct en parcelle) | NULL (non précisé,
    # ou geste autre qu'un semis). Jamais présumé : NULL reste NULL (CA5).
    # Ne pilote AUCUN calcul de stock (CA8) — le seul lecteur est
    # app/services/contexte_semis.py (statistiques, fenêtre conseillée).
    contexte_semis = Column(String(16), nullable=True)

    # [US-209 / CA1 / migration_v55] Numéro court du LOT de pépinière que forme ce
    # semis : unique par potager, attribué à l'enregistrement par
    # database/numerotation_lots.py, jamais réutilisé. Distinct de `id` (global,
    # il changerait de sens à chaque import). NULL = semis hors pépinière.
    numero_lot = Column(Integer, nullable=True)

    # [US-212 / migration_v57] Une LEVÉE (comptage des graines levées d'un lot) peut être
    # déclarée terminée : la germination du lot est alors close, les graines non levées
    # sont soldées. NULL pour tout autre geste ; FALSE/NULL pour une levée encore en cours.
    levee_terminee = Column(Boolean, nullable=True)

    # [US-241 / migration_v58] Pépinière d'ORIGINE d'un déplacement chiffré (d'où partent
    # les godets ; NULL = emplacement jamais renseigné), ou d'une plantation, perte ou vente
    # qui retire des godets d'un lot réparti (NULL = non dite). NULL pour tout autre geste.
    parcelle_origine_id = Column(Integer, ForeignKey("parcelles.id", ondelete="SET NULL"), nullable=True)

    # [US-394 / CA7 / migration_v85] La raison dite d'un geste et à qui des plants sont allés.
    # `est_don` : une sortie de plants offerte — même stock qu'une vente, jamais comptée comme telle.
    motif        = Column(Text, nullable=True)
    destinataire = Column(String(120), nullable=True)
    est_don      = Column(Boolean, nullable=True)

    # [US-040] Rattachement tenant, backfillé = potager #1.
    # [US-042 / migration_v17] NOT NULL en production — laissé nullable=True ici
    # (comme Evenement.parcelle_id, cf. CLAUDE.md) pour que les fixtures de tests
    # SQLite existantes n'aient pas à fournir potager_id partout ; le scoping
    # applicatif réel se fait par ctx.potager_id dans app/services/, pas par
    # cette contrainte ORM. La contrainte NOT NULL réelle vit dans le schéma SQL.
    # default=1 (= app.services.context.DEFAULT_POTAGER_ID) : toute création sans
    # potager_id explicite (tests existants, scripts) tombe sur le potager #1,
    # cohérent avec default_context() tant que le multi-potager réel n'existe pas.
    potager_id = Column(Integer, ForeignKey("potagers.id"), nullable=True, default=1)

    # Relation vers la parcelle — permet d'accéder à e.parcelle_rel.nom
    parcelle_rel = relationship("Parcelle", foreign_keys=[parcelle_id])

    __table_args__ = (
        Index("idx_evenements_potager_date", "potager_id", "date"),
        # [US-163/CA12] Historique d'une parcelle par campagne — requête posée
        # par app.services.rotation.evaluer_rotation.
        Index("idx_evenements_parcelle_date", "parcelle_id", "date"),
        # [US-209 / CA1] Un numéro de lot est unique dans son potager.
        Index(
            "ux_evenements_potager_numero_lot", "potager_id", "numero_lot", unique=True,
            postgresql_where=text("numero_lot IS NOT NULL"),
            sqlite_where=text("numero_lot IS NOT NULL"),
        ),
    )

    @property
    def parcelle(self) -> str | None:
        """Nom de la parcelle (compatibilité avec l'ancien champ texte dénormalisé)."""
        return self.parcelle_rel.nom if self.parcelle_rel else None


class CultureConfig(Base):
    """
    [US-001] Configuration des cultures avec leur type d'organe récolté.

    Permet de distinguer :
    - "végétatif"    : récolte destructive (salade, carotte, radis...)
                       → 1 récolte = 1 plant consommé/détruit
    - "reproducteur" : récolte continue (tomate, courgette, poivron...)
                       → la plante reste en vie, produit plusieurs fois
    """
    __tablename__ = "culture_config"

    id                      = Column(Integer, primary_key=True, index=True)
    nom                     = Column(String, unique=True, index=True, nullable=False)
    type_organe_recolte     = Column(String, nullable=False)   # "végétatif" | "reproducteur"
    description_agronomique = Column(String)
    espacement              = Column(String, nullable=True)    # ex: "30 × 40 cm"
    surface_m2              = Column(Float,  nullable=True)    # surface au sol par plant en m²

    # [US-040] NULL = fiche référentiel globale partagée entre potagers ;
    # non NULL = fiche personnalisée à un potager (le backfill ne force pas
    # cette colonne, contrairement aux tables purement métier)
    potager_id               = Column(Integer, ForeignKey("potagers.id"), nullable=True, index=True)

    # [US-067 / CA1] Famille botanique — référence vers la table dédiée, jamais
    # un libellé texte ici : le délai de retour (FamilleBotanique) est un
    # attribut de la FAMILLE, pas de la culture (voir FamilleBotanique
    # ci-dessous). NULL = famille non renseignée, affichée "Autres" (CA3).
    famille_id                = Column(Integer, ForeignKey("familles_botaniques.id"), nullable=True, index=True)
    famille_rel               = relationship("FamilleBotanique", foreign_keys=[famille_id])

    # [US-166 / CA1-CA3] Origine du rattachement `famille_id` — jamais l'origine
    # de la fiche culture_config elle-même, qui naît de la dictée du jardinier.
    # Renseignée que la famille vienne d'un import (`wikidata`) ou d'une
    # correction au bot (`saisie_manuelle`) : il n'existe aucune donnée sans
    # origine. NULL = rattachement antérieur à l'US, origine non connaissable —
    # jamais devinée après coup.
    famille_source_id         = Column(Integer, ForeignKey("referentiel_source.id"), nullable=True, index=True)
    famille_source_rel        = relationship("ReferentielSource", foreign_keys=[famille_source_id])

    # ── [US-161 / CA1, CA2] Attributs agronomiques de conduite ────────────────
    # Rien que des attributs : de la donnée qui s'affiche, se filtre et se trie
    # sans jamais passer par un modèle de langage. Tous nullables — un attribut
    # non renseigné se lit « non renseigné » (CA4), jamais deviné ni moyenné.
    #
    # ⚠️ Aucun attribut de calendrier ici (CA8) : ni fenêtre de semis, ni durée
    # de germination, ni date — ils appartiennent au référentiel calendrier
    # d'US-068. Ni aucune relation (CA9) : associations, rotations et
    # bioagresseurs sont des arêtes (US-162, US-163), pas des colonnes.

    # [CA2] Vocabulaire fermé — app.services.attributs_culture.EXPOSITIONS.
    # Stocké en VARCHAR plutôt qu'en ENUM Postgres : ajouter une valeur au
    # vocabulaire resterait un ALTER TYPE, alors que la validation vit déjà en
    # un seul endroit applicatif que l'import comme le bot traversent.
    exposition                = Column(String, nullable=True)
    # [CA2] Vocabulaire fermé — app.services.attributs_culture.BESOINS_EAU.
    besoin_eau                = Column(String, nullable=True)
    # [CA10] Chiffres : jamais produits par un modèle de langage, exclusivement
    # importés (US-166) ou saisis par le jardinier. L'unité est dans le nom,
    # comme `surface_m2`, pour qu'aucune lecture n'ait à la supposer.
    profondeur_semis_cm       = Column(Float, nullable=True)
    rusticite_min_c           = Column(Float, nullable=True)

    # [CA3] Une source PAR attribut, et non une source de ligne : c'est ce qui
    # permet à une profondeur corrigée à la main de survivre à un rejeu d'import
    # (CA6) sans figer pour autant l'exposition, que l'import doit continuer de
    # rafraîchir. Aucun attribut orphelin : une valeur renseignée porte toujours
    # son origine. NULL = attribut non renseigné.
    exposition_source_id      = Column(Integer, ForeignKey("referentiel_source.id"), nullable=True)
    besoin_eau_source_id      = Column(Integer, ForeignKey("referentiel_source.id"), nullable=True)
    profondeur_semis_source_id = Column(Integer, ForeignKey("referentiel_source.id"), nullable=True)
    rusticite_min_source_id   = Column(Integer, ForeignKey("referentiel_source.id"), nullable=True)


class FamilleBotanique(Base):
    """
    [US-067] Table de référence des familles botaniques.

    Table à part plutôt que colonne texte sur `culture_config` (CA1) : le délai
    de retour recommandé est un attribut de la FAMILLE, pas de la culture — en
    colonne sur `culture_config`, il se dupliquerait sur chaque culture de la
    famille et deviendrait incohérent à la première correction (le jardinier
    corrige "Solanacées : 4 ans" sur la tomate, la pomme de terre reste à 3).

    Aucune colonne `potager_id` : une famille botanique est un fait, identique
    quel que soit le potager (CA7) — jamais une préférence de jardinier.
    """
    __tablename__ = "familles_botaniques"

    id                   = Column(Integer, primary_key=True, index=True)
    nom                  = Column(String, unique=True, nullable=False)
    # [CA6] Casse/accents indifférents à la résolution — même stratégie que
    # Parcelle.nom_normalise (strip + lower + unidecode).
    nom_normalise        = Column(String, unique=True, nullable=False, index=True)
    # [CA12/CA13] Délai de retour recommandé, en années. Nullable : une famille
    # sans délai renseigné n'empêche aucun affichage, elle rend seulement
    # l'avertissement de rotation indisponible pour ses cultures (US-163).
    delai_retour_annees  = Column(Integer, nullable=True)

    # [US-166] Nom scientifique de la famille ('Solanaceae') — c'est l'apport
    # propre de Wikidata (CC0) au référentiel structuré, et le champ prévu par
    # `docs/CONCEPTION_REFERENTIEL_CONNAISSANCE_CULTURES.md` §4.1. Nullable :
    # une famille saisie au bot n'a aucune raison d'en porter un.
    nom_scientifique     = Column(String, nullable=True)

    # [US-166 / CA1-CA3] Origine de la ligne — import (`wikidata`), saisie du
    # jardinier (`saisie_manuelle`) ou rédaction interne. C'est cette colonne
    # que l'import relit pour ne jamais écraser une correction humaine (CA5) et
    # que la requête de retrait de source suit pour identifier tout ce qui
    # dérive d'une source (CA4).
    source_id            = Column(Integer, ForeignKey("referentiel_source.id"), nullable=True, index=True)
    source_rel           = relationship("ReferentielSource", foreign_keys=[source_id])


class ReferentielSource(Base):
    """
    [US-166] Registre des sources du référentiel — d'où vient chaque donnée.

    Une ligne par origine, importée ou non (CA3) : `wikidata` et `ephy_anses`
    sont des sources d'import ; `saisie_manuelle` (le jardinier corrige au bot)
    et `redaction_interne` (contenu écrit par le projet) n'importent rien mais
    sont des origines à part entière — il n'existe aucune donnée sans origine.

    L'attribution est portée par la ligne, jamais par un README : c'est une
    obligation par enregistrement (CA1), et c'est ce qui rend le retrait d'une
    source répondable six mois plus tard, quand plus personne ne se souvient de
    ce qui venait d'où (CA4, voir `app.services.referentiel_sources.donnees_derivees`).
    """
    __tablename__ = "referentiel_source"

    id                  = Column(Integer, primary_key=True, index=True)
    # [CA1] Code stable, c'est lui que citent les scripts d'import et les
    # requêtes de traçabilité — jamais l'id, qui dépend de l'ordre d'insertion.
    code                = Column(String, unique=True, nullable=False, index=True)
    libelle             = Column(String, nullable=False)
    # [CA6] Valeur du socle uniquement — voir LICENCES_SOCLE dans
    # app/services/referentiel_sources.py, qui refuse tout le reste.
    licence             = Column(String, nullable=False)
    # [CA1] Mention à afficher. NOT NULL : une source sans attribution connue
    # n'entre pas au registre, donc rien ne peut en dériver.
    attribution         = Column(String, nullable=False)
    url                 = Column(String, nullable=True)
    # [CA1] Date du dernier import réussi. NULL pour les origines non importées
    # (CA3) comme pour une source déclarée mais jamais encore rejouée.
    date_dernier_import = Column(DateTime, nullable=True)
    # [CA2] Exclut d'un éventuel export les sources contaminantes. `true` pour
    # toutes les sources retenues aujourd'hui (arbitrage option A,
    # docs/VAGUE0_EPIC6_DECISIONS_ET_EXTRACTIONS.md §2.1) : la colonne existe
    # pour rendre l'option B réversiblement atteignable, pas parce qu'un cas
    # `false` existe déjà.
    partageable         = Column(Boolean, nullable=False, default=True)
    # [CA3] False = origine non importée (saisie, rédaction interne). C'est
    # aussi ce qui distingue les licences acceptables : `proprietaire` n'est
    # légitime que pour une origine interne, jamais pour un contenu importé.
    importee            = Column(Boolean, nullable=False, default=True)


class ItineraireCultural(Base):
    """
    [US-068 / CA1] Itinéraire cultural d'une culture — « standard », « culture
    précoce », « culture d'hiver »… Une CONDUITE, portée soit par la culture
    (`variete` vide), soit par une de ses VARIÉTÉS (US-376, qui abroge « jamais
    une variété » d'US-068) : une variété sans calendrier propre lit celui de sa culture.

    Table à part plutôt que colonnes sur `culture_config` : une culture porte
    plusieurs itinéraires, chacun avec ses fenêtres (par zone) et ses durées.

    [CA11] `potager_id` NULL = calendrier PARTAGÉ ; non NULL = calendrier
    PERSONNALISÉ d'un potager — la convention de fiche personnalisée de
    `culture_config` (US-040), réappliquée ici parce qu'elle ne peut pas l'être
    sur `culture_config` elle-même (`nom` y est UNIQUE : deux fiches « tomate »,
    une partagée et une locale, sont impossibles). Un itinéraire personnalisé
    REMPLACE, pour son potager seulement, l'itinéraire partagé de même nom
    (copie à la première correction) : un calendrier est une préférence
    légitime, pas un fait botanique — contrairement à la famille (US-067/CA7).
    """
    __tablename__ = "itineraire_cultural"

    id            = Column(Integer, primary_key=True, index=True)
    culture_id    = Column(Integer, ForeignKey("culture_config.id"), nullable=False, index=True)
    nom           = Column(String, nullable=False)
    # [CA12] Casse/accents indifférents — même stratégie que les autres noms.
    nom_normalise = Column(String, nullable=False)
    # [US-376] Variété à laquelle ce calendrier est propre ; chaîne vide = calendrier de la
    # CULTURE, repli de toute variété qui n'en a pas. Jamais NULL : l'unicité partielle en dépend.
    variete            = Column(String, nullable=False, default="", server_default="")
    variete_normalisee = Column(String, nullable=False, default="", server_default="")
    potager_id    = Column(Integer, ForeignKey("potagers.id"), nullable=True, index=True)
    source_id     = Column(Integer, ForeignKey("referentiel_source.id"), nullable=False, index=True)
    # [US-279 / CA2] Copie personnalisée seulement : empreinte du partagé copié,
    # ou gardé par le jardinier (« Garder ma version »). C'est elle qui dit que
    # le référentiel a évolué depuis. NULL = base inconnue (copie d'avant
    # migration_v63, partagé jamais copié) ; toujours NULL sur un partagé.
    empreinte_reference = Column(String(64), nullable=True)

    culture_rel   = relationship("CultureConfig", foreign_keys=[culture_id])


class FenetreCulturale(Base):
    """
    [US-068 / CA2, CA6] Fenêtre conseillée d'un itinéraire, POUR UNE ZONE
    climatique : semis en pépinière, semis en pleine terre, ou récolte.

    Une ligne par (itinéraire, zone, phase) : une fenêtre absente est une
    fenêtre VIDE — une culture qui ne se sème jamais en godet n'a simplement pas
    de ligne `semis_pepiniere`. Granularité au mois, bornes incluses ; une
    fenêtre peut chevaucher la fin d'année (`mois_debut` > `mois_fin`, ex.
    novembre → février).

    `potager_id` est dénormalisé depuis l'itinéraire (toujours identique) : c'est
    ce qui permet la même policy RLS que `culture_bioagresseur`, sans jointure.
    `source_id` par fenêtre : une fenêtre corrigée par le jardinier et ses
    voisines importées gardent chacune leur origine.
    """
    __tablename__ = "fenetre_culturale"

    id             = Column(Integer, primary_key=True, index=True)
    itineraire_id  = Column(Integer, ForeignKey("itineraire_cultural.id", ondelete="CASCADE"), nullable=False, index=True)
    # 'oceanique' | 'continental' | 'mediterraneen' | 'montagnard'
    zone_climatique = Column(String(20), nullable=False)
    # 'semis_pepiniere' | 'semis_pleine_terre' | 'recolte'
    phase          = Column(String(20), nullable=False)
    mois_debut     = Column(Integer, nullable=False)   # 1..12
    mois_fin       = Column(Integer, nullable=False)   # 1..12
    potager_id     = Column(Integer, ForeignKey("potagers.id"), nullable=True, index=True)
    source_id      = Column(Integer, ForeignKey("referentiel_source.id"), nullable=False, index=True)

    __table_args__ = (
        UniqueConstraint("itineraire_id", "zone_climatique", "phase", name="uq_fenetre_culturale"),
    )


class DureeCulturale(Base):
    """
    [US-068 / CA3, CA4, CA6] Durée conseillée d'un itinéraire, COMMUNE à toutes
    les zones : semis → levée, semis → première récolte, semis → repiquage (ce
    dernier pour un itinéraire passant par la pépinière seulement).

    [US-177 / CA1] Une quatrième étape, `plantation_recolte`, compte depuis la
    PLANTATION et non depuis le semis — la seule origine dont dispose un plant
    acheté. Elle n'est portée que par un itinéraire qui se plante, et n'est
    jamais déduite des trois autres (CA2). Aucune migration : `etape` n'a pas de
    CHECK de vocabulaire (arbitrage de migration_v46), ce module en est le seul
    garant via `calendrier_cultural.normaliser_etape`.

    [US-213 / CA1] Une cinquième, `semis_godet` : semis → repiquage EN GODET, le
    passage de la barquette au godet, distinct de `repiquage` (mise en place).
    Portée par un itinéraire qui passe par la pépinière, jamais déduite d'une
    autre durée (CA5), sans migration : « semis_godet » tient dans VARCHAR(20).

    En jours, fourchette possible (`jours_min` ≤ `jours_max`, égaux pour une
    valeur unique), ou mention libre (« vivace ») pour ce qui n'en relève pas —
    jamais les deux. Une durée absente se lit « — » : l'application n'invente
    aucun délai (CA13).
    """
    __tablename__ = "duree_culturale"

    id            = Column(Integer, primary_key=True, index=True)
    itineraire_id = Column(Integer, ForeignKey("itineraire_cultural.id", ondelete="CASCADE"), nullable=False, index=True)
    # 'levee' | 'recolte' | 'repiquage' | 'plantation_recolte' [US-177] | 'semis_godet' [US-213]
    etape         = Column(String(20), nullable=False)
    jours_min     = Column(Integer, nullable=True)
    jours_max     = Column(Integer, nullable=True)
    mention       = Column(String(60), nullable=True)
    potager_id    = Column(Integer, ForeignKey("potagers.id"), nullable=True, index=True)
    source_id     = Column(Integer, ForeignKey("referentiel_source.id"), nullable=False, index=True)

    __table_args__ = (
        UniqueConstraint("itineraire_id", "etape", name="uq_duree_culturale"),
    )


class AssociationCulture(Base):
    """
    [US-163] Association orientée entre deux cultures et/ou familles botaniques.

    Une arête typée (CA1) plutôt qu'un paragraphe dans une fiche — c'est
    précisément ce que US-140/CA7bis interdit d'écrire ailleurs
    (docs/VAGUE0_EPIC6_DECISIONS_ET_EXTRACTIONS.md §1.2). `nature` porte la
    relation, `motif` le texte court qui la rend compréhensible, `niveau_preuve`
    distingue une relation établie d'une relation seulement traditionnelle
    (CA2) — la formulation différenciée à la restitution (CA3) est portée par
    `app.services.associations.formuler_nature`, pas par une colonne.

    [CA4] Chaque côté référence SOIT une culture (`culture_x_id`) SOIT une
    famille botanique (`famille_x_id`), jamais les deux ni aucun des deux —
    contrôlé par `app.services.associations` à l'écriture, doublé d'un CHECK
    Postgres (`migrations/migration_v41.sql`) non reproduit ici : SQLite (tests)
    n'a pas besoin de cette défense en profondeur, la validation Python suffit.

    [CA5] Le stockage reste ORIENTÉ (une ligne par couple, comme `Evenement`) :
    c'est la LECTURE qui est symétrique — `app.services.associations.lire_associations`
    interroge les deux côtés, jamais la forme de stockage.

    [CA10] `source_id` NOT NULL : aucune arête anonyme. Les associations sont
    saisies, pas importées — l'origine est presque toujours `saisie_manuelle`.
    """
    __tablename__ = "association_culture"

    id             = Column(Integer, primary_key=True, index=True)
    culture_a_id   = Column(Integer, ForeignKey("culture_config.id"), nullable=True, index=True)
    famille_a_id   = Column(Integer, ForeignKey("familles_botaniques.id"), nullable=True, index=True)
    culture_b_id   = Column(Integer, ForeignKey("culture_config.id"), nullable=True, index=True)
    famille_b_id   = Column(Integer, ForeignKey("familles_botaniques.id"), nullable=True, index=True)
    # [CA1] 'favorable' | 'defavorable' | 'neutre'. Vocabulaire fermé validé par
    # app.services.associations, pas par un CHECK — même arbitrage que
    # culture_config.exposition (US-161) : une décision produit révisable.
    nature         = Column(String, nullable=False)
    # [CA1] Motif court en clair — ce qui rend l'avertissement compréhensible
    # plutôt qu'autoritaire ("répulsif contre la mouche de la carotte").
    motif          = Column(String, nullable=False)
    # [CA2] 'etabli' | 'traditionnel'.
    niveau_preuve  = Column(String, nullable=False)
    # [CA10] Traçabilité obligatoire, jamais NULL.
    source_id      = Column(Integer, ForeignKey("referentiel_source.id"), nullable=False, index=True)

    culture_a_rel  = relationship("CultureConfig", foreign_keys=[culture_a_id])
    famille_a_rel  = relationship("FamilleBotanique", foreign_keys=[famille_a_id])
    culture_b_rel  = relationship("CultureConfig", foreign_keys=[culture_b_id])
    famille_b_rel  = relationship("FamilleBotanique", foreign_keys=[famille_b_id])
    source_rel     = relationship("ReferentielSource", foreign_keys=[source_id])


class Bioagresseur(Base):
    """
    [US-162 / CA1] Identité propre d'un bioagresseur — ce que l'application ne
    savait pas jusqu'ici.

    « Mildiou » est aujourd'hui une chaîne dans un commentaire d'événement :
    rien ne relie cette chaîne aux pommes de terre de la parcelle d'à côté. Une
    ligne ici lui donne une identité stable, à laquelle une arête
    (`CultureBioagresseur`) et, plus tard, un narratif (US-098) viennent se
    rattacher.

    [CA1] `code_eppo` est la SEULE clé de rapprochement fiable entre sources —
    les libellés d'usage E-Phy, eux, sont du texte. Nullable : un bioagresseur
    saisi au bot par un jardinier n'en porte aucun, et ne doit pas être refusé
    pour autant. L'unicité est PARTIELLE (voir `migrations/migration_v43.sql`) :
    elle ne porte que sur les lignes partagées, sans quoi le premier potager
    qui saisirait « mildiou » chez lui bloquerait tous les autres.

    [CA3] `potager_id` NULL = connaissance partagée — le pattern d'isolation du
    projet (`culture_config`, `knowledge_documents`), réappliqué tel quel. Un
    potager ajoute *son* bioagresseur local sans polluer les 499 autres, et cet
    ajout n'est JAMAIS promu au partagé automatiquement : la promotion est une
    décision humaine, pas un effet de bord de la saisie.

    [CA4] `source_id` NOT NULL : aucune identité anonyme, même saisie au bot.

    [CA10, CA11] Ce que cette table N'A PAS, et n'aura pas ici : aucune colonne
    de produit, de dosage ni de conduite à tenir — l'absence de colonne est la
    garantie structurelle qu'aucune prescription ne peut être stockée, donc
    restituée. Aucune colonne de description narrative non plus : les symptômes
    et la biologie relèvent d'US-140, ingérés par US-098, et se rattachent à
    cette identité — ils ne la dupliquent pas.
    """
    __tablename__ = "bioagresseur"

    id               = Column(Integer, primary_key=True, index=True)
    # [CA1] Clé pivot inter-sources ('1PHYTIN' pour Phytophthora infestans).
    code_eppo        = Column(String, nullable=True, index=True)
    nom_commun_fr    = Column(String, nullable=False)
    # [CA1] Casse/accents indifférents à la résolution — même stratégie que
    # FamilleBotanique.nom_normalise et utils.culture_resolve.normaliser_culture.
    nom_normalise    = Column(String, nullable=False, index=True)
    nom_scientifique = Column(String, nullable=True)
    # [CA1] 'champignon' | 'insecte' | 'mollusque' | 'nematode' | 'bacterie' |
    # 'virus' | 'abiotique' | 'carence'. `mollusque` et `nematode` ajoutés le
    # 06/09/2026 : sans eux, limaces et nématodes à galles tombaient en
    # 'insecte' faute de case — voir app.services.bioagresseurs.CATEGORIES.
    # Vocabulaire fermé validé par app.services.bioagresseurs, pas
    # par un CHECK — même arbitrage que culture_config.exposition (US-161) et
    # association_culture.nature (US-163) : fermé mais révisable en produit.
    categorie        = Column(String, nullable=False)
    # [CA3] NULL = partagé entre tous les potagers.
    potager_id       = Column(Integer, ForeignKey("potagers.id"), nullable=True, index=True)
    # [CA4] Traçabilité obligatoire, jamais NULL.
    source_id        = Column(Integer, ForeignKey("referentiel_source.id"), nullable=False, index=True)

    source_rel       = relationship("ReferentielSource", foreign_keys=[source_id])


class CultureBioagresseur(Base):
    """
    [US-162 / CA2] L'arête culture × bioagresseur — une table de liaison, jamais
    un texte.

    C'est elle qui rend « qu'est-ce qui attaque mes poireaux » résoluble à zéro
    jeton (`docs/CONCEPTION_REFERENTIEL_CONNAISSANCE_CULTURES.md` §5.2, étage 1) :
    une jointure ordonnée par fréquence, et non une recherche de similarité sur
    un corpus narratif. Écrite dans une fiche, la même information ne serait ni
    joignable, ni triable, ni comptable.

    [CA2] `frequence` porte le tri de la restitution ; `periode_risque` reste un
    libellé court et NULLABLE ('juin-septembre') — une période inconnue se lit
    « non renseignée », jamais « toute l'année ».

    [CA3] `potager_id` NULL = arête partagée. Un jardinier peut rattacher un
    bioagresseur à une culture chez lui sans que ce rattachement vaille pour les
    autres — le mildiou est partout, l'altise de son coin de vallée ne l'est pas.

    [CA12] L'absence de ligne pour une culture n'est PAS une absence de risque :
    c'est `app.services.bioagresseurs.lire_bioagresseurs` qui porte cette
    honnêteté à la restitution, aucune colonne ne peut la porter.
    """
    __tablename__ = "culture_bioagresseur"

    id              = Column(Integer, primary_key=True, index=True)
    culture_id      = Column(Integer, ForeignKey("culture_config.id"), nullable=False, index=True)
    bioagresseur_id = Column(Integer, ForeignKey("bioagresseur.id"), nullable=False, index=True)
    # [CA2] 'courant' | 'occasionnel' | 'rare' — vocabulaire fermé validé par
    # app.services.bioagresseurs, qui porte aussi l'ordre de restitution.
    frequence       = Column(String, nullable=False)
    # [CA2] Libellé court, NULL = période non renseignée.
    periode_risque  = Column(String, nullable=True)
    # [CA3] NULL = arête partagée.
    potager_id      = Column(Integer, ForeignKey("potagers.id"), nullable=True, index=True)
    # [CA4] Traçabilité obligatoire, jamais NULL.
    source_id       = Column(Integer, ForeignKey("referentiel_source.id"), nullable=False, index=True)

    culture_rel      = relationship("CultureConfig", foreign_keys=[culture_id])
    bioagresseur_rel = relationship("Bioagresseur", foreign_keys=[bioagresseur_id])
    source_rel       = relationship("ReferentielSource", foreign_keys=[source_id])


# [US-162 / CA1] Unicité PARTIELLE du code EPPO : une seule identité partagée
# par code, mais un potager reste libre d'ajouter la sienne (CA3). Un UNIQUE
# simple sur la colonne ferait échouer la saisie locale du 2ᵉ potager.
Index(
    "uq_bioagresseur_code_eppo_partage",
    Bioagresseur.code_eppo,
    unique=True,
    sqlite_where=Bioagresseur.code_eppo.isnot(None) & Bioagresseur.potager_id.is_(None),
    postgresql_where=Bioagresseur.code_eppo.isnot(None) & Bioagresseur.potager_id.is_(None),
)
# [US-162 / CA1] Idem sur le nom normalisé : deux fiches partagées « mildiou »
# seraient deux vérités concurrentes pour la même chose.
Index(
    "uq_bioagresseur_nom_partage",
    Bioagresseur.nom_normalise,
    unique=True,
    sqlite_where=Bioagresseur.potager_id.is_(None),
    postgresql_where=Bioagresseur.potager_id.is_(None),
)
# [US-162 / CA5] Idempotence de l'import garantie en base et pas seulement dans
# le service : rejouer un manifeste hebdomadaire ne peut pas créer de doublon
# d'arête, partagée comme locale.
Index(
    "uq_culture_bioagresseur_partage",
    CultureBioagresseur.culture_id,
    CultureBioagresseur.bioagresseur_id,
    unique=True,
    sqlite_where=CultureBioagresseur.potager_id.is_(None),
    postgresql_where=CultureBioagresseur.potager_id.is_(None),
)
Index(
    "uq_culture_bioagresseur_local",
    CultureBioagresseur.culture_id,
    CultureBioagresseur.bioagresseur_id,
    CultureBioagresseur.potager_id,
    unique=True,
    sqlite_where=CultureBioagresseur.potager_id.isnot(None),
    postgresql_where=CultureBioagresseur.potager_id.isnot(None),
)

# [US-068 / CA11] Un seul itinéraire PARTAGÉ par (culture, nom), et un seul
# itinéraire PERSONNALISÉ par (culture, nom, potager) — unicité partielle, même
# motif que `culture_bioagresseur`.
Index(
    "uq_itineraire_cultural_partage",
    ItineraireCultural.culture_id,
    ItineraireCultural.variete_normalisee,
    ItineraireCultural.nom_normalise,
    unique=True,
    sqlite_where=ItineraireCultural.potager_id.is_(None),
    postgresql_where=ItineraireCultural.potager_id.is_(None),
)
Index(
    "uq_itineraire_cultural_local",
    ItineraireCultural.culture_id,
    ItineraireCultural.variete_normalisee,
    ItineraireCultural.nom_normalise,
    ItineraireCultural.potager_id,
    unique=True,
    sqlite_where=ItineraireCultural.potager_id.isnot(None),
    postgresql_where=ItineraireCultural.potager_id.isnot(None),
)


class Symptome(Base):
    """
    [US-165 / CA1] Ce que le jardinier VOIT, décrit avec ses mots.

    Un symptôme n'appartient à AUCUNE culture, et c'est la décision de
    conception centrale de l'US : « des traits orange qui partent en poussière »
    est le même symptôme sur l'ail et sur le poireau. C'est le CROISEMENT avec
    `CultureBioagresseur` (US-162) qui décide de la piste. Une colonne
    `culture_id` ici aurait dupliqué chaque symptôme autant de fois qu'il y a de
    cultures qui le montrent, et aurait rendu le cas de désambiguïsation du CA14
    structurellement intraitable.

    [CA1] `synonymes` est le cœur de la table, pas un complément. La mesure du
    25/08/2026 a invalidé l'hypothèse de départ — le vocabulaire des fiches est
    technique (« oïdium », « nécrose apicale »), celui des questions est courant
    (« poudre blanche », « cul noir »). Écrire les DEUX registres ici supprime la
    majeure partie du besoin de recherche sémantique : c'est l'arbitrage tranché
    de l'US, et `recherche_fts` est ce qui le rend exécutable.

    ⚠️ `app/services/prediagnostic.py` est le SEUL point d'écriture de cette
    table : `recherche_fts` est maintenu à l'écriture, une insertion faite
    ailleurs laisserait le vecteur vide, donc le symptôme introuvable — même
    invariant que `KnowledgeChunk` et `app.services.connaissance`.
    """
    __tablename__ = "symptome"

    id                = Column(Integer, primary_key=True, index=True)
    libelle           = Column(String, nullable=False)
    # Casse/accents indifférents à la résolution — même stratégie que
    # Bioagresseur.nom_normalise et utils.culture_resolve.normaliser_culture.
    libelle_normalise = Column(String, nullable=False, index=True)
    # [CA1] 'feuille' | 'fruit' | 'tige' | 'racine' | 'plant entier' | 'fleur' |
    # 'graine' | 'bulbe'. Vocabulaire fermé validé par app.services.prediagnostic,
    # pas par un CHECK — voir ORGANES pour les trois valeurs ajoutées et pourquoi.
    organe            = Column(String, nullable=False)
    # [CA1] Les deux registres, séparés par ' ; ' — jamais affichés au jardinier,
    # ils ne servent qu'à l'index.
    synonymes         = Column(Text, nullable=True)
    # [CA9] TSVECTOR sous PostgreSQL, texte indexable sous SQLite (tests), même
    # variante que KnowledgeChunk.recherche_fts et même configuration de
    # dictionnaire (`french_sans_accent`). Maintenu à l'ÉCRITURE.
    recherche_fts     = Column(TSVECTOR().with_variant(Text(), "sqlite"), nullable=True)
    # [CA3 d'US-162] NULL = symptôme partagé entre tous les potagers.
    potager_id        = Column(Integer, ForeignKey("potagers.id"), nullable=True, index=True)
    # [CA4 d'US-162] Traçabilité obligatoire, jamais NULL.
    source_id         = Column(Integer, ForeignKey("referentiel_source.id"), nullable=False, index=True)

    source_rel        = relationship("ReferentielSource", foreign_keys=[source_id])


class SymptomeBioagresseur(Base):
    """
    [US-165 / CA2] L'arête PONDÉRÉE symptôme × bioagresseur.

    `poids` exprime une plausibilité RELATIVE dans ]0, 1]. Il ordonne, il ne se
    montre jamais : `app.services.prediagnostic` ne le verse pas dans ce qu'il
    rend, et c'est cette absence — pas une consigne de rédaction — qui empêche
    qu'un pourcentage soit un jour affiché. Le nombre n'est du reste que la
    transcription d'un ordre déjà écrit en toutes lettres dans les fiches
    d'US-140 (« évoque en premier lieu », « vient loin derrière »).

    [CA6] `niveau_confiance` reprend le vocabulaire d'US-098 (`verifie` |
    `indicatif`) au lieu d'en inventer un second : une arête `indicatif` est
    servie avec `connaissance.RESERVE_INDICATIF`, mot pour mot.

    [CA7] Aucune colonne de produit, de dosage ni de conduite à tenir — même
    garantie structurelle que `CultureBioagresseur`.
    """
    __tablename__ = "symptome_bioagresseur"

    id               = Column(Integer, primary_key=True, index=True)
    symptome_id      = Column(Integer, ForeignKey("symptome.id"), nullable=False, index=True)
    bioagresseur_id  = Column(Integer, ForeignKey("bioagresseur.id"), nullable=False, index=True)
    poids            = Column(Float, nullable=False)
    niveau_confiance = Column(String, nullable=False, default="indicatif")
    potager_id       = Column(Integer, ForeignKey("potagers.id"), nullable=True, index=True)
    source_id        = Column(Integer, ForeignKey("referentiel_source.id"), nullable=False, index=True)

    symptome_rel     = relationship("Symptome", foreign_keys=[symptome_id])
    bioagresseur_rel = relationship("Bioagresseur", foreign_keys=[bioagresseur_id])
    source_rel       = relationship("ReferentielSource", foreign_keys=[source_id])


# [US-165 / CA1] Unicité PARTIELLE du libellé : un seul symptôme PARTAGÉ par
# libellé, mais un potager reste libre de décrire le sien (CA3 d'US-162).
Index(
    "uq_symptome_libelle_partage",
    Symptome.libelle_normalise,
    unique=True,
    sqlite_where=Symptome.potager_id.is_(None),
    postgresql_where=Symptome.potager_id.is_(None),
)
# [US-165 / CA2] Idempotence de l'import garantie en base : rejouer le manifeste
# de symptômes ne peut pas créer de doublon d'arête, partagée comme locale.
Index(
    "uq_symptome_bio_partage",
    SymptomeBioagresseur.symptome_id,
    SymptomeBioagresseur.bioagresseur_id,
    unique=True,
    sqlite_where=SymptomeBioagresseur.potager_id.is_(None),
    postgresql_where=SymptomeBioagresseur.potager_id.is_(None),
)
Index(
    "uq_symptome_bio_local",
    SymptomeBioagresseur.symptome_id,
    SymptomeBioagresseur.bioagresseur_id,
    SymptomeBioagresseur.potager_id,
    unique=True,
    sqlite_where=SymptomeBioagresseur.potager_id.isnot(None),
    postgresql_where=SymptomeBioagresseur.potager_id.isnot(None),
)


class Parcelle(Base):
    """
    [US_Plan_occupation_parcelles / CA8]
    Représente une parcelle physique du potager.

    - nom_normalise : forme canonique (strip + lower + unidecode + sans tirets/espaces),
                      unique PAR POTAGER (migration_v23) — deux potagers différents
                      peuvent chacun avoir une parcelle "planche-tomate"
    - ordre         : position pour l'affichage trié du plan
    - actif         : permet de désactiver sans supprimer
    - est_pepiniere : [migration_v13] une parcelle pépinière/serre n'est jamais comptée
                      comme "pleine terre" pour un semis, même avec un parcelle_id renseigné
                      (voir utils.stock._cond_semis_pleine_terre)
    - type_sol      : [migration_v28 / US-058] texte libre informatif (ex. "Limoneux"),
                      non exploité par le calcul de stock/plan
    - abri, paillage : [migration_v49 / US-181] déclarés par le jardinier, NULL =
                      jamais renseigné (distinct de abri='aucun'). Ne pilotent que
                      la confiance (app/services/confiance_semis.py) ; `abri` n'est
                      PAS `est_pepiniere`.
    - nb_rangs      : [migration_v52 / US-197] nombre de rangs DÉCLARÉS de la
                      planche, entier 1 à 99, NULL = jamais renseigné — ce qui
                      n'est PAS « zéro rang ». C'est le dénominateur de la Vue
                      plan (« 13 rangs occupés sur 18 déclarés »), sans rapport
                      avec le « rang » d'un ÉVÉNEMENT, qui est un multiplicateur
                      de geste. N'entre dans aucun calcul de stock, d'occupation
                      en surface (`occupation_pct`) ni de confiance.
    - longueur_m    : [migration_v53 / US-225] longueur UTILE de la planche dans
                      le sens où l'on plante, en mètres, 0,5 à 200, NULL =
                      jamais renseignée — ce qui n'est PAS « zéro mètre ».
                      Propriété de la PARCELLE, pas du rang : tous les rangs
                      d'une planche partagent cette longueur, et c'est elle qui
                      sert de base au compte des places (US-227).
                      ⚠️ La LARGEUR n'existe pas en base : elle se déduit à la
                      lecture (`utils.parcelles.largeur_deduite`) et ne sert
                      qu'à l'affichage. N'entre dans aucun calcul de stock,
                      d'occupation en surface, de rendement ni de confiance.
    - type_pepiniere : [migration_v54 / US-208] « chaude » (chauffée ou à
                      l'intérieur) ou « froide », NULL = type non renseigné.
                      N'existe que sur une pépinière (CHECK
                      `ck_parcelles_type_pepiniere`). Ce n'est PAS `abri`, qui
                      module la confiance des cultures EN PLACE. Ne change aucun
                      calcul dans US-208 : ses effets viennent avec US-214,
                      US-219 et US-220.
    """
    __tablename__ = "parcelles"

    id            = Column(Integer, primary_key=True, index=True)
    nom           = Column(String, nullable=False)
    nom_normalise = Column(String, nullable=False, index=True)
    exposition    = Column(String, nullable=True)
    # [US-239 / migration_v56] Ensoleillement : « plein soleil », « mi-ombre » ou
    # « ombre » (vocabulaire d'US-161), NULL = non renseigné. Distinct de
    # `exposition`, qui reste l'orientation en texte libre : aucune des deux
    # valeurs n'est déduite de l'autre. Validé au point d'écriture Python
    # (`utils.parcelles.normaliser_ensoleillement`), sans CHECK SQL — même
    # arbitrage que `culture_config.exposition`.
    ensoleillement = Column(String(16), nullable=True)
    superficie_m2 = Column(Float, nullable=True)
    ordre         = Column(Integer, default=0)
    actif         = Column(Boolean, default=True, nullable=False)
    est_pepiniere = Column(Boolean, default=False, nullable=False)
    type_sol      = Column(String, nullable=True)
    abri          = Column(String(16), nullable=True)
    paillage      = Column(Boolean, nullable=True)
    # [US-197 / migration_v52] Bornes 1–99 garanties par le CHECK SQL
    # `ck_parcelles_nb_rangs` et revalidées au point d'écriture Python
    # (`utils.parcelles.update_parcelle`), que SQLite ne porte pas.
    nb_rangs      = Column(SmallInteger, nullable=True)
    # [US-225 / migration_v53] NUMERIC(5,1) en base, bornes 0,5–200 garanties
    # par le CHECK SQL `ck_parcelles_longueur_m` et revalidées au point
    # d'écriture Python. Déclarée en Float côté ORM — comme `superficie_m2` —
    # pour que la valeur circule en flottant jusqu'à `GET /plan` sans passer
    # par un Decimal que le JSON ne saurait pas sérialiser.
    longueur_m    = Column(Float, nullable=True)
    # [US-208 / migration_v54] Vocabulaire et cohérence avec `est_pepiniere`
    # garantis par le CHECK SQL, revalidés au point d'écriture Python.
    type_pepiniere = Column(String(8), nullable=True)

    # [US-326 / migration_v76] Géométrie sur le plan. La LONGUEUR est
    # `longueur_m` ci-dessus (G1 : pas de second champ). x_m et y_m NULL ensemble
    # = parcelle « à placer » ; aucune géométrie n'est inventée (G6). `forme` est
    # un champ libre de toute cohérence avec `abri` / `type_pepiniere` (P7).
    # Validation : `app.services.geometrie`, doublée du CHECK `ck_parcelles_geometrie`.
    forme         = Column(String(12), nullable=True)
    x_m           = Column(Float, nullable=True)
    y_m           = Column(Float, nullable=True)
    largeur_m     = Column(Float, nullable=True)
    rotation_deg  = Column(Float, nullable=True)
    sens_rangs    = Column(String(10), nullable=True)

    # [US-040] Rattachement tenant, backfillé = potager #1.
    # [US-042 / migration_v17] NOT NULL en production — voir commentaire équivalent
    # sur Evenement.potager_id (nullable=True + default=1 ORM volontairement conservés).
    potager_id    = Column(Integer, ForeignKey("potagers.id"), nullable=True, index=True, default=1)

    __table_args__ = (
        # [migration_v23] Unicité par potager, pas globale — remplace l'ancienne
        # contrainte UNIQUE(nom_normalise) seule (parcelles_nom_normalise_key).
        UniqueConstraint("potager_id", "nom_normalise", name="uq_parcelles_potager_nom_normalise"),
        # [US-208 / CA1] Pas de type hors pépinière, et deux valeurs seulement.
        CheckConstraint(
            "type_pepiniere IS NULL OR "
            "(est_pepiniere AND type_pepiniere IN ('chaude', 'froide'))",
            name="ck_parcelles_type_pepiniere",
        ),
    )


class ConsoTokens(Base):
    """
    [US-092 / CA5] Consommation LLM mesurée, une ligne par appel passé par la
    passerelle (`llm/passerelle.py`) — succès comme échec.

    Cette table **mesure**, elle ne plafonne pas : les budgets par potager, le
    blocage au dépassement et l'incitation à l'abonnement relèvent de l'US de
    quotas, qui consommera ces lignes. Nom et colonnes repris du cadrage initial
    d'US-123 pour ne pas créer une table concurrente.

    - date         : jour d'imputation (agrégation quotidienne par potager)
    - appel_type   : classification | parsing | question | synthese | transcription | agent
                     | compagnon_signal | analyse | dictee | voix
                     (colonne libre, pas de contrainte en base : un type ajouté
                     ne demande aucune migration)
    - modele       : modèle réellement appelé (les quotas Groq sont par modèle)
    - tokens_in    : jetons d'entrée ; [US-299] pour `dictee`, SECONDES d'audio ;
                     pour `voix`, CARACTÈRES envoyés à la synthèse (facturation
                     Voxtral à la minute et au caractère, pas au jeton)
    - tokens_cache : [CA6] jetons servis depuis le cache de prompt du fournisseur,
                     distingués des jetons facturés plein tarif — 0 tant que le
                     fournisseur ne les expose pas
    - latence_ms   : durée de l'appel, échecs et nouvelle tentative comprises
    - issue        : ok | quota | delai | erreur
    - user_id      : [CA2] auteur de l'appel, en complément du potager — ajout au
                     cadrage initial, nullable (appels de fond sans utilisateur)
    - provenance   : [US-306] usage | mesure | test | fond | historique — d'où vient
                     l'appel ; `historique` = lignes d'avant la colonne (jamais reclassées)
    - echange_ref  : [US-307] identifiant de l'échange (la réponse) auquel l'appel a servi ;
                     partagé par la dictée, l'agent, le résumé parlé et la voix d'une même
                     réponse. Nul pour les lignes d'avant la colonne. Sans clé étrangère.
    - canal        : [US-307] telegram | pwa | mcp | fond | outil | inconnu
    - version_app  : [US-307] contenu du fichier VERSION au démarrage du processus
    - unite        : [US-307] ce que `tokens_in` / `tokens_out` comptent : jeton | seconde
                     | caractere — fixée par la passerelle d'après le type d'appel
    - fournisseur  : [US-309] qui a servi l'appel (groq | mistral | fournisseur compatible)
    - cout_micro_eur : [US-309] coût estimé en micro-euros ENTIERS, figé à l'écriture au tarif
                     public de la grille `tarif_version` (même au palier gratuit). NULL = non
                     chiffrable (modèle absent de la grille) ; jamais un coût inventé.
    - tarif_version : [US-309] version de `data/tarifs/tarifs_llm.json` utilisée pour le calcul
    """
    __tablename__ = "conso_tokens"

    id           = Column(Integer, primary_key=True, index=True)
    potager_id   = Column(Integer, ForeignKey("potagers.id"), nullable=False, index=True)
    user_id      = Column(Integer, ForeignKey("users.id"), nullable=True)
    date         = Column(Date, nullable=False, index=True)
    appel_type   = Column(String(32), nullable=False, index=True)
    modele       = Column(String(120), nullable=False)
    tokens_in    = Column(Integer, nullable=False, default=0)
    tokens_out   = Column(Integer, nullable=False, default=0)
    tokens_cache = Column(Integer, nullable=False, default=0)
    latence_ms   = Column(Integer, nullable=False, default=0)
    issue        = Column(String(16), nullable=False, default="ok")
    provenance   = Column(String(12), nullable=False, server_default="historique")  # [US-306]
    echange_ref  = Column(String(40), nullable=True, index=True)                     # [US-307]
    canal        = Column(String(12), nullable=False, server_default="inconnu")      # [US-307]
    version_app  = Column(String(40), nullable=True)                                 # [US-307]
    unite        = Column(String(10), nullable=False, server_default="jeton")        # [US-307]
    fournisseur  = Column(String(40), nullable=True)                                 # [US-309]
    cout_micro_eur = Column(BigInteger, nullable=True)                               # [US-309]
    tarif_version = Column(String(40), nullable=True)                                # [US-309]
    cree_le      = Column(DateTime, server_default=func.now())

    __table_args__ = (
        # Agrégation type « consommation du potager X sur le mois » — c'est la
        # requête que l'US de quotas exécutera à chaque appel.
        Index("idx_conso_tokens_potager_date", "potager_id", "date"),
        # [US-310] Lecture de pilotage : période + provenance, tous potagers confondus.
        Index("idx_conso_tokens_date_provenance", "date", "provenance"),
        Index("idx_conso_tokens_cree_le", "cree_le"),
        CheckConstraint("provenance IN ('usage', 'mesure', 'test', 'fond', 'historique')",
                        name="ck_conso_tokens_provenance"),  # [US-306]
        CheckConstraint("canal IN ('telegram', 'pwa', 'mcp', 'fond', 'outil', 'inconnu')",
                        name="ck_conso_tokens_canal"),  # [US-307]
        CheckConstraint("unite IN ('jeton', 'seconde', 'caractere')",
                        name="ck_conso_tokens_unite"),  # [US-307]
        CheckConstraint("cout_micro_eur IS NULL OR cout_micro_eur >= 0",
                        name="ck_conso_tokens_cout_positif"),  # [US-309]
    )


class RoutageLog(Base):
    """
    [US-097 / CA1] Une ligne par question passée par le routeur
    (`llm/routeur.py::repondre_avec_cascade`) — succès comme remontée de
    cascade.

    - question_normalisee    : [CA2] question NORMALISÉE, jamais le message brut
    - nature                 : ACTION | QUESTION_DATA | QUESTION_SAVOIR | QUESTION_HYBRIDE
    - origine_classification : regle | cache | modele | agent — origine de la DÉCISION
                                de classification (llm.routeur.DecisionRoutage.origine)
    - etage_resolveur        : donnee | savoir | raisonnement — étage ayant
                                produit la réponse FINALE (distinct de la
                                classification : peut différer en cas de
                                remontée de cascade)
    - cascade_remontee       : vrai si l'étage data n'a pas su répondre et que
                                le raisonnement a pris le relais (US-093 CA7)
    - tokens_consommes       : [CA5] jetons consommés pour cette réponse,
                                routage (appel de classification) inclus
    """
    __tablename__ = "routage_logs"

    id                     = Column(Integer, primary_key=True, index=True)
    potager_id             = Column(Integer, ForeignKey("potagers.id"), nullable=False, index=True)
    cree_le                = Column(DateTime, server_default=func.now())
    question_normalisee    = Column(String, nullable=False)
    nature                 = Column(String(20), nullable=False)
    origine_classification = Column(String(10), nullable=False)
    etage_resolveur        = Column(String(20), nullable=False)
    cascade_remontee       = Column(Boolean, nullable=False, default=False)
    confiance              = Column(Float, nullable=True)
    latence_ms             = Column(Integer, nullable=False, default=0)
    tokens_consommes       = Column(Integer, nullable=False, default=0)

    # [US-098 / CA14] Score et issue de la recherche de savoir, quand la
    # question a traversé l'étage 2. Deux colonnes distinctes de `confiance`
    # ci-dessus, qui est la confiance de la CLASSIFICATION : les confondre
    # rendrait illisibles les deux mesures. NULL = étage du savoir non traversé.
    # C'est `issue_savoir = 'vide'` qui répond à « quelles questions ne trouvent
    # rien ? », donc à « que faut-il écrire ensuite ? ».
    score_savoir           = Column(Float, nullable=True)
    issue_savoir           = Column(String(16), nullable=True)

    # [US-172 / CA18] Commande retenue par l'interpréteur et issue de sa
    # proposition. NULL = la demande n'est pas passée par l'interpréteur, ce qui
    # est le cas de l'écrasante majorité des lignes (les questions). Deux
    # colonnes distinctes de `issue_savoir` ci-dessus : y loger l'issue d'une
    # validation de commande rendrait illisibles les deux mesures à la fois.
    # C'est `issue_interpretation IN ('refusee', 'abandonnee')` qui répond à
    # « quelles formulations le jardinier n'a pas obtenues ? », donc à « quelles
    # règles enrichir ensuite ? ».
    commande_interpretee   = Column(String(64), nullable=True)
    issue_interpretation   = Column(String(16), nullable=True)

    # [US-235 / CA14, migration_v59] Outils appelés par l'agent interpréteur,
    # séparés par des virgules (`parcelle_modifier`, `poser_question`…). NULL hors
    # `origine_classification = 'agent'`. Avec `issue_interpretation = 'ombre'`,
    # c'est ce que l'agent AURAIT proposé : la matière du passage en `actif`.
    # [US-236] `issue_interpretation` = 'precision' ou 'hors_perimetre' : l'agent
    # a demandé une précision, ou la demande n'existe pas au catalogue — la
    # liste des demandes de fonctionnalité.
    outils_agent           = Column(String(128), nullable=True)

    __table_args__ = (
        Index("idx_routage_logs_potager_date", "potager_id", "cree_le"),
    )


class RoutageRetour(Base):
    """
    [US-097 / CA9-CA11] Avis 👍/👎 du jardinier sur une réponse de savoir ou de
    raisonnement — au plus un par ligne de `routage_logs` (contrainte UNIQUE,
    CA11 : jamais redemandé pour la même réponse).

    potager_id est dénormalisé depuis routage_logs : évite une jointure pour la
    purge potager (CA3) et pour le scoping tenant d'un futur endpoint web.
    """
    __tablename__ = "routage_retours"

    id             = Column(Integer, primary_key=True, index=True)
    routage_log_id = Column(Integer, ForeignKey("routage_logs.id"), nullable=False, unique=True)
    potager_id     = Column(Integer, ForeignKey("potagers.id"), nullable=False, index=True)
    avis           = Column(String(10), nullable=False)  # 'positif' | 'negatif'
    cree_le        = Column(DateTime, server_default=func.now())


class QuestionCache(Base):
    """
    [US-095 / CA1] Réponse mémorisée — étage 0bis de la cascade
    (`llm/routeur.py::repondre_avec_cascade`), servie par
    `app/services/cache_questions.py`.

    Deux natures de réponse, qu'il ne faut jamais confondre :

    - `type_reponse='template_sql'` : seuls le motif et l'**aiguillage** sont
      mémorisés (`template` = famille du catalogue + culture + parcelle, en
      JSON). Les valeurs sont recalculées à chaque service par l'étage des
      données (US-096) : la réponse est donc juste *par construction*,
      personnalisée à chaque appel, et coûte zéro jeton (CA3).
    - `type_reponse='figee'` : `reponse_figee` est le texte servi tel quel,
      réservé au savoir général. `potager_id` est alors NULL — l'entrée est
      partageable entre tous les potagers (CA1), ce qui est précisément la
      raison pour laquelle elle ne peut contenir aucune donnée de potager
      (CA8, contrôle à l'écriture dans le service).

    **Deux natures de réponse, donc deux espaces de clés** (CA2) :

    - `cle_aiguillage` (`famille|culture|parcelle`) est la clé des entrées
      `template_sql`. Elle est bornée par construction — quelques centaines de
      valeurs pour un potager — là où l'espace des formulations ne l'est pas.
      « quel est ma production de concombre », « ma production de concombre » et
      « production de concombre » sont trois phrases pour une seule question :
      une seule ligne. Corrigé le 29/08/2026 après constat en usage réel, où
      ces trois formulations avaient créé trois lignes et servi zéro réponse.
    - `motif_normalise` est la clé des entrées `figee` — pour du savoir général
      il n'existe aucun aiguillage, la phrase est tout ce qu'on a. Sur une
      entrée `template_sql`, la colonne reste renseignée mais ne sert qu'à
      l'**audit** : elle dit quelle formulation a créé l'entrée.

    - motif_normalise : question normalisée par `llm.routeur.normaliser_question`,
                        la MÊME fonction que le routeur, jamais une variante (CA2)
    - source_etage    : sql | rag | llm — étage ayant produit la réponse, pour audit
    - culture         : [CA4] culture dont dérive l'entrée, NULL si elle porte
                        sur l'ensemble du potager (stock global, rendement global)
    - natures         : [CA4] natures de donnée dont dérive l'entrée, encadrées
                        de « | » (ex. `|stock|recolte|journal|`) — support de
                        l'invalidation événementielle (CA5), voir
                        `utils/dependances_donnee.py`
    - fragment_id     : [CA10] fragment de connaissance dont une réponse figée
                        est issue ; NULL tant qu'US-098 n'existe pas
    - valide_jusqu_au : [CA11] écartée à la lecture au-delà, nettoyée au fil de
                        l'eau — aucun job planifié n'est ajouté pour cela
    """
    __tablename__ = "questions_cache"

    id              = Column(Integer, primary_key=True, index=True)
    # Nullable : NULL = savoir général partageable entre tous les potagers.
    potager_id      = Column(Integer, ForeignKey("potagers.id"), nullable=True, index=True)
    motif_normalise = Column(String(500), nullable=False)
    # [US-095 / CA2] Clé des entrées `template_sql` — NULL sur une entrée figée,
    # qui n'a pas d'aiguillage.
    cle_aiguillage  = Column(String(300), nullable=True)
    type_reponse    = Column(String(16), nullable=False)
    template        = Column(String, nullable=True)
    reponse_figee   = Column(String, nullable=True)
    source_etage    = Column(String(8), nullable=False)
    culture         = Column(String(120), nullable=True)
    natures         = Column(String(200), nullable=False, default="")
    # [US-098] Sans borne, comme `KnowledgeChunk.reference` dont c'est le report.
    # VARCHAR(120) (migration_v36) refusait 19 des 96 fragments du premier corpus
    # agronomique réel — une réponse dérivée de l'un d'eux échouait à la
    # mémorisation sur un DataError, donc repayait un appel modèle à chaque fois.
    fragment_id     = Column(String, nullable=True)
    valide_jusqu_au = Column(DateTime, nullable=True)
    cree_le         = Column(DateTime, server_default=func.now(), default=func.now())

    __table_args__ = (
        # Requête de service d'une réponse paramétrée : « ce potager a-t-il déjà
        # répondu à cette question, quelle qu'en soit la formulation ? »
        Index("idx_questions_cache_aiguillage", "cle_aiguillage", "potager_id"),
        # Requête de service d'une réponse figée : la phrase est la seule clé.
        Index("idx_questions_cache_motif", "motif_normalise", "potager_id"),
    )


# ═════════════════════════════════════════════════════════════════════════════
# [US-098] Socle de connaissance — le contenant, pas le contenu
# ═════════════════════════════════════════════════════════════════════════════
class KnowledgeDocument(Base):
    """
    [US-098 / CA1] Document de connaissance versionné dans le dépôt.

    Le contenu vit dans le dépôt, la base en est l'INDEX (arbitrage tranché de
    l'US) : ces lignes sont produites exclusivement par
    `tools/ingerer_connaissance.py` à partir de fichiers Markdown relus et
    corrigés comme du code. Rien ne s'édite en base.

    `potager_id` NULL = savoir global partagé entre tous les potagers ; non NULL
    = savoir privé d'un potager (US-141). Motif déjà éprouvé sur
    `culture_config` (CA3) — une seule fiche « tomate » sert tous les jardins.
    """
    __tablename__ = "knowledge_documents"

    id               = Column(Integer, primary_key=True, index=True)
    potager_id       = Column(Integer, ForeignKey("potagers.id"), nullable=True, index=True)

    # [CA10] Identité STABLE du document — chemin relatif du .md dans le dépôt.
    # C'est elle qui rend l'ingestion idempotente : sans identité stable, un
    # rejeu créerait un second document au lieu de retrouver le premier.
    reference        = Column(String, nullable=False, unique=True, index=True)

    titre            = Column(String, nullable=False)
    # agronomie | doc_app | memoire_potager — vocabulaire fermé validé par
    # app.services.connaissance.FAMILLES, pas par un CHECK en base : même
    # arbitrage que `culture_config.exposition` (migration_v39), un vocabulaire
    # fermé mais révisable sans ALTER TYPE.
    famille          = Column(String, nullable=False, index=True)
    source           = Column(String, nullable=False)
    # verifie | indicatif — app.services.connaissance.NIVEAUX_CONFIANCE.
    niveau_confiance = Column(String, nullable=False)

    # [CA10] SHA-256 du fichier source : « ce document a-t-il changé ? » sans
    # comparer le texte entier, et sans réécrire des fragments identiques.
    empreinte        = Column(String, nullable=False)

    cree_le          = Column(DateTime, server_default=func.now(), default=func.now())
    mis_a_jour_le    = Column(DateTime, server_default=func.now(), default=func.now(),
                              onupdate=func.now())

    fragments        = relationship(
        "KnowledgeChunk", back_populates="document",
        cascade="all, delete-orphan", passive_deletes=True,
    )


class KnowledgeChunk(Base):
    """
    [US-098 / CA2] Fragment autonome d'un document — l'unité de la recherche.

    [CA12] Un fragment porte une idée répondable à lui seul, et conserve le
    titre de son document (`titre_document`) : un fragment qui n'a de sens
    qu'avec le précédent est un défaut de découpage, pas une fatalité du format.

    [CA2 amendé le 25/08/2026 — docs/VAGUE0_EPIC6_DECISIONS_ET_EXTRACTIONS.md
    §1.3] La culture est une RÉFÉRENCE (`culture_id`), jamais un libellé : un
    libellé ici serait l'erreur corrigée par `migration_v12` sur
    `evenements.parcelle`, et une culture renommée depuis le bot orphelinerait
    silencieusement ses fragments (CA2bis).

    ⚠️ `app/services/connaissance.py` est le SEUL point d'écriture de cette
    table : `recherche_fts` est maintenu à l'écriture, une insertion faite
    ailleurs laisserait le vecteur vide, donc le fragment introuvable.
    """
    __tablename__ = "knowledge_chunks"

    id             = Column(Integer, primary_key=True, index=True)
    document_id    = Column(Integer, ForeignKey("knowledge_documents.id", ondelete="CASCADE"),
                            nullable=False, index=True)

    # [CA2, CA5] Dénormalisé depuis le document : le filtre d'isolation se pose
    # alors sur la table interrogée, sans jointure — une jointure oubliée est un
    # chemin de fuite, une colonne absente n'en est pas un.
    potager_id     = Column(Integer, ForeignKey("potagers.id"), nullable=True, index=True)

    # [CA11] Identité stable du fragment, reportée dans
    # `questions_cache.fragment_id` : c'est par elle qu'une réingestion invalide
    # les réponses figées qui en dérivaient (US-095 / CA10).
    reference      = Column(String, nullable=False, unique=True, index=True)

    ordre          = Column(Integer, nullable=False, default=0)
    # [CA12] Contexte du titre du document conservé sur CHAQUE fragment : c'est
    # ce qui rend « arroser deux fois par semaine » lisible sans le document.
    titre_document = Column(String, nullable=False)
    intitule       = Column(String, nullable=True)
    contenu        = Column(Text, nullable=False)

    culture_id     = Column(Integer, ForeignKey("culture_config.id"), nullable=True, index=True)
    culture_rel    = relationship("CultureConfig", foreign_keys=[culture_id])

    # maladie | semis | association | rotation… — vocabulaire ouvert : il sert à
    # restreindre une recherche (CA6), jamais à valider une saisie.
    type           = Column(String, nullable=True, index=True)
    saison         = Column(String, nullable=True)

    # [CA4] TSVECTOR sous PostgreSQL, texte indexable sous SQLite (tests) — voir
    # `app.services.connaissance` pour les deux chemins. Maintenu à l'ÉCRITURE,
    # jamais recalculé par requête (note technique de l'US), et jamais par un
    # trigger ni une colonne GENERATED : le projet tourne aussi sur SQLite.
    recherche_fts  = Column(TSVECTOR().with_variant(Text(), "sqlite"), nullable=True)

    # [CA2] Créée, nullable et INUTILISÉE — aucune lecture, aucune écriture nulle
    # part dans le code. Pas de pgvector à ce stade (arbitrage tranché) : la
    # colonne existe pour éviter de rouvrir cette table le jour où la recherche
    # sémantique sera décidée, décision suspendue à la mesure du CA13.
    embedding      = Column(Text, nullable=True)

    document       = relationship("KnowledgeDocument", back_populates="fragments")


class Proposition(Base):
    """[US-196, US-224, US-259] Une chose proposée au jardinier, en attente de sa réponse.

    [US-259] Une seule table de propositions, communes aux canaux : un geste
    préparé par la PWA (la file d'US-224, nature `geste`) n'est qu'une nature
    parmi d'autres, à côté de la commande et du plan proposés en conversation
    (natures `commande` et `plan`). Deux magasins de choses en attente auraient
    fait deux moteurs : deux règles d'expiration, deux relances. L'état, la
    consommation atomique et l'expiration vivent dans
    `app.services.compagnon.propositions`, seule référence.

    Un geste en attente n'est PAS un événement : rien ici n'apparaît au Journal,
    dans un stock ou dans une statistique (US-224 / CA1). Ce n'est qu'une
    **préparation** — le seul chemin d'écriture reste `saisie._parse_and_save`,
    qui le recevra sous la forme d'un item pré-parsé, exactement comme le
    bouton « Enregistrer » d'US-179.

    US-196 en faisait un laissez-passer : un code à usage unique, quinze
    minutes, consommé À L'OUVERTURE du lien. Trois façons d'y perdre un geste
    (annuler le récapitulatif, laisser passer les 60 s de confirmation, fermer
    la conversation) et aucune de le rejouer. US-224 en fait une FILE :

    * `etat` dit où en est le geste, et lui seul l'en retire (CA3, CA8) — ni
      l'ouverture du lien, ni un délai de confirmation dépassé ne le touchent ;
    * `expire_le` est à trois jours du dépôt de CE geste : la péremption se
      compte par geste, jamais par pile (CA3) ;
    * `code` n'est plus à usage unique : le lien reste valide tant que le geste
      l'est (CA11).

    ⚠️ RLS par potager (migration_v50, table renommée par migration_v61),
    policy tolérante au GUC non armé en LECTURE seulement : le bot cherche une
    proposition par son code avant de savoir de quel potager elle relève. Il arme
    `app.potager_id` sur le potager DE LA PROPOSITION avant toute écriture
    (`file_gestes._ecriture`, `propositions.ecriture`), la policy restant
    stricte là où elle protège.
    """
    __tablename__ = "propositions"

    id          = Column(Integer, primary_key=True, index=True)
    # [US-196 / CA3] ≥128 bits d'aléa pour un geste, préfixe réservé, compatible
    # `?start=`. [US-259] Identifiant repris par les boutons d'une proposition de
    # conversation (`interp:ok:<code>`).
    code        = Column(String(64), unique=True, nullable=False, index=True)
    user_id     = Column(Integer, ForeignKey("users.id"), nullable=False)
    potager_id  = Column(Integer, ForeignKey("potagers.id"), nullable=False, index=True)
    # [US-259] geste | commande | plan — voir `propositions.NATURES`. [US-394] operations : la fiche
    # `noter`, dont chaque opération a sa ligne dans `operations_proposees`.
    nature      = Column(String(16), nullable=False, default="geste")
    # [US-224 / CA2] Pour un geste : l'item au contrat de `llm.parseur_deterministe`
    # (US-094). [US-259] Pour une commande ou un plan : la proposition sérialisée.
    # JSON générique plutôt que JSONB : la même définition doit tenir sous SQLite.
    contenu     = Column(JSON, nullable=False)
    ecran       = Column(String(32), nullable=True)
    # [US-259] telegram | pwa — le canal où elle a été faite.
    canal       = Column(String(16), nullable=True)
    cree_le     = Column(DateTime, server_default=func.now())
    # [US-259 / CA5] 30 min en conversation ; 3 jours une fois notifiée (la file d'US-224).
    expire_le   = Column(DateTime, nullable=False)
    notifiee    = Column(Boolean, nullable=False, default=False)
    # en_attente | confirmee | abandonnee | perimee | remplacee — voir
    # `app.services.compagnon.propositions.ETAT_*`, qui est la seule référence.
    etat        = Column(String(16), nullable=False, default="en_attente")
    # [US-224 / CA8] Instant de SORTIE de l'attente, jamais d'ouverture du lien.
    traite_le   = Column(DateTime, nullable=True)
    # [US-224 / CA12] Pourquoi ce geste n'a pas pu être joué — dit en clair, jamais tu.
    motif_refus = Column(String(200), nullable=True)
    # [US-224 / CA17] L'avertissement « vidé dans 4 heures », une fois par geste.
    avertissement_le = Column(DateTime, nullable=True)
    # [US-259] La proposition qui a remplacé celle-ci (état `remplacee`).
    remplacee_par_id = Column(Integer, ForeignKey("propositions.id", ondelete="SET NULL"), nullable=True)
    # [US-260 / CA5] telegram | pwa — le canal qui l'a fait sortir de l'attente (migration_v62).
    traite_canal = Column(String(16), nullable=True)
    # [US-272 / F2] La carte de cette proposition dans Telegram, pour la RÉÉCRIRE au changement
    # d'état (migration_v68). NULL : aucune carte postée (compte sans Telegram, envoi perdu).
    telegram_chat_id    = Column(BigInteger, nullable=True)
    telegram_message_id = Column(BigInteger, nullable=True)

    __table_args__ = (
        CheckConstraint("nature IN ('geste', 'commande', 'plan', 'operations')", name="ck_propositions_nature"),
        CheckConstraint(
            "etat IN ('en_attente', 'confirmee', 'abandonnee', 'perimee', 'remplacee')",
            name="ck_propositions_etat",
        ),
        Index("ix_propositions_conversation", "user_id", "potager_id", "nature", "etat"),
    )


class OperationProposee(Base):
    """[US-394 / CA8, CA13 / migration_v85] Une opération d'une proposition `operations`, avec son sort.

    `sort` : prête, à préciser ou impossible — décidé avant l'accord. `etat` : ce qu'il est advenu après.
    Le passage à `ecrite` se fait dans la transaction qui écrit : une opération s'écrit une seule fois.
    """
    __tablename__ = "operations_proposees"

    id             = Column(Integer, primary_key=True, index=True)
    proposition_id = Column(Integer, ForeignKey("propositions.id", ondelete="CASCADE"), nullable=False, index=True)
    potager_id     = Column(Integer, ForeignKey("potagers.id"), nullable=False, index=True)
    rang           = Column(Integer, nullable=False)
    type           = Column(String(32), nullable=False, default="")
    sort           = Column(String(12), nullable=False)
    etat           = Column(String(12), nullable=False, default="en_attente")
    contenu        = Column(JSON, nullable=False)
    evenement_ids  = Column(Text, nullable=True)     # « 12;13 » : ce que l'opération a écrit
    motif_echec    = Column(Text, nullable=True)
    ecrite_le      = Column(DateTime, nullable=True)

    __table_args__ = (
        CheckConstraint("sort IN ('prete', 'a_preciser', 'impossible')", name="ck_operations_proposees_sort"),
        CheckConstraint("etat IN ('en_attente', 'ecrite', 'echouee', 'abandonnee')", name="ck_operations_proposees_etat"),
        UniqueConstraint("proposition_id", "rang", name="uq_operations_proposees_rang"),
    )


class FileGestesReglage(Base):
    """[US-224 / CA14, CA15, CA19, CA20] La relance d'une file, par compte.

    Tout ce qui ne relève d'aucun geste en particulier : la coupure des
    relances (CA20 — la soupape de l'US), la trace de la dernière invitation
    (CA14 — une seule par session de préparation), celle de la dernière relance
    (CA15 — deux créneaux par jour), l'instant de la dernière activité (CA19 —
    qui remet le compteur à zéro sans jamais rallonger la vie d'un geste) et
    l'identifiant du message à remplacer plutôt qu'à empiler (CA20).

    Pas de RLS : aucune donnée de potager ici. Même traitement que
    `LiaisonTelegram` (US-045), pour la même raison — c'est une table de
    compte, pas une table de jardin. Une ligne créée à la demande.
    """
    __tablename__ = "files_gestes_reglages"

    user_id                = Column(Integer, ForeignKey("users.id"), primary_key=True)
    relances_actives       = Column(Boolean, nullable=False, default=True)
    derniere_activite_le   = Column(DateTime, nullable=True)
    derniere_invitation_le = Column(DateTime, nullable=True)
    derniere_relance_le    = Column(DateTime, nullable=True)
    message_relance_id     = Column(Integer, nullable=True)


class PreferencesVoix(Base):
    """[US-300 / CA1] Les réglages vocaux du compagnon, par jardinier.

    Préférence de la PERSONNE, pas du potager : un jardinier membre de deux potagers
    garde sa voix. Pas de RLS (table de compte, comme `FileGestesReglage`) ; le service
    ne lit et n'écrit que la ligne du jardinier connecté. Une ligne créée à la première
    écriture : sans ligne, les défauts s'appliquent (migration_v71).

    - mode_vocal   : faux par défaut — sans lui, ni micro ni lecture dans la PWA
    - voix_id      : identifiant Mistral (ex. `voice_592`) ; NULL = `VOIX_PAR_DEFAUT`
    - lecture_auto : vrai par défaut — lecture de la réponse après une dictée
    """
    __tablename__ = "preferences_voix"

    user_id      = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    mode_vocal   = Column(Boolean, nullable=False, default=False, server_default="false")
    voix_id      = Column(String(64), nullable=True)
    lecture_auto = Column(Boolean, nullable=False, default=True, server_default="true")
    maj_le       = Column(DateTime, nullable=False, server_default=func.now(), onupdate=func.now())


class EchangeConversation(Base):
    """[US-259 / CA1] Un échange entre le jardinier et le compagnon, quel que soit le canal.

    La mémoire courte de la conversation, commune à Telegram et à la PWA : la
    phrase du jardinier, ce que le compagnon en a fait, les outils appelés, la
    proposition laissée en attente et le signal d'origine (un message spontané
    du veilleur, plus tard). Rangée par jardinier ET par potager, lue sur 30
    minutes glissantes, purgée à 30 jours (`app.services.compagnon.conversations`).

    Pour l'ancien moteur, les résultats des lectures n'y sont pas : seul le texte du
    compagnon l'est (architecture §12.5). [US-343] La boucle à capacités garde le tour
    complet dans `messages` (résultats datés) : elle les relit pour COMPRENDRE la phrase
    suivante ; le validateur relit toujours en base pour proposer et exécuter.

    RLS stricte par potager (migration_v61) : un échange s'écrit et se lit dans
    le potager où il a eu lieu.
    """
    __tablename__ = "echanges_conversation"

    id              = Column(Integer, primary_key=True, index=True)
    user_id         = Column(Integer, ForeignKey("users.id"), nullable=False)
    potager_id      = Column(Integer, ForeignKey("potagers.id"), nullable=False)
    canal           = Column(String(16), nullable=False)
    texte_jardinier = Column(Text, nullable=False, default="")
    texte_compagnon = Column(Text, nullable=False, default="")
    outils          = Column(JSON, nullable=True)
    proposition_id  = Column(Integer, ForeignKey("propositions.id", ondelete="SET NULL"), nullable=True)
    signal          = Column(String(64), nullable=True)
    #: [US-284 / CA1] La question que le compagnon a posée pour faire ce que la phrase demandait :
    #: {"phrase", "question", "choix"}. Lue avec la phrase suivante, 10 minutes au plus ;
    #: seul le dernier échange compte (migration_v67).
    question        = Column(JSON(none_as_null=True), nullable=True)
    #: [US-303 / CA1] Le résumé parlé de la réponse (1 à 2 phrases), calculé à la première lecture
    #: puis réutilisé : une seconde lecture ne rappelle pas le modèle (migration_v72).
    texte_oral      = Column(Text, nullable=True)
    #: [US-323 / CA6] Ce que le jardinier avait sous les yeux dans la PWA quand il a écrit :
    #: {"niveau", "parcelle_id", "parcelle", "culture", "variete", "rang"} ; NULL sans contexte
    #: (Telegram, conversation libre). Sert à mesurer l'effet du contexte (migration_v77).
    contexte        = Column(JSON(none_as_null=True), nullable=True)
    #: [US-307 / CA7] L'échange (au sens de la mesure) que cette réponse a produit : retrouve ses
    #: lignes de `conso_tokens`. Sans clé étrangère (migration_v74).
    echange_ref     = Column(String(40), nullable=True, index=True)
    #: [US-343 / CA1] Les messages complets d'un tour de la boucle à capacités (US-342) : phrase, appels
    #: d'outils avec arguments, résultats datés et tronqués, réponse. NULL pour l'ancien moteur (migration_v81).
    messages        = Column(JSON(none_as_null=True), nullable=True)
    cree_le         = Column(DateTime, nullable=False, server_default=func.now())

    __table_args__ = (
        Index("ix_echanges_conversation_fil", "user_id", "potager_id", "cree_le"),
    )


class ActionMenee(Base):
    """[US-261 / CA1] Une écriture exécutée pour le jardinier, quel que soit le canal.

    La mémoire de ce que le compagnon a FAIT, pour qu'une phrase puisse la désigner
    (« mon dernier semis », « ce que je viens de noter »). Elle est écrite par le
    chemin d'exécution — l'enregistrement d'un geste, l'exécuteur d'une commande ou
    d'une étape de plan — et jamais par le modèle : aucun outil de l'agent n'y
    écrit (CA2). Elle porte la nature de l'action, la référence de sa cible en
    base, un résumé, les valeurs avant / après quand l'exécuteur les connaît, le
    canal et le statut. Voir `app.services.compagnon.actions_menees`.

    RLS stricte par potager (migration_v62) : les actions d'un potager ne sont
    jamais visibles depuis un autre (CA6).
    """
    __tablename__ = "actions_menees"

    id             = Column(Integer, primary_key=True, index=True)
    user_id        = Column(Integer, ForeignKey("users.id"), nullable=True)
    potager_id     = Column(Integer, ForeignKey("potagers.id"), nullable=False)
    # telegram | pwa | inconnu
    canal          = Column(String(16), nullable=False, default="inconnu")
    # geste (un événement enregistré) | commande (une commande ou une étape de plan)
    nature         = Column(String(16), nullable=False)
    # Ce que l'action a touché : le type (evenement, parcelle…), son id, ou son nom.
    cible_type     = Column(String(32), nullable=True)
    cible_id       = Column(Integer, nullable=True)
    cible_nom      = Column(String(120), nullable=True)
    resume         = Column(Text, nullable=False, default="")
    avant          = Column(JSON, nullable=True)
    apres          = Column(JSON, nullable=True)
    # reussie | echouee — seules les réussies sont transmises à l'agent.
    statut         = Column(String(16), nullable=False, default="reussie")
    proposition_id = Column(Integer, ForeignKey("propositions.id", ondelete="SET NULL"), nullable=True)
    cree_le        = Column(DateTime, nullable=False, server_default=func.now())

    __table_args__ = (
        CheckConstraint("nature IN ('geste', 'commande')", name="ck_actions_menees_nature"),
        CheckConstraint("statut IN ('reussie', 'echouee')", name="ck_actions_menees_statut"),
        Index("ix_actions_menees_fil", "potager_id", "cree_le"),
    )
from database import numerotation_lots  # noqa: E402,F401  [US-209] enregistre l'écouteur


class FaitCarnet(Base):
    """[US-265] Un fait que le jardinier a DIT au compagnon de lui-même (« j'arrose le soir »).

    Le carnet du compagnon : personnel (un jardinier × un potager, D9), 30 faits au plus,
    200 caractères chacun. Écrit uniquement après la confirmation d'une proposition
    (`retenir_carnet`, R9), consultable, modifiable et effaçable à tout moment (RGPD).
    Distinct de la mémoire du potager d'US-141, qui retrouve ce que le jardinier a ÉCRIT
    dans ses notes. RLS stricte par potager (migration_v64).
    """
    __tablename__ = "carnet_faits"

    id         = Column(Integer, primary_key=True, index=True)
    user_id    = Column(Integer, ForeignKey("users.id"), nullable=False)
    potager_id = Column(Integer, ForeignKey("potagers.id"), nullable=False)
    texte      = Column(String(200), nullable=False)
    #: L'échange qui a fait naître le fait : ce que le jardinier avait dit (tronqué à 500).
    origine    = Column(Text, nullable=True)
    cree_le    = Column(DateTime, nullable=False, server_default=func.now())

    __table_args__ = (
        Index("ix_carnet_faits_jardinier", "user_id", "potager_id", "cree_le"),
    )


class SignalVeilleur(Base):
    """[US-266] Ce que le veilleur a détecté dans un potager, et qui mérite peut-être un message.

    Écrit par le veilleur seul (`app.services.compagnon.signaux`), sans modèle (R7) : un
    gel annoncé sur des cultures en place, un lot à repiquer, une levée non notée…
    `cle_unique` décrit le FAIT (« gel:2026-10-28:parcelle-12 ») : un même fait ne
    produit qu'un signal par potager, quel que soit le nombre de passages (CA3).

    `etat` est le sort du signal ; le distributeur d'US-267 le fera avancer. Ici, rien
    n'est envoyé : un signal reste `detecte`, visible dans la base et les journaux.
    Horodatages en heure locale du potager (Europe/Paris), comme les prévisions qui les
    font naître. RLS stricte par potager (migration_v65) ; purge à 30 jours.
    """
    __tablename__ = "signaux"

    id          = Column(Integer, primary_key=True, index=True)
    potager_id  = Column(Integer, ForeignKey("potagers.id"), nullable=False)
    #: NULL = un fait du potager (le gel concerne chaque membre) ; renseigné pour un fait
    #: propre à un jardinier (un rappel qu'il a demandé).
    user_id     = Column(Integer, ForeignKey("users.id"), nullable=True)
    # meteo | suivis | echeances | suggestions | rappels | resume
    theme       = Column(String(16), nullable=False)
    cle_unique  = Column(String(160), nullable=False)
    # immediat | normal | resume
    priorite    = Column(String(10), nullable=False)
    expire_le   = Column(DateTime, nullable=False)
    donnees     = Column(JSON, nullable=True)
    # detecte | planifie (US-267, pris en charge par le distributeur) | envoye | regroupe
    # | ignore | repondu
    etat        = Column(String(12), nullable=False, default="detecte", server_default="detecte")
    detecte_le  = Column(DateTime, nullable=False, server_default=func.now())

    __table_args__ = (
        UniqueConstraint("potager_id", "cle_unique", name="uq_signaux_potager_cle"),
        CheckConstraint(
            "theme IN ('meteo', 'suivis', 'echeances', 'suggestions', 'rappels', 'resume')",
            name="ck_signaux_theme",
        ),
        CheckConstraint("priorite IN ('immediat', 'normal', 'resume')", name="ck_signaux_priorite"),
        CheckConstraint(
            "etat IN ('detecte', 'planifie', 'envoye', 'regroupe', 'ignore', 'repondu')",
            name="ck_signaux_etat",
        ),
        Index("ix_signaux_potager_detecte", "potager_id", "detecte_le"),
    )


class MessageSpontane(Base):
    """[US-267] Un message parti de lui-même vers UN jardinier : un ou plusieurs signaux
    regroupés, ou le point du matin.

    `telegram_message_id` est gardé pour réécrire la carte plus tard (F2) ; `reaction_le`
    reste NULL tant que le jardinier n'a ni cliqué ni répondu (trois messages d'un thème
    sans réaction le font passer au point du matin). Heure locale (Europe/Paris). RLS
    stricte par potager (migration_v66) ; purge à 30 jours avec les signaux.
    """
    __tablename__ = "messages_spontanes"

    id                  = Column(Integer, primary_key=True, index=True)
    potager_id          = Column(Integer, ForeignKey("potagers.id"), nullable=False)
    user_id             = Column(Integer, ForeignKey("users.id"), nullable=False)
    # signal | resume
    genre               = Column(String(10), nullable=False)
    themes              = Column(JSON, nullable=False)
    texte               = Column(Text, nullable=False)
    # agent | gabarit
    redige              = Column(String(8), nullable=False)
    telegram_chat_id    = Column(BigInteger, nullable=True)
    telegram_message_id = Column(BigInteger, nullable=True)
    envoye_le           = Column(DateTime, nullable=False)
    reaction_le         = Column(DateTime, nullable=True)

    __table_args__ = (
        CheckConstraint("genre IN ('signal', 'resume')", name="ck_messages_spontanes_genre"),
        CheckConstraint("redige IN ('agent', 'gabarit')", name="ck_messages_spontanes_redige"),
        Index("ix_messages_spontanes_destinataire", "potager_id", "user_id", "envoye_le"),
    )


class EnvoiSignal(Base):
    """[US-267] Le sort d'un signal pour UN jardinier, décidé par le distributeur.

    Planifié une fois par jardinier (UNIQUE `(signal_id, user_id)`), puis consommé de façon
    atomique : `en_attente` → `envoye` (dans `message_id`) ou `ignore` (`motif` : thème
    coupé, expiré pendant le silence…). `envoyer_le` est l'heure où il peut partir : tout de
    suite, à la fin de la plage de silence, ou au point du matin. RLS stricte par potager.
    """
    __tablename__ = "envois_signaux"

    id              = Column(Integer, primary_key=True, index=True)
    potager_id      = Column(Integer, ForeignKey("potagers.id"), nullable=False)
    signal_id       = Column(Integer, ForeignKey("signaux.id", ondelete="CASCADE"), nullable=False)
    user_id         = Column(Integer, ForeignKey("users.id"), nullable=False)
    # immediat | resume | coupe
    mode            = Column(String(10), nullable=False)
    # en_attente | envoye | ignore
    etat            = Column(String(12), nullable=False, default="en_attente", server_default="en_attente")
    envoyer_le      = Column(DateTime, nullable=False)
    motif           = Column(String(32), nullable=True)
    #: Ce signal a fait passer son thème au point du matin : le message qui le porte le dit.
    annonce_bascule = Column(Boolean, nullable=False, default=False, server_default=text("false"))
    message_id      = Column(Integer, ForeignKey("messages_spontanes.id", ondelete="SET NULL"), nullable=True)
    traite_le       = Column(DateTime, nullable=True)

    __table_args__ = (
        UniqueConstraint("signal_id", "user_id", name="uq_envois_signaux_signal_user"),
        CheckConstraint("mode IN ('immediat', 'resume', 'coupe')", name="ck_envois_signaux_mode"),
        CheckConstraint("etat IN ('en_attente', 'envoye', 'ignore')", name="ck_envois_signaux_etat"),
        Index("ix_envois_signaux_a_envoyer", "potager_id", "etat", "envoyer_le"),
    )


class Rappel(Base):
    """[US-266] Un rappel confirmé par le jardinier (« vérifier la levée vers le 12 »).

    La table naît avec celle des signaux (cadrage §3 : « signaux et rappels ») ; US-268
    l'écrit, après confirmation (R9), et le veilleur en tire un signal « rappels » à
    l'échéance. RLS stricte par potager (migration_v65) ; purge 30 jours après l'échéance.
    """
    __tablename__ = "rappels"

    id             = Column(Integer, primary_key=True, index=True)
    user_id        = Column(Integer, ForeignKey("users.id"), nullable=False)
    potager_id     = Column(Integer, ForeignKey("potagers.id"), nullable=False)
    objet          = Column(String(200), nullable=False)
    echeance_le    = Column(DateTime, nullable=False)
    # Ce que le rappel concerne, quand il en a une cible (lot, événement…).
    cible_type     = Column(String(32), nullable=True)
    cible_id       = Column(Integer, nullable=True)
    # programme | echu | annule
    etat           = Column(String(12), nullable=False, default="programme", server_default="programme")
    proposition_id = Column(Integer, ForeignKey("propositions.id", ondelete="SET NULL"), nullable=True)
    cree_le        = Column(DateTime, nullable=False, server_default=func.now())

    __table_args__ = (
        CheckConstraint("etat IN ('programme', 'echu', 'annule')", name="ck_rappels_etat"),
        Index("ix_rappels_echeance", "potager_id", "etat", "echeance_le"),
    )


# ── [US-290] Canal MCP : connecteurs d'assistants IA externes ──────────────────
# Cinq tables de COMPTE, sans RLS (comme `liaisons_telegram`) : un connecteur
# appartient à un jardinier, pas à un jardin. Le potager visé est vérifié à
# chaque appel (consentement + appartenance), puis la RLS du potager s'applique
# aux lectures de l'outil. Aucun secret n'est stocké en clair : seule l'empreinte
# SHA-256 d'un jeton, d'un code ou d'un secret client l'est. Migration v69.

class McpClient(Base):
    """[US-290 / CA2] Un client OAuth enregistré (Claude, ChatGPT, Le Chat, Inspector…).

    Créé par l'enregistrement dynamique (RFC 7591) : le client se présente seul, nous
    ne connaissons que le nom qu'il se donne. Ce nom n'est donc jamais une garantie
    d'identité ; la page de consentement le cite avec l'adresse de retour.
    """
    __tablename__ = "mcp_clients"

    id                 = Column(Integer, primary_key=True, index=True)
    client_id          = Column(String(64), unique=True, nullable=False, index=True)
    nom                = Column(String(120), nullable=False)
    redirect_uris      = Column(JSON, nullable=False)  # liste d'URL de retour exactes
    # none (client public + PKCE) | client_secret_post | client_secret_basic
    methode_auth_jeton = Column(String(24), nullable=False, default="none", server_default="none")
    secret_empreinte   = Column(String(64), nullable=True)
    cree_le            = Column(DateTime, nullable=False, server_default=func.now())


class McpAutorisation(Base):
    """[US-290 / CA2, CA8, CA9] Ce que le jardinier a consenti à UN connecteur.

    `type` = `oauth` (connecteur d'un assistant, via la page de consentement) ou
    `personnel` (jeton créé depuis la PWA pour un client de développement). `portee`
    = `lecture` ou `ecriture` (l'écriture inclut la lecture). `potager_ids` = la liste
    fermée des potagers consentis. Révoquer l'autorisation coupe tous ses jetons.
    """
    __tablename__ = "mcp_autorisations"

    id                   = Column(Integer, primary_key=True, index=True)
    user_id              = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    client_id            = Column(Integer, ForeignKey("mcp_clients.id", ondelete="CASCADE"), nullable=True)
    type                 = Column(String(10), nullable=False)
    libelle              = Column(String(120), nullable=False)
    portee               = Column(String(10), nullable=False, default="lecture", server_default="lecture")
    potager_ids          = Column(JSON, nullable=False)
    cree_le              = Column(DateTime, nullable=False, server_default=func.now())
    dernier_appel_le     = Column(DateTime, nullable=True)
    revoque_le           = Column(DateTime, nullable=True)

    __table_args__ = (
        CheckConstraint("type IN ('oauth', 'personnel')", name="ck_mcp_autorisations_type"),
        CheckConstraint("portee IN ('lecture', 'ecriture')", name="ck_mcp_autorisations_portee"),
    )


class McpJeton(Base):
    """[US-290 / CA8, CA9] Un jeton opaque rattaché à une autorisation.

    `type` = `acces` (1 h), `rafraichissement` (30 jours, à usage unique : rotation)
    ou `personnel` (expiration choisie). Seule l'empreinte est stockée.
    """
    __tablename__ = "mcp_jetons"

    id              = Column(Integer, primary_key=True, index=True)
    autorisation_id = Column(Integer, ForeignKey("mcp_autorisations.id", ondelete="CASCADE"), nullable=False, index=True)
    type            = Column(String(16), nullable=False)
    empreinte       = Column(String(64), unique=True, nullable=False, index=True)
    expire_le       = Column(DateTime, nullable=False)
    revoque_le      = Column(DateTime, nullable=True)
    cree_le         = Column(DateTime, nullable=False, server_default=func.now())

    __table_args__ = (
        CheckConstraint("type IN ('acces', 'rafraichissement', 'personnel')", name="ck_mcp_jetons_type"),
    )


class McpCodeAutorisation(Base):
    """[US-290 / CA2] Code d'autorisation OAuth : 10 minutes, usage unique, lié au PKCE."""
    __tablename__ = "mcp_codes_autorisation"

    id              = Column(Integer, primary_key=True, index=True)
    autorisation_id = Column(Integer, ForeignKey("mcp_autorisations.id", ondelete="CASCADE"), nullable=False)
    empreinte       = Column(String(64), unique=True, nullable=False, index=True)
    code_challenge  = Column(String(128), nullable=False)
    redirect_uri    = Column(Text, nullable=False)
    expire_le       = Column(DateTime, nullable=False)
    utilise_le      = Column(DateTime, nullable=True)


class McpAppel(Base):
    """[US-290 / CA6, CA7] Journal des appels d'outils MCP — sert aussi au plafond d'appels.

    Jamais le contenu des arguments ni des textes libres : la date, le client, l'outil,
    le potager, le résultat (`ok` | `refus` | `erreur`), un motif court et la durée.
    """
    __tablename__ = "mcp_appels"

    id              = Column(Integer, primary_key=True, index=True)
    horodatage      = Column(DateTime, nullable=False, server_default=func.now())
    user_id         = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    autorisation_id = Column(Integer, ForeignKey("mcp_autorisations.id", ondelete="CASCADE"), nullable=False)
    client          = Column(String(120), nullable=False)
    outil           = Column(String(64), nullable=False)
    potager_id      = Column(Integer, ForeignKey("potagers.id", ondelete="SET NULL"), nullable=True)
    resultat        = Column(String(8), nullable=False)
    motif           = Column(String(32), nullable=True)
    duree_ms        = Column(Integer, nullable=False, default=0)
    # [US-294 / CA3] Le geste écrit par un appel confirmé ; sans clé étrangère. Migration v70.
    evenement_id    = Column(Integer, nullable=True)

    __table_args__ = (
        CheckConstraint("resultat IN ('ok', 'refus', 'erreur')", name="ck_mcp_appels_resultat"),
        Index("ix_mcp_appels_autorisation_horodatage", "autorisation_id", "horodatage"),
    )


class SeuilPilotage(Base):
    """[US-316 / CA1] Un seuil de contrôle de la consommation, du coût ou de la fiabilité du modèle.

    Table d'administration (comme `conso_tokens`, sans RLS) : elle ne dit rien d'un potager.
    - indicateur    : un des `app.services.pilotage.seuils.INDICATEURS` (coût du jour, jetons d'entrée
                      médians, taux d'erreur…)
    - perimetre     : `tous` ou un type d'appel (`agent`…) pour les indicateurs qui en portent un
    - fenetre_jours : 1 = la journée en cours ; N = les N derniers jours, aujourd'hui compris
    - comparaison   : `fixe` (valeur dans l'unité de l'indicateur) ou `ecart_7j` (écart en pourcentage
                      à la valeur des 7 jours précédant la fenêtre)
    - gravite       : `haute` (rappel quotidien tant qu'elle reste ouverte) | `moyenne` | `basse`
    - a_valider     : vrai tant que l'administrateur n'a pas confirmé la valeur (défauts posés par le code)
    """
    __tablename__ = "seuils_pilotage"

    id            = Column(Integer, primary_key=True, index=True)
    indicateur    = Column(String(32), nullable=False)
    perimetre     = Column(String(32), nullable=False, server_default="tous")
    fenetre_jours = Column(SmallInteger, nullable=False, server_default="1")
    comparaison   = Column(String(12), nullable=False, server_default="fixe")
    valeur        = Column(Float, nullable=False)
    gravite       = Column(String(8), nullable=False, server_default="moyenne")
    actif         = Column(Boolean, nullable=False, server_default=text("false"))
    a_valider     = Column(Boolean, nullable=False, server_default=text("true"))
    cree_le       = Column(DateTime, server_default=func.now())
    modifie_le    = Column(DateTime, nullable=True)

    __table_args__ = (
        UniqueConstraint("indicateur", "perimetre", "fenetre_jours", "comparaison",
                         name="uq_seuils_pilotage_definition"),
        CheckConstraint("comparaison IN ('fixe', 'ecart_7j')", name="ck_seuils_pilotage_comparaison"),
        CheckConstraint("gravite IN ('haute', 'moyenne', 'basse')", name="ck_seuils_pilotage_gravite"),
        CheckConstraint("fenetre_jours BETWEEN 1 AND 31", name="ck_seuils_pilotage_fenetre"),
    )


class AlertePilotage(Base):
    """[US-316 / CA1, CA7, CA9] Un franchissement de seuil, de son ouverture à sa résolution.

    Au plus UNE alerte ouverte (`resolue_le` nul) par seuil : l'index partiel `uq_alertes_pilotage_ouverte`
    le garantit, et c'est ce qui empêche de renvoyer une alerte déjà ouverte.
    - canaux_notifies : canaux qui ont réellement reçu l'alerte (`telegram`, `email`, séparés par une
                        virgule) ; un canal en échec n'y figure pas
    - retour_notifie  : le message de « retour à la normale » est parti (une seule fois)
    - dernier_rappel_le : dernier rappel quotidien d'une alerte de gravité haute
    Ne contient jamais le contenu d'un message de jardinier : que des mesures.
    """
    __tablename__ = "alertes_pilotage"

    id                = Column(Integer, primary_key=True, index=True)
    seuil_id          = Column(Integer, ForeignKey("seuils_pilotage.id", ondelete="CASCADE"), nullable=False)
    valeur_mesuree    = Column(Float, nullable=False)
    valeur_reference  = Column(Float, nullable=True)
    nb_appels         = Column(Integer, nullable=False, server_default="0")
    declenchee_le     = Column(DateTime, nullable=False, server_default=func.now())
    resolue_le        = Column(DateTime, nullable=True)
    canaux_notifies   = Column(String(40), nullable=False, server_default="")
    dernier_rappel_le = Column(DateTime, nullable=True)
    retour_notifie    = Column(Boolean, nullable=False, server_default=text("false"))

    __table_args__ = (
        Index("uq_alertes_pilotage_ouverte", "seuil_id", unique=True,
              postgresql_where=text("resolue_le IS NULL"), sqlite_where=text("resolue_le IS NULL")),
        Index("idx_alertes_pilotage_declenchee", "declenchee_le"),
    )


class BilanPilotage(Base):
    """[US-317 / CA8] La trace d'un résumé quotidien ou d'un bilan hebdomadaire.

    UNIQUE `(type, periode_debut)` : un bilan n'est jamais produit deux fois pour la même période.
    `tentatives` plafonne à 2 : un envoi échoué est rejoué une seule fois, jamais davantage.
    """
    __tablename__ = "bilans_pilotage"

    id            = Column(Integer, primary_key=True, index=True)
    type          = Column(String(12), nullable=False)
    periode_debut = Column(Date, nullable=False)
    periode_fin   = Column(Date, nullable=False)
    statut        = Column(String(8), nullable=False)
    tentatives    = Column(SmallInteger, nullable=False, server_default="0")
    envoye_le     = Column(DateTime, nullable=True)
    erreur        = Column(String(200), nullable=True)
    cree_le       = Column(DateTime, server_default=func.now())

    __table_args__ = (
        UniqueConstraint("type", "periode_debut", name="uq_bilans_pilotage_periode"),
        CheckConstraint("type IN ('quotidien', 'hebdomadaire')", name="ck_bilans_pilotage_type"),
        CheckConstraint("statut IN ('envoye', 'echoue')", name="ck_bilans_pilotage_statut"),
    )
