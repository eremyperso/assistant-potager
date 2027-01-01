**ID :** US-400
**Titre :** Rejouer la saison 2026 entière sur Telegram et décider de la suite
**Épic :** ÉPIC 24 — Un seul lecteur

**Story :**
En tant qu'administrateur
Je veux rejouer les 135 messages de la saison sur Telegram et comparer chaque résultat à la fiche de recette
Afin de décider sur preuves si le nouveau lecteur peut passer dans la PWA

**Contexte fonctionnel :**
Le 3e passage du 29/12, sur l'ancien moteur, a donné 64 ✅, 21 🟠 et 50 ❌. Les US-395 et 396 ont été validées sur 5 essais seulement, pas sur les étapes 11 à 41 prévues. Cette US apporte donc la vraie preuve de l'épic.

Elle ne corrige rien : elle mesure, classe les écarts et s'arrête.

**Critères d'acceptance :**

*Préparer*
- [ ] CA1 : Avant de jouer, le porteur a tranché les attendus encore ouverts de l'US-392 : CA3 (questions acceptables aux étapes 56, 59, 65, 88, 113) et CA4 (étapes 65, 97, 114, 127). Aucun attendu ne change ensuite au vu d'un résultat
- [ ] CA2 : Les US-397, 398 et 399 sont livrées sur la version jouée. Le relevé porte le commit, le modèle et son réglage ; ni le code ni la consigne ne changent pendant le passage
- [ ] CA3 : `rejouer_saison.py --verifier` et `--simule` sont à 100 %, sans appel payant
- [ ] CA4 : Le volume et le coût sont annoncés par `--dry-run`, et le porteur donne son accord écrit
- [ ] CA5 : Le potager de recette est vide, vérifié en base, et actif avant le premier message

*Jouer*
- [ ] CA6 : Le porteur envoie les 135 messages sur Telegram, dans l'ordre et tels quels, selon les règles du scénario. Une demande échouée n'est reformulée qu'une fois
- [ ] CA7 : Chaque étape reçoit un seul verdict : ✅ conforme du premier coup, question acceptable comprise ; 🟠 conforme après reformulation ou question imprévue ; ❌ échec ou étape rendue injouable par un échec précédent. Le verdict du porteur prime
- [ ] CA8 : Après un ❌ qui bloque la suite, le geste manquant est noté par une commande ou un écran, et signalé au relevé. L'étape reste ❌ et les suivantes sont jouées
- [ ] CA9 : Le contenu de la base est comparé à l'attendu, pas seulement la réponse du bot. Un ✅ dont la donnée enregistrée est fausse devient ❌

*Contrôler la saison*
- [ ] CA10 : Les contrôles de fin sont faits : total pesé de 76,5 kg et détail par culture, aucun doublon, aucune date du jour du rejeu, rien d'écrit à l'étape annulée, correction de juillet appliquée, 10 plants vendus ou donnés, pertes et lots abandonnés conformes
- [ ] CA11 : **Végétatif** : les récoltes comptées retirent les pieds, et les cultures au reste inconnu sont « en récolte » avec leur cumul. **Reproducteur**, semé en pleine terre (haricot) ou planté (tomate) : première récolte, récoltes suivantes et fin de culture donnent le bon rendement, sans retirer de pieds aux récoltes
- [ ] CA12 : Au moins 10 étapes prises au hasard, dont 3 en vocal, sont redites avec les mots du porteur dans un second potager préparé à cet effet. Leur résultat est donné à part

*Conclure*
- [ ] CA13 : Le rapport donne le total par verdict, la comparaison avec le 3e passage et le coût réel. Chaque étape 🟠 ou ❌ est classée : mal comprise, mal contrôlée, mal écrite, mal calculée ou mal répondue, réponse brute du modèle à l'appui
- [ ] CA14 : Le seuil est d'**au moins 130 ✅ sur 135**. Aucun geste écrit sans accord et aucune donnée inventée en silence ne sont tolérés, même au-dessus du seuil
- [ ] CA15 : **ARRÊT** : le porteur juge Telegram et conclut par écrit, GO ou NO-GO. L'US-401 ne démarre pas sans ce GO
- [ ] CA16 : Sous le seuil, aucune règle sur une phrase n'est ajoutée. Les défauts sont regroupés par cause et proposés au porteur

**Notes fonctionnelles :**
- Zone fonctionnelle concernée : interaction Telegram, enregistrement, analyse
- Migration BDD requise : non
- Dépendances : US-392 (CA3 et CA4, à la charge du porteur), US-397, US-398, US-399
- **Coût indicatif** : environ 0,90 $ pour les 135 messages, d'après l'essai de l'US-394 (1,76 $ pour deux passages), hors seconds appels, réponses aux questions et transcription. À remplacer par le résultat de `--dry-run`
- Le passage se joue à la main par le porteur ; il peut s'étaler sur plusieurs jours sur la même version
- Le résultat rejoint le dossier `docs/epic-24-un-seul-lecteur/`, à côté des passages précédents
- Les 135 messages ayant guidé le travail, CA12 vérifie que le lecteur tient aussi avec d'autres mots. Le jeu de reformulations du porteur reste hors dépôt et n'est ni lu ni cité
- Hors périmètre : toute correction, et le rejeu dans la PWA (US-401)
- Modèle / effort conseillé : **Sonnet 5.6, `low`** ; ni Opus ni Fable requis

**Estimation :** 3 points

**Scénario Gherkin :**
```gherkin
Scenario: une bonne réponse avec une mauvaise donnée
  Given le bot annonce une récolte notée
  When la base montre une autre date que celle du message
  Then l'étape est comptée en échec
  And le rapport la classe d'après sa cause

Scenario: seuil atteint
  Given 131 étapes sont conformes du premier coup
  And aucun geste n'a été écrit sans accord
  When le rapport est remis au porteur
  Then l'US-401 attend encore son GO écrit

Scenario: seuil manqué
  Given 124 étapes sont conformes du premier coup
  When le rapport est remis au porteur
  Then les échecs sont regroupés par cause
  And aucune règle sur une phrase n'est ajoutée
```

**Labels :** `us`, `recette`, `compagnon`, `telegram`
