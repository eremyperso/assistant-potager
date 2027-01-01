**ID :** US-403
**Titre :** Retirer les anciens lecteurs une fois Gaston passé sur le moteur commun
**Épic :** ÉPIC 24 — Un seul lecteur

**Story :**
En tant qu'administrateur
Je veux supprimer les anciens moteurs de lecture devenus inutiles
Afin qu'une phrase soit toujours comprise de la même façon et qu'une correction se fasse à un seul endroit

**Contexte fonctionnel :**
Seconde moitié de l'US-401 du plan, séparée comme le recommande le plan d'organisation du 01/01. Après l'US-401, plus aucun message libre ne devrait passer par les anciens moteurs, mais ils existent encore :

- l'ancien moteur de Gaston dans la PWA ;
- sur Telegram, l'ancien lecteur reste utilisé par les boutons des messages spontanés (choix validé à l'US-396) ;
- des corrections et des lectures par mots-clés restent autour de l'écriture des gestes (audit, cause C5).

Le jardinier ne doit voir aucune différence.

**Critères d'acceptance :**

*Savoir ce que l'on retire*
- [ ] CA1 : Un inventaire est remis au porteur avant toute suppression : chaque élément est « retiré », « gardé » ou « déplacé », avec ce qui s'en sert encore. Le porteur le valide par écrit

*Retirer*
- [ ] CA2 : Il ne reste qu'un lecteur pour les messages libres, texte et voix, sur Telegram et dans la PWA. Ni réglage ni repli ne permet de revenir à un ancien
- [ ] CA3 : Les boutons et les réponses des messages spontanés passent par le moteur commun, avec le même résultat pour le jardinier
- [ ] CA4 : Plus aucun code ne relit, complète ou corrige par mots-clés un geste compris par le modèle. Un test automatique empêche son retour
- [ ] CA5 : Les réglages devenus inutiles disparaissent de l'application et de sa documentation. Un ancien réglage encore présent sur un serveur est signalé au démarrage, sans empêcher l'application de démarrer

*Garder*
- [ ] CA6 : Fonctionnent comme avant : commandes, boutons, boutons de geste des écrans (sur la carte de Gaston depuis l'US-391). Leur ancienne file n'est retirée que si elle est vide partout et que rien d'autre ne s'en sert, connecteur pour assistants externes, suivi des coûts, conseils, météo et mode d'emploi
- [ ] CA7 : Les conversations et les gestes déjà enregistrés restent lisibles ; aucune donnée n'est supprimée
- [ ] CA8 : Le jeu d'évaluation de l'épic 20 peut jouer ses cas de questions sur le moteur commun. Sa mise en état se vérifie sans appel payant ; les anciens rapports sont conservés et signalés comme non comparables

*Vérifier*
- [ ] CA9 : La suite de tests ne compte aucun échec de plus qu'avant le retrait. Les tests supprimés ne portaient que sur des éléments retirés ; leur liste est donnée
- [ ] CA10 : `rejouer_saison.py --verifier` et `--simule` restent à 100 %, sans appel payant
- [ ] CA11 : Les cycles de vie sont revérifiés sur les deux canaux, du début à la fin : **végétatif** (semis, récolte, fin) et **reproducteur** semé en pleine terre (semis, première récolte, récolte suivante, fin). Le carnet est identique avant et après le retrait
- [ ] CA12 : La recette finale est jouée avec l'accord écrit du porteur, après `--dry-run` : le seuil de l'US-400 (au moins 130 ✅ sur 135) est tenu sur la version finale
- [ ] CA13 : Les notes de conception et les fiches d'aide qui décrivent l'ancien fonctionnement sont corrigées dans la même livraison. La réingestion du corpus est signalée au porteur

**Notes fonctionnelles :**
- Zone fonctionnelle concernée : interaction Telegram, enregistrement, consultation (PWA)
- Migration BDD requise : non. Les colonnes devenues inutiles restent ; leur nettoyage serait une US à part
- Dépendances : US-401 et son **GO écrit** (CA19) ; US-391
- **Absorbe l'US-347** (épic 20), dont la condition de mesure G2 est remplacée par la recette de la saison
- Clôt l'épic 24 et ouvre la reprise de l'épic 23 : US-380 réduite
- Volume et coût de CA12 : à annoncer par `--dry-run`, non estimés ici
- À ne pas confondre avec la mise à niveau de la production, chantier séparé
- Modèle / effort conseillé : **Sonnet 5.6, `high`** : suppression large, risque de dépendance oubliée ; ni Opus ni Fable requis

**Estimation :** 5 points

**Scénario Gherkin :**
```gherkin
Scenario: répondre à un message spontané
  Given Gaston a demandé si les semis de céleri ont levé
  When le jardinier répond avec un bouton ou une phrase
  Then la levée lui est proposée par le moteur commun
  And elle n'est notée qu'après son accord

Scenario: rien ne change pour le jardinier
  Given un potager où une culture végétative et des haricots semés en pleine terre sont suivis
  When les mêmes gestes sont joués avant et après le retrait
  Then les carnets, les pieds en place et les rendements sont identiques

Scenario: ancien réglage oublié sur un serveur
  Given un réglage de l'ancien moteur est encore présent sur le serveur
  When l'application démarre
  Then elle fonctionne avec le moteur commun
  And l'ancien réglage est signalé comme ignoré
```

**Labels :** `us`, `compagnon`, `refactoring`, `telegram`, `pwa`
