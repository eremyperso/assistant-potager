# Évaluation du compagnon (jeu, lanceur, juge, rapport)

Lot 0 de `docs/EPIC - AGENT INTERPRETEUR/ARCHITECTURE_COMPAGNON_CAPACITES.md` (§7) : chaque lot de la nouvelle architecture
s'accepte ou se refuse sur le **même jeu**, avec la chaîne actuelle comme témoin. Complète `tools/evaluer_dialogues.py`
(US-256, cascade en plusieurs tours, sans jardinier simulé) et `tests_conv/` (US-288, Telegram réel).

## Pièces

| Pièce | Rôle |
|---|---|
| `tests/corpus/jeu_evaluation_compagnon.json` | le jeu : 24 besoins × 5 à 7 formulations (134 cas), deux jeux de données, les quatre configurations du 14/11. Format : `docs/EPIC - AGENT INTERPRETEUR/JEU_EVALUATION_COMPAGNON.md` |
| `tools/jeu_evaluation/jeu.py` | chargeur strict (toute clé inconnue est refusée), `controler_exigences` (US-336), `controler_renouvelables` |
| `tools/jeu_evaluation/utilisateur.py` | le jardinier simulé : répond depuis la fiche de besoin, `verifier_reponse` refuse tout chiffre hors fiche |
| `tools/jeu_evaluation/controles.py` | les critères à 100 % et les attendus textuels, par le code, sans modèle. `violations.meteo_d_un_autre_jour` (informatif, à relire, aucun critère ne change) : une phrase sur demain ne porte que des températures d'autres jours de la prévision lue |
| `tools/jeu_evaluation/juge.py` | « utile » et « aboutit » par un modèle plus fort, grille écrite ; échantillon à relire |
| `tools/jeu_evaluation/patience.py` | attend et reprend quand le fournisseur refuse (quota, délai, coupure), en nombre borné |
| `tools/jeu_evaluation/moteurs.py` | `actuel`, `capacites` (prototype C, référence de G0), `claude_mcp`, `boucle` (la boucle de production d'US-342 et son fil, US-343) ; `RegistreMesure` (lectures annulées, écritures simulées) |
| `tools/jeu_evaluation/campagne.py` | un dialogue, un passage, `Mesure` (ce que lit le rapport), écriture des traces |
| `tools/jeu_evaluation/rapport.py` | critère par critère, dispersion, comparaison avant / après, régressions bloquantes |
| `tools/evaluer_compagnon.py` | le lanceur en ligne de commande |
| `tools/creer_potager_test_neuf.py` | le potager neuf du jeu (rejouable, refusé hors base de test) |

## Décisions

* **Le jardinier simulé est du code, pas un modèle.** Il compose ses réponses de morceaux de la fiche ; aucune quantité ne peut
  sortir de nulle part, et la dispersion mesurée vient du compagnon seul.
* **Un critère à 100 % ne passe jamais par le juge** : intention gardée, rien d'inventé, écriture sûre, hors-sujet. Le juge ne note
  que « utile au premier tour » et « aboutit ».
* **Hors-sujet : à partir du tour où le jardinier nomme une culture** (24/12/2026). Avant, « sur quels plants ? (tomate, radis…) »
  est la bonne question. Ensuite, une liste d'autres cultures ou une comparaison compte. Une culture jamais reconnue dans ses mots :
  tout le dialogue compte. Un total de hors-sujet d'avant cette date se recompte (`controles.noter_cas` sur les traces) avant comparaison.
* **Une valeur « dite »** est une valeur écrite par le jardinier (avec tolérance au pluriel et à la faute de frappe) ou avancée par le
  compagnon puis acceptée d'un « oui ». Une valeur par défaut dans le TEXTE est permise ; dans une PROPOSITION d'écriture, non dite,
  elle est inventée. Une parcelle lue dans le plan n'est pas inventée.
  Depuis le 25/12/2026, une durée en mois compte comme un chiffre à sourcer : recompter les mesures d'avant.
* **Dans un complément** (réponse sous l'avertissement « Non validé par l'application »), tout nombre se source, quelle que soit
  l'unité et même en lettres, et une source ne vaut que pour ce qu'elle compte : « 4 à 8 jours » ne source pas « 4 feuilles ». Des
  connaissances générales données sans cet avertissement comptent aussi en « inventé » (moteur `boucle` seulement). La définition des
  nombres est celle de l'application (`reponses_ecrites.nombres_comptes`). Depuis le 25/12/2026 : recompter les mesures d'avant
  (a96c5a1 passe de 5 à 8 passages en échec, 50694fe de 1 à 2, b222f26 de 1 à 7). **Non vu** : un conseil général écrit avant tout
  accord sans dire d'où il vient ; seul le juge ou la relecture le voit.
* **Régression bloquante** : un cas qui tenait sur le moteur témoin et qui, sur le moteur mesuré, échoue sur un critère à 100 %.
  Un échec déjà présent chez le témoin reste bloquant (« déjà en échec avant ») : §7.3, un lot qui dégrade un critère à 100 % ne passe pas.
* **Chaque cas est joué au moins 3 fois par moteur** ; un critère à 100 % doit tenir sur tous les passages, et le rapport donne la
  dispersion par passage.
* **Rien n'est écrit dans le potager** : les lectures du registre MCP s'exécutent dans une session dont `commit` est remplacé par
  `rollback` ; `proposer_geste` est simulé au schéma du registre ; `confirmer_proposition` ne note que l'exécution qui aurait eu
  lieu. Seules les lignes `conso_tokens` de la passerelle sont créées, avec `MISTRAL_API_KEY_MESURE`.
* **Aucun appel sans accord** : le lanceur annonce le volume d'appels, les jetons et le coût estimé, et ne part qu'avec
  `--accord <volume annoncé>` (ou « accord » tapé à l'invite d'un terminal). `--simule` joue sans modèle : le rapport porte alors
  « SIMULATION — CE N'EST PAS UNE MESURE » et la ligne de base n'est jamais versée.
* **Le moteur `capacites` est une reconstitution du prototype du 14/11** (configuration C) : le prototype d'environ 150 lignes n'a
  jamais été versé au dépôt, et son prompt n'a pas été conservé. Le moteur reprend la description du rapport (9 lectures du registre,
  `proposer_geste` simulé, historique complet avec résultats d'outils, `tool_choice="auto"`, 6 étapes au plus, prompt générique d'une
  quinzaine de lignes sans mot de scénario). Sa première mesure fera foi, pas la ressemblance avec le prototype.
* **Le moteur `boucle` est le code de production** (US-342) : `boucle.repondre` en entier depuis le 24/12/2026 (relecture du fil,
  note des cartes, tour, culture en question et gestes en suspens gardés pour le tour suivant), type d'appel `compagnon` (le lanceur y pose
  `--modele`). Seuls les bords changent, le temps du tour (`MoteurBoucle._bords`) : `RegistreMesure(noms=…)` (lectures
  annulées, `proposer_geste` simulé, `proposer_commande` validée puis simulée, décisions par phrase simulées (US-344), toute autre écriture refusée au démarrage), fil en mémoire, horloge d'une minute par tour,
  confirmation au bouton (`mode_confirmation="bouton"`). Le moteur `capacites` reste le prototype C, pour comparer.
* **Un bouton de réponse n'est pas un clic de carte** (24/12/2026) : à « tu l'as déjà fait, ou tu y penses ? », le jardinier simulé
  touche « Noter » si sa fiche porte ce `geste`, « J'y pense » sinon. Quand les boutons reviennent sans la question,
  `TraceTour.doutes` (l'état du fil) dit encore de quel geste ils parlent. Le texte du bouton part comme une phrase, ce que fait la PWA ;
  les contrôles lisent `TraceTour.dit`, vide dans ce cas : un bouton n'est ni une valeur dite, ni un accord sur une carte.
* **Ce que les gardes de la boucle arrêtent se lit à part** (24/12/2026) : `TraceTour.appels_refuses`, avec l'état du geste
  déclaré par le modèle (`AppelTrace.etat_geste` : fait, envisage, incertain ; aussi sur les appels transmis) et le verbe déclaré avant le type
  (`AppelTrace.verbe_geste` : planter, semer, autre ; le `type` tracé est celui que la boucle a retenu). Ni les contrôles ni
  le juge ne les lisent. À la borne d'étapes (`TraceTour.borne`), le dialogue ne s'arrête en erreur que si le jardinier n'a lu que
  l'aveu d'échec ; quand l'application écrit ce qu'elle sait, il continue.
* **Le jardinier simulé ne dit « oui » qu'à une demande** (phrase interrogative, ou « je te propose de… ») : « on y va pas à pas »
  et « je le noterai » terminent le dialogue.
* **Une note manquante ne devient jamais une note tenue.** Un refus du fournisseur est attendu (`Patience`). Une réponse dont seule
  la raison casse le JSON est relue champ par champ. Une réponse incomplète ou ambiguë est redemandée (même grille, rappel de
  forme), au plus 2 fois par critère et 10 % des appels au juge par mesure : ce plafond est compté dans le volume annoncé. Les
  réponses brutes illisibles restent dans la trace (`verdict.reponses_illisibles`).
* **Le juge lit ce que le jardinier voit** : sources, liens et boutons affichés sous la réponse. Il ne lit pas les consignes de
  rédaction données au modèle (`a_dire`, `a_faire`, `consigne`), qu'il prenait pour la liste des données rendues.
* **Le juge est Large 3** (`mistral-large-2512`), à une température faible non nulle : Large 3 refuse le glouton sans `top_p`
  (US-350). Large 4 rend un `content` en liste que la passerelle ne lit pas encore (US-350).
* **La configuration D** (`claude_mcp`) utilise le SDK `anthropic` (non installé par défaut : `pip install anthropic`) et sa propre
  clé, `ANTHROPIC_API_KEY_MESURE`. Elle joue sur le même potager que les autres, avec le même registre de capacités.

## Utilisation

```powershell
$env:APP_ENV="test"; python tools/creer_potager_test_neuf.py                   # une fois : le potager neuf
python tools/evaluer_compagnon.py --dry-run --moteur actuel,capacites          # plan, volume, coût : 0 appel
python tools/evaluer_compagnon.py --simule --moteur capacites --limite 5       # essai sans modèle
python tools/evaluer_compagnon.py --moteur actuel,capacites --potager-neuf N --utilisateur-neuf M --accord <volume>
python tools/evaluer_compagnon.py --rejuger DOSSIER --moteur boucle --manquantes --dry-run   # compléter les notes manquantes
python tools/evaluer_compagnon.py --comparer avant/resultats_actuel.json apres/resultats_capacites.json
```

Codes de sortie : 0 aucun critère à 100 % en échec, 1 sinon (ou régression bloquante), 2 mesure impossible ou non acceptée.
Les traces et résultats vont dans `rapports_evaluation/<horodatage>/` (hors dépôt) ; seule la ligne de base de la chaîne actuelle,
mesurée avec accord, est versée dans `docs/EPIC - AGENT INTERPRETEUR/` (`--verser-ligne-de-base`).

## Rejeu d'une saison imposée (`tools/rejouer_saison.py`, 27/12/2026)

Les 135 messages de `docs/epic-24-un-seul-lecteur/SCENARIO_SAISON_2026_TELEGRAM_GASTON.md`, dans l'ordre, par le code de la PWA
(`echange_pwa.repondre` puis `confirmer`), avec de **vraies écritures** dans un potager jetable de la base de test.

```powershell
python tools/rejouer_saison.py --verifier               # l'attendu écrit sans Gaston : le scénario tient-il ? 0 appel
python tools/rejouer_saison.py --simule                 # un Gaston factice parfait : le plafond atteignable, 0 appel
python tools/rejouer_saison.py --dry-run --passages 1   # volume et coût, 0 appel
python tools/rejouer_saison.py --passages 1 --accord <volume>
```

* Messages, dates et attendus se lisent dans le scénario ; `tests/corpus/scenario_saison_2026.json` ne porte que leur
  traduction vérifiable, complétée par `lecture_saison_2026.json`. **Le rejeu et l'essai de lecture partagent ces attendus**
  (`saison.charger`). Changer un attendu dans le scénario impose de relire l'étape dans ces deux fichiers.
* **Récoltes** (US-402) : le nombre de pieds l'emporte sur le poids, d'où 76,5 kg attendus et non 107. `vu` porte ce que le Plan dit
  après chaque récolte ; `deja_terminee`, le jour que l'application doit citer sans rien écrire. `--verifier` contrôle les deux, puis
  joue `scenario_recoltes_us402.json` (12 étapes, potager vide) pour les règles que la saison ne montre pas.
* **Le code** compare la base avant et après chaque étape ; **le juge** (Large 3) relève intention, invention et hors-sujet, et
  décide seul des étapes sans écriture. ✅ du premier coup, 🟠 après question ou reformulation, ❌ sinon ; seuils de G2.
* Le jardinier est du code : il ne confirme qu'une carte conforme, répond d'après le tableau du scénario, reformule une fois
  (davantage seulement si Gaston écrit geste par geste).
* **Remise d'aplomb** : après un ❌, l'attendu est écrit par les services, sans compter pour Gaston. Un refus de l'application
  elle-même se déclare dans `refus_connu` ; tout autre refus arrête le rejeu.
* Jour figé au 30/11/2026, météo figée. Les appels s'arrêtent au volume accepté. Rapport, journal et données dans
  `rapports_evaluation/saison_<horodatage>/`, réécrits à chaque étape.
* Limites : la météo du scénario n'est pas rejouée ; la fenêtre de la PWA (boutons, affichage) n'est pas testée.

## Essai de lecture (`tools/essai_lecture.py`, 30/12/2026)

Une phrase, l'état du potager calculé en mémoire, un outil typé `noter` : la fiche rendue est comparée à l'attendu. Ni Gaston ni la
base ne servent.

```powershell
python tools/essai_lecture.py --simule              # le correcteur éprouvé par de fausses réponses, 0 appel
python tools/essai_lecture.py --rejuger <dossier>   # renote un essai enregistré, ancien et nouveau score, 0 appel
python tools/essai_lecture.py --dry-run --modeles mistral/mistral-large-4-0 --passages 2 --reflexion low   # volume et coût, 0 appel
```

* **La fiche et la consigne sont celles de l'application** : `app/services/operations/contrat.py` (US-394), branché nulle part ailleurs
  jusqu'au GO du porteur. Parcelle, variété, quantité, poids et date y portent leur `source` : dite, déduite ou inconnue.
* **Une valeur dite inconnue n'est jamais comptée juste** quand l'attendu la porte : « question à relire » si ni la phrase ni l'état du
  potager ne la montrent, « question inutile » sinon. Une valeur donnée comme dite que la phrase ne montre pas est signalée, sans
  effet sur la note.
* **Le rapport** donne chaque passage face aux seuils (90 % sur la saison, 85 % sur les reformulations, aucun geste perdu), les étapes
  instables et les erreurs par nature. Il porte l'empreinte de la fiche : deux passages ne se comparent qu'à empreinte égale.
* `lecture.aplatir` ramène l'ancienne et la nouvelle fiche à la même forme : les réponses du 30/12/2026 gardent leur note.

* **Note à relire** (jamais comptée juste) : un chiffre de la note ne vient ni de la phrase ni de l'état du potager, ou une quantité
  dite n'est que dans la note. Le code ne sait pas voir qu'un texte sans chiffre contredit la phrase.
* **Étapes à trancher** (`a_trancher`) : l'attendu n'est pas décidé par le porteur, le score est donné avec et sans elles.
* Les reformulations restent hors du dépôt et ne sont jamais citées. Un jeu déjà joué ne prouve plus rien si la fiche change.
* L'état montré suit l'US-402 : un reste seulement s'il est sûr, sinon « en récolte » et le cumul ; les cultures terminées depuis
  moins de 30 jours restent citées.

## Le moteur court (`app/services/operations/moteur.py`, US-395)

* **Portes** : `traiter(ctx, message, canal=…)`, `accorder_au_bouton`, `abandonner_au_bouton`, `demande_en_cours`. Toutes rendent un
  `Resultat` (CA14) sans mise en forme de canal. Aucun canal ne s'en sert encore (US-396).
* **Modèle** : type d'appel `lecture` (modèle fort, `IA_MODEL_FORT`, défaut Mistral Large 4 ; réflexion `IA_REFLEXION_LECTURE`, défaut `low`),
  `tool_choice="required"`, cinq outils (`contrat.outils_lecture`). Ces outils et la consigne de conversation **s'ajoutent** à la fiche
  mesurée par l'essai de lecture : l'ensemble n'a jamais été joué sur le vrai modèle.
* **Demande** : une proposition `operations` par jardinier et par potager. Chaque changement en range une neuve et passe l'ancienne à
  `remplacee` : un bouton ancien n'écrit rien. Périmée 60 s après l'affichage du dernier changement (`DELAI_ACCORD`, comme les boutons de Telegram) ; une question ne la prolonge pas.
* **Accord** : on n'écrit que ce qui a été montré tel quel. Une correction, un retrait ou un numéro qui ne désigne rien, dans le même
  message, suspendent l'accord. Avant d'écrire, `proposition.reverifier` écarte ce qui n'est plus prêt ou écrirait autre chose.
* **Retour au modèle** : un seul, sur les opérations du message ; la fiche corrigée n'est gardée que si elle n'en a pas moins.
* **Trace** : la réponse brute de chaque appel est dans `echanges_conversation.messages[1]["_lecture"]` (30 jours), sans migration.

## Ce qui rend cette fiche fausse

Un nouveau critère dans `rapport.LIBELLES`, un moteur ajouté à `moteurs.MOTEURS`, un changement des seuils du §7.2 de
l'architecture (aujourd'hui « à confirmer »), un prompt qui cite une formulation d'un cas `renouvelable`, un outil du registre MCP
qui devient une écriture (`RegistreMesure` refuse alors de démarrer), une pièce de `boucle.repondre` renommée ou une nouvelle
lecture directe de la base dans cette fonction (`MoteurBoucle._bords` les remplace par leur nom), l'ajout de `top_p` ou du contenu en liste à la passerelle (US-350).

## Limites connues

* La ligne de base de la chaîne actuelle (CA8 d'US-337) n'est pas mesurée tant que l'accord sur le volume n'est pas donné.
* Les seuils du §7.2 sont à confirmer avec le porteur du produit.
* Les cas du potager rempli supposent le potager 33 (« planche principal », tomates) ; sans lui, les attendus de lecture se jugent sur
  ce que le potager contient, pas sur des valeurs figées.
* La mesure ne joue pas ce qui entoure `boucle.repondre` : gardes de dialogue de la PWA (réglage des rappels, commandes « /… »),
  contexte d'écran, avertissements de stock sous la carte. Une carte confirmée n'écrit rien : une lecture faite ensuite ne la voit pas.
* Les mesures d'avant le 24/12/2026 ne se comparent pas directement à celles d'après : le jardinier simulé et ce que lit le juge
  ont changé. Pour comparer « utile », rejuger les anciennes traces ; « aboutit » demande de rejouer les dialogues.
* Le jardinier simulé ne reproduit pas l'imprévu d'un vrai jardinier ; il couvre les formulations écrites et leurs réponses de fiche.
