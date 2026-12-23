# Configuration du compagnon : référence

Tout ce qui règle le compagnon (agent, boucle à capacités, messages spontanés, voix, modèles).
Relevé le 17/12/2026 dans `app/config.py`, `.env.example` et `app/services/compagnon/`.
Cette fiche décrit le code ; en cas d'écart, le code fait foi. Le détail de chaque variable est commenté dans `.env.example`.

## 1. Réglages `.env` (redémarrage nécessaire)

| Variable | Valeurs possibles | Défaut | Effet |
|---|---|---|---|
| `AGENT_MODE` | `off` / `ombre` / `actif` / `prioritaire` (toute autre valeur retombe sur `off`) | `off` | `ombre` : l'agent interprète et journalise sans rien montrer. `actif` : ses propositions s'affichent, repli silencieux. `prioritaire` : toute phrase libre va à l'agent avant les règles et les raccourcis (US-287). |
| `AGENT_MAX_TOURS` | entier ≥ 1 | 6 | Borne de la boucle de l'agent (US-257). |
| `COMPAGNON_MOTEUR` | `ancien` / `capacites` (écrit tel quel, sinon `ancien`) | `ancien` | `capacites` : la boucle à capacités sert le panneau de la PWA. Telegram n'est pas concerné (US-346). Exige la migration v81 ; à ne pas activer en prod avant la porte G2. |
| `COMPAGNON_ETAPES_MAX` | entier ≥ 1 | 6 | Appels au modèle par tour, au plus. |
| `COMPAGNON_REPONSES_ECRITES` | `oui` / `non` | `oui` | `non` : le code n'écrit plus de réponse et ne lit plus la phrase. Interrupteur de mesure (G2), pas pour la prod. |
| `COMPAGNON_FIL_TOURS` | entier ≥ 1 | 12 | Tours gardés en entier ; les plus anciens sont résumés en faits établis. |
| `COMPAGNON_FIL_PAUSE_H` | entier ≥ 1 | 3 h | Une pause plus longue clôt la séance. |
| `COMPAGNON_FIL_REPRISE_H` | entier ≥ 1 | 36 h | Pendant ce délai, la séance close est relue en résumé. |
| **`COMPAGNON_PROACTIF`** | `oui`, `1`, `true`, `on`, `actif` ; tout le reste vaut non | **`non`** | `oui` : le distributeur envoie dans Telegram ce que le veilleur détecte. `non` : le veilleur détecte toujours, rien ne part. C'est le retour arrière (US-267, migration v66). |
| `ANALYSE_MAX_TOURS` | entier ≥ 1 | 6 | Tours de lecture de l'analyse approfondie (US-273). |
| `ANALYSE_MAX_JETONS` | entier ≥ 1 | 20000 | Au-delà, l'analyse cesse de lire et rend ce qu'elle a. |

Une valeur numérique invalide ou inférieure à 1 retombe sur le défaut.

## 2. Modèles par type d'appel

| Variable | Défaut | Usage |
|---|---|---|
| `GROQ_MODEL` | (modèle de base) | Repli de tous les types. |
| `GROQ_MODEL_AGENT` | `GROQ_MODEL` | Agent interpréteur. |
| `GROQ_MODEL_COMPAGNON` | `GROQ_MODEL_AGENT` | Boucle à capacités (type `compagnon`). |
| `GROQ_MODEL_COMPAGNON_SIGNAL` | `GROQ_MODEL_AGENT` | Rédaction des messages spontanés. En cas de panne, le gabarit du code part à la place. |
| `GROQ_MODEL_ANALYSE` | `GROQ_MODEL_AGENT` | Analyse approfondie (« Approfondir », `/approfondir`). |
| `GROQ_MODEL_CLASSIFICATION`, `_PARSING`, `_QUESTION`, `_SYNTHESE` | `GROQ_MODEL` | Cascade classique. |
| `GROQ_MODEL_TRANSCRIPTION` | `GROQ_WHISPER_MODEL` | Transcription. |
| `GROQ_MODEL_DICTEE`, `_VOIX`, `_ORAL` | voir `.env.example` | Dictée, synthèse vocale, texte oral (Voxtral). |
| `GROQ_REASONING_EFFORT` | `low` | `aucun` ou vide : le paramètre n'est pas envoyé. |
| `GROQ_TIMEOUT_S` / `GROQ_RETRY_MAX_S` | 30 / 2 | Délai par appel et plafond avant le nouvel essai sur 429/5xx. |

Un préfixe `mistral/` route vers l'API Mistral. Un fournisseur compatible OpenAI se déclare par
`FOURNISSEURS_COMPATIBLES=oai,…`, puis s'utilise avec le préfixe `oai/`. Clés : `MISTRAL_API_KEY`,
`MISTRAL_BASE_URL`, `MISTRAL_API_KEY_MESURE`.

## 3. Voix du compagnon (PWA)

| Variable | Défaut |
|---|---|
| `VOIX_PAR_DEFAUT` | `voice_592` (doit figurer dans le catalogue) |
| `VOIX_CATALOGUE` | `id:Nom[:genre],…` ; vide = catalogue Mistral |
| `VOIX_FORMATS_A_CONVERTIR` | vide |
| `VOIX_DICTEE_DUREE_MAX_S` | 60 |
| `VOIX_DICTEE_TAILLE_MAX_KO` | 3072 |
| `VOIX_PLAFOND_DICTEES_JOUR` | 100 |
| `VOIX_ORAL_MAX_CARACTERES` | 300 |
| `VOIX_PLAFOND_LECTURES_JOUR` | 100 |

## 4. Proactivité : réglages par jardinier (base, `/profil`)

Colonnes de `potager_membres` : `silence_debut`, `silence_fin`, `heure_resume` (entiers 0 à 23, NULL = défaut).
Les modes par thème sont lus par `distributeur.Reglages`.

| Réglage | Valeurs | Défaut |
|---|---|---|
| Mode par thème | `immediat` / `resume` (point du matin) / `coupe` (jamais) | météo : immédiat ; rappels : immédiat ; échéances : résumé ; suivis : résumé ; suggestions : résumé ; bilan du dimanche : immédiat (dimanche 18 h) |
| Plage de silence | début et fin, en heures | 21 h → 8 h |
| Heure du point du matin | 0 à 23 | 8 h |

Thèmes réglables : météo, rappels, échéances (pépinière et récoltes), suivis (levées, arrosages),
suggestions de semis, bilan du dimanche. Le bilan ne bascule jamais en résumé, même sans réaction.

## 5. Constantes du code (modifiables par un diff, pas par le `.env`)

| Constante | Valeur | Rôle |
|---|---|---|
| `FENETRE_REGROUPEMENT` | 30 min | Les signaux de la même demi-heure partent dans un seul message. |
| `NB_SANS_REACTION` | 3 | Après 3 messages d'un thème sans réaction, il passe au point du matin. |
| `HEURE_RAPPEL` | 9 h | Heure des rappels. |
| `HORIZON_METEO_JOURS` | 3 | Jours de prévision regardés. |
| `HORIZON_IMMEDIAT_JOURS` | 1 | Alerte du jour ou du lendemain : tout de suite ; au-delà, elle attend. |
| `SEUIL_CANICULE_C` 🧪 | 32 °C | Canicule. |
| `SEUIL_FORTES_PLUIES_MM` 🧪 | 20 mm | Fortes pluies. |
| `SEUIL_CHALEUR_C` 🧪 | 28 °C | Sécheresse : chaleur... |
| `JOURS_CHAUDS_SECHERESSE` 🧪 | 3 jours | ...annoncée d'affilée... |
| `SEUIL_PLUIE_UTILE_MM` 🧪 | 2 mm | ...sans pluie utile... |
| `JOURS_SANS_ARROSAGE` 🧪 | 5 jours | ...et sans arrosage noté depuis ce délai. |
| `DUREE_PERTINENCE` | 7 jours | Durée de vie d'un signal sans date. |
| `JOURS_BILAN` | 7 | Période couverte par le bilan. |
| `NB_FENETRES_MAX` | 12 | Fenêtres de semis citées dans un signal, au plus. |
| `JOURS_DE_JOURNAL` | 14 | Journal pris en compte par le passage du veilleur. |
| `FENETRE_REPONSE` | 12 h | Délai pour qu'une réponse soit rattachée au message. |
| `NB_MESSAGES_REGARDES` | 20 | Messages examinés pour la distribution. |
| Fenêtre de conversation | 30 min (`conversations.FENETRE`) | Suite d'un échange. |
| Proposition en attente | 30 min en conversation ; 3 jours si notifiée | Durée de validité (`propositions.py`). |
| `DELAI_CORRECTION` | 10 min | Délai pour corriger. |
| `DUREE_INVITATION` | 10 min | Invitation entre les deux canaux. |
| Fenêtres d'actions menées | 24 h (contexte) / 7 jours (lecture) | `actions_menees.py`. |
| `FENETRE_TRAITEES` | 12 h | Échanges traités de la PWA. |

🧪 = seuil à valider (d'après le carnet).

## 6. Réglages voisins (pas le compagnon lui-même)

- Prédiagnostic : `PREDIAGNOSTIC_SEUIL_SYMPTOME` (0,35), `PREDIAGNOSTIC_MAX_PISTES` (3).
- Autres : `RAG_*`, `CALENDRIER_ZONE_DEFAUT`.
- MCP : `MCP_URL_PUBLIQUE`, `MCP_QUOTA_MINUTE` (30), `MCP_QUOTA_JOUR` (1000), `MCP_ACCES_TTL_MIN` (60),
  `MCP_RAFRAICHISSEMENT_TTL_JOURS` (30), `MCP_PERSONNEL_TTL_JOURS` (90).

## 7. Récapitulatif au démarrage

Le bot affiche un récapitulatif de ces valeurs au lancement (`app/config.py`, fonction qui appelle `_ligne(...)`).
Y figurent : `AGENT_MODE`, `AGENT_MAX_TOURS`, `COMPAGNON_PROACTIF`, `COMPAGNON_MOTEUR`, `COMPAGNON_ETAPES_MAX`,
`COMPAGNON_REPONSES_ECRITES`, `COMPAGNON_FIL_TOURS` et les réglages `VOIX_*`.

Non vérifié ou absent du récapitulatif : `COMPAGNON_FIL_PAUSE_H`, `COMPAGNON_FIL_REPRISE_H`, `ANALYSE_*`, `GROQ_MODEL_COMPAGNON*` et `GROQ_MODEL_ANALYSE`.
