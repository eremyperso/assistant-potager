**ID :** US-391
**Titre :** Confirmer dans la PWA tout geste lancé depuis un écran, sans passer par Telegram
**Épic :** ÉPIC 23 — Gaston autonome *(nom à valider)*

**Story :**
En tant que jardinier
Je veux que les boutons de geste des écrans ouvrent directement la carte de Gaston dans la PWA
Afin de noter mon geste sur place, sans qu'il parte attendre dans Telegram

**Contexte fonctionnel :**
Décision du porteur (27/12/2026) : « je ne veux plus de geste vers telegram, terminé. on supprime DEFINITIVEMENT les passages par telegram pour effectuer tel ou tel action ou geste ».

Aujourd'hui, un bouton de geste (levée, mise en godet, mise en terre, perte, clôture d'un lot, « Ajouter » d'un soin du sol, « Enregistrer » d'une fiche calendrier) **dépose** le geste dans une file. Seul Telegram peut le confirmer ; la PWA montre la file sans pouvoir agir, et invite à activer Telegram.

Les règles communes d'US-380 s'appliquent, en particulier R9. Lignes du tableau de parité : **S4, B1 à B4**.

**Critères d'acceptance :**
- [ ] CA1 : Chaque bouton de geste de la PWA ouvre la carte de Gaston, remplie avec ce que l'écran connaît (culture, variété, lot, parcelle, quantité, date) ; confirmer sur place l'écrit au carnet
- [ ] CA2 : S'il manque une information, Gaston pose la même question que pour un geste dit en une phrase, avec les mêmes choix
- [ ] CA3 : Aucun bouton ne dépose plus de geste dans la file. Aucun écran n'invite à activer ou à ouvrir Telegram pour enregistrer un geste, et tout fonctionne pour un jardinier qui n'a jamais lié Telegram
- [ ] CA4 : Les gestes déjà en file au moment de la livraison ne sont pas perdus : Gaston les présente dans la PWA avec « Confirmer », « Plus tard » et « Abandonner ». Chacun garde la date de son dépôt et son potager, et n'est écrit qu'une fois
- [ ] CA5 : La file ne reçoit plus rien ; ses relances et ses avertissements par Telegram cessent une fois qu'elle est vide
- [ ] CA6 : Les protections actuelles des boutons restent : pas plus de plants que le lot n'en a, geste identique déjà en attente signalé, date future ramenée et dite, rien d'affiché pour un membre en lecture seule
- [ ] CA7 : Cycle de vie : une mise en terre depuis un lot diminue le lot et crée les pieds, pour une culture végétative comme reproductrice ; une perte retire des plants ; une clôture termine le lot. Le résultat au carnet est celui du même geste dit à Gaston ou à Telegram
- [ ] CA8 : Après confirmation, l'écran d'origine se met à jour sans rechargement
- [ ] CA9 : Aucun texte de Gaston, d'une carte, d'un bouton ou d'un message de la PWA ne demande de faire ou de confirmer une action dans Telegram. Un contrôle automatique le vérifie
- [ ] CA10 : Corpus `doc_app`, aide et guide mis à jour, en particulier `enregistrer-un-geste.md`, `compagnon-telegram.md` et `pepiniere-par-lot.md`
- [ ] CA type : Le rendu correspond visuellement à la carte de Gaston de référence (US-357) à 375px/768px/desktop

**Question ouverte (porteur) :**
Une carte proposée dans la PWA part aujourd'hui **aussi** dans Telegram, en double, pour qui l'a lié (US-272). La garder comme copie facultative, ou ne plus rien envoyer ? Tant que ce n'est pas tranché, rien ne change sur ce point.

**Notes fonctionnelles :**
- Zone fonctionnelle concernée : enregistrement
- Migration BDD requise : non pressentie, à confirmer
- Dépendances : **US-401**, qui remplace US-344, 381, 382 et 383. À faire juste après elle, avant l'US-403 (porteur, 01/01/2027)
- Remplace le principe de dépôt d'US-196 et US-224 ; reprend CA4 et CA5 d'US-387
- Hors périmètre : le bot Telegram lui-même, qui reste utilisable par qui le souhaite
- Modèle / effort conseillé : **Sonnet 5.5, `medium`**

**Estimation :** 5 points

**Scénario Gherkin :**
```gherkin
Scénario: Mettre un lot en terre sans Telegram
  Given je n'ai jamais lié Telegram et le lot 12 compte 10 plants de tomate
  When je touche "Mettre en terre ici" pour la planche sud
  Then la carte de Gaston s'ouvre dans la PWA avec 10 tomates du lot 12, planche sud
  When je touche "Confirmer"
  Then la plantation est au carnet et la fiche du lot est à jour
  And rien n'est déposé dans la file

Scénario: Un geste déposé avant le changement
  Given un paillage déposé hier attend encore dans la file
  When j'ouvre Gaston
  Then il me le présente avec "Confirmer", "Plus tard" et "Abandonner"
  When je confirme
  Then le paillage est au carnet à la date d'hier
```

**Labels :** `us`, `compagnon`, `pwa`, `enregistrement`
