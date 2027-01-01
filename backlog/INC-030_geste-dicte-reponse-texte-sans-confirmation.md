**ID :** INC-030
**Titre :** Geste dicté : la même phrase donne tantôt la carte de confirmation, tantôt une simple réponse en texte qui n'enregistre rien
**Type :** Incident
**Priorité :** Majeur

**Signalé le :** 2026-12-29

**Reproduction (jeu de test réalisé) :**
Bot Telegram (dev), potager « Potager de recette » (n° 33), étape 67 du rejeu de la saison 2026, modèle `mistral/mistral-small-2603`.
1. 15:47:04 : envoyer « le 15/06/26 premieres courgettes !! 2 kg ».
2. 16:02:04 : annuler la confirmation proposée.
3. 16:02:10 : renvoyer exactement la même phrase.

**Résultat obtenu :**
- 1er envoi : le modèle choisit l'outil `saisir_geste`. La récolte est bien comprise (courgette, 2 kg, 15/06/2026, Planche courges) et la
  confirmation est demandée.
- 2e envoi : le modèle répond par du texte seul, sans outil : « Ah, enfin les premières courgettes, Emmanuel ! Deux kilos, c'est du lourd
  pour un début de saison. Tu veux noter ça dans ton carnet ? ». Aucune confirmation n'est préparée et rien n'est écrit en base (vérifié
  selon le signalement).

Traces du 2e envoi :
- `AGENT : conversation — 1 échange(s)`
- `AGENT : projection sans_destruction (15 outils)`
- `AGENT : texte seul → aucune proposition`
- `AGENT : question en attente — … (choix : aucun nommé)`

Aucune capture fournie, seulement les traces du bot.

**Même famille, constatée dans le même passage (étapes du rejeu) :**
- 20, 29, 30, 61 : le bot propose de noter le geste en texte libre, reçoit une validation, et rien n'est enregistré.
- 37, 41 : le bot propose de noter, reçoit « oui », rien n'est enregistré (« oui » vérifié en base, table `echanges_conversation`).
- 42 : arrosage de toutes les planches proposé, puis perte du fil au « oui » (vérifié en base) ; rien n'est enregistré.
- 56, 59 : le bot propose de noter, puis perd le fil au « oui ». Le geste est en plus mal compris (arrachage au lieu de perte en pépinière).
- 51 : 4 essais, 4 fois « Je te propose de noter ce geste… », rien n'est enregistré.

Détail : `docs/epic-24-un-seul-lecteur/SCENARIO_SAISON_2026_resultats_telegram_manuel_passage3_potager33.md`.
Ces étapes montrent le même symptôme, une cause commune n'est pas établie.

**Essais complémentaires du 29/12/2026 (même phrase, relevés dans `echanges_conversation`) :**

| Heure | Mémoire de conversation | Réponse du bot |
|---|---|---|
| 15:47 | vide (dernier échange de plus de 30 min) | carte de confirmation |
| 16:02 | 1 échange récent | texte seul, rien d'écrit |
| 16:06:12 | question en attente (« Tu veux noter ça ? ») | saisie du geste |
| 16:06:36 | échanges récents | texte seul, rien d'écrit |

Le porteur dit avoir reproduit le défaut après un redémarrage du bot. C'est compatible avec la piste de la mémoire : les échanges
sont gardés en base pendant 30 minutes glissantes (`contexte_court.py`, `compagnon/conversations.py`), un redémarrage ne les efface pas.
Corrélation sur 4 envois, cause non prouvée. Contre-essai : aucun message pendant plus de 30 minutes, puis renvoyer la phrase ;
la carte doit revenir.

**Deux chemins selon les 4 premiers mots (relevé après l'étape 71) :**
En `AGENT_MODE=actif`, `annonce_un_geste` (`llm/routeur.py`, `_FENETRE_GESTE_MOTS = 4`) cherche un mot de geste connu dans les
4 premiers mots. Trouvé : la phrase va droit à la saisie. Sinon elle va à l'agent, qui peut répondre en texte sans rien enregistrer.
Règle rejouée sur le message du scénario (pas sur les reformulations), étapes 10 à 71 jouées :

| Chemin | ✅ | 🟠 | ❌ |
|---|---|---|---|
| Direct à la saisie (31) | 28 | 1 | 2 |
| Par l'agent (29) | 6 | 8 | 15 |

- L'étape 71 réussit car « observation » est le 3e mot ; les observations 11, 26, 29 et 61 passent par l'agent et échouent.
- Une date en toutes lettres en tête prend 3 mots sur 4 : la placer à la fin ramène le geste dans la fenêtre (étape 50).
- La mémoire de conversation (ci-dessus) ne joue que sur le chemin de l'agent.
Relevé établi par corrélation et lecture du code ; aucune correction proposée ici.

**Résultat attendu (ou : ce qui ne devrait pas se produire) :**
À chaque envoi, la carte de confirmation de la récolte (courgette, 2 kg, 15/06/2026, Planche courges), sans question intermédiaire en
texte libre.

**Analyse grosse maille (premier niveau — pas un diagnostic) :**
- Zone(s) impactée(s) : Bot Telegram, couche agent (`app/services/agent/`).
- Nature probable : à investiguer. Le modèle n'appelle pas l'outil de saisie et sa réponse en texte est transmise telle quelle.
  Seule différence visible entre les deux envois : l'échange précédent est en mémoire au 2e. Lien de cause non établi.
- Fichiers probablement concernés : `app/services/agent/interpreteur_agent.py` (traces « conversation » vers la ligne 955 et « question en
  attente » vers la ligne 1133), `app/services/agent/contexte_court.py` (mémoire de l'échange et question en attente).
- Incidents voisins, non doublons : INC-022, INC-026 et INC-027 (réponse en texte seul sans outil, mais sur une question ou une clôture
  de lot), INC-023 (clôture annoncée, consultation exécutée).
- Contrainte pour la correction (`CLAUDE.md`, section Compagnon) : pas de règle ni d'expression régulière écrite pour cette phrase.
- Corpus de connaissance concerné : non a priori, la correction rétablit le comportement attendu.

**Labels :** incident, bot
